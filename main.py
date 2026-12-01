import os
from datetime import datetime
from typing import List, Optional
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from supabase import Client, create_client

load_dotenv()

app = FastAPI(title="Maison & Mesa — MVP Restaurante")

if os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


def formato_cop(valor) -> str:
    try:
        numero = int(float(valor))
        return f"${numero:,.0f}".replace(",", ".")
    except (ValueError, TypeError):
        return f"${valor}"


templates.env.filters["cop"] = formato_cop

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
COCINA_PIN = os.getenv("COCINA_PIN", "1234")

supabase: Optional[Client] = None
if SUPABASE_URL and SUPABASE_KEY and SUPABASE_URL != "https://tu-proyecto.supabase.co":
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception as e:
        print(f"Error inicializando Supabase: {e}")

productos_memoria = [
    {
        "id": 1,
        "nombre": "Hamburguesa Clásica",
        "categoria": "Fuertes",
        "precio": 22000,
        "disponible": True,
        "maridaje": "Ideal con Limonada de Coco",
        "imagen": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=600&q=80",
    },
    {
        "id": 2,
        "nombre": "Papas Rústicas",
        "categoria": "Acompañamientos",
        "precio": 9500,
        "disponible": True,
        "maridaje": "Combina perfecto con Fuertes",
        "imagen": "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?auto=format&fit=crop&w=600&q=80",
    },
    {
        "id": 3,
        "nombre": "Limonada de Coco",
        "categoria": "Bebidas",
        "precio": 8000,
        "disponible": True,
        "maridaje": "Refrescante y cremosa",
        "imagen": "https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?auto=format&fit=crop&w=600&q=80",
    },
    {
        "id": 4,
        "nombre": "Pasta Alfredo con Pollo",
        "categoria": "Fuertes",
        "precio": 26500,
        "disponible": True,
        "maridaje": "Sugerencia del chef",
        "imagen": "https://images.unsplash.com/photo-1621996346565-e3dbc646d9a9?auto=format&fit=crop&w=600&q=80",
    },
    {
        "id": 5,
        "nombre": "Brownie con Helado",
        "categoria": "Postres",
        "precio": 12000,
        "disponible": True,
        "maridaje": "Cierre dulce de la casa",
        "imagen": "https://images.unsplash.com/photo-1564355808539-22fda35bed7e?auto=format&fit=crop&w=600&q=80",
    },
]

pedidos_memoria: List[dict] = []


class ItemPedido(BaseModel):
    id: Optional[int] = None
    nombre: str
    precio: int
    cantidad: int
    nota: Optional[str] = ""


class PedidoCrear(BaseModel):
    mesa: str = "01"
    items: List[ItemPedido]
    total: Optional[int] = None


class SolicitudMesa(BaseModel):
    mesa: str = "01"
    motivo: str = "Llamar al mesero"


class DisponibilidadUpdate(BaseModel):
    disponible: bool


class EstadoUpdate(BaseModel):
    estado: str


def _deduplicar_productos(items: list) -> list:
    ids_vistos = set()
    nombres_vistos = set()
    limpios = []
    for p in items:
        pid = p.get("id")
        nombre_norm = str(p.get("nombre", "")).strip().lower()
        if pid is not None and pid in ids_vistos:
            continue
        if nombre_norm and nombre_norm in nombres_vistos:
            continue
        if pid is not None:
            ids_vistos.add(pid)
        if nombre_norm:
            nombres_vistos.add(nombre_norm)
        limpios.append(p)
    return limpios


def obtener_productos_db():
    if supabase:
        try:
            res = supabase.table("productos").select("*").order("id").execute()
            if res.data:
                return _deduplicar_productos(res.data)
        except Exception as e:
            print(f"Aviso leyendo productos en Supabase: {e}")
    return _deduplicar_productos(productos_memoria)


def obtener_pedidos_db():
    if supabase:
        try:
            res = supabase.table("pedidos").select("*").order("id", desc=True).execute()
            if res.data is not None:
                return res.data
        except Exception as e:
            print(f"Aviso leyendo pedidos en Supabase: {e}")
    return pedidos_memoria


def _calcular_total_seguro(items_enviados: List[ItemPedido], catalogo: list) -> tuple[list, int]:
    por_id = {p.get("id"): p for p in catalogo if p.get("id") is not None}
    por_nombre = {
        str(p.get("nombre", "")).strip().lower(): p for p in catalogo if p.get("nombre")
    }

    items_validados = []
    total_calculado = 0

    for item in items_enviados:
        cantidad = max(1, int(item.cantidad))
        prod = por_id.get(item.id) or por_nombre.get(item.nombre.strip().lower())
        if prod and prod.get("disponible") is False:
            raise HTTPException(
                status_code=400,
                detail=f'"{prod.get("nombre")}" está agotado en este momento.',
            )
        precio_real = int(prod["precio"]) if prod and prod.get("precio") is not None else int(item.precio)
        nombre_real = prod["nombre"] if prod and prod.get("nombre") else item.nombre
        total_calculado += precio_real * cantidad
        items_validados.append(
            {
                "id": item.id,
                "nombre": nombre_real,
                "precio": precio_real,
                "cantidad": cantidad,
                "nota": (item.nota or "").strip(),
            }
        )

    return items_validados, total_calculado


@app.get("/menu", response_class=HTMLResponse)
async def vista_menu(request: Request, mesa: str = "01"):
    productos = obtener_productos_db()
    categorias_ordenadas = ["Fuertes", "Acompañamientos", "Bebidas", "Postres"]
    otras_categorias = [
        p.get("categoria", "General")
        for p in productos
        if p.get("categoria", "General") not in categorias_ordenadas
    ]
    categorias = categorias_ordenadas + list(dict.fromkeys(otras_categorias))

    return templates.TemplateResponse(
        request=request,
        name="menu.html",
        context={
            "mesa": mesa or "01",
            "productos": productos,
            "categorias": categorias,
        },
    )


@app.get("/cocina", response_class=HTMLResponse)
async def vista_cocina(request: Request, pin: Optional[str] = None):
    autorizado = pin == COCINA_PIN
    productos = obtener_productos_db() if autorizado else []
    pedidos = obtener_pedidos_db() if autorizado else []

    return templates.TemplateResponse(
        request=request,
        name="cocina.html",
        context={
            "autorizado": autorizado,
            "pin_actual": pin or "",
            "productos": productos,
            "pedidos": pedidos,
        },
    )


@app.get("/api/menu")
async def api_obtener_menu():
    return {"productos": obtener_productos_db()}


@app.get("/api/mesa/{mesa}/estado")
async def api_estado_mesa(mesa: str):
    mesa_limpia = (mesa or "01").strip()
    todos = obtener_pedidos_db()
    pedidos_mesa = [
        p for p in todos if str(p.get("mesa", "01")).strip() == mesa_limpia
    ]
    return {"mesa": mesa_limpia, "pedidos": pedidos_mesa[:8]}


@app.get("/api/cocina/estado")
async def api_cocina_estado(pin: str = Query(...)):
    if pin != COCINA_PIN:
        raise HTTPException(status_code=401, detail="PIN incorrecto")
    return {
        "productos": obtener_productos_db(),
        "pedidos": obtener_pedidos_db(),
    }


@app.post("/api/pedidos")
async def api_crear_pedido(payload: PedidoCrear):
    if not payload.items:
        raise HTTPException(status_code=400, detail="El pedido no tiene productos")

    catalogo = obtener_productos_db()
    items_validados, total_calculado = _calcular_total_seguro(payload.items, catalogo)

    nuevo_pedido = {
        "mesa": payload.mesa or "01",
        "items": items_validados,
        "total": total_calculado,
        "estado": "pendiente",
        "creado_en": datetime.now().strftime("%H:%M:%S"),
    }

    if supabase:
        try:
            res = supabase.table("pedidos").insert(nuevo_pedido).execute()
            if res.data:
                return {"ok": True, "pedido": res.data[0]}
        except Exception as e:
            print(f"Error al guardar pedido en Supabase: {e}")

    nuevo_pedido["id"] = len(pedidos_memoria) + 1
    pedidos_memoria.insert(0, nuevo_pedido)
    return {"ok": True, "pedido": nuevo_pedido}


@app.post("/api/solicitud-mesa")
async def api_solicitud_mesa(payload: SolicitudMesa):
    aviso_pedido = {
        "mesa": payload.mesa or "01",
        "items": [
            {
                "id": None,
                "nombre": f"ATENCIÓN: {payload.motivo}",
                "precio": 0,
                "cantidad": 1,
                "nota": "Solicitud directa desde la mesa",
            }
        ],
        "total": 0,
        "estado": "aviso_mesa",
        "creado_en": datetime.now().strftime("%H:%M:%S"),
    }

    if supabase:
        try:
            res = supabase.table("pedidos").insert(aviso_pedido).execute()
            if res.data:
                return {"ok": True, "pedido": res.data[0]}
        except Exception as e:
            print(f"Error guardando solicitud de mesa en Supabase: {e}")

    aviso_pedido["id"] = len(pedidos_memoria) + 1
    pedidos_memoria.insert(0, aviso_pedido)
    return {"ok": True, "pedido": aviso_pedido}


@app.patch("/api/productos/{producto_id}/disponibilidad")
async def actualizar_disponibilidad(
    producto_id: int,
    payload: DisponibilidadUpdate,
    pin: str = Query(...),
):
    if pin != COCINA_PIN:
        raise HTTPException(status_code=401, detail="PIN incorrecto")

    actualizado_en_db = False
    if supabase:
        try:
            res = (
                supabase.table("productos")
                .update({"disponible": payload.disponible})
                .eq("id", producto_id)
                .execute()
            )
            if res.data:
                actualizado_en_db = True
        except Exception as e:
            print(f"Error actualizando disponibilidad en Supabase: {e}")

    for prod in productos_memoria:
        if prod["id"] == producto_id:
            prod["disponible"] = payload.disponible

    if actualizado_en_db:
        return {"ok": True, "producto_id": producto_id, "disponible": payload.disponible}

    for prod in productos_memoria:
        if prod["id"] == producto_id:
            return {"ok": True, "producto": prod}

    raise HTTPException(status_code=404, detail="Producto no encontrado")


@app.patch("/api/pedidos/{pedido_id}/estado")
async def actualizar_estado_pedido(
    pedido_id: int,
    payload: EstadoUpdate,
    pin: str = Query(...),
):
    if pin != COCINA_PIN:
        raise HTTPException(status_code=401, detail="PIN incorrecto")

    if supabase:
        try:
            res = (
                supabase.table("pedidos")
                .update({"estado": payload.estado})
                .eq("id", pedido_id)
                .execute()
            )
            if res.data:
                return {"ok": True, "pedido": res.data[0]}
        except Exception as e:
            print(f"Error actualizando pedido en Supabase: {e}")

    for ped in pedidos_memoria:
        if ped["id"] == pedido_id:
            ped["estado"] = payload.estado
            return {"ok": True, "pedido": ped}

    raise HTTPException(status_code=404, detail="Pedido no encontrado")
import os
from datetime import datetime
from typing import List, Optional
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from supabase import Client, create_client

load_dotenv()

app = FastAPI(title="Restaurante El Oasis — Carta y Cocina")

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
    {"id": 1, "nombre": "Almuerzo Ejecutivo", "categoria": "Almuerzos", "precio": 18900, "disponible": True, "maridaje": "Sopa, bandeja y bebida (vaso 7 oz)"},
    {"id": 2, "nombre": "Bandeja Corriente", "categoria": "Almuerzos", "precio": 15500, "disponible": True, "maridaje": "Arroz, principio, ensalada, plátano y carne"},
    {"id": 3, "nombre": "Sopa del Día", "categoria": "Almuerzos", "precio": 7000, "disponible": True, "maridaje": "Sopa casera tradicional"},
    {"id": 4, "nombre": "Carne a la Plancha (300gr)", "categoria": "Platos a la Carta", "precio": 31900, "disponible": True, "maridaje": "Con papitas y platanitos"},
    {"id": 5, "nombre": "Chuleta Valluna (300gr)", "categoria": "Platos a la Carta", "precio": 31900, "disponible": True, "maridaje": "Cerdo apanado, papas y platanitos"},
    {"id": 6, "nombre": "Pechuga a la Plancha (300gr)", "categoria": "Platos a la Carta", "precio": 29900, "disponible": True, "maridaje": "Con papitas y platanitos"},
    {"id": 7, "nombre": "Pechuga en Salsa de Champiñones", "categoria": "Platos a la Carta", "precio": 31900, "disponible": True, "maridaje": "Pechuga 300gr, papitas y platanitos"},
    {"id": 8, "nombre": "Pechuga Gratinada (300gr)", "categoria": "Platos a la Carta", "precio": 31900, "disponible": True, "maridaje": "Con papitas y platanitos"},
    {"id": 9, "nombre": "Costillas BBQ (400gr)", "categoria": "Platos a la Carta", "precio": 31900, "disponible": True, "maridaje": "Con papitas y platanitos"},
    {"id": 10, "nombre": "Alitas BBQ (5 unidades)", "categoria": "Platos a la Carta", "precio": 22000, "disponible": True, "maridaje": "Con papitas y platanitos"},
    {"id": 11, "nombre": "Trucha en Salsa (Champiñones o Camarones)", "categoria": "Pescados", "precio": 31900, "disponible": True, "maridaje": "Trucha 350gr bañada en salsa con patacón"},
    {"id": 12, "nombre": "Bagre en Salsa (350gr)", "categoria": "Pescados", "precio": 31900, "disponible": True, "maridaje": "Con salsa de la casa y patacón"},
    {"id": 13, "nombre": "Filete Mojarra Apanada", "categoria": "Pescados", "precio": 31900, "disponible": True, "maridaje": "Dos filetes en panko y patacón"},
    {"id": 14, "nombre": "Pollo Broaster Entero", "categoria": "Pollo", "precio": 40000, "disponible": True, "maridaje": "4 arepas, 1 yuca, papa francesa y platanitos"},
    {"id": 15, "nombre": "1/2 Pollo Broaster", "categoria": "Pollo", "precio": 22000, "disponible": True, "maridaje": "2 arepas, 1 yuca, papa francesa y platanitos"},
    {"id": 16, "nombre": "1/4 Pollo Broaster", "categoria": "Pollo", "precio": 12000, "disponible": True, "maridaje": "Con papa francesa"},
    {"id": 17, "nombre": "Arroz Chino Especial (400gr)", "categoria": "Arroz Chino", "precio": 26900, "disponible": True, "maridaje": "Pollo, cerdo, camarones y jamón con papa francesa"},
    {"id": 18, "nombre": "Arroz Chino con Costillas", "categoria": "Arroz Chino", "precio": 30900, "disponible": True, "maridaje": "1/2 porción de arroz + 250gr costillas y papa francesa"},
    {"id": 19, "nombre": "Perro Americano Sencillo", "categoria": "Comidas Rápidas", "precio": 9900, "disponible": True, "maridaje": "Salchicha americana, ripio, queso y cebolla caramelizada"},
    {"id": 20, "nombre": "Perro Especial Oasis", "categoria": "Comidas Rápidas", "precio": 13900, "disponible": True, "maridaje": "Con 3 huevos de codorniz, tocineta y 3 tajadas de queso"},
    {"id": 21, "nombre": "Salchipapa Tradicional", "categoria": "Comidas Rápidas", "precio": 11900, "disponible": True, "maridaje": "Salchicha americana y papa francesa"},
    {"id": 22, "nombre": "Salchipapa Especial Oasis", "categoria": "Comidas Rápidas", "precio": 22000, "disponible": True, "maridaje": "Carne desmechada, maíz tierno, huevos de codorniz y queso"},
    {"id": 23, "nombre": "Hamburguesa de la Casa", "categoria": "Hamburguesas", "precio": 17000, "disponible": True, "maridaje": "Carne artesanal, cebolla caramelizada, queso y tocineta"},
    {"id": 24, "nombre": "Hamburguesa Tocineta-Huevo", "categoria": "Hamburguesas", "precio": 19900, "disponible": True, "maridaje": "Búfalo, res o pollo apanado + huevo frito y tocineta"},
    {"id": 25, "nombre": "Ensalada de Frutas Grande", "categoria": "Frutería", "precio": 15900, "disponible": True, "maridaje": "Fruta fresca, queso y helado"},
    {"id": 26, "nombre": "Salpicón con Helado", "categoria": "Frutería", "precio": 8900, "disponible": True, "maridaje": "Refrescante copa de fruta picada"},
    {"id": 27, "nombre": "Jugo Natural en Agua", "categoria": "Bebidas", "precio": 5900, "disponible": True, "maridaje": "Maracuyá, lulo, mora o guanábana"},
    {"id": 28, "nombre": "Jugo Natural en Leche", "categoria": "Bebidas", "precio": 7900, "disponible": True, "maridaje": "Cremoso en leche (Maracuyá, lulo, mora, guanábana)"},
]

pedidos_memoria: List[dict] = []
calificaciones_memoria: List[dict] = []


class ItemPedido(BaseModel):
    id: Optional[int] = None
    nombre: str
    precio: int
    cantidad: int
    nota: Optional[str] = ""


class PedidoCrear(BaseModel):
    mesa: str = "01"
    cliente_nombre: str
    cliente_telefono: str
    items: List[ItemPedido]
    total: Optional[int] = None


class SolicitudMesa(BaseModel):
    mesa: str = "01"
    cliente_nombre: Optional[str] = "Comensal"
    motivo: str = "Llamar al mesero"


class CalificacionCrear(BaseModel):
    mesa: str = "01"
    cliente_nombre: str
    estrellas: int
    comentario: Optional[str] = ""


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
    por_nombre = {str(p.get("nombre", "")).strip().lower(): p for p in catalogo if p.get("nombre")}

    items_validados = []
    total_calculado = 0

    for item in items_enviados:
        cantidad = max(1, int(item.cantidad))
        prod = por_id.get(item.id) or por_nombre.get(item.nombre.strip().lower())
        if prod and prod.get("disponible") is False:
            raise HTTPException(status_code=400, detail=f'"{prod.get("nombre")}" está agotado en este momento.')
        precio_real = int(prod["precio"]) if prod and prod.get("precio") is not None else int(item.precio)
        nombre_real = prod["nombre"] if prod and prod.get("nombre") else item.nombre
        total_calculado += precio_real * cantidad
        items_validados.append({
            "id": item.id,
            "nombre": nombre_real,
            "precio": precio_real,
            "cantidad": cantidad,
            "nota": (item.nota or "").strip(),
        })

    return items_validados, total_calculado


@app.get("/")
async def raiz():
    return RedirectResponse(url="/menu")


@app.get("/menu", response_class=HTMLResponse)
async def vista_menu(request: Request, mesa: str = "01"):
    productos = obtener_productos_db()
    categorias_ordenadas = [
        "Almuerzos",
        "Platos a la Carta",
        "Pescados",
        "Pollo",
        "Arroz Chino",
        "Comidas Rápidas",
        "Hamburguesas",
        "Frutería",
        "Bebidas",
    ]
    otras_categorias = [
        p.get("categoria", "General")
        for p in productos
        if p.get("categoria", "General") not in categorias_ordenadas
    ]
    categorias = [c for c in (categorias_ordenadas + list(dict.fromkeys(otras_categorias))) if any(p.get("categoria") == c for p in productos)]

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
    pedidos_mesa = [p for p in todos if str(p.get("mesa", "01")).strip() == mesa_limpia]
    return {"mesa": mesa_limpia, "pedidos": pedidos_mesa[:8]}


@app.get("/api/cocina/estado")
async def api_cocina_estado(pin: str = Query(...)):
    if pin != COCINA_PIN:
        raise HTTPException(status_code=401, detail="PIN incorrecto")
    return {"productos": obtener_productos_db(), "pedidos": obtener_pedidos_db()}


@app.post("/api/pedidos")
async def api_crear_pedido(payload: PedidoCrear):
    if not payload.items:
        raise HTTPException(status_code=400, detail="El pedido no tiene productos")

    catalogo = obtener_productos_db()
    items_validados, total_calculado = _calcular_total_seguro(payload.items, catalogo)

    nuevo_pedido = {
        "mesa": payload.mesa or "01",
        "cliente_nombre": payload.cliente_nombre.strip(),
        "cliente_telefono": payload.cliente_telefono.strip(),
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
            print(f"Aviso guardando pedido en Supabase: {e}")

    nuevo_pedido["id"] = len(pedidos_memoria) + 1
    pedidos_memoria.insert(0, nuevo_pedido)
    return {"ok": True, "pedido": nuevo_pedido}


@app.post("/api/solicitud-mesa")
async def api_solicitud_mesa(payload: SolicitudMesa):
    aviso_pedido = {
        "mesa": payload.mesa or "01",
        "cliente_nombre": payload.cliente_nombre or "Comensal",
        "items": [
            {
                "id": None,
                "nombre": f"ATENCIÓN ({payload.cliente_nombre}): {payload.motivo}",
                "precio": 0,
                "cantidad": 1,
                "nota": "Solicitud desde la pantalla de mesa",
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
            print(f"Aviso guardando solicitud en Supabase: {e}")

    aviso_pedido["id"] = len(pedidos_memoria) + 1
    pedidos_memoria.insert(0, aviso_pedido)
    return {"ok": True, "pedido": aviso_pedido}


@app.post("/api/calificacion")
async def api_guardar_calificacion(payload: CalificacionCrear):
    registro = {
        "mesa": payload.mesa,
        "cliente_nombre": payload.cliente_nombre,
        "estrellas": payload.estrellas,
        "comentario": payload.comentario or "",
        "creado_en": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    if supabase:
        try:
            supabase.table("calificaciones").insert(registro).execute()
        except Exception as e:
            print(f"Aviso guardando calificación en Supabase: {e}")
    calificaciones_memoria.append(registro)
    return {"ok": True}


@app.patch("/api/productos/{producto_id}/disponibilidad")
async def actualizar_disponibilidad(producto_id: int, payload: DisponibilidadUpdate, pin: str = Query(...)):
    if pin != COCINA_PIN:
        raise HTTPException(status_code=401, detail="PIN incorrecto")

    if supabase:
        try:
            res = supabase.table("productos").update({"disponible": payload.disponible}).eq("id", producto_id).execute()
            if res.data:
                return {"ok": True, "producto_id": producto_id, "disponible": payload.disponible}
        except Exception as e:
            print(f"Error actualizando disponibilidad en Supabase: {e}")

    for prod in productos_memoria:
        if prod["id"] == producto_id:
            prod["disponible"] = payload.disponible
            return {"ok": True, "producto": prod}

    raise HTTPException(status_code=404, detail="Producto no encontrado")


@app.patch("/api/pedidos/{pedido_id}/estado")
async def actualizar_estado_pedido(pedido_id: int, payload: EstadoUpdate, pin: str = Query(...)):
    if pin != COCINA_PIN:
        raise HTTPException(status_code=401, detail="PIN incorrecto")

    if supabase:
        try:
            res = supabase.table("pedidos").update({"estado": payload.estado}).eq("id", pedido_id).execute()
            if res.data:
                return {"ok": True, "pedido": res.data[0]}
        except Exception as e:
            print(f"Error actualizando pedido en Supabase: {e}")

    for ped in pedidos_memoria:
        if ped["id"] == pedido_id:
            ped["estado"] = payload.estado
            return {"ok": True, "pedido": ped}

    raise HTTPException(status_code=404, detail="Pedido no encontrado")
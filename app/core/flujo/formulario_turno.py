"""EL FORMULARIO EN EL RECORRIDO DEL MENSAJE, 12-dic-2026, pedido de Martin, detras de una llave apagada.

El formulario de `app/core/formulario` contesta el turno solo para los clientes de `FORMULARIO_USUARIOS`. Vacia, que
es como viene, nadie lo usa y el turno sigue por el flujo nuevo como siempre: con la llave apagada este archivo no
carga el formulario. Con un asterisco lo usan todos.

El estado de la charla del formulario, el pedido, lo ofrecido, el tope y el pago, se guarda como texto JSON en el
documento de la charla, `formulario_estado`: Firestore no acepta listas dentro de listas y asi no hay que mirar su forma.

Dos mensajes del mismo cliente casi juntos leian el mismo estado y el segundo pisaba lo que guardo el primero: por eso
el turno del formulario va con un cerrojo por cliente, el segundo espera al primero. Vale dentro de una instancia.

Si el formulario falla, el turno sigue por el flujo nuevo, el de respaldo, y queda en el log.

Los productos los lee de Firestore, los mismos que el resto del bot; el banco lee la copia del repo pasada por la misma
carga. `banco_pruebas/comparar_firestore.py` dice si las dos son la misma tienda.
"""
import asyncio
import contextlib
import json

from app.config import get_settings
from app.logger import get_logger
from app.storage import firestore_client as fc

log = get_logger(__name__)
_CERROJOS: dict = {}


def activo_para(user_id: str) -> bool:
    lista = {u.strip() for u in (get_settings().FORMULARIO_USUARIOS or "").split(",") if u.strip()}
    return "*" in lista or str(user_id) in lista


@contextlib.asynccontextmanager
async def cerrojo(clave):
    """Un candado por cliente mientras haya un turno suyo andando o esperando; despues se borra."""
    c = _CERROJOS.setdefault(clave, [asyncio.Lock(), 0])
    c[1] += 1
    try:
        async with c[0]:
            yield
    finally:
        c[1] -= 1
        if not c[1]:
            _CERROJOS.pop(clave, None)


async def responder(user_id, raw_message, tienda_id, conv, trace_id):
    """El texto y el estado nuevo, o None si el formulario fallo y el turno tiene que seguir por el respaldo."""
    try:
        from app.core.formulario import fuente
        fuente.DE_FIRESTORE = True  # los productos de Firestore; vale para la primera carga, la que arma el indice
        estado = json.loads(conv.get("formulario_estado") or "null")
        return await _con_ficha(raw_message, estado, conv, trace_id)
    except Exception as e:  # noqa: BLE001 — el cliente recibe la respuesta del flujo de respaldo
        log.error("formulario_error", trace_id=trace_id, user_id=user_id, error=str(e)[:300])
        return None


async def _con_ficha(raw_message, estado, conv, trace_id):
    """La ficha completa: la charla entera y el pedido entero rehecho cada turno. Una charla que venia del formulario
    viejo arranca con su historial guardado."""
    from app.core.formulario import ficha as FI
    if not (estado or {}).get("charla"):
        estado = {"charla": [list(x) for x in _charla_entera(conv.get("history") or [])], "ficha": {}}
    antes = FI.LLAMADAS[-1] if FI.LLAMADAS else None
    res = await asyncio.to_thread(FI.turno, raw_message, estado)
    det = res.get("detalle") or {}
    log.info("ficha_turno", trace_id=trace_id, lineas=len(res["ficha"].get("lineas") or []),
             llamadas=_llamadas_del_turno(FI.LLAMADAS, antes), mensaje=raw_message[:2000],
             lectura=_json_corto(det.get("lectura")), bloques=_json_corto(det.get("bloques")))
    return res["texto"], json.dumps(res["estado"], ensure_ascii=False)


def _llamadas_del_turno(todas, antes):
    """Las llamadas al modelo de este turno, la lectura y la redaccion: las que vienen despues de la ultima del turno
    anterior. Con dos clientes a la vez en la misma instancia se pueden mezclar; cada una dice su modo."""
    idx = next((i for i in range(len(todas) - 1, -1, -1) if todas[i] is antes), -1) if antes is not None else -1
    return todas[idx + 1:][-4:]


def _json_corto(x, tope=20000):
    """Lo que leyo Luna y lo que puso el codigo, como texto, para que el log diga de quien es cada falla."""
    return json.dumps(x, ensure_ascii=False, default=str)[:tope] if x is not None else None


def _charla_entera(history):
    return [("Cliente" if h.get("role") == "user" else "Tienda", h.get("content") or "") for h in history]


def guardar(user_id, history, conv, tienda_id, estado, trace_id):
    try:
        fc.save_conversation(user_id, history, conv.get("summary") or "", tienda_id=tienda_id,
                             estado_conversacion="en_curso", formulario_estado=estado)
    except Exception as e:  # noqa: BLE001 — el cliente recibe su respuesta aunque no se haya guardado
        log.error("formulario_guardar_error", trace_id=trace_id, error=str(e)[:200])

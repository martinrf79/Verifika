"""EL TURNO — el mensaje, el flujo nuevo de dos llamadas con su memoria, y la respuesta (20-oct-2026; el flujo, 17-nov).

Desde el 17-nov, por orden de Martin, FICHA 101, el turno lo contesta el flujo nuevo, `nuevo/turno.py`: la llamada 0
separa y traduce, los cinco nexos con Jev buscan en la tienda, el codigo arma la respuesta y la segunda llamada la retoca
y manda los comandos del pedido. El agente de la FICHA 83 quedo archivado: se vuelve a el con git revert. La memoria de
la charla es el historial y `memoria_agente`, en el documento de la charla.

Desde el 12-dic, con la llave `FORMULARIO_USUARIOS`, el formulario contesta a los clientes de la lista, un turno por
cliente a la vez, y si falla sigue el flujo nuevo: ver `formulario_turno.py`. La llave viene apagada.
"""
from app.config import get_settings
from app.core import guardas_salida as gs
from app.core.contexto_turno import set_current_tienda
from app.logger import get_logger
from app.storage import firestore_client as fc

from . import agente, formulario_turno
from .nuevo import turno as flujo

log = get_logger(__name__)
settings = get_settings()


async def procesar_turno(user_id: str, raw_message: str, tienda_id: str, canal: str, trace_id: str) -> str:
    set_current_tienda(tienda_id)
    if formulario_turno.activo_para(user_id):
        async with formulario_turno.cerrojo((tienda_id, user_id)):
            return await _turno(user_id, raw_message, tienda_id, canal, trace_id, con_formulario=True)
    return await _turno(user_id, raw_message, tienda_id, canal, trace_id)


async def _turno(user_id, raw_message, tienda_id, canal, trace_id, con_formulario=False):
    conv = fc.get_conversation(user_id, tienda_id=tienda_id) or {}
    if con_formulario:
        r = await formulario_turno.responder(user_id, raw_message, tienda_id, conv, trace_id)
        if r:
            texto, history = _con_historia(conv.get("history") or [], raw_message, r[0], tienda_id)
            formulario_turno.guardar(user_id, history, conv, tienda_id, r[1], trace_id)
            return texto
    history = conv.get("history") or []
    memoria = agente.memoria_de(conv)
    r = await flujo.responder(raw_message, history, memoria, user_id, canal, tienda_id, trace_id)
    if "respuesta" not in r:
        from app.core.guia_venta_prosa import mensaje
        return mensaje("sobrecarga", "Perdón, estoy con mucha demanda en este momento. "
                                     "Probá de nuevo en un ratito y te respondo. 🙏")
    texto, history = _con_historia(history, raw_message, r["respuesta"], tienda_id)
    try:
        fc.save_conversation(user_id, history, conv.get("summary") or "", tienda_id=tienda_id,
                             estado_conversacion="en_curso", memoria_agente=memoria,
                             ultimo_presupuesto=(r.get("presupuesto") or "")[-1500:] or None)
    except Exception as e:  # noqa: BLE001 — el cliente recibe su respuesta aunque no se haya guardado
        log.error("flujo_guardar_error", trace_id=trace_id, error=str(e)[:200])
    return texto


def _con_historia(history, raw_message, texto, tienda_id):
    """El texto final, con el saludo si es el primer mensaje, y el historial con el turno agregado."""
    texto = texto.strip() or "¿En qué te puedo ayudar?"
    if not history:
        texto = gs.con_saludo_inicial(texto, gs.business_name(tienda_id))
    return texto, (history + [{"role": "user", "content": raw_message},
                              {"role": "assistant", "content": texto}])[-(settings.HISTORY_LIMIT * 2):]

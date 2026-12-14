"""LUNA COMO CHAT, 14-dic-2026, pedido de Martin: la prueba de si Luna sola, conversando como un chat comun, contesta bien
donde la ficha rompe la union de las piezas.

Lo que hace cada uno:
1. Luna conversa con la charla entera como memoria, como un chat. Tiene tres herramientas: buscar en el catalogo,
   cotizar el pedido entero y leer un tema de la FAQ. No escribe ningun precio ni cuenta de la cotizacion: pone la marca
   {COTIZACION} y el codigo la reemplaza por la ultima cotizacion, armada con las funciones del bot,
   `ficha_lineas.bloque_pedido` y `bloque_cuentas`: precios del catalogo, envio por provincia, reparto y descuento.
2. El control, en el codigo, despues: cada monto que Luna escriba fuera de la marca tiene que ser un precio de un producto
   que trajo una herramienta, o un monto de la FAQ leida. Si marca, Luna reescribe una vez con el motivo; si vuelve a
   marcar, sale solo la cotizacion del codigo.

Entra por la puerta de WhatsApp, `app.main._process_and_reply_whatsapp`, con la charla guardada entre turnos; lo que se
reemplaza es el turno de la ficha, `formulario_turno.responder`, por este chat. La red de WhatsApp y Firestore van
simuladas, como en `diagnostico_13dic/diag.py`.

uso: python3 chat.py ETIQUETA [VUELTAS]      graba chat_<etiqueta>.jsonl
"""
import asyncio
import json
import os
import re
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, REPO + "/banco_pruebas")
os.chdir(REPO)
import flujo_entero as FE  # noqa: E402

os.environ["FORMULARIO_USUARIOS"] = "*"
import app.main as M  # noqa: E402
import app.core.notificador as N  # noqa: E402
from app.storage import firestore_client as fc  # noqa: E402
from app.core.flujo import formulario_turno as FT  # noqa: E402
from app.core.formulario import buscador as B, fuente as _FU  # noqa: E402,F401
from app.core.formulario.ficha_lineas import bloque_pedido, bloque_cuentas, unificar_destinos  # noqa: E402
from app.core.formulario.ficha_base import _precio  # noqa: E402
from banco_pruebas import sim_firestore as _SIM  # noqa: E402
import costo  # noqa: E402

fc.get_config = lambda key, default=None, tienda_id=None: _SIM._CONFIG.get(key, default)
_SIM.install()

MODELO = os.environ.get("CHAT_MODELO") or "gpt-6-luna"
ESFUERZO = os.environ.get("CHAT_ESFUERZO", "low")
TOPE_DOLARES = float(os.environ.get("DOLARES") or 0.30)
LLAMADAS = []
FAQ = {t["tema"]: t for t in json.load(open(REPO + "/data/clientes/verifika_prod/faq.json", encoding="utf-8"))}
RUBROS = sorted({k[0] for k in B.TODAS})

SISTEMA = f"""Sos el vendedor de Verifika Tech, una tienda de tecnologia de Argentina, y le contestas a un cliente por
WhatsApp. Hablas en espanol argentino, con voseo, corto y claro.

Lo que no sale de una herramienta no lo sabes: no inventes productos, precios, stock, envios, plazos ni politicas.
- buscar: los productos de un rubro, con precio, stock, origen y cada dato de la ficha. Rubros: {", ".join(RUBROS)}.
- cotizar: el pedido ENTERO como esta ahora, cada renglon con su producto, cantidad y destino, y el pago dicho por el
  cliente hasta ahora, todas sus partes. El codigo calcula precios, envios, reparto y descuentos.
- faq: un tema de la tienda: {", ".join(FAQ)}.

Cuando cotices, no escribas ningun numero de la cotizacion: pone la marca {{COTIZACION}} donde va, y el codigo la
reemplaza por la cuenta exacta. Fuera de la marca, solo podes escribir precios de productos que trajo buscar.
Si el cliente pide algo que el catalogo no tiene, decilo y ofrece lo mas cercano segun lo que pidio. Si algo es ambiguo
y cambia la cotizacion, pregunta una sola vez. Si es lo mas razonable, asumilo y decilo. No pidas DNI, CUIT ni tarjeta:
para cerrar solo el nombre."""

HERRAMIENTAS = [
    {"type": "function", "name": "buscar", "strict": True,
     "description": "Los productos con stock de un rubro, del mas barato al mas caro, con todos sus datos.",
     "parameters": {"type": "object", "additionalProperties": False, "required": ["rubro"],
                    "properties": {"rubro": {"type": "string", "enum": RUBROS}}}},
    {"type": "function", "name": "cotizar", "strict": True,
     "description": "Cotiza el pedido entero. Devuelve la cuenta exacta que va en {COTIZACION}, o los errores.",
     "parameters": {"type": "object", "additionalProperties": False, "required": ["renglones", "pago"], "properties": {
         "renglones": {"type": "array", "items": {
             "type": "object", "additionalProperties": False, "required": ["id", "cantidad", "destino"],
             "properties": {"id": {"type": "string", "description": "el id exacto que dio buscar"},
                            "cantidad": {"type": "integer"},
                            "destino": {"type": ["string", "null"], "description": "localidad, o null si no la dijo"}}}},
         "pago": {"type": "array", "items": {
             "type": "object", "additionalProperties": False, "required": ["medio", "porcentaje"],
             "properties": {"medio": {"type": ["string", "null"]}, "porcentaje": {"type": "number"}}}}}}},
    {"type": "function", "name": "faq", "strict": True, "description": "La respuesta de la tienda sobre un tema.",
     "parameters": {"type": "object", "additionalProperties": False, "required": ["tema"],
                    "properties": {"tema": {"type": "string", "enum": list(FAQ)}}}},
]


def _buscar(a, vistos):
    ks = sorted([k for k in B.CLAVES if k[0] == a["rubro"]], key=lambda k: B.FUENTE[k]["precio"])
    filas = [B.fila(k) for k in ks]
    vistos.update(f["precio"] for f in filas)
    return {"rubro": a["rubro"], "productos": filas, "comun_a_todos": B._COMUN.get(a["rubro"]) or {}}


def _cotizar(a, vistos, estado):
    errores, pedido = [], []
    for r in a["renglones"]:
        k = tuple(r["id"].split(" | "))
        if k not in B.F.VISTA:
            errores.append(f"no existe el producto {r['id']}: usa el id exacto de buscar")
        elif B.FUENTE[k]["stock"] <= 0:
            errores.append(f"{r['id']} esta agotado")
        else:
            pedido.append({"producto": r["id"], "cantidad": int(r["cantidad"]), "destino": r.get("destino"),
                           "elegido_por": "cliente", "que": r["id"], "rubro": k[0]})
            vistos.add(_precio(r["id"]))
    if errores:
        return {"errores": errores}
    pedido = unificar_destinos(pedido)
    texto = "Tu pedido:\n" + bloque_pedido(pedido) + "\n\n" + bloque_cuentas(pedido, a["pago"])
    estado["cotizacion"] = texto
    return {"cotizacion": texto, "nota": "va en {COTIZACION}; no copies sus numeros"}


def _faq(a, montos):
    t = FAQ[a["tema"]]
    for v in t.get("valores") or []:
        for c in ("monto", "monto_min", "monto_max", "umbral_ars"):
            if isinstance(v.get(c), (int, float)):
                montos.add(int(v[c]))
    return {"tema": a["tema"], "respuesta": t.get("respuesta"), "valores": t.get("valores")}


def _llamar(entrada):
    from openai import OpenAI
    cli = OpenAI(api_key=(os.environ.get("OPENAI_API_KEY") or "").split()[0], timeout=120, max_retries=1)
    t0 = time.time()
    r = cli.responses.create(model=MODELO, instructions=SISTEMA, input=entrada, tools=HERRAMIENTAS,
                             reasoning={"effort": ESFUERZO})
    LLAMADAS.append({"modelo": MODELO, "entrada": r.usage.input_tokens, "salida": r.usage.output_tokens,
                     "seg": round(time.time() - t0, 1)})
    return r


def _montos(texto):
    return [int(x.replace(".", "")) for x in re.findall(r"\$\s?(\d{1,3}(?:\.\d{3})+|\d+)", texto)]


def control(texto, vistos):
    """Lo que el codigo no deja salir: un monto que no es precio de un producto traido ni de la FAQ leida."""
    fuera = [m for m in _montos(texto.replace("{COTIZACION}", "")) if m not in vistos]
    return f"escribiste montos que no salen de ninguna herramienta: {fuera}" if fuera else None


def turno_chat(charla, estado, mensaje, reg):
    entrada = [{"role": "user" if q == "Cliente" else "assistant", "content": t} for q, t in charla]
    entrada.append({"role": "user", "content": mensaje})
    vistos, reg["herramientas"], reg["control"] = set(estado.get("vistos") or []), [], []
    texto = None
    for intento in range(2):
        for _ in range(8):
            r = _llamar(entrada)
            llamadas = [o for o in r.output if o.type == "function_call"]
            if not llamadas:
                texto = r.output_text
                break
            entrada += [o.model_dump(exclude_none=True) for o in r.output]
            for c in llamadas:
                a = json.loads(c.arguments)
                out = (_buscar(a, vistos) if c.name == "buscar" else _cotizar(a, vistos, estado)
                       if c.name == "cotizar" else _faq(a, vistos))
                reg["herramientas"].append({"nombre": c.name, "args": a,
                                            "salida": out if c.name != "buscar" else f"{len(out['productos'])} filas"})
                entrada.append({"type": "function_call_output", "call_id": c.call_id,
                                "output": json.dumps(out, ensure_ascii=False)})
        malo = control(texto or "", vistos)
        reg["control"].append(malo)
        if not malo:
            break
        entrada += [{"role": "assistant", "content": texto},
                    {"role": "user", "content": f"[control de la tienda, no del cliente] {malo}. Reescribi la "
                                                "respuesta sin esos montos; las cuentas van en {COTIZACION}."}]
    if malo or not texto:
        reg["salio"] = "el texto del codigo"
        texto = estado.get("cotizacion") or "Perdón, no pude armar bien la respuesta: ¿me lo repetís?"
    elif "{COTIZACION}" in texto:
        texto = texto.replace("{COTIZACION}", estado.get("cotizacion") or "")
    estado["vistos"] = sorted(vistos)
    reg["luna"] = texto
    return texto


REG = {}


async def _responder_chat(user_id, raw_message, tienda_id, conv, trace_id):
    estado = json.loads(conv.get("formulario_estado") or "null") or {}
    charla = estado.get("charla") or []
    texto = await asyncio.to_thread(turno_chat, charla, estado, raw_message, REG)
    estado["charla"] = charla + [["Cliente", raw_message], ["Tienda", texto]]
    return texto, json.dumps(estado, ensure_ascii=False)
FT.responder = _responder_chat


async def _sin_aviso(*a, **k):
    return True
N.notificar_lead = _sin_aviso
charlas = {}
fc.get_conversation = lambda user_id, tienda_id=None: json.loads(json.dumps(charlas.get(user_id, {})))


def _guardar(user_id, history, summary="", tienda_id=None, **campos):
    d = charlas.setdefault(user_id, {})
    d.update({"history": history, "summary": summary, **{k: v for k, v in campos.items() if v is not None}})
fc.save_conversation = _guardar

# La charla real de Martin por WhatsApp del 14-dic, los mensajes tal cual
CHARLA = [
    "Dame precio de dos auriculares, dos mouse y dos memorias. El precio no sería tan importante. Lo que sí que necesito "
    "que lleven las menos partes chinas posibles. Un auricular y un mouse será envío a Córdoba capital. Un teclado y un "
    "mouse será envío a Concordia. Los otros dos artículos serán con envío a posadas. Divide el presupuesto en setenta "
    "treinta, ya que veré en la fase siguiente cómo seguimos",
    "El 70 seria por transferencia, si esta bien son 7 articulos pero el teclado va a cordoba.",
    "Y el 30 mercado pago",
]


def gastado():
    return sum(costo.dolares(x["entrada"], x["salida"], x["modelo"]) for x in LLAMADAS)


async def correr(etq, vuelta, fh):
    con = FE.Conector()
    M.get_whatsapp_connector_for_tienda = lambda *a, **k: con
    user = f"chat_{etq}_{vuelta}"
    for i, msg in enumerate(CHARLA):
        REG.clear()
        con.mandado.clear()
        t0 = time.time()
        await M._process_and_reply_whatsapp("verifika_prod", user, msg, "token_falso", "id_falso")
        fila = {"vuelta": vuelta, "turno": i, "cliente": msg, "leyo": "\n".join(con.mandado),
                "seg": round(time.time() - t0, 1), **REG}
        fh.write(json.dumps(fila, ensure_ascii=False, default=str) + "\n")
        fh.flush()
        print(f"vuelta {vuelta} t{i + 1} {fila['seg']}s gasto {gastado():.3f}", flush=True)


if __name__ == "__main__":
    etq = sys.argv[1]
    vueltas = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    salida = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"chat_{etq}.jsonl")
    with open(salida, "w", encoding="utf-8") as fh:
        for v in range(1, vueltas + 1):
            if gastado() >= TOPE_DOLARES:
                print("TOPE")
                break
            asyncio.run(correr(etq, v, fh))
    print(f"FIN gasto {gastado():.3f} dolares, llamadas {len(LLAMADAS)}")

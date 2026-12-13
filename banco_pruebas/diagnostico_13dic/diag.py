"""Diagnostico de punta a punta: charlas de vara_58 por la puerta de WhatsApp con la ficha completa.
Graba por turno: lo que recibio Luna (sin el catalogo), lo que devolvio, el reintento, lo que hizo el codigo y lo que leyo el cliente.
uso: python3 diag.py ETIQUETA C01,C02,...   (o 'todo')"""
import asyncio, json, os, sys, time
REPO = "/home/user/Verifika"
sys.path.insert(0, REPO); sys.path.insert(0, REPO + "/banco_pruebas")
os.chdir(REPO)
import flujo_entero as FE

etq, pedidas = sys.argv[1], sys.argv[2]
vara = json.load(open(REPO + "/banco_pruebas/vara_58.json", encoding="utf-8"))["charlas"]
sel = vara if pedidas == "todo" else [c for c in vara if c["id"] in pedidas.split(",")]
tope = float(os.environ.get("DOLARES") or 1.5)
salida = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"diag_{etq}.jsonl")

os.environ["FORMULARIO_USUARIOS"] = "*"
import app.main as M
import app.core.notificador as N
from app.storage import firestore_client as fc
from app.core.formulario import ficha as FI
from app.core.flujo import formulario_turno as FT
import costo

REG = {}
_llamar = FI._llamar
def llamar(entrada):
    out = _llamar(entrada)
    REG.setdefault("llamadas", []).append({"entrada_sin_catalogo": entrada.split("</catalogo>", 1)[-1][:6000], "salida": out})
    return out
FI._llamar = llamar
_controlar = FI.controlar
def controlar(ficha, anterior, mensaje, dichos=""):
    antes = json.loads(json.dumps(ficha))
    f, extra = _controlar(ficha, anterior, mensaje, dichos)
    REG["control"] = {"antes": antes.get("lineas"), "despues": f.get("lineas"), "extra": extra}
    return f, extra
FI.controlar = controlar

async def _sin_aviso(*a, **k):
    return True
N.notificar_lead = _sin_aviso
charlas = {}
fc.get_conversation = lambda user_id, tienda_id=None: json.loads(json.dumps(charlas.get(user_id, {})))
def _guardar(user_id, history, summary="", tienda_id=None, **campos):
    d = charlas.setdefault(user_id, {})
    d.update({"history": history, "summary": summary, **{k: v for k, v in campos.items() if v is not None}})
fc.save_conversation = _guardar
fc.reset_conversation = lambda user_id, tienda_id=None: charlas.pop(user_id, None)

async def _responder_ficha(user_id, raw_message, tienda_id, conv, trace_id):
    estado = json.loads(conv.get("formulario_estado") or "null") or {}
    if not estado.get("charla"):
        estado = {"charla": [["Cliente" if h.get("role") == "user" else "Tienda", h.get("content") or ""]
                             for h in conv.get("history") or []], "ficha": {}}
    try:
        res = await asyncio.to_thread(FI.turno, raw_message, estado)
    except Exception as e:
        REG["error"] = f"{type(e).__name__}: {e}"[:300]
        raise
    return res["texto"], json.dumps(res["estado"], ensure_ascii=False)
FT.responder = _responder_ficha

def gastado():
    return sum(costo.dolares(x["entrada"], x["salida"], x["modelo"]) for x in FI.LLAMADAS)

async def charla(c, fh):
    user = f"diag_{etq}_{c['id']}"
    con = FE.Conector()
    M.get_whatsapp_connector_for_tienda = lambda *a, **k: con
    for i, t in enumerate(c["turnos"]):
        REG.clear(); con.mandado.clear()
        t0 = time.time()
        await M._process_and_reply_whatsapp("verifika_prod", user, t["texto"], "token_falso", "id_falso")
        fila = {"id": c["id"], "clase": c.get("clase"), "turno": i, "cliente": t["texto"],
                "casillas": [x.get("n") for x in t.get("casillas") or []], "leyo": "\n".join(con.mandado),
                "seg": round(time.time() - t0, 1), **REG}
        fh.write(json.dumps(fila, ensure_ascii=False) + "\n"); fh.flush()
        print(f"{c['id']} t{i+1} {fila['seg']}s gasto {gastado():.3f}", flush=True)

with open(salida, "a", encoding="utf-8") as fh:
    for c in sel:
        if gastado() >= tope:
            print("TOPE"); break
        asyncio.run(charla(c, fh))
print(f"FIN gasto {gastado():.3f} dolares, llamadas {len(FI.LLAMADAS)}")

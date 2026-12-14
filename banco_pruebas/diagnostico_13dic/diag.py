"""Diagnostico de punta a punta: charlas de vara_58 por la puerta de WhatsApp con la ficha completa.
Graba por turno: lo que recibio Luna (sin la tienda), lo que devolvio en la lectura y en la redaccion, lo que resolvio el
codigo por linea, los bloques, el pedido y lo que leyo el cliente. Desde el 13-dic, con la ficha rehecha por el contrato de
la FICHA 123; la corrida d1 es de la ficha anterior.
uso: python3 diag.py ETIQUETA C01,C02,...   (o 'todo')"""
import asyncio, json, os, sys, time
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, REPO); sys.path.insert(0, REPO + "/banco_pruebas")
os.chdir(REPO)
import flujo_entero as FE

etq, pedidas = sys.argv[1], sys.argv[2]
vara = json.load(open(os.environ.get("DIAG_VARA") or REPO + "/banco_pruebas/vara_58.json", encoding="utf-8"))["charlas"]
sel = vara if pedidas == "todo" else [c for c in vara if c["id"] in pedidas.split(",")]
hechas = set()
salida_ = os.environ.get("DIAG_SALIDA") or os.path.join(os.path.dirname(os.path.abspath(__file__)), f"diag_{etq}.jsonl")
if os.path.exists(salida_):  # una corrida cortada sigue donde quedo: las charlas enteras ya grabadas no se repiten
    filas_ = [json.loads(x) for x in open(salida_, encoding="utf-8")]
    hechas = {c["id"] for c in sel if sum(1 for f in filas_ if f["id"] == c["id"]) == len(c["turnos"])}
    sel = [c for c in sel if c["id"] not in hechas]
    with open(salida_, "w", encoding="utf-8") as _f:  # lo de una charla a medias se borra: se corre entera de nuevo
        _f.writelines(json.dumps(f, ensure_ascii=False) + "\n" for f in filas_ if f["id"] in hechas
                      or f["id"] not in {c["id"] for c in sel})
tope = float(os.environ.get("DOLARES") or 1.5)
salida = salida_

os.environ["FORMULARIO_USUARIOS"] = "*"
import app.main as M
import app.core.notificador as N
from app.storage import firestore_client as fc
from app.core.formulario import ficha as FI
from app.core.flujo import formulario_turno as FT
import costo
from banco_pruebas import sim_firestore as _SIM

# la config de la tienda, como la tiene Firestore en produccion: la tabla de tarifas por provincia pisa a config.py
fc.get_config = lambda key, default=None, tienda_id=None: _SIM._CONFIG.get(key, default)

REG = {}
AHORA = {}  # la charla y el turno que se estan corriendo, para la lectura perfecta
_llamar = FI._llamar
if os.environ.get("FICHA_LECTURA") == "perfecta":
    # Sin gasto: la lectura es la escrita a mano en lecturas_perfectas.py, con los M y R pasados a numero leyendo lo
    # que recibiria Luna; la redaccion pone todos los bloques con sus marcas. Mide el codigo, no a Luna.
    import re as _re
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from lecturas_perfectas import LECTURAS

    def _numero(patron, filas):
        """El numero de la fila que nombra el patron; "mouse#2" es la segunda que lo nombra."""
        pat, _, cual = str(patron).partition("#")
        hallados = [num for num, texto in filas if pat.lower() in texto.lower()]
        cual = int(cual or 1)
        return hallados[cual - 1] if len(hallados) >= cual else None

    def _perfecta(entrada, sistema=None, esquema=None, nombre="ficha"):
        if nombre != "ficha":
            ids = _re.findall(r"^B(\d+):", entrada.split("<bloques>", 1)[-1], _re.M)
            return {"texto": "Te cuento.\n\n" + "\n\n".join("{{B%s}}" % i for i in ids)}
        lec = json.loads(json.dumps(LECTURAS[AHORA["id"]][AHORA["turno"]]))
        mos = [(int(m), t) for m, t in _re.findall(r"^M(\d+): (.+)$", entrada.split("<mostrado>", 1)[-1].split("</mostrado>")[0], _re.M)]
        ren = [(int(r), t) for r, t in _re.findall(r"^R(\d+): (.+)$", entrada.split("<pedido_anotado>", 1)[-1].split("</pedido_anotado>")[0], _re.M)]
        for l in lec["lineas"]:
            l["mostrados"] = [x for x in (_numero(m, mos[::-1]) for m in l["mostrados"]) if x is not None]
        for o in lec["operaciones"]:
            if o["renglon"] is not None:
                o["renglon"] = _numero(o["renglon"], ren)
        return lec
    _llamar = _perfecta
elif os.environ.get("FICHA_LECTURA") == "claude":
    # Sin gasto: Claude hace de Luna en la lectura, 14-dic, pedido de Martin. Lee solo lo que recibiria Luna, la
    # entrada que se escribe en pendiente_claude.txt, y escribe su salida en lecturas_claude.json. Si falta la del
    # turno, la corrida se corta ahi y se vuelve a correr cuando esta escrita. La redaccion pone los bloques juntos:
    # mide la lectura, el codigo, el orden y si se contesta todo, no la redaccion de Luna.
    _ARCH = os.environ.get("DIAG_LECTURAS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "lecturas_claude.json")

    def _claude(entrada, sistema=None, esquema=None, nombre="ficha"):
        if nombre != "ficha":
            ids = re.findall(r"^B(\d+):", entrada.split("<bloques>", 1)[-1], re.M)
            return {"texto": "\n\n".join("{{B%s}}" % i for i in ids)}
        hechas = json.load(open(_ARCH, encoding="utf-8")) if os.path.exists(_ARCH) else {}
        clave = f"{AHORA['id']} t{AHORA['turno'] + 1}"
        # una lectura vale solo para la entrada contra la que se escribio, 14-dic: si un arreglo del codigo cambio el
        # pedido o lo mostrado que recibe Luna, la corrida para en ese turno y la lectura se vuelve a hacer
        _ENT = os.path.join(os.path.dirname(_ARCH), os.path.basename(_ARCH).replace("lecturas", "entradas"))
        entradas = json.load(open(_ENT, encoding="utf-8")) if os.path.exists(_ENT) else {}
        ahora = entrada.split("</tienda>", 1)[-1][:6000]
        if clave in hechas and clave in entradas and entradas[clave] != ahora:
            with open(os.path.join(os.path.dirname(_ARCH), "pendiente_claude.txt"), "w", encoding="utf-8") as f:
                f.write(clave + " CAMBIO LA ENTRADA\n" + entrada.split("</tienda>", 1)[-1])
            print("CAMBIO", clave, flush=True)
            os._exit(3)
        if clave not in hechas:
            with open(os.path.join(os.path.dirname(_ARCH), "pendiente_claude.txt"), "w", encoding="utf-8") as f:
                f.write(clave + "\n" + entrada.split("</tienda>", 1)[-1])
            print("FALTA", clave, flush=True)
            os._exit(3)
        return json.loads(json.dumps(hechas[clave]))
    import re
    _llamar = _claude
def llamar(entrada, sistema=None, esquema=None, nombre="ficha"):
    out = _llamar(entrada, sistema, esquema, nombre)
    REG.setdefault("llamadas", []).append({"modo": nombre, "entrada_sin_tienda": entrada.split("</tienda>", 1)[-1][:6000],
                                           "salida": out})
    return out
FI._llamar = llamar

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
        d = res.get("detalle") or {}
        REG["bloques"] = d.get("bloques")
        REG["resultados"] = {k: {"ks": [" | ".join(x) for x in v.get("ks") or []], "ok": v.get("ok"),
                                 "salteada": v.get("salteada"), "error": v.get("error")}
                             for k, v in (d.get("resultados") or {}).items()}
        REG["redaccion"] = d.get("redaccion")
        REG["pedido"] = res["ficha"].get("lineas")
        REG["pago"] = res["ficha"].get("pago")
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
        REG.clear(); con.mandado.clear(); AHORA.update(id=c["id"], turno=i)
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

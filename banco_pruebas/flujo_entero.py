"""EL FLUJO ENTERO, 12-dic-2026, pedido de Martin: probar el bot como le llega un mensaje real de WhatsApp.

Cada charla entra por la misma puerta que un mensaje de WhatsApp despues de leer el webhook, `_process_and_reply_whatsapp`
de app/main.py, con el mismo codigo, el modelo real, la Firestore real y la configuracion que tiene Cloud Run. Lo unico
cambiado es el conector: en vez de mandar el mensaje a un telefono, lo guarda para leerlo aca. No se manda nada a nadie.

Cada charla usa un cliente de prueba propio, `flujo_...`. Los productos se leen de la Firestore real; la charla se
guarda en memoria de la corrida, porque la cuenta de la sonda solo puede leer Firestore. Al final compara el pedido anotado con el esperado: por rubro, destino y cantidad.

Corre en GitHub con la sonda: `/sonda FLUJO_ENTERO 3 proveedor=openai dolares=0.25`, el numero son las vueltas.
Con la palabra FICHA, el turno lo contesta la ficha completa, `banco_pruebas/ficha.py`, en el mismo lugar que el
formulario: `/sonda FLUJO_ENTERO 1 FICHA proveedor=openai dolares=0.10`.
"""
import asyncio
import json
import os
import subprocess
import sys
import time
import unicodedata

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "banco_pruebas"))

R01 = ["Dame precio de dos auriculares, dos mouse y dos memorias. El precio no sería tan importante. Lo que sí que "
       "necesito que lleven las menos partes chinas posibles. Un auricular y un mouse será envío a Córdoba capital. Un "
       "teclado y un mouse será envío a Concordia. Los otros dos artículos serán con envío a posadas. Divide el "
       "presupuesto en setenta treinta, ya que veré en la fase siguiente cómo seguimos",
       "El 70 transferencia, son 7 articulos en total , el teclado va tambien a concordia."]
CHARLAS = [
    ("R01", R01, {"auricular|cordoba": 1, "auricular|posadas": 1, "mouse|cordoba": 1, "mouse|concordia": 1,
                  "teclado|concordia": 1, "memoria|posadas": 2}),
    ("R02", [R01[0], "70 transferencia, en realidad son 7 articulos el teclado va a concordia"],
     {"auricular|cordoba": 1, "auricular|posadas": 1, "mouse|cordoba": 1, "mouse|concordia": 1,
      "teclado|concordia": 1, "memoria|posadas": 2}),
    ("F03", ["Necesito tres mouse y dos teclados. Dos mouse van a Rosario y el resto a Mendoza. Pago mitad transferencia "
             "y mitad tarjeta", "sumame un auricular para Rosario"],
     {"mouse|rosario": 2, "mouse|mendoza": 1, "teclado|mendoza": 2, "auricular|rosario": 1}),
    ("F04", ["Cotizame dos memorias y un ssd, las memorias van a Salta y el ssd a Jujuy",
             "son 4 cosas, agregá un mouse que va a Salta"],
     {"memoria|salta": 2, "ssd|jujuy": 1, "mouse|salta": 1}),
    ("F05", ["quiero 2 teclados y 1 mouse a rosario, y 1 auricular a cordoba",
             "dale, pago 60 transferencia y 40 mercado pago"],
     {"teclado|rosario": 2, "mouse|rosario": 1, "auricular|cordoba": 1}),
    ("M01", [R01[0], "Ok ordena los 6 articulos mas el teclado envio a posadas, todos los baratos de cada clase que "
                     "tengas 70 transferencia"],
     {"auricular|cordoba": 1, "auricular|posadas": 1, "mouse|cordoba": 1, "mouse|concordia": 1,
      "teclado|posadas": 1, "memoria|posadas": 2}),
    ("F06", ["Pasame precio de 2 auriculares y 3 memorias. Un auricular y una memoria van a Neuquén, lo demás a "
             "Cipolletti"],
     {"auricular|neuquen": 1, "auricular|cipolletti": 1, "memoria|neuquen": 1, "memoria|cipolletti": 2}),
]
# K20 y K21 de la vara de 58, con sus turnos tal cual: el teclado que era una memoria, y la charla de Julio hasta el pago
_VARA = {c["id"]: [t["texto"] for t in c["turnos"]]
         for c in json.load(open(os.path.join(REPO, "banco_pruebas", "vara_58.json"), encoding="utf-8"))["charlas"]
         if c.get("id") in ("K20", "K21")}
CHARLAS += [
    ("K20", _VARA["K20"], {"auricular|cordoba": 1, "auricular|posadas": 1, "mouse|cordoba": 1, "mouse|concordia": 1,
                           "memoria|concordia": 1, "memoria|posadas": 1}),
    ("K21", _VARA["K21"], {"auricular|cordoba": 1, "auricular|posadas": 1, "mouse|cordoba": 1, "mouse|concordia": 1,
                           "teclado|concordia": 1, "memoria|posadas": 2}),
]


def n(t):
    t = unicodedata.normalize("NFKD", str(t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c)).strip()


def entorno_de_cloud_run():
    """La configuracion de produccion que no es secreta, leida de Cloud Run; las claves vienen de la corrida."""
    try:
        out = subprocess.run(["gcloud", "run", "services", "describe", "agente-bot", "--region",
                              "southamerica-east1", "--project", "memory-engine-v1", "--format=json"],
                             capture_output=True, text=True, timeout=60)
        env = json.loads(out.stdout)["spec"]["template"]["spec"]["containers"][0].get("env") or []
    except Exception as e:  # noqa: BLE001
        print("no pude leer la configuracion de Cloud Run: " + str(e)[:120])
        return []
    puestas = []
    for v in env:
        nom = v.get("name", "")
        if "value" in v and not any(k in nom for k in ("KEY", "TOKEN", "SECRET", "PASS")):
            os.environ[nom] = v["value"]
            puestas.append(nom)
    return puestas


class Conector:
    def __init__(self):
        self.mandado = []

    async def send_message(self, user_id, texto):
        self.mandado.append(texto)
        return True

    async def download_media(self, media_id):
        return None


def pedido_de(estado):
    tot = {}
    if (estado or {}).get("ficha") is not None:  # la ficha completa: sus lineas
        for l in estado["ficha"].get("lineas") or []:
            clave = n(l.get("rubro")) + "|" + n(l.get("destino"))
            tot[clave] = tot.get(clave, 0) + int(l.get("cantidad") or 0)
        return tot
    for p in (estado or {}).get("pedido", []) + (estado or {}).get("propuesta", []):
        clave = n(p.get("rubro")) + "|" + n(p.get("destino"))
        tot[clave] = tot.get(clave, 0) + int(p.get("cantidad") or 0)
    return tot


def coincide(esperado, anotado):
    """Cada linea esperada tiene que estar con su cantidad, y no puede sobrar nada."""
    libres = dict(anotado)
    for clave, cant in esperado.items():
        rub, dst = clave.split("|")
        hit = next((k for k in libres if rub in k.split("|")[0] and dst in k.split("|")[1] and libres[k] == cant), None)
        if not hit:
            return False
        libres.pop(hit)
    return not libres


async def una_charla(M, fc, cid, turnos, vuelta, tienda):
    user = f"flujo_{int(time.time())}_{cid}_{vuelta}"
    con = Conector()
    M.get_whatsapp_connector_for_tienda = lambda *a, **k: con
    tiempos = []
    for t in turnos:
        con.mandado.clear()
        t0 = time.time()
        await M._process_and_reply_whatsapp(tienda, user, t, "token_falso", "id_falso")
        tiempos.append(round(time.time() - t0, 1))
        print(f"\nCLIENTE: {t}\nBOT, {tiempos[-1]} s:\n" + "\n".join(con.mandado))
    conv = fc.get_conversation(user, tienda_id=tienda) if hasattr(fc, "get_conversation") else {}
    estado = json.loads((conv or {}).get("formulario_estado") or "null")
    try:
        fc.reset_conversation(user, tienda_id=tienda)
    except Exception as e:  # noqa: BLE001
        print("no pude borrar la charla de prueba: " + str(e)[:120])
    return estado, tiempos


def main():
    vueltas = 1
    partes = (os.environ.get("PREGUNTA") or " ".join(sys.argv[1:])).split()
    for p in partes[1:]:
        if p.isdigit():
            vueltas = max(1, min(5, int(p)))
    tope = float(os.environ.get("DOLARES") or 0.25)
    solo = {c for c in (os.environ.get("CASOS") or "").replace(",", "|").split("|") if c}
    tienda = os.environ.get("TIENDA_ID") or "verifika_prod"
    print("configuracion de Cloud Run copiada: " + ", ".join(entorno_de_cloud_run()))
    os.environ["FORMULARIO_USUARIOS"] = "*"
    con_ficha = "FICHA" in [x.upper() for x in partes[1:]]
    # la ficha completa, `banco_pruebas/ficha.py`: entra en el mismo lugar que el formulario, `formulario_turno.responder`
    print("con la ficha completa" if con_ficha else "con el formulario")
    from app.config import get_settings
    get_settings.cache_clear() if hasattr(get_settings, "cache_clear") else None
    import app.main as M
    import app.core.notificador as N
    from app.storage import firestore_client as fc
    from app.core.formulario import formulario as F
    from app.core.formulario import ficha as FI
    import costo

    def gastado():
        return sum(costo.dolares(x["entrada"], x["salida"], x["modelo"]) for x in F.LLAMADAS + FI.LLAMADAS)

    async def _sin_aviso(*a, **k):
        print("aviso al encargado: no se manda en la prueba")
        return True
    N.notificar_lead = _sin_aviso
    # la cuenta de la sonda solo lee Firestore: las charlas de prueba se guardan aca, con la misma mezcla que set(merge)
    charlas = {}

    def _leer(user_id, tienda_id=None):
        return json.loads(json.dumps(charlas.get(user_id, {})))

    def _guardar(user_id, history, summary="", tienda_id=None, **campos):
        d = charlas.setdefault(user_id, {})
        d.update({"history": history, "summary": summary, **{k: v for k, v in campos.items() if v is not None}})
    fc.get_conversation, fc.save_conversation = _leer, _guardar
    fc.reset_conversation = lambda user_id, tienda_id=None: charlas.pop(user_id, None)
    from app.core.formulario import respuesta as R
    turno_real = R.turno

    def _turno(*a, **k):
        res = turno_real(*a, **k)
        det = res.get("detalle") or {}
        print("LECTURA: " + json.dumps({"formulario": res.get("formulario"), "cobertura": det.get("cobertura")},
                                       ensure_ascii=False)[:3000])
        return res
    R.turno = _turno
    if con_ficha:
        from app.core.flujo import formulario_turno as FT

        async def _responder_ficha(user_id, raw_message, tienda_id, conv, trace_id):
            estado = json.loads(conv.get("formulario_estado") or "null") or {}
            if not estado.get("charla"):
                estado = {"charla": [["Cliente" if h.get("role") == "user" else "Tienda", h.get("content") or ""]
                                     for h in conv.get("history") or []], "ficha": {}}
            res = await asyncio.to_thread(FI.turno, raw_message, estado)
            print("FICHA: " + json.dumps(res["ficha"], ensure_ascii=False)[:3000])
            return res["texto"], json.dumps(res["estado"], ensure_ascii=False)
        FT.responder = _responder_ficha
    resultados = []
    for vuelta in range(1, vueltas + 1):
        for cid, turnos, esperado in CHARLAS:
            if solo and cid not in solo:
                continue
            gasto = gastado()
            if gasto >= tope:
                print(f"\nTOPE: gastado {gasto:.3f} de {tope} dolares, corto aca")
                break
            print("\n" + "=" * 60 + f"\n{cid}, vuelta {vuelta}")
            estado, tiempos = asyncio.run(una_charla(M, fc, cid, turnos, vuelta, tienda))
            anotado = pedido_de(estado)
            ok = coincide(esperado, anotado)
            pago = (estado or {}).get("pago") or ((estado or {}).get("ficha") or {}).get("pago") or []
            pagos = [(p.get("medio"), p.get("porcentaje")) for p in pago]
            print(f"PEDIDO ANOTADO: {anotado}\nPAGO: {pagos}\nRESULTADO: {'BIEN' if ok else 'MAL'}")
            resultados.append({"caso": cid, "vuelta": vuelta, "bien": ok, "anotado": anotado, "segundos": tiempos})
    gasto = gastado()
    for x in FI.LLAMADAS:
        print(f"llamada de la ficha: entrada {x['entrada']} tokens, salida {x['salida']}, {x['seg']} s")
    bien = sum(r["bien"] for r in resultados)
    print("\n" + "=" * 60 + f"\nTOTAL: {bien} bien de {len(resultados)} charlas, gasto {gasto:.3f} dolares")
    for r in resultados:
        print(f"{r['caso']} vuelta {r['vuelta']}: {'bien' if r['bien'] else 'mal'}, segundos {r['segundos']}")
    with open("salida.json", "w", encoding="utf-8") as f:
        json.dump({"resultados": resultados, "gasto": gasto}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

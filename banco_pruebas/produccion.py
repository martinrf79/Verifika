"""
PRODUCCION COMO BANCO — cada charla real de Martin se vuelve un test, sola.

POR QUE EXISTE (Martin, 10-ago-2026): "en cada prueba en real aparecen nuevos
errores". Es cierto y tiene explicacion: los guiones los escribimos nosotros y
el cliente real no saca sus preguntas de esa lista. Las charlas grabadas cubren
lo que alguien penso; la charla de Martin cubre lo que pasa.

LO QUE CAMBIA ESTE ARCHIVO. Hasta hoy, para saber si una charla real salio bien
habia que LEERLA a mano. Asi se encontro el error de plata del 10-ago -cobrarle
$225.000 a un cliente que debia $131.625- y llevo una hora de leer logs. Con
esto, la misma charla se audita sola en dos segundos, y **sin que nadie escriba
la respuesta esperada**: los invariantes de `app/verifika/invariantes.py` no comparan contra
un texto, afirman propiedades que ninguna respuesta correcta viola.

O sea que cada vez que Martin prueba por WhatsApp, el sistema se mide gratis
contra la distribucion VERDADERA de preguntas. Eso es lo que ningun guion
escrito a mano reproduce.

Y DESDE EL 3-SEP EL INFORME TERMINA CON LA CHARLA LITERAL. El texto que
recibio el cliente NO esta en ningun log: `flujo_turno` anota lo que hizo el codigo, la
latencia y los puntos, nunca el mensaje. Este script ya bajaba el `history`
entero de la conversacion para correr los invariantes y despues lo tiraba. Ese
descarte costaba una sesion completa: desde afuera se podia decir que fallo por
dentro y no como sono por fuera, que es justo lo unico que Martin ve. Ahora la
transcripcion va al FINAL del informe, que es la punta que el puente conserva
cuando recorta.

ES DE SOLO LECTURA. Baja conversaciones y las revisa. No escribe en Firestore,
no toca produccion, no gasta una llamada al modelo: los invariantes son
aritmetica y texto. No necesita clave de LLM, ni la gratis ni la paga.

USO:
    python3 banco_pruebas/produccion.py --desde 18h   # solo lo NUEVO
    python3 banco_pruebas/produccion.py --limite 50
    python3 banco_pruebas/produccion.py --usuario 5493547504287
    python3 banco_pruebas/produccion.py --desde 4h --sin-transcripcion

LA VENTANA ES LO QUE HACE COMPARABLE EL NUMERO (3-sep-2026). Sin `--desde`
esto pide una pagina de conversaciones y Firestore la devuelve por orden de
NOMBRE, o sea siempre las mismas charlas viejas, y el denominador de "defectos
por charla" termina siendo `--limite`. Medido: el mismo estado del bot dio 0,8
y 0,20 en dos corridas sin que cambiara un solo defecto. Con `--desde` se
recorren todas las paginas y se auditan solo las charlas tocadas dentro de la
ventana: el denominador pasa a ser una cantidad del mundo y dos corridas con la
misma ventana se pueden comparar.

CREDENCIAL: la env `GCP_SA_KEY_B64`, que trae la clave de `claude-lector`
(logging.viewer + datastore.viewer). Sin ella el script avisa y sale sin error,
para que corra en cualquier lado sin romper nada. Tambien acepta un access token
ya hecho en `GCP_ACCESS_TOKEN`, que es por donde entra el puente de Actions con
WIF, sin ninguna llave.

EL NUMERO QUE DEJA, y es el que contesta "¿cuando es robusto?": **defectos por
charla real**. Hoy es alto. Cuando quince o veinte charlas reales seguidas no
traigan ninguno, es robusto. Hasta entonces hay una curva y no una sensacion.
"""
import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from banco_pruebas.invariantes import revisar_charla  # noqa: E402

TIENDA = "verifika_prod"
_BASE = ("https://firestore.googleapis.com/v1/projects/memory-engine-v1/"
         "databases/(default)/documents")

# TOPES DE LA TRANSCRIPCION. El puente corta `auditoria.txt` en 20.000
# caracteres y se queda con la COLA, asi que la transcripcion tiene que entrar
# entera abajo sin empujar los numeros afuera del recorte.
TOPE_CHARLAS_TRANSCRIPTAS = 5
TOPE_MENSAJES = 30
TOPE_CARACTERES_MENSAJE = 2000
TOPE_TRANSCRIPCION = 12000


# ── CREDENCIAL ──────────────────────────────────────────────────────────────
def _token() -> str | None:
    """Access token desde `GCP_SA_KEY_B64`. None si no esta la env o falta la
    libreria de firma: el script avisa y sale limpio, no explota.

    ATAJO PARA EL PUENTE (31-ago-2026). Si el entorno ya trae un access token
    hecho en `GCP_ACCESS_TOKEN`, se usa ese y no hace falta ninguna llave. Es lo
    que permite que `.github/workflows/puente_cowork.yml` corra este script con
    WIF -sin secreto que rotar ni que se pueda filtrar en un log-, y no cambia
    nada para quien corre con la clave de `claude-lector`: si esa env no esta,
    el camino de abajo es el de siempre.
    """
    ya_hecho = (os.environ.get("GCP_ACCESS_TOKEN") or "").strip()
    if ya_hecho:
        return ya_hecho
    crudo = (os.environ.get("GCP_SA_KEY_B64") or "").strip()
    if not crudo:
        return None
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding
    except ImportError:
        return None
    sa = json.loads(base64.b64decode(crudo))

    def b64(d):
        return base64.urlsafe_b64encode(d).rstrip(b"=")

    ahora = int(time.time())
    hdr = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    cuerpo = b64(json.dumps({
        "iss": sa["client_email"],
        "scope": "https://www.googleapis.com/auth/cloud-platform",
        "aud": "https://oauth2.googleapis.com/token",
        "exp": ahora + 3600, "iat": ahora}).encode())
    key = serialization.load_pem_private_key(sa["private_key"].encode(),
                                             password=None)
    firma = b64(key.sign(hdr + b"." + cuerpo, padding.PKCS1v15(), hashes.SHA256()))
    jwt = (hdr + b"." + cuerpo + b"." + firma).decode()
    datos = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": jwt}).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=datos)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["access_token"]


def _get(url: str, tok: str) -> dict:
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def _post(url: str, tok: str, cuerpo: dict) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(cuerpo).encode(),
        headers={"Authorization": f"Bearer {tok}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


PROYECTO = os.environ.get("GCP_PROJECT", "memory-engine-v1")
SERVICIO = os.environ.get("CLOUD_RUN_SERVICIO", "agente-bot")
TOPE_PAGINAS = 5


def _n(v) -> int:
    """Un numero del jsonPayload. Cloud Logging manda los enteros como float o
    como cadena segun el humor, asi que se normaliza en un solo lugar."""
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


# ── BAJAR LAS CHARLAS ───────────────────────────────────────────────────────
def _respuestas_del_bot(doc: dict) -> list:
    """Las respuestas del bot, en orden, de un documento de conversacion."""
    hist = (doc.get("fields", {}).get("history", {})
            .get("arrayValue", {}).get("values", []) or [])
    salida = []
    for it in hist:
        f = it.get("mapValue", {}).get("fields", {})
        if f.get("role", {}).get("stringValue") == "assistant":
            salida.append(f.get("content", {}).get("stringValue", ""))
    return salida


def _dialogo(doc: dict) -> list:
    """La charla ENTERA en orden: `[(rol, texto)]`, cliente y bot.

    Es el mismo `history` que lee `_respuestas_del_bot`, sin filtrar por rol.
    Se agrega aparte y no se toca la otra funcion a proposito: los invariantes
    se corren sobre las respuestas del bot y esa entrada no cambia.

    El rol se guarda tal cual viene. Si algun dia aparece uno que no es `user`
    ni `assistant`, la transcripcion lo muestra con su nombre en vez de
    esconderlo: un rol que no se esperaba es informacion, no ruido.
    """
    hist = (doc.get("fields", {}).get("history", {})
            .get("arrayValue", {}).get("values", []) or [])
    salida = []
    for it in hist:
        f = it.get("mapValue", {}).get("fields", {})
        rol = f.get("role", {}).get("stringValue", "") or "?"
        txt = f.get("content", {}).get("stringValue", "")
        if txt:
            salida.append((rol, txt))
    return salida


def ventana_a_segundos(txt: str) -> int:
    """`18h`, `2d`, `30m` a segundos. Cero si no se entiende o viene vacio."""
    m = re.fullmatch(r"(\d+)\s*([smhd])", (txt or "").strip().lower())
    if not m:
        return 0
    return int(m.group(1)) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)]


def _cuando(doc: dict) -> float:
    """El `updateTime` del documento, en epoch. Cero si no vino."""
    t = str(doc.get("updateTime") or "").strip()
    if not t:
        return 0.0
    # Firestore manda NANOsegundos y `fromisoformat` solo aguanta micro. La
    # fraccion se tira entera: la ventana mas corta que se pide son minutos.
    t = re.sub(r"\.\d+", "", t).replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(t).timestamp()
    except ValueError:
        return 0.0


def charlas(tok: str, limite: int = 20, usuario: str = "",
            desde_s: int = 0) -> tuple:
    """`([(user_id, [respuestas])], meta)` de las conversaciones vivas.

    LA VENTANA, Y ES LA MITAD DEL INSTRUMENTO (3-sep-2026). Sin ella esta
    funcion pedia UNA pagina de `pageSize=limite` y Firestore la devuelve en
    orden de NOMBRE de documento, o sea siempre las mismas charlas viejas. Dos
    consecuencias, las dos medidas: el puente re-auditaba las mismas cinco
    charlas corrida tras corrida, y como el denominador de "defectos por
    charla" era `limite`, el numero se movia entre 0,8 y 0,20 sin que cambiara
    UN SOLO defecto. Un instrumento cuyo numero depende de cuanto le pedis no
    mide nada.

    Con `desde_s` se recorren TODAS las paginas y se queda solo lo que se toco
    dentro de la ventana. Ahi el denominador pasa a ser "las charlas que hubo
    en la ventana", que es una cantidad del mundo y no del pedido, y dos
    corridas con la misma ventana se pueden comparar.

    `limite` deja de elegir el conjunto y queda como tope de seguridad.

    `meta["dialogos"]` lleva la charla literal de cada una, para la
    transcripcion del final. La forma de `out` NO cambia: quien ya usaba esta
    funcion sigue recibiendo los mismos pares.
    """
    if usuario:
        doc = _get(f"{_BASE}/tiendas/{TIENDA}/conversaciones/{usuario}", tok)
        out = [(usuario, _respuestas_del_bot(doc))]
        dialogos = {usuario: _dialogo(doc)}
        for uid, d in _archivadas(tok, desde_s, usuario):
            out.append((uid, _respuestas_del_bot(d)))
            dialogos[uid] = _dialogo(d)
        return (out, {"ventana_s": 0, "vistas": len(out), "usuario": usuario,
                      "dialogos": dialogos})

    tope = max(1, min(int(limite), 300))
    corte = (time.time() - desde_s) if desde_s else 0
    out, vistas, token = [], 0, ""
    dialogos: dict = {}
    while True:
        url = (f"{_BASE}/tiendas/{TIENDA}/conversaciones"
               f"?pageSize={300 if desde_s else tope}")
        if token:
            url += f"&pageToken={urllib.parse.quote(token)}"
        datos = _get(url, tok)
        for doc in datos.get("documents", []) or []:
            vistas += 1
            if corte and _cuando(doc) < corte:
                continue
            uid = str(doc.get("name", "")).rsplit("/", 1)[-1]
            out.append((uid, _respuestas_del_bot(doc)))
            dialogos[uid] = _dialogo(doc)
            if len(out) >= tope:
                break
        token = datos.get("nextPageToken") or ""
        if len(out) >= tope or not token or not desde_s:
            break
    for uid, d in _archivadas(tok, desde_s):
        if len(out) >= tope:
            break
        vistas += 1
        out.append((uid, _respuestas_del_bot(d)))
        dialogos[uid] = _dialogo(d)
    return out, {"ventana_s": desde_s, "vistas": vistas, "usuario": "",
                 "dialogos": dialogos}


def _archivadas(tok: str, desde_s: int = 0, usuario: str = "") -> list:
    """Las charlas que el RESET_CODE archivo desde el 27-sep: `(id, doc)`,
    donde el id es `<usuario>_<fecha del reset>`. Con `desde_s`, solo las
    archivadas dentro de la ventana."""
    corte = (time.time() - desde_s) if desde_s else 0
    out, token = [], ""
    while True:
        url = f"{_BASE}/tiendas/{TIENDA}/conversaciones_archivo?pageSize=300"
        if token:
            url += f"&pageToken={urllib.parse.quote(token)}"
        try:
            datos = _get(url, tok)
        except Exception:  # noqa: BLE001 — sin archivo, el informe sale igual
            return out
        for doc in datos.get("documents", []) or []:
            uid = str(doc.get("name", "")).rsplit("/", 1)[-1]
            if usuario and not uid.startswith(usuario + "_"):
                continue
            if corte and _cuando(doc) < corte:
                continue
            out.append((uid, doc))
        token = datos.get("nextPageToken") or ""
        if not token:
            return out


# ── EL INFORME ──────────────────────────────────────────────────────────────
def transcripcion(revisadas: list, dialogos: dict) -> list:
    """La charla LITERAL, y va al FINAL del informe a proposito.

    El puente recorta `auditoria.txt` por la COLA -se queda con los ultimos
    20.000 caracteres-, asi que lo que va abajo es lo que sobrevive al recorte.
    Los topes de arriba estan puestos para que la transcripcion no empuje los
    numeros afuera de esa ventana.

    NO SE RESUME NI SE LIMPIA NADA. El unico recorte es por largo, y cuando
    pasa lo dice con el numero de caracteres que tenia el mensaje entero: un
    texto acortado en silencio es exactamente el defecto que este archivo
    existe para no repetir.
    """
    lineas = ["", "=" * 78,
              "LA CHARLA, TAL CUAL LA RECIBIO EL CLIENTE",
              "=" * 78,
              "Esto NO esta en los logs: `flujo_turno` guarda lo que hizo el",
              "codigo, nunca el texto. Sale del `history` de la",
              "conversacion, que es lo mismo que se le mando a Telegram o a",
              "WhatsApp.", ""]
    usadas, gastado, cortadas = 0, 0, 0
    for uid, _mensajes, _fallas in revisadas:
        dia = dialogos.get(uid) or []
        if not dia:
            continue
        if usadas >= TOPE_CHARLAS_TRANSCRIPTAS or gastado >= TOPE_TRANSCRIPCION:
            cortadas += 1
            continue
        usadas += 1
        recorte = dia[-TOPE_MENSAJES:]
        bloque = [f"-- charla {uid}: {len(dia)} mensajes"
                  + (f", se muestran los ultimos {TOPE_MENSAJES}"
                     if len(dia) > TOPE_MENSAJES else "")]
        for rol, texto in recorte:
            quien = {"user": "CLIENTE", "assistant": "BOT    "}.get(
                rol, f"{rol:<7}")
            t = (texto or "").strip()
            if len(t) > TOPE_CARACTERES_MENSAJE:
                t = (t[:TOPE_CARACTERES_MENSAJE]
                     + f" [...recortado, el mensaje entero tenia {len(texto)}"
                       " caracteres]")
            bloque.append(f"  {quien}  " + t.replace("\n", "\n           "))
        bloque.append("")
        gastado += sum(len(x) for x in bloque)
        lineas += bloque
    if cortadas:
        lineas += [f"[{cortadas} charlas quedaron sin transcribir por el tope. "
                   "Para ver una entera, pedila sola con usuario=<id>.]", ""]
    return lineas


def informe(revisadas: list, meta: dict | None = None) -> str:
    meta = meta or {}
    lineas = ["", "=" * 78,
              "PRODUCCION COMO BANCO — los invariantes sobre las charlas REALES",
              "=" * 78, ""]
    # QUE CONJUNTO SE MIDIO, ARRIBA DE TODO. Un numero sin su denominador se
    # compara con el de la corrida anterior y no significa nada.
    if meta.get("usuario"):
        lineas += [f"CONJUNTO: la charla {meta['usuario']}, sola.", ""]
    elif meta.get("ventana_s"):
        horas = meta["ventana_s"] / 3600
        lineas += [f"VENTANA: las ultimas {horas:.0f} horas. "
                   f"Se miraron {meta.get('vistas', 0)} charlas y entraron "
                   f"{len(revisadas)}.",
                   "Dos corridas con la MISMA ventana se comparan; con "
                   "ventanas distintas, no.", ""]
    else:
        lineas += ["SIN VENTANA: se midieron las primeras charlas por orden de "
                   "id, que son siempre las mismas.",
                   "El numero de abajo se mueve con --limite y NO se compara "
                   "con el de otra corrida. Pasa --desde para que se pueda.",
                   ""]
    total_turnos = sum(len(m) for _, m, _ in revisadas)
    con_falla = [r for r in revisadas if r[2]]
    todas = [f for _, _, fs in revisadas for f in fs]

    for uid, mensajes, fallas in revisadas:
        if not fallas:
            continue
        lineas.append(f"── charla {uid} — {len(mensajes)} turnos, "
                      f"{len(fallas)} violaciones")
        for f in fallas:
            lineas.append(f"   turno {f['turno']:>2}  {f['regla']:<38} "
                          f"{f['detalle']}")
        lineas.append("")

    porc = (100 * len(con_falla) / len(revisadas)) if revisadas else 0
    por_charla = (len(todas) / len(revisadas)) if revisadas else 0
    lineas += [
        "=" * 78,
        f"CHARLAS: {len(revisadas)}   TURNOS: {total_turnos}   "
        f"VIOLACIONES: {len(todas)}",
        f"CHARLAS CON AL MENOS UNA FALLA: {len(con_falla)} de {len(revisadas)} "
        f"({porc:.0f}%)",
        f"EL NUMERO QUE MANDA — DEFECTOS POR CHARLA REAL: {por_charla:.2f}",
        "",
        "Robusto es que esto de CERO sobre quince o veinte charlas seguidas.",
        "",
        "Y ESTE NUMERO MIDE EL TEXTO DE SALIDA, NADA MAS. `revisar` recibe el",
        "mensaje, el anterior y el vocabulario: no ve el estado del turno. Los",
        "avisos que el turno si deja -turno_incompleto,",
        "punto_con_material_sin_texto, turno_guarda_error- viven en los LOGS y",
        "no cuentan aca. Cero violaciones y tres avisos en la misma ventana es",
        "un resultado posible, no una contradiccion: leelo junto a los logs y",
        "junto a la charla de abajo.",
        "=" * 78]

    if todas:
        cuenta = {}
        for f in todas:
            cuenta[f["regla"]] = cuenta.get(f["regla"], 0) + 1
        lineas += ["", "POR REGLA, de la que mas duele para abajo:"]
        for regla, n in sorted(cuenta.items(), key=lambda x: -x[1]):
            lineas.append(f"  {n:>3}  {regla}")

    dialogos = meta.get("dialogos") or {}
    if dialogos:
        lineas += transcripcion(revisadas, dialogos)
    return "\n".join(lineas)



# ── LA PELICULA DEL TURNO — que tradujo, que encontraron los nexos, que retoco la segunda y que marco el control ──
# Desde el 17-nov el turno es el flujo nuevo, `app/core/flujo/nuevo/turno.py`, y escribe un renglon por paso: la llamada
# 0, Jev, los nexos con el texto del codigo, la segunda llamada y el cierre del turno, `flujo_turno`. Los errores tienen
# su renglon. El texto que leyo el cliente no esta en los logs: esta en la transcripcion, al final del informe.

EVENTOS_PELICULA = (
    "message_received", "antijailbreak_bloqueo", "flujo_llamada0", "flujo_jev", "flujo_nexos", "flujo_segunda",
    "flujo_turno", "flujo_llamada0_error", "flujo_jev_error", "flujo_nexos_error", "flujo_segunda_error",
    "flujo_comando_error", "agente_lead_error", "agente_cobro_error", "flujo_guardar_error",
    "ficha_turno", "formulario_error", "formulario_guardar_error", "reset_code")

# Desde el 14-dic la ficha contesta por `flujo/formulario_turno.py` y deja un renglon `ficha_turno` con el mensaje, lo
# que leyo Luna, los bloques que puso el codigo y las llamadas: con eso se separa una falla de Luna de una del codigo.

# Los renglones que avisan que algo fallo: la pelicula los muestra con su error.
AVISOS = ("antijailbreak_bloqueo", "flujo_llamada0_error", "flujo_jev_error", "flujo_nexos_error", "flujo_segunda_error",
          "flujo_comando_error", "agente_lead_error", "agente_cobro_error", "flujo_guardar_error",
          "formulario_error", "formulario_guardar_error")

# Cuantos turnos se cuentan por defecto. Tres alcanzan para una prueba por
# WhatsApp; el informe de arriba sigue midiendo la ventana entera.
TURNOS_PELICULA = 3


def renglones_del_turno(tok: str, desde_s: int, limite: int = 600) -> list:
    """Los eventos que arman la pelicula, del mas viejo al mas nuevo.

    Si la credencial no alcanza, se devuelve vacio y el resto del informe sigue.
    """
    desde = datetime.utcfromtimestamp(
        time.time() - (desde_s or 86400)).strftime("%Y-%m-%dT%H:%M:%SZ")
    eventos = " OR ".join(f'"{e}"' for e in EVENTOS_PELICULA)
    filtro = (f'resource.type="cloud_run_revision" '
              f'AND resource.labels.service_name="{SERVICIO}" '
              f'AND jsonPayload.event=({eventos}) '
              f'AND timestamp>="{desde}"')
    fuera, token = [], ""
    for _ in range(TOPE_PAGINAS):
        cuerpo = {"resourceNames": [f"projects/{PROYECTO}"],
                  "filter": filtro, "orderBy": "timestamp desc",
                  "pageSize": min(1000, max(1, limite))}
        if token:
            cuerpo["pageToken"] = token
        try:
            r = _post("https://logging.googleapis.com/v2/entries:list",
                      tok, cuerpo)
        except Exception as e:  # noqa: BLE001 — sin logs, el resto del informe
            print(f"[la pelicula no se pudo leer: "
                  f"{type(e).__name__}: {str(e)[:120]}]")
            return fuera
        for e in r.get("entries") or []:
            p = e.get("jsonPayload")
            if isinstance(p, dict):
                p = dict(p)
                p["_t"] = e.get("timestamp") or ""
                fuera.append(p)
        token = r.get("nextPageToken") or ""
        if not token or len(fuera) >= limite:
            break
    return list(reversed(fuera[:limite]))


def pelicula(eventos: list, turnos: int = TURNOS_PELICULA) -> list:
    """LOS ULTIMOS TURNOS, ETAPA POR ETAPA. Funcion PURA sobre los renglones: lo que decide que se ve se prueba sin
    red y sin credencial, en `tests/test_pelicula.py`."""
    por_turno: dict = {}
    for e in eventos or []:
        t = str(e.get("trace_id") or "")
        if t and e.get("event") in EVENTOS_PELICULA:
            por_turno.setdefault(t, []).append(e)
    if not por_turno:
        return []
    ultimos = list(por_turno.items())[-max(1, turnos):]
    out = ["", "=" * 64, f"LA PELICULA DE LOS ULTIMOS {len(ultimos)} TURNOS",
           "Lo que tradujo la llamada 0, lo que encontraron los nexos, lo que retoco la segunda llamada y lo que marco el "
           "control. El texto que leyo el cliente esta en la transcripcion, al final.", "=" * 64]
    for trace, evs in ultimos:
        cab = next((e for e in evs if e.get("event") == "message_received"), {})
        hora = str(cab.get("_t") or evs[0].get("_t") or "")[11:19]
        out += ["", f"--- TURNO {trace}   {hora} UTC ---"]
        if cab.get("msg_preview"):
            out.append(f"  CLIENTE: {cab['msg_preview']}")
        for e in evs:
            ev = e.get("event")
            if ev == "flujo_llamada0":
                out.append("  TRADUJO   " + str([(x.get("busqueda"), x.get("destino")) for x in e.get("lineas") or []])
                           + (f" · {_n(e.get('entrada'))}+{_n(e.get('salida'))} tokens" if e.get("entrada") else ""))
            elif ev == "flujo_jev":
                out.append("  JEV       " + str(e.get("elige")))
            elif ev == "flujo_nexos":
                out.append("  NEXOS     " + str(e.get("nexos")))
                if e.get("codigo"):
                    out.append("  CODIGO    " + str(e["codigo"])[:300].replace("\n", " | "))
            elif ev == "flujo_segunda":
                out.append("  RETOCO    " + str(e.get("responde"))[:300]
                           + (f" · {_n(e.get('entrada'))}+{_n(e.get('salida'))} tokens" if e.get("entrada") else ""))
            elif ev == "flujo_turno":
                out.append("  HIZO      " + (", ".join(map(str, e.get("comandos") or [])) or "sin comandos")
                           + (f" · {e.get('seg')} s" if e.get("seg") is not None else ""))
                if e.get("hallazgos"):
                    out.append("  VERIFICO  " + str(e["hallazgos"]) + " · salio el texto del codigo")
            elif ev == "ficha_turno":
                out += _renglones_ficha(e)
            elif ev in AVISOS:
                out.append(f"  AVISO     {ev} " + str(e.get("error") or e.get("motivo") or e.get("cita") or "")[:160])
        if not any(e.get("event") in ("flujo_turno", "ficha_turno", "reset_code") for e in evs) and \
                not any(e.get("event") == "antijailbreak_bloqueo" for e in evs):
            out.append("  (este turno no llego a `flujo_turno`: se cayo antes de contestar)")
    return out


def _renglones_ficha(e: dict) -> list:
    """El turno de la ficha: lo que leyo Luna, linea por linea, lo que puso el codigo y las llamadas."""
    out = []
    try:
        lec = json.loads(e.get("lectura") or "null") or {}
    except ValueError:
        lec = {}
        out.append("  LUNA      (la lectura vino cortada en el log)")
    for l in lec.get("lineas") or []:
        rep = ", ".join(f"{r.get('cantidad')} a {r.get('destino') or 'sin destino'}" for r in l.get("reparto") or [])
        extra = [f"filtros {[(f.get('campo'), f.get('valor')) for f in l['filtros']]}" if l.get("filtros") else "",
                 f"orden {l['orden']}" if l.get("orden") else "", f"aclarar {l['aclarar']!r}" if l.get("aclarar") else "",
                 f"condicion {l['condicion']!r}" if l.get("condicion") else ""]
        out.append(f"  LUNA      {l.get('id')} {l.get('tipo')} {l.get('rubro')} «{l.get('frase')}»"
                   + (f" · {rep}" if rep else "") + "".join(f" · {x}" for x in extra if x))
    for o in lec.get("operaciones") or []:
        out.append(f"  LUNA      operacion {o.get('op')} R{o.get('renglon')} «{o.get('frase')}»"
                   + (f" · destino {o['destino']}" if o.get("destino") else ""))
    if lec.get("pago"):
        out.append("  LUNA      pago " + str([(p.get("medio"), p.get("porcentaje")) for p in lec["pago"]]))
    otros = {k: lec[k] for k in ("tope", "total_anunciado", "nombre_cliente", "quiere_cerrar") if lec.get(k)}
    if otros:
        out.append(f"  LUNA      {otros}")
    try:
        bloques = json.loads(e.get("bloques") or "null") or []
    except ValueError:
        bloques = []
    for b in bloques:
        txt = b.get("texto") if isinstance(b, dict) else b
        out.append("  CODIGO    " + str(txt)[:240].replace("\n", " | "))
    for c in e.get("llamadas") or ([e["llamada"]] if e.get("llamada") else []):
        out.append(f"  LLAMADA   {c.get('modo')} · {_n(c.get('entrada'))}+{_n(c.get('salida'))} tokens · {c.get('seg')} s")
    if not e.get("lectura"):
        out.append("  (el log de este turno es de antes de que guardara la lectura de Luna)")
    return out


# ── JUNTAR — cada charla real queda como caso, con la agenda exacta del modelo (19-oct-2026) ──
# Reemplaza a `cosecha.py`, que juntaba los pedidos del camino viejo. Cada turno trae lo que escribio el cliente,
# la agenda que devolvio el modelo —el `interprete_ok`— y lo que contesto el bot. Con eso el turno se repite por el
# flujo vivo sin modelo, en `tests/test_reales.py`. Una charla se corta en el turno que no tiene agenda: el reset o
# una caida. El usuario se guarda con un hash: el numero de telefono no entra al repo.

REALES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reales")


def casos(eventos: list, dialogos: dict) -> list:
    """Funcion PURA: los renglones del log y las charlas de Firestore -> los casos, uno por charla."""
    import hashlib
    turnos: dict = {}
    for e in eventos or []:
        t = str(e.get("trace_id") or "")
        if t:
            turnos.setdefault(t, {}).setdefault(e.get("event"), e)
    por_usuario: dict = {}
    for t, evs in turnos.items():
        cab = evs.get("message_received")
        if cab and cab.get("user_id"):
            por_usuario.setdefault(str(cab["user_id"]), []).append((str(cab.get("_t") or ""), t, evs))
    fuera = []
    for uid, lista in por_usuario.items():
        charla = [(r, x) for k, d in dialogos.items() if k == uid or k.startswith(uid + "_") for r, x in d]
        caso = None
        for hora, t, evs in sorted(lista):
            ok = evs.get("interprete_ok")
            try:
                agenda = json.loads(ok.get("agenda") or "") if ok else None
            except (TypeError, ValueError):
                agenda = None
            if agenda is None:
                caso = None
                continue
            corto = str(evs["message_received"].get("msg_preview") or "")
            i = next((i for i, (r, x) in enumerate(charla) if r == "user" and x.startswith(corto)), None)
            mensaje = charla[i][1] if i is not None else corto
            respondio = charla[i + 1][1] if i is not None and i + 1 < len(charla) and \
                charla[i + 1][0] == "assistant" else ""
            if caso is None:
                caso = {"id": hashlib.sha1(f"{uid}{hora}".encode()).hexdigest()[:10], "desde": hora[:19],
                        "turnos": []}
                fuera.append(caso)
            caso["turnos"].append({"trace": t, "mensaje": mensaje, "agenda": agenda, "respondio": respondio})
    return fuera


def juntar(tok: str, desde_s: int) -> list:
    """Baja la ventana y guarda cada charla en `banco_pruebas/reales/<id>.json`. Lo ya guardado no se pisa: el
    defecto que se le marco a mano —`no_debe`, `debe`— queda."""
    eventos = renglones_del_turno(tok, desde_s, 2000)
    _, meta = charlas(tok, 300, "", desde_s or 86400)
    os.makedirs(REALES, exist_ok=True)
    nuevos = []
    for c in casos(eventos, meta.get("dialogos") or {}):
        ruta = os.path.join(REALES, f"{c['id']}.json")
        if not os.path.exists(ruta):
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(c, f, ensure_ascii=False, indent=1)
            nuevos.append(ruta)
    return nuevos


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limite", type=int, default=20,
                    help="tope de charlas. Con --desde es solo un tope de "
                         "seguridad: el conjunto lo elige la ventana.")
    ap.add_argument("--usuario", default="")
    ap.add_argument("--desde", default="",
                    help="ventana de tiempo: 30m, 18h, 2d. Audita SOLO las "
                         "charlas tocadas dentro de la ventana, que es lo "
                         "unico que hace comparables dos corridas.")
    ap.add_argument("--pelicula", type=int, default=TURNOS_PELICULA,
                    help="cuantos turnos se muestran etapa por etapa. 0 los "
                         "apaga.")
    ap.add_argument("--sin-transcripcion", action="store_true",
                    help="no imprime la charla literal al final. Por defecto "
                         "SE IMPRIME: el texto que recibio el cliente no esta "
                         "en ningun log y sin el no se puede juzgar un turno.")
    ap.add_argument("--juntar", action="store_true",
                    help="guarda cada charla de la ventana como caso en banco_pruebas/reales/, con la agenda del "
                         "modelo, para repetirla en tests/test_reales.py.")
    args = ap.parse_args(argv)
    desde_s = ventana_a_segundos(args.desde)
    if args.desde and not desde_s:
        print(f"No entiendo la ventana '{args.desde}'. Se espera 30m, 18h o 2d.")
        return 1

    tok = _token()
    if not tok:
        print("Sin GCP_SA_KEY_B64 en el entorno (o sin la libreria de firma):\n"
              "no se pueden bajar las charlas reales. No es un error del\n"
              "sistema; es que este entorno no tiene la credencial de lectura.")
        return 0

    if args.juntar:
        nuevos = juntar(tok, desde_s)
        print(f"JUNTAR: {len(nuevos)} charlas nuevas en banco_pruebas/reales/" + "".join(f"\n  {n}" for n in nuevos))
        return 0

    # LA PELICULA VA ANTES DE LAS CHARLAS. Sale siempre, haya o no charlas nuevas.
    if args.pelicula:
        print("\n".join(pelicula(
            renglones_del_turno(tok, desde_s), args.pelicula)))

    try:
        crudas, meta = charlas(tok, args.limite, args.usuario, desde_s)
    except Exception as e:
        print(f"No se pudieron bajar las charlas: {type(e).__name__}: {e}")
        return 1

    if args.sin_transcripcion:
        meta["dialogos"] = {}

    revisadas = []
    for uid, mensajes in crudas:
        if not mensajes:
            continue
        revisadas.append((uid, mensajes, revisar_charla(mensajes)))

    if not revisadas:
        # NO ES LO MISMO "no hubo" que "no anduvo", y con ventana hay que
        # decirlo: cero charlas nuevas es un resultado valido del instrumento.
        if desde_s:
            print(f"Ninguna charla se toco en las ultimas "
                  f"{desde_s / 3600:.0f} horas. Se miraron "
                  f"{meta.get('vistas', 0)}. No hay nada nuevo que auditar.")
        else:
            print("No hay charlas con respuestas del bot para revisar.")
        return 0

    print(informe(revisadas, meta))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

"""EL IDIOMA DE LUNA, FICHA 135 seccion 7, 15-dic-2026, pedido de Martin: la misma informacion pasada a Luna de
distintas formas, dentro del flujo del mensaje, sobre diez preguntas complejas. Sin oro ni vara: se lee a mano.

Cada pregunta entra por la puerta de WhatsApp, `app.main._process_and_reply_whatsapp`, con la ficha de
`app/core/formulario/`. Lo unico que cambia es como le llega a Luna lo que arma `ficha.entrada`: el codigo del bot no
se toca y recibe la lectura de Luna igual que siempre.
- Los turnos anteriores a la pregunta, en Z01 y C55, usan la lectura que dio Luna en la corrida del 14-dic,
  `diagnostico_14dic/luna_real.jsonl`, para llegar al mismo pedido sin gasto.
- La redaccion no llama a Luna: el cliente lee los bloques del codigo juntos. Se mide la lectura.

    MARTIN_AUTORIZO_LA_PAGA=15-dic-2026 python3 formas.py ETIQUETA base,json,tabla,orden,ejemplos [K20:0,...]
Graba formas_<etiqueta>.jsonl. Tope en dolares: DOLARES, por defecto 0.15.
"""
import asyncio, json, os, re, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, REPO); sys.path.insert(0, REPO + "/banco_pruebas")
os.chdir(REPO)
import flujo_entero as FE  # noqa: E402

os.environ["FORMULARIO_USUARIOS"] = "*"
import app.main as M  # noqa: E402
import app.core.notificador as N  # noqa: E402
from app.storage import firestore_client as fc  # noqa: E402
from app.core.formulario import ficha as FI  # noqa: E402
from app.core.formulario.ficha_base import RUBROS, TEMAS, valores  # noqa: E402
from banco_pruebas import sim_firestore as _SIM  # noqa: E402
import costo  # noqa: E402

fc.get_config = lambda key, default=None, tienda_id=None: _SIM._CONFIG.get(key, default)

PREGUNTAS = [("K20", 0), ("K06", 0), ("K07", 0), ("K04", 0), ("C31", 0), ("K11", 0), ("K12", 0), ("J08", 0),
             ("Z01", 3), ("C55", 1)]

# ── las partes de la entrada de hoy ───────────────────────────────────────────


def _parte(entrada, tag):
    m = re.search(rf"<{tag}>\n(.*?)\n?</{tag}>", entrada, re.S)
    return m.group(1).strip() if m else ""


def _partes(entrada):
    return {t: _parte(entrada, t) for t in ("tienda", "charla", "pedido_anotado", "mostrado", "mensaje_nuevo_del_cliente")}


def _charla_lista(texto):
    """La charla en turnos: cada turno arranca con 'Cliente:' o 'Tienda:' al principio de una linea."""
    if texto in ("", "es el primer mensaje"):
        return []
    out = []
    for linea in texto.split("\n"):
        m = re.match(r"^(Cliente|Tienda): (.*)$", linea)
        if m:
            out.append({"quien": m.group(1), "texto": m.group(2)})
        elif out:
            out[-1]["texto"] += "\n" + linea
    return out


def _filas(texto, letra):
    return [(int(n), t) for n, t in re.findall(rf"^{letra}(\d+): (.+)$", texto, re.M)]


def _extras(texto):
    return [x for x in texto.split("\n") if x.strip() and not re.match(r"^R\d+: ", x) and x.strip() != "nada todavia"]


def _tienda_dict():
    out = {"rubros": RUBROS, "columnas_por_rubro": {}, "temas_de_la_faq": TEMAS}
    for r in RUBROS:
        v = valores(r)
        out["columnas_por_rubro"][r] = {**{c: vs for c, vs in v["cerradas"].items()},
                                        "texto_libre": v["libres"], "si_o_no": v["si_no"], "numeros": v["numeros"],
                                        "origen": "el nombre de un pais, como China"}
    return out


# ── las formas ─────────────────────────────────────────────────────────────────


def f_base(entrada, sistema):
    return entrada, sistema


def f_json(entrada, sistema):
    p = _partes(entrada)
    d = {"tienda": _tienda_dict(),
         "charla": _charla_lista(p["charla"]),
         "pedido_anotado": [{"renglon": n, "texto": t} for n, t in _filas(p["pedido_anotado"], "R")],
         "pedido_otros_datos": _extras(p["pedido_anotado"]),
         "mostrado": [{"numero": n, "producto": t} for n, t in _filas(p["mostrado"], "M")],
         "mensaje_nuevo_del_cliente": p["mensaje_nuevo_del_cliente"]}
    aviso = ("\n\nLa entrada llega como un JSON con las claves tienda, charla, pedido_anotado, mostrado y "
             "mensaje_nuevo_del_cliente. El renglon N del pedido es el R N; el numero N de mostrado es el M N.")
    return json.dumps(d, ensure_ascii=False, separators=(",", ":")), sistema + aviso


def f_tabla(entrada, sistema):
    p = _partes(entrada)
    t = [f"rubros: {', '.join(RUBROS)}", ""]
    for r in RUBROS:
        v = valores(r)
        t += [f"### {r}", "| columna | valores |", "|---|---|"]
        t += [f"| {c} | {' / '.join(vs)} |" for c, vs in v["cerradas"].items()]
        if v["libres"]:
            t.append(f"| texto libre, vale si contiene la palabra | {', '.join(v['libres'])} |")
        t.append(f"| si o no | {', '.join(v['si_no']) or 'ninguna'} |")
        t.append(f"| numeros | {', '.join(v['numeros'])} |")
        t.append("| origen | el nombre de un pais, como China |")
        t.append("")
    t.append("temas de la FAQ: " + ", ".join(TEMAS))
    ch = _charla_lista(p["charla"])
    charla = "\n".join(["| turno | quien | texto |", "|---|---|---|"] +
                       [f"| {i + 1} | {x['quien']} | {x['texto'].replace(chr(10), ' / ')} |" for i, x in enumerate(ch)]) \
        if ch else "es el primer mensaje"
    ren = _filas(p["pedido_anotado"], "R")
    ped = "\n".join(["| R | renglon |", "|---|---|"] + [f"| R{n} | {x.replace(' | ', ' ')} |" for n, x in ren]) if ren else "nada todavia"
    ped += ("\n" + "\n".join(_extras(p["pedido_anotado"]))) if _extras(p["pedido_anotado"]) else ""
    mos = _filas(p["mostrado"], "M")
    mo = "\n".join(["| M | producto y precio |", "|---|---|"] + [f"| M{n} | {x.replace(' | ', ' ')} |" for n, x in mos]) if mos else "nada todavia"
    return (f"<tienda>\n{chr(10).join(t)}\n</tienda>\n<charla>\n{charla}\n</charla>\n"
            f"<pedido_anotado>\n{ped}\n</pedido_anotado>\n<mostrado>\n{mo}\n</mostrado>\n"
            f"<mensaje_nuevo_del_cliente>\n{p['mensaje_nuevo_del_cliente']}\n</mensaje_nuevo_del_cliente>"), sistema


def f_orden(entrada, sistema):
    """El mensaje nuevo primero, despues el pedido, lo mostrado y la charla, la tienda al final, y el mensaje repetido."""
    p = _partes(entrada)
    msj = p["mensaje_nuevo_del_cliente"]
    return (f"<mensaje_nuevo_del_cliente>\n{msj}\n</mensaje_nuevo_del_cliente>\n"
            f"<pedido_anotado>\n{p['pedido_anotado'] or 'nada todavia'}\n</pedido_anotado>\n"
            f"<mostrado>\n{p['mostrado'] or 'nada todavia'}\n</mostrado>\n"
            f"<charla>\n{p['charla'] or 'es el primer mensaje'}\n</charla>\n"
            f"<tienda>\n{p['tienda']}\n</tienda>\n"
            f"<de_nuevo_el_mensaje_a_leer>\n{msj}\n</de_nuevo_el_mensaje_a_leer>"), sistema


EJEMPLOS = """

EJEMPLOS de lectura, abreviados: solo los campos que importan. No son de este cliente.

1. "quiero 3 parlantes, dos a Salta y uno a Jujuy, y una webcam tambien a Jujuy"
   L1 comprar parlante, reparto [{destino Salta, cantidad 2}, {destino Jujuy, cantidad 1}]
   L2 comprar webcam, reparto [{destino Jujuy, cantidad 1}]
   Son cuatro articulos: las cantidades de los repartos suman 4, y cada destino dicho esta en algun reparto.

2. Despues de mostrarle dos webcams, M1 y M2: "me gusta la primera, que resolucion tiene?"
   L1 consultar webcam, mostrados [1], datos de resolucion. No es comprar: opinar o preguntar no suma al pedido.

3. Con R1 y R2 en el pedido: "si pago la mitad con transferencia y la mitad con tarjeta, cuanto me queda?"
   pago [{medio transferencia, porcentaje 50}, {medio tarjeta, porcentaje 50}]
   L1 tienda, temas de descuento y formas de pago, datos total_del_pedido. El pago se anota aunque lo diga como
   pregunta.

4. "tenes consolas?" cuando consola no esta en los rubros: L1 listar, rubro "no lo vende la tienda".

5. "un teclado para la oficina" cuando la columna uso del rubro solo trae Gaming: sin filtro de uso; va en datos
   "otro" con dato_dicho "para la oficina". Nunca el valor mas parecido.

6. "sumame un monitor y una webcam, y si pasa de 200 mil saca la webcam":
   L1 comprar monitor; L2 comprar webcam con condicion si_total_no_supera 200000."""


def f_ejemplos(entrada, sistema):
    return entrada, sistema + EJEMPLOS


def f_orden_ejemplos(entrada, sistema):
    """Las dos que mejor dieron en f1, juntas: el orden arreglo el reparto, los ejemplos el tipo de pedido."""
    ent, sis = f_orden(entrada, sistema)
    return ent, sis + EJEMPLOS


# Turnos que andaban bien con Luna el 14-dic, para ver que una forma nueva no los rompa
ANDABAN = [("C50", 2), ("C53", 1), ("K10", 6), ("K16", 2), ("Z02", 0)]

# ── ejemplos a medida, herramienta 1 ───────────────────────────────────────────
# El banco son las lecturas correctas escritas a mano, `diagnostico_13dic/lecturas_perfectas.py`, sobre las charlas de
# vara_58. Quedan afuera las charlas que se prueban aca y K21, que repite el mensaje de K20: Luna nunca ve como ejemplo
# la lectura de la pregunta que contesta. Por mensaje nuevo, el codigo elige las tres mas parecidas por embeddings.
_EXCLUIDAS = {c for c, _ in PREGUNTAS + ANDABAN} | {"K21"}
_BANCO = []


# Las seis clases de EJEMPLOS escritas como lecturas, para el banco: las clases que las charlas de vara_58 no traen,
# como opinar sin pedir o el uso que no esta en la lista. El banco crece por clase; el prompt sigue con tres.
_CLASES = [
    {"id": "clase 1", "mensaje": "quiero 3 parlantes, dos a Salta y uno a Jujuy, y una webcam tambien a Jujuy", "antes": [],
     "lectura": {"lineas": [
         {"frase": "3 parlantes, dos a Salta y uno a Jujuy", "tipo": "comprar", "rubro": "parlante",
          "reparto": [{"cantidad": 2, "destino": "Salta"}, {"cantidad": 1, "destino": "Jujuy"}]},
         {"frase": "una webcam tambien a Jujuy", "tipo": "comprar", "rubro": "webcam",
          "reparto": [{"cantidad": 1, "destino": "Jujuy"}]}]}},
    {"id": "clase 2", "mensaje": "me gusta la primera, que resolucion tiene?", "antes": ["que webcams tenes?"],
     "lectura": {"lineas": [{"frase": "me gusta la primera, que resolucion tiene?", "tipo": "consultar",
                             "rubro": "webcam", "mostrados": ["la primera webcam mostrada"], "datos": ["resolucion"]}]}},
    {"id": "clase 4", "mensaje": "si pago la mitad con transferencia y la mitad con tarjeta, cuanto me queda?",
     "antes": ["sumame el monitor y la webcam"],
     "lectura": {"lineas": [{"frase": "cuanto me queda?", "tipo": "tienda", "rubro": "ninguno",
                             "datos": ["total_del_pedido"], "temas": ["descuento_transferencia", "formas_pago"]}],
                 "pago": [{"medio": "transferencia", "porcentaje": 50}, {"medio": "tarjeta", "porcentaje": 50}]}},
    {"id": "clase 5", "mensaje": "tenes consolas?", "antes": [],
     "lectura": {"lineas": [{"frase": "tenes consolas?", "tipo": "listar", "rubro": "no lo vende la tienda"}]}},
    {"id": "clase 6", "mensaje": "busco un teclado para la oficina", "antes": [],
     "lectura": {"lineas": [{"frase": "busco un teclado para la oficina", "tipo": "listar", "rubro": "teclado",
                             "datos": ["otro"], "dato_dicho": "para la oficina"}]}},
    {"id": "clase 7", "mensaje": "sumame un monitor y una webcam, y si pasa de 200 mil saca la webcam", "antes": [],
     "lectura": {"lineas": [
         {"id": "L1", "frase": "una webcam", "tipo": "comprar", "rubro": "webcam",
          "reparto": [{"cantidad": 1, "destino": None}],
          "condicion": {"tipo": "si_total_no_supera", "linea": "L1", "monto": 200000}},
         {"frase": "un monitor", "tipo": "comprar", "rubro": "monitor", "reparto": [{"cantidad": 1, "destino": None}]}]}},
]


def _banco():
    if _BANCO:
        return _BANCO
    if os.environ.get("BANCO_CLASES"):
        _BANCO.extend(json.loads(json.dumps(_CLASES)))
    sys.path.insert(0, os.path.join(REPO, "banco_pruebas/diagnostico_13dic"))
    from lecturas_perfectas import LECTURAS
    vara = {c["id"]: c for c in json.load(open(REPO + "/banco_pruebas/vara_58.json", encoding="utf-8"))["charlas"]}
    for cid, lecs in LECTURAS.items():
        if cid in _EXCLUIDAS or cid not in vara:
            continue
        for i, lec in enumerate(lecs):
            antes = [t["texto"] for t in vara[cid]["turnos"][:i]][-2:]
            _BANCO.append({"id": f"{cid} t{i + 1}", "mensaje": vara[cid]["turnos"][i]["texto"], "antes": antes,
                           "lectura": lec})
    cache = os.path.join(AQUI, "banco_vectores.json")
    vec = json.load(open(cache, encoding="utf-8")) if os.path.exists(cache) else {}
    faltan = [b["mensaje"] for b in _BANCO if b["mensaje"] not in vec]
    if faltan:
        vec.update(dict(zip(faltan, _vectores(faltan))))
        json.dump(vec, open(cache, "w", encoding="utf-8"), ensure_ascii=False)
    for b in _BANCO:
        b["v"] = vec[b["mensaje"]]
    return _BANCO


def _vectores(textos):
    from openai import OpenAI
    cli = OpenAI(api_key=(os.environ.get("OPENAI_API_KEY") or "").split()[0], timeout=60)
    out = []
    for i in range(0, len(textos), 90):
        out += [d.embedding for d in cli.embeddings.create(model="text-embedding-3-small", input=textos[i:i + 90]).data]
    return out


def _coseno(a, b):
    import math
    return sum(x * y for x, y in zip(a, b)) / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def _corta(lec):
    """La lectura sin los campos vacios, para que el ejemplo sea corto."""
    def limpio(d):
        return {k: v for k, v in d.items() if v not in (None, [], "", False) and k != "id"}
    out = {"lineas": [limpio(l) for l in lec.get("lineas") or []]}
    for k in ("operaciones", "pago", "nombre_cliente", "tope", "quiere_cerrar", "total_anunciado"):
        if lec.get(k) not in (None, [], False):
            out[k] = [limpio(o) for o in lec[k]] if k == "operaciones" else lec[k]
    return out


def f_a_medida(entrada, sistema, cuantos=3):
    msj = _partes(entrada)["mensaje_nuevo_del_cliente"]
    q = _vectores([msj])[0]
    elegidos = sorted(_banco(), key=lambda b: -_coseno(q, b["v"]))[:cuantos]
    REG["ejemplos"] = [b["id"] for b in elegidos]
    t = ["", "", "EJEMPLOS de lecturas correctas de mensajes parecidos, de otros clientes. Muestran como se lee esa clase de "
         "mensaje; no copies sus productos ni sus destinos. En los ejemplos, mostrados y renglones van por nombre; vos "
         "usa los numeros M y R de tu entrada."]
    for i, b in enumerate(elegidos, 1):
        antes = f" Antes el cliente habia dicho: {' / '.join(b['antes'])}." if b["antes"] else ""
        t.append(f"\n{i}.{antes} Mensaje: \"{b['mensaje']}\"\n   Lectura: {json.dumps(_corta(b['lectura']), ensure_ascii=False)}")
    return entrada, sistema + "\n".join(t)


# ── nada del mensaje queda sin leer, herramienta 2 ─────────────────────────────
# El codigo no interpreta: junta los numeros y los lugares de la tabla de envios que trae el mensaje, y controla que
# cada uno este usado en algun campo de la lectura. Si falta algo, o la lectura quedo vacia, vuelve una vez a Luna con
# el motivo, FICHA 135 seccion 5.
def _lugares():
    from app.core import envio as E
    return sorted(set(E._PROVINCIAS_INTERIOR) | set(E._CIUDADES_INTERIOR) | set(E._PARTIDOS_GBA)
                  | set(E._CIUDAD_PROVINCIA), key=len, reverse=True)


_PALABRAS = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
             "veinte": 20, "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80,
             "noventa": 90, "cien": 100}


def _nrm(t):
    import unicodedata
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _numeros(t):
    out = []
    for m in re.finditer(r"(?<![\w.,])(\d+(?:[.,]\d+)*)(\s*(mil|lucas|k)\b)?(?![\w])", t):
        v = float(m.group(1).replace(".", "").replace(",", "."))
        v = v * 1000 if m.group(3) else v
        if v != 1:
            out.append((m.group(0).strip(), v))
    for m in re.finditer(r"\b(" + "|".join(_PALABRAS) + r")\b(\s+mil\b)?", t):
        out.append((m.group(0), _PALABRAS[m.group(1)] * (1000 if m.group(2) else 1)))
    return out


def _sin_leer(lec, msj):
    t = _nrm(msj)
    usados_v, textos = set(), []
    for l in lec.get("lineas") or []:
        reps = l.get("reparto") or []
        usados_v |= {r.get("cantidad") for r in reps} | {sum(r.get("cantidad") or 0 for r in reps), l.get("cuantos")}
        textos += [r.get("destino") for r in reps] + list(l.get("nombrados") or [])
        for f in l.get("filtros") or []:
            usados_v |= {f.get("min"), f.get("max")}
        if l.get("condicion"):
            usados_v.add(l["condicion"].get("monto"))
    for o in lec.get("operaciones") or []:
        usados_v |= {o.get("cantidad")}
        textos.append(o.get("destino"))
    usados_v |= {p.get("porcentaje") for p in lec.get("pago") or []} | {lec.get("tope"), lec.get("total_anunciado")}
    usados_v.add(len([l for l in lec.get("lineas") or [] if l.get("rubro") not in (None, "ninguno")]))  # "los dos a Rosario"
    textos = _nrm(" | ".join(str(x) for x in textos if x))
    faltan = [dicho for dicho, v in _numeros(t) if v not in usados_v and dicho not in textos]
    resto = t
    for lugar in _lugares():
        if re.search(rf"\b{re.escape(lugar)}\b", resto):
            resto = re.sub(rf"\b{re.escape(lugar)}\b", " ", resto)
            if lugar not in textos:
                faltan.append(lugar)
    hay_lugar = any(re.search(rf"\b{re.escape(x)}\b", t) for x in _lugares())
    if hay_lugar and any(r.get("destino") in (None, "") for l in lec.get("lineas") or [] if l.get("tipo") == "comprar"
                         for r in l.get("reparto") or []):
        faltan.append("hay unidades sin destino, y el mensaje dice destinos")
    vacia = not (lec.get("lineas") or lec.get("operaciones") or lec.get("pago") or lec.get("nombre_cliente")
                 or lec.get("quiere_cerrar"))
    return faltan, vacia


def revisar(entrada, sistema, esquema, nombre, out):
    msj = _partes(entrada)["mensaje_nuevo_del_cliente"]
    faltan, vacia = _sin_leer(out, msj)
    REG["revision"] = {"faltan": faltan, "vacia": vacia}
    if not faltan and not vacia:
        return out
    motivo = []
    if faltan:
        motivo.append("Tu lectura no usa esto que dijo el cliente: " + ", ".join(f"«{x}»" for x in faltan) +
                      ". Cada numero y cada lugar del mensaje tiene que quedar en algun campo: una cantidad del reparto, "
                      "un destino, un monto, un porcentaje o un filtro. Si el mensaje se contradice y no se puede saber, "
                      "pone aclarar en la linea.")
    if vacia:
        motivo.append("Tu lectura quedo vacia. Cada mensaje del cliente pide, pregunta, opina, cambia o confirma algo: "
                      "leelo de nuevo con la charla.")
    REG["primera"] = out
    out2 = _real(entrada + "\n<revision_de_tu_lectura>\n" + "\n".join(motivo) + "\n</revision_de_tu_lectura>",
                 sistema, esquema, nombre)
    REG["revision"]["despues"] = dict(zip(("faltan", "vacia"), _sin_leer(out2, msj)))
    return out2


FORMAS = {"base": f_base, "json": f_json, "tabla": f_tabla, "orden": f_orden, "ejemplos": f_ejemplos,
          "orden_ejemplos": f_orden_ejemplos, "a_medida": f_a_medida, "a_medida_cobertura": f_a_medida}

# ── el flujo ───────────────────────────────────────────────────────────────────

GRABADAS = {}
for _l in open(os.path.join(REPO, "banco_pruebas/diagnostico_14dic/luna_real.jsonl"), encoding="utf-8"):
    _f = json.loads(_l)
    _fi = [x for x in _f.get("llamadas") or [] if x["modo"] == "ficha"]
    if _fi:
        GRABADAS[(_f["id"], _f["turno"])] = _fi[0]["salida"]

AHORA, REG = {}, {}
_real = FI._llamar


def llamar(entrada, sistema=None, esquema=None, nombre="ficha"):
    if nombre != "ficha":  # la redaccion: los bloques del codigo juntos, sin Luna
        ids = re.findall(r"^B(\d+):", entrada.split("<bloques>", 1)[-1], re.M)
        return {"texto": "\n\n".join("{{B%s}}" % i for i in ids)}
    if not AHORA["objetivo"]:
        return json.loads(json.dumps(GRABADAS[(AHORA["id"], AHORA["turno"])]))
    ent, sis = FORMAS[AHORA["forma"]](entrada, sistema or FI.SISTEMA)
    REG["entrada"] = ent
    REG["sistema_extra"] = sis[len(FI.SISTEMA):]
    t0 = time.time()
    try:
        out = _real(ent, sis, esquema, nombre)
        if AHORA["forma"].endswith("_cobertura"):
            out = revisar(ent, sis, esquema, nombre, out)
    except Exception as e:  # una forma que Luna no acepta queda anotada y el turno sigue con nada
        REG["error"] = f"{type(e).__name__}: {e}"[:300]
        raise
    REG["salida"] = out
    REG["seg"] = round(time.time() - t0, 1)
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
_SIM.install()
_turno_real = FI.turno


def _turno_grabado(raw_message, estado):
    res = _turno_real(raw_message, estado)
    if AHORA["objetivo"]:
        REG["pedido"] = res["ficha"].get("lineas")
        REG["pago"] = res["ficha"].get("pago")
    return res


FI.turno = _turno_grabado


def gastado():
    return sum(costo.dolares(x["entrada"], x["salida"], x["modelo"]) for x in FI.LLAMADAS)


async def pregunta(c, hasta, forma, etq):
    user = f"idioma_{etq}_{forma}_{c['id']}"
    charlas.pop(user, None)
    con = FE.Conector()
    M.get_whatsapp_connector_for_tienda = lambda *a, **k: con
    for i, t in enumerate(c["turnos"][:hasta + 1]):
        REG.clear(); con.mandado.clear()
        AHORA.update(id=c["id"], turno=i, forma=forma, objetivo=(i == hasta))
        await M._process_and_reply_whatsapp("verifika_prod", user, t["texto"], "token_falso", "id_falso")
    return {"id": c["id"], "turno": hasta, "forma": forma, "cliente": c["turnos"][hasta]["texto"],
            "leyo": "\n".join(con.mandado), **REG}


def main():
    etq, formas = sys.argv[1], sys.argv[2].split(",")
    if len(sys.argv) < 4:
        preg = PREGUNTAS
    elif sys.argv[3] in ("andaban", "todas"):
        preg = ANDABAN if sys.argv[3] == "andaban" else PREGUNTAS + ANDABAN
    else:
        preg = [(x.split(":")[0], int(x.split(":")[1])) for x in sys.argv[3].split(",")]
    tope = float(os.environ.get("DOLARES") or 0.15)
    vara = {c["id"]: c for c in json.load(open(REPO + "/banco_pruebas/diagnostico_14dic/vara_luna.json",
                                                encoding="utf-8"))["charlas"]}
    with open(os.path.join(AQUI, f"formas_{etq}.jsonl"), "a", encoding="utf-8") as fh:
        for forma in formas:
            for cid, hasta in preg:
                if gastado() >= tope:
                    print("TOPE", flush=True)
                    return
                fila = asyncio.run(pregunta(vara[cid], hasta, forma, etq))
                fh.write(json.dumps(fila, ensure_ascii=False) + "\n"); fh.flush()
                print(f"{forma} {cid} t{hasta + 1} {fila.get('seg')}s gasto {gastado():.4f}", flush=True)
    print(f"FIN gasto {gastado():.4f} dolares, llamadas {len(FI.LLAMADAS)}")


if __name__ == "__main__":
    main()

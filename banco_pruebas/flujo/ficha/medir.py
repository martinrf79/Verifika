"""LA FICHA MEDIDA POR CASILLERO (30-nov-2026). Criterio en `medir_criterio.md`, la ficha correcta en `oro.py`.

Prueba 0, sin modelo: el dato 2 con la ficha perfecta, por el codigo que ya existe. Pruebas A, B y C: Luna interpreta
los 44 turnos de la muestra, dos corridas cada una, y el corrector compara con el oro casillero por casillero.

    python3 banco_pruebas/flujo/ficha/medir.py --oro [--ver]
    python3 banco_pruebas/flujo/ficha/medir.py A --correr 1
    python3 banco_pruebas/flujo/ficha/medir.py A [--ver]

Con --val, todo lo mismo sobre la validacion, D011 a D040 de `primeros/largos40.json` con su oro `oro.ORO_VAL`, escrito
antes de correr, FICHA 116, seccion 2; las corridas se graban aparte, `medir_<prueba>V<n>.jsonl`.
"""
import collections, concurrent.futures as cf, json, os, re, sys, threading, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
FL = os.path.join(AQUI, "..")
REPO = os.path.abspath(os.path.join(FL, "..", ".."))
sys.path[:0] = [AQUI, os.path.join(FL, "primeros"), os.path.join(FL, "lab"), REPO]
sys.dont_write_bytecode = True
_argv, sys.argv = sys.argv, ["x"]
import interpretar as I  # noqa: E402
import condicion as K  # noqa: E402
import existe as EX  # noqa: E402
sys.argv = _argv
from oro import ORO, ORO_VAL  # noqa: E402
from app.core.flujo.agente import MEDIOS  # noqa: E402

F, nrm = K.F, K.nrm
TOPE = 0.30  # dolares por prueba
VAL = "--val" in sys.argv
if VAL:
    ORO = ORO_VAL
CHARLAS = ["C21", "K07", "K10", "K13", "K17", "K20", "K21"]
_lock = threading.Lock()


# ---------------------------------------------------------------- la muestra

def muestra():
    """{id: [turnos]}, cada turno {mensaje, respuesta}. Por regla, `medir_criterio.md`. Con --val, D011 a D040."""
    pr = os.path.join(FL, "primeros")
    if VAL:
        return {x["id"]: [{"mensaje": x["texto"], "respuesta": ""}] for x in sorted(
            json.load(open(os.path.join(pr, "largos40.json"), encoding="utf-8")), key=lambda x: x["id"])[10:40]}
    C = I.R._charlas()
    out = {c: C[c] for c in CHARLAS}
    for x in sorted(json.load(open(os.path.join(pr, "largos40.json"), encoding="utf-8")), key=lambda x: x["id"])[:10]:
        out[x["id"]] = [{"mensaje": x["texto"], "respuesta": ""}]
    reales = sorted(json.load(open(os.path.join(pr, "reales.json"), encoding="utf-8")), key=lambda x: x["id"])
    for x in [x for x in reales if len(x["pedidos"]) > 1 or x["global"]]:
        out[x["id"]] = [{"mensaje": x["texto"], "respuesta": ""}]
    return out


# ---------------------------------------------------------------- las pruebas: esquema y prompt

S, Ie, A_ = {"type": "string"}, {"type": "integer"}, lambda x: {"type": "array", "items": x}
EN, obj = I.EN, I.obj
MEDIO = list(MEDIOS) + [""]
ESQUEMA_B = obj({
    "productos": A_(obj({"id": S, "producto": S, "rubro": EN(I.RUBROS), "nombrado": S, "cantidad": Ie, "destino": S,
                         "conceptos": A_(EN(I.CONCEPTOS)), "condiciones": A_(S), "orden": EN(I.ORDEN),
                         "estado": EN(["pedido", "consultado", "descartado"])})),
    "pedido": obj({"destino": S, "pago": A_(obj({"medio": EN(MEDIO), "porcentaje": Ie})), "presupuesto": S,
                   "nombre": S}),
    "turno": obj({"acciones": A_(EN(I.ACCIONES)), "sobre": A_(S), "temas": A_(EN(I.TEMAS)), "campos": A_(EN(I.CAMPOS)),
                  "duda": S, "citas": A_(S)})})

_FICHA_A = I.SISTEMA[I.SISTEMA.index("La ficha:"):I.SISTEMA.index("Las reglas:")]
_FICHA_B = """La ficha:
- productos: una linea por producto y por lugar de envio. Si el cliente manda dos mouse a lugares distintos, son dos lineas de un mouse cada una; si los manda al mismo lugar, una linea con cantidad 2. id corto y estable, "p1", "p2": una linea que ya estaba conserva su id. producto: como lo dice el cliente. rubro: de la lista, o "fuera" si no esta. nombrado: marca o modelo que el cliente nombro o eligio de lo que se le mostro, como "Logitech G203"; vacio si no. cantidad: 0 si no la dijo. destino: el nombre del lugar y nada mas, "Rosario"; vacio si no lo dijo. conceptos: los de la lista que pide para esa linea. condiciones: lo que pide y la lista no dice, en sus palabras. orden: de la lista, si para esa linea pide el mas barato, el mas caro u otro orden; vacio si no. estado: pedido si lo quiere, consultado si solo pregunto, descartado si lo saco o lo cambio por otro.
- pedido: lo que vale para todo: destino, si todo va al mismo lugar; pago, una parte por medio con su porcentaje, el medio de la lista: """ + ", ".join(MEDIOS) + """, o vacio si dijo el porcentaje y no el medio; presupuesto; nombre del cliente.
- turno: lo que hace este mensaje. acciones: pide_nuevo, pregunta_producto, cambia, saca, confirma, pregunta_tienda, da_dato, charla. sobre: los id de las lineas a las que se refiere. temas y campos: de la lista, lo que pregunta en este turno. duda: si no se puede saber a que se refiere, o las cuentas del mensaje no cierran, decilo; si no, vacio. citas: los pedazos del mensaje nuevo, copiados letra por letra, que justifican lo que entendiste.

"""
SISTEMA_B = I.SISTEMA.replace(_FICHA_A, _FICHA_B)
assert SISTEMA_B != I.SISTEMA

# Prueba D, 30-nov, clase I6 de la FICHA 116: B con el contrato de la FICHA 117, seccion 4, en la definicion de las
# condiciones. Una sola variable: lo demas es B. Los ejemplos no estan en la muestra, para no ensenar el examen.
_COND_B = "condiciones: lo que pide y la lista no dice, en sus palabras."
_COND_D = ("condiciones: como tiene que ser el producto, cuando la lista no lo dice, en sus palabras: una por cosa que "
           "pide, con la forma en que la pide, \"si puede ser en negro\", \"que no sea Redragon\", \"de mas de 2 "
           "metros\". Solo el producto: lo del envio, la entrega, el pago, el precio, el apuro o para quien es, como "
           "\"que llegue antes del viernes\" o \"es para mi hermano\", no va en condiciones; si es un tema de la lista, "
           "va en temas. Lo que ya dice un concepto no se repite. Si se refiere a otro producto, \"del mismo color que "
           "el teclado\", escribi lo que eso es segun la charla y la ficha: \"negro\".")
assert _COND_B in SISTEMA_B
SISTEMA_D = SISTEMA_B.replace(_COND_B, _COND_D)
# Prueba E, 30-nov: D con el tope de plata de cada producto en sus condiciones. En D y en B, D005 dejaba "como 60 lucas"
# y "hasta 40" en el presupuesto del pedido, que es del total, y el codigo ofrecia sin tope.
_COND_E = _COND_D.replace("el pago, el precio, el apuro", "el pago, un descuento, el apuro") + (
    " El tope o el piso de plata de un producto, \"hasta 30 mil\", va en sus condiciones; el presupuesto del pedido es "
    "solo el del total.")
assert _COND_E != _COND_D
SISTEMA_E = SISTEMA_B.replace(_COND_B, _COND_E)
# Prueba F, 30-nov, clase I3 de la FICHA 116: D con cada tema de la lista explicado por las palabras clave de la FAQ de
# la tienda, que es la fuente: "factura a", "por cantidad". Antes cada tema llegaba solo con su nombre.
_FAQ = {x["tema"]: x for x in json.load(open(os.path.join(F.D, "faq.json"), encoding="utf-8"))}


def _tema_con_palabras(m):
    kw = (_FAQ.get(m.group(1)) or {}).get("keywords") or []
    return m.group(0) + (", como: " + ", ".join(kw) if kw else "")


SISTEMA_F = SISTEMA_D.replace(I.LISTA, re.sub(r"(?m)^- tema:(\w+): pregunta a la tienda sobre: .*$", _tema_con_palabras,
                                              I.LISTA))
assert SISTEMA_F != SISTEMA_D


def vistos(charla, i):
    """Lo que la tienda le mostro al cliente antes de este turno: los productos del catalogo que nombran las respuestas."""
    out = []
    for t in charla[:i]:
        r = nrm(t["respuesta"])
        for k, v in F.VISTA.items():
            if k not in out and re.search(r"\b" + re.escape(nrm(k[1] + " " + k[2])) + r"\b", r):
                out.append(k)
    return out


def usuario(prueba, charla, i, ficha):
    u = I.usuario(charla, i, ficha)
    if prueba == "C":
        vs = vistos(charla, i)
        lista = "\n".join(f"- {F.VISTA[k]['nombre']}, ${F.VISTA[k]['precio']:,}".replace(",", ".") for k in vs)
        u = u.replace("\n\nMENSAJE NUEVO", f"\n\nLO QUE LA TIENDA YA LE MOSTRO:\n{lista or '(nada)'}\n\nMENSAJE NUEVO")
    if prueba == "G":
        u += f"\n\nLO QUE LA TIENDA RECONOCE EN EL MENSAJE NUEVO:\n{pista(charla[i]['mensaje'])}"
    return u


# Prueba G, 30-nov, Martin: la informacion rotativa. Cada mensaje le llega a Luna con lo que la tienda reconoce en el,
# sacado por codigo de la fuente: los rubros por los alias, los temas por las palabras de la FAQ y de los alias, las
# cifras, las caracteristicas del lexico y las palabras de modelo poco comunes. No es la lista entera, que en la prueba
# F le saco atencion a los productos: es lo de este mensaje, para que en un mensaje largo no se pierda nada.
_ALIAS = json.load(open(os.path.join(F.D, "alias.json"), encoding="utf-8"))
_RUB_FRASES = sorted({(nrm(x), k) for k, xs in _ALIAS["rubros"].items() for x in xs + [k]}, key=lambda z: -len(z[0]))
_TEMA_FRASES = {(nrm(x), t) for t, v in _FAQ.items() for x in v.get("keywords") or []} | \
               {(nrm(x), t) for t, xs in _ALIAS["temas"].items() for x in xs}
_CUANTOS_MODELOS = collections.Counter(w for k in F.VISTA for w in set(nrm(k[2]).replace("-", " ").split()))
_MARCAS_TODAS = {nrm(k[1]) for k in F.VISTA}


def pista(mensaje):
    """Lo que la tienda reconoce en el mensaje, en el orden en que aparece."""
    s = nrm(mensaje)
    rub, tomado = [], []
    for f, k in _RUB_FRASES:
        for m in re.finditer(r"\b" + re.escape(f) + r"(?:s|es)?\b", s):
            if not any(a < m.end() and m.start() < b for a, b in tomado):
                tomado.append(m.span())
                rub.append((m.start(), k))
    temas = sorted({t for f, t in _TEMA_FRASES if f and re.search(r"\b" + re.escape(f) + r"\b", s)}
                   & {x.replace("tema:", "") for x in I.TEMAS})
    cifras = [o["texto"] for o in K.N.leer(mensaje, None) if o["tipo"] != "cantidad"]
    ds = [d for d in K.escanear(mensaje, None) if d["tipo"] not in ("numero", "marca", "modelo")]
    # De las que se pisan, "para la play 5" y "play 5", queda la que toma mas texto.
    ds = [d for d in ds if not any(e is not d and e["pos"] <= d["pos"] and d["pos"] + len(d["texto"]) <= e["pos"] + len(
        e["texto"]) and len(e["texto"]) > len(d["texto"]) for e in ds)]
    caract = list(dict.fromkeys(("no: " if d["modo"] == "no" else "") + d["texto"] for d in sorted(ds, key=lambda d: d["pos"])))
    leidas = {w for d in ds for w in d["texto"].split()}
    marcas = list(dict.fromkeys(m for m in s.split() if m in _MARCAS_TODAS))
    nombres = list(dict.fromkeys(w for w in s.replace("-", " ").split()
                                 if w in VOCABULARIO_MODELOS and _CUANTOS_MODELOS[w] <= 3 and len(w) > 2
                                 and not w.isdigit() and w not in leidas))
    partes = [("productos de la tienda que nombra", list(dict.fromkeys(k for _, k in sorted(rub)))),
              ("marcas", marcas), ("palabras de nombres de productos", nombres), ("caracteristicas", caract),
              ("cifras", cifras), ("temas", temas)]
    return "\n".join(f"- {n}: {', '.join(v)}" for n, v in partes if v) or "- nada"


# EL VALIDADOR DE LA CUENTA, clase I1 de la FICHA 116, 30-nov. El codigo lee las cantidades del mensaje y controla que
# la ficha de Luna cierre; si no cierra, le devuelve el error concreto una vez. Tres controles aritmeticos:
#   1. por producto, la ficha trae por lo menos la mayor cantidad nombrada y como mucho la suma de todas: "dos mouse",
#      "un mouse a Cordoba" y "un mouse a Concordia" son entre 2 y 4 mouse;
#   2. el total dicho: "son 7 articulos" son 7 unidades; "los otros dos" deja 2 en el ultimo destino nombrado;
#   3. el resto: si el mensaje dice "el resto", "lo demas" o "los otros" y la ficha tiene destinos, ninguna unidad queda
#      sin destino.
# Los numerales y las palabras del resto son clases cerradas del castellano, no de una tienda ni de un caso.
_NUMERALES = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
              "ocho": 8, "nueve": 9, "diez": 10, "un par de": 2}
_NUM = r"(\d{1,3}|un par de|" + "|".join(k for k in _NUMERALES if k != "un par de") + r")"
_ARTICULOS = r"(?:articulos?|productos?|cosas?|unidades?|items?)"
_RESTO = re.compile(r"\b(el resto|lo demas|los otros|las otras|lo otro)\b")
_TIENE = re.compile(r"\b(tengo|tiene|tenemos|ya tengo|mi|mis|nuestra|nuestro)\b")


def _n(x):
    return int(x) if x.isdigit() else _NUMERALES[x]


# Lo que el cliente ya tiene, 30-nov, por las falsas alarmas de la validacion, clases cerradas del castellano:
# - el alcance de "tengo": "tengo un monitor samsung de 32 y una notebook con usb c" llega hasta el proximo verbo de
#   pedir o preguntar, no seis palabras;
# - el posesivo despues: "un gabinete chico mini itx, el mio es un nr200".
_PIDE = re.compile(r"\b(quiero|queria|quisiera|necesito|necesitaria|busco|buscaba|buscando|me interesa|dame|pasame|"
                   r"mandame|cotizame|agregame|agreguenme|sumame|llevo|compro|comprar|precio|cuanto|cuesta|tienen|hay|"
                   r"aparte|ademas|tambien)\b")
_MIO = re.compile(r"\b(mio|mia|mios|mias)\b")
_MARCAS_FRASES = sorted({nrm(k[1]) for k in F.VISTA if " " in nrm(k[1])}, key=len, reverse=True)
# "y otra para adentro", "y otro igual": una unidad mas del ultimo producto nombrado.
_OTRO = re.compile(r"\by\s+(otro|otra)\b")


def _ya_lo_tiene(s, i, fin):
    antes = s[:i]
    t = [m.end() for m in _TIENE.finditer(antes)]
    p = [m.end() for m in _PIDE.finditer(antes)]
    if t and (not p or t[-1] > p[-1]):
        return True
    return bool(_MIO.search(" ".join(s[fin:].split()[:5])))


def cantidades(mensaje):
    """[(posicion, cantidad, rubro)] de "dos auriculares", "un par de auriculares", "20 webcams"."""
    s, out = nrm(mensaje), []
    # Una palabra de producto adentro de una marca de la tienda, "un cooler master nr200", no es el producto.
    marcas = [m.span() for f in _MARCAS_FRASES for m in re.finditer(r"\b" + re.escape(f) + r"\b", s)]
    for f, k in _RUB_FRASES:
        # El numeral pegado al producto: "16 de ram" y "8 gb" son datos del producto, no cantidades.
        for m in re.finditer(r"\b" + _NUM + r"\s+" + re.escape(f) + r"(?:s|es)?\b", s):
            ini = m.start() + len(m.group(1)) + 1
            if any(a <= ini < b for a, b in marcas):
                continue
            # Lo que el cliente dice que ya tiene, "tengo una pc con una mother", no es una cantidad pedida.
            if _ya_lo_tiene(s, m.start(), m.end()):
                continue
            if not any(p == m.start() for p, _, _ in out):
                out.append((m.start(), _n(m.group(1)), k))
    for m in _OTRO.finditer(s):
        prev = [x for x in out if x[0] < m.start()]
        if prev:
            out.append((m.start(), 1, max(prev)[2]))
    return sorted(out)


_HABLA_DE_DESTINO = re.compile(r"\b(envio|enviar|envian|mandar|manda|mandame|va|van|a|para|destino|llega)\b")


def validar(mensaje, lu, prev=None, antes=""):
    """Los errores de cuenta de la ficha de Luna contra el mensaje, en palabras para devolverselos. prev: la ficha del
    turno anterior; sin ella es el primer mensaje de la charla. antes: lo que el cliente escribio en los turnos
    anteriores, para el resto que dijo antes. Se devuelve aunque Luna haya marcado duda: la devolucion le dice que si no
    se puede saber, deje la duda."""
    s, errores = nrm(mensaje), []
    vivas = [y for y in lu["lineas"] if y["e"] != "descartado" and y["r"] != "fuera"]
    total = collections.Counter()
    for y in vivas:
        total[y["r"].replace("rubro:", "").replace("_", " ")] += max(1, y["n"] or 1)
    nombradas = collections.defaultdict(list)
    # Por producto, solo en el primer mensaje: los siguientes hablan de cambios, "el teclado era una memoria".
    for _, n, k in cantidades(mensaje) if prev is None else []:
        nombradas[k].append(n)
    for k, ns in nombradas.items():
        if not max(ns) <= total[k] <= sum(ns):
            errores.append(f"el mensaje nombra {k} con estas cantidades: {', '.join(map(str, ns))}; la ficha tiene "
                           f"{total[k]}")
    m = re.search(r"\bson\s+" + _NUM + r"\s+" + _ARTICULOS, s)
    if m and sum(total.values()) != _n(m.group(1)):
        errores.append(f"el cliente dice que son {_n(m.group(1))} articulos y la ficha suma {sum(total.values())}")
    destinos = [y["d"] for y in vivas if y["d"]]
    if destinos:
        ultimo = max(destinos, key=lambda d: s.rfind(nrm(d).split()[0]) if nrm(d) else -1)
        m = re.search(r"\b(?:los|las) otr[oa]s\s+" + _NUM + r"\b", s)
        if m and s.rfind(nrm(ultimo).split()[0]) > m.start():
            en = sum(max(1, y["n"] or 1) for y in vivas if nrm(y["d"]) == nrm(ultimo))
            if en != _n(m.group(1)):
                errores.append(f"el cliente dice que los otros {_n(m.group(1))} van a {ultimo} y la ficha manda {en}")
        if _RESTO.search(s) or _RESTO.search(nrm(antes)):
            sin = [y["r"].replace("rubro:", "") for y in vivas if not y["d"]]
            if sin:
                errores.append(f"el cliente manda el resto a un destino y quedan sin destino: {', '.join(sin)}")
    # 4. Lo que ya estaba: un destino de la ficha anterior no se pierde si el mensaje no habla de destinos.
    if prev is not None and not _HABLA_DE_DESTINO.search(s):
        antes = {y.get("id"): y["d"] for y in prev["lineas"] if y["d"]}
        perdidos = [y["r"].replace("rubro:", "") + " a " + antes[y.get("id")] for y in vivas
                    if y.get("id") in antes and not y["d"]]
        if perdidos:
            errores.append(f"el mensaje no habla de destinos y la ficha perdio: {', '.join(perdidos)}")
    return errores


_PISTA_REGLA = ("\n- Con el mensaje nuevo llega LO QUE LA TIENDA RECONOCE EN EL MENSAJE, que encontro un programa: puede "
                "sobrar o faltar algo, y decidis vos. Antes de cerrar la ficha, revisa que cada cosa de esa lista quede "
                "donde corresponde, en un producto, una condicion, un tema o el pedido, o que no corresponda.")
assert "\n\nLISTA:" in SISTEMA_E
SISTEMA_G = SISTEMA_E.replace("\n\nLISTA:", _PISTA_REGLA + "\n\nLISTA:")


def grabado_de(prueba, n):
    return os.path.join(AQUI, f"medir_{prueba}{'V' if VAL else ''}{n}.jsonl")


def grabado(prueba, n):
    f = grabado_de(prueba, n)
    return {r["clave"]: r for r in map(json.loads, open(f, encoding="utf-8"))} if os.path.exists(f) else {}


def correr(prueba, n):
    if prueba == "A":
        esquema, sistema = I.ESQUEMA, I.SISTEMA
    else:
        esquema, sistema = ESQUEMA_B, {"D": SISTEMA_D, "E": SISTEMA_E, "F": SISTEMA_F, "G": SISTEMA_G, "H": SISTEMA_E}.get(prueba, SISTEMA_B)
    M, hay = muestra(), grabado(prueba, n)
    gasto = [sum(r["dolares"] for r in hay.values())]

    def charla(cid):
        ficha = None
        for i, t in enumerate(M[cid]):
            clave = f"{cid}|{i}"
            if clave in hay:
                ficha = {k: hay[clave][k] for k in ("productos", "pedido")}
                continue
            if gasto[0] > TOPE:
                raise SystemExit(f"{prueba}: tope de {TOPE} dolares")
            u = usuario(prueba, M[cid], i, ficha)
            sal, uso = pedir(esquema, sistema, u)
            revision = []
            if prueba == "H":
                # El validador de la cuenta, clase I1: si la ficha no cierra, se le devuelve a Luna el error una vez.
                antes = " ".join(x["mensaje"] for x in M[cid][:i])
                revision = validar(t["mensaje"], normal(sal, prueba), normal(ficha, prueba) if ficha else None, antes)
                if revision:
                    sal2, uso2 = pedir(esquema, sistema, u + "\n\nLA FICHA QUE DEVOLVISTE:\n" + json.dumps(
                        {k: sal.get(k) for k in ("productos", "pedido", "turno")}, ensure_ascii=False)
                        + "\n\nUN PROGRAMA QUE CUENTA ENCONTRO ESTO:\n" + "\n".join(f"- {e}" for e in revision)
                        + "\nRevisa la ficha contra el mensaje y devolvela corregida. Si estaba bien, devolvela igual. "
                          "Si no se puede saber, ponelo en duda.")
                    # La devolucion corrige solo lo que el control senalo, los productos y la duda: el pago, el nombre
                    # y el presupuesto quedan los de la primera respuesta. En la primera corrida sin esto, Luna rehizo
                    # la ficha al corregir K21 y perdio el pago 70/30 por cuatro turnos.
                    turno2 = dict(sal.get("turno") or {}, duda=(sal2.get("turno") or {}).get("duda", ""))
                    sal = dict(sal, productos=sal2.get("productos", sal.get("productos")), turno=turno2)
                    uso = {k: uso[k] + uso2[k] if k != "seg" else round(uso[k] + uso2[k], 2) for k in uso}
            r = {"clave": clave, "mensaje": t["mensaje"], **sal, **uso, "revision": revision,
                 "citas_falsas": I.citas_falsas(t["mensaje"], (sal.get("turno") or {}).get("citas") or [])}
            with _lock:
                gasto[0] += uso["dolares"]
                open(grabado_de(prueba, n), "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
            ficha = {k: sal.get(k) for k in ("productos", "pedido")}
    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(charla, sorted(M)))
    print(f"{prueba}{n}: {gasto[0] * 100:.2f} centavos")


def pedir(esquema, sistema, usuario_):
    """`interpretar.pedir` con Luna y el esquema de la prueba."""
    viejo = I.ESQUEMA
    try:
        I.ESQUEMA = esquema
        return I.pedir("luna", sistema, usuario_)
    finally:
        I.ESQUEMA = viejo


# ---------------------------------------------------------------- lo que devolvio Luna, en la forma del oro

PCT = re.compile(r"(\d{1,3})\s*(?:%|por ciento|porciento)")


def partes_de_texto(t):
    """El pago escrito como texto, prueba A: [[medio, porcentaje]] leidos en orden."""
    # Sin pasar por `nrm`, que borra el signo de porcentaje y la barra de "70/30".
    t = "".join(c for c in unicodedata.normalize("NFKD", (t or "").lower()) if not unicodedata.combining(c))
    if not t.strip():
        return []
    evs = [(m.start(), "pct", int(m.group(1))) for m in PCT.finditer(t)]
    for m in re.finditer(r"\b(\d{1,3})\s*/\s*(\d{1,3})\b", t):
        evs += [(m.start(), "pct", int(m.group(1))), (m.end(), "pct", int(m.group(2)))]
    for m in re.finditer(r"\bmitad\b", t):
        evs.append((m.start(), "pct", 50))
    for medio, rx in MEDIOS.items():
        for m in re.finditer(r"\b(?:" + rx + r")\b", t):
            evs.append((m.start(), "medio", medio))
    evs.sort()
    pcts = [e for e in evs if e[1] == "pct"]
    meds = [e for e in evs if e[1] == "medio"]
    if not pcts:
        return [[meds[0][2], 100]] if len(meds) == 1 else [[x[2], 0] for x in meds]
    out = []
    for j, p in enumerate(pcts):
        fin = pcts[j + 1][0] if j + 1 < len(pcts) else 10 ** 9
        sig = [m for m in meds if p[0] < m[0] < fin]
        out.append([sig[0][2] if sig else "", p[2]])
    return out


def partes_a(pedido):
    p1, p2 = partes_de_texto(pedido.get("pago")), partes_de_texto(pedido.get("reparto_pago"))
    if len(p1) >= len(p2):
        return p1
    medio = {pc: m for m, pc in p1}
    return [[medio.get(pc, m), pc] for m, pc in p2]


def normal(r, prueba):
    """{lineas, pago, temas, duda, nombre} de la salida grabada."""
    t, pd = r.get("turno") or {}, r.get("pedido") or {}
    lineas = []
    for p in r.get("productos") or []:
        o = p.get("orden", "") if prueba != "A" else (t.get("orden") or "" if p["id"] in (t.get("sobre") or []) else "")
        lineas.append(dict(r=p["rubro"], n=p["cantidad"], d=p["destino"] or pd.get("destino") or "", e=p["estado"],
                           nom=(p["nombrado"] + " " + p["producto"]).strip(), nombrado=p["nombrado"], id=p["id"],
                           dice=" ".join(c.split(":", 1)[-1].replace("_", " ") for c in p["conceptos"]) + " "
                           + " ".join(p["condiciones"]), o=o,
                           conc=[c for c in p["conceptos"] if c in K.CONC], conds=list(p["condiciones"])))
    pago = partes_a(pd) if prueba == "A" else [[x["medio"], x["porcentaje"]] for x in pd.get("pago") or []]
    return dict(lineas=lineas, pago=pago, temas=sorted(set(t.get("temas") or [])), duda=bool((t.get("duda") or "").strip()),
                nombre=(pd.get("nombre") or "").strip())


# ---------------------------------------------------------------- el dato 2 por el codigo que ya existe

ORDENES = {"orden:mas_barato": ("precio", "asc"), "orden:mas_caro": ("precio", "desc")}


def _rubro(r):
    r = r[0] if isinstance(r, list) else r
    return None if r == "fuera" else r.replace("rubro:", "").replace("_", " ")


def _tok(s):
    return set(nrm(s).replace("-", " ").split())


def por_nombre(texto, pool):
    """Los productos cuyo modelo nombra el texto: los codigos del modelo, sin las capacidades, estan todos en el texto;
    un modelo sin codigos, con todas sus palabras. Se quedan los de mas palabras."""
    tt, out = _tok(texto), []
    for k in pool:
        mt = _tok(k[2])
        cod = {w for w in mt if re.search(r"\d", w) and not re.fullmatch(r"\d+(gb|tb)", w)}
        if (cod and cod <= tt) or (not cod and mt <= tt):
            out.append((len(mt & tt), k))
    tope = max((s for s, _ in out), default=0)
    return [k for s, k in out if s == tope]


# Las palabras de los modelos de la tienda, sin las marcas: sale de la fuente, no de una lista escrita.
_MARCAS_PAL = {w for k in F.VISTA for w in nrm(k[1]).split()}
VOCABULARIO_MODELOS = {w for k in F.VISTA for w in nrm(k[2]).replace("-", " ").split()} - _MARCAS_PAL


def por_modelo(nombrado, pool):
    """D4 de la FICHA 116, 30-nov: (palabras de modelo del nombrado, productos que las traen todas en su modelo). Un
    nombre que calza a medias, "Kumara Pro" cuando la tienda trae el Kumara K552, no deja ningun producto: no se ofrece
    otro en su lugar. Sin palabras de modelo, "Logitech", el nombrado no restringe por aca y lo lee la marca."""
    w = [x for x in nrm(nombrado).replace("-", " ").split() if x in VOCABULARIO_MODELOS]
    return w, [k for k in pool if set(w) <= set(nrm(k[2]).replace("-", " ").split())] if w else []


TIPO_CONCEPTO = {"color": "color", "atributo": "atributo", "plataforma": "atributo", "origen": "atributo",
                 "preferencia": "pref"}


def de_concepto(cid):
    """Un concepto de la lista cerrada, atado por su condicion de `conceptos.json`, sin volver a leer su nombre."""
    c = K.CONC[cid]
    if c["tipo"] == "orden":
        campo, _, sentido = c["cond"][0]
        return {"tipo": "orden", "orden": (campo, sentido), "modo": "", "texto": cid, "pos": 0}
    return {"tipo": TIPO_CONCEPTO[c["tipo"]], "cond": [tuple(x) for x in c["cond"]], "modo": "", "texto": nrm(c["nombre"]),
            "pos": 0}


def leer(linea):
    """(atadas, sin leer) de una linea con el contrato de la FICHA 117: el nombrado, los conceptos por su condicion, y
    cada condicion leida sola. Una condicion de la que ninguna regla lee nada queda sin leer, entera."""
    rv, nom = _rubro(linea["r"]), linea.get("nom", "")
    marcadas = set(nrm(nom).split())
    at = K.escanear(nom, rv, marcadas) if nom else []
    at += [de_concepto(c) for c in linea.get("conc") or []]
    sin = []
    for frase in linea.get("conds") or []:
        ds = K.escanear(frase, rv, marcadas)
        if not ds:
            sin.append(frase)
        at += ds
    at = [d for d in at if d["modo"] != "anulado"]
    if linea.get("o") in ORDENES and not any(d["tipo"] == "orden" for d in at):
        at.append({"tipo": "orden", "orden": ORDENES[linea["o"]], "modo": "", "texto": linea["o"], "pos": 0})
    if linea.get("orden_msg") and not any(d["tipo"] == "orden" for d in at):
        at.append(linea["orden_msg"])
    return at, sin


def orden_del_mensaje(mensaje, lu, sobre):
    """El orden que dice el mensaje y la ficha no anoto, 30-nov: el codigo lee el mensaje con el mismo lexico, como
    control del otro lado. "Cual es el mas barato de esos teclados?" es una pregunta, y Luna no lo pone como orden de la
    linea. Va a las lineas a las que se refiere el turno, `sobre`, que no traen orden; si el mensaje dice dos ordenes
    distintos, no se sabe cual es de cual y no se pone ninguno."""
    ords = {d["orden"]: d for d in K.escanear(mensaje, None) if d["tipo"] == "orden"}
    if len(ords) != 1:
        return lu
    d = next(iter(ords.values()))
    return dict(lu, lineas=[dict(y, orden_msg=d) if y.get("id") in sobre and not y["o"] else y for y in lu["lineas"]])


def codigo(linea, con_sin_leer=True):
    """("ofrece", producto) | ("no_hay", None) | ("duda", candidatos) | ("sin_leer", lo no leido).
    Sin leer, FICHA 117: lo que cumple todo lo leido existe, pero el cliente dijo algo que ninguna regla lee, o que la
    tienda no trae como campo en ese rubro. No se ofrece como si cumpliera: se repregunta o se dice que no se puede
    confirmar. La preferencia sin dato no cuenta: filtra solo si deja algo, y no se pregunta. Nada cumple sigue siendo
    no hay, porque ya lo leido no lo tiene ningun producto."""
    rv = _rubro(linea["r"])
    if rv is None:
        return "no_hay", None
    pool = [k for k in F.VISTA if k[0] == rv]
    if not pool:
        return "no_hay", None
    at, sin_leer = leer(linea)
    cands = por_nombre(linea.get("nom", ""), pool) if linea.get("nom") else []
    if linea.get("nom") and not cands and EX.existe(linea["nom"])[0] == "no_hay":
        return "no_hay", None
    if not cands:
        w, cands = por_modelo(linea.get("nombrado", linea.get("nom", "")), pool)
        if w and not cands:
            return "no_hay", None
    v, q, _ = K.resolver(at, cands or pool)
    if v != "ofrece":
        # Nada cumple todo, 30-nov: no hay, y lo mas cercano dicho con lo que no cumple, nunca como si cumpliera.
        # `condicion.resolver` ya lo ordena por cuantas condiciones falla; el banco lo tiraba y contaba solo no hay.
        if not q:
            return "no_hay", None
        duras = [d for d in at if d["tipo"] not in ("orden", "pref", "modelo")]
        return "cercano", (q[0], [d["texto"] for d in duras if K._con_dato(d, pool) and (
            K._cumple1(F.VISTA[q[0]], d, pool) if d["modo"] == "no" else not K._cumple1(F.VISTA[q[0]], d, pool))])
    sin_campo = [d["texto"] for d in at if d["tipo"] != "pref" and not K._con_dato(d, pool)]
    if con_sin_leer and (sin_leer or sin_campo):
        return "sin_leer", sin_leer + sin_campo
    # Varios modelos que calzan con el nombrado son duda, salvo que el cliente diera un orden que elige uno: "la Fury
    # Beast mas barata" no se pregunta.
    if len(cands) > 1 and len({k[2] for k in q}) > 1 and not any(d["tipo"] == "orden" for d in at):
        return "duda", q
    return "ofrece", q[0]


def sirven(a, rv):
    ks = [k for k in F.VISTA if k[0] == rv]
    v = F.VISTA
    for c, x in a.items():
        if c == "modelo_eq":
            ks = [k for k in ks if k[2] == x]
        elif c == "modelo":
            ks = [k for k in ks if any(s in k[2] for s in x)]
        elif c == "marca":
            ks = [k for k in ks if k[1] in x]
        elif c == "marca_no":
            ks = [k for k in ks if k[1] not in x]
        elif c == "con":
            ks = [k for k in ks if set(v[k]["conecta_por"] or []) & set(x)]
        elif c == "con_no":
            ks = [k for k in ks if not set(v[k]["conecta_por"] or []) & set(x)]
        elif c == "color":
            ks = [k for k in ks if x in (v[k]["color"] or [])]
        elif c == "mic":
            ks = [k for k in ks if nrm(v[k]["microfono"] or "").startswith("si")]
        elif c == "plat":
            ks = [k for k in ks if x in (v[k]["plataformas"] or [])]
        elif c == "max":
            ks = [k for k in ks if (v[k]["precio"] or 0) <= x]
        elif c in ("cap", "pulg", "hz"):
            campo = {"cap": "capacidad_gb", "pulg": "pulgadas", "hz": "hz"}[c]
            ks = [k for k in ks if v[k][campo] == x]
        elif c == "extra":
            ks = [k for k in ks if x in nrm(v[k]["extra"])]
    if a.get("orden") and ks:
        p = [v[k]["precio"] for k in ks]
        ks = [k for k in ks if v[k]["precio"] == (min(p) if a["orden"] == "barato" else max(p))]
    return set(ks)


def acierta(a, res, rv, duda_turno=False, sl=False):
    """sl: el oro acepta sin leer en esa linea, `oro.PARTES`."""
    if res[0] == "sin_leer":
        return sl
    if res[0] == "dos":
        # Las dos lecturas mostradas al cliente, 30-nov: vale si una de las dos sirve, y cuenta como pregunta.
        return any(acierta(a, r, rv, duda_turno, sl) for r in res[1])
    if isinstance(a, list):
        return any(acierta(x, res, rv, duda_turno) for x in a)
    if res[0] == "cercano":
        # No hay, con lo mas cercano y lo que no cumple: acierta si la tienda no lo tiene, o si lo cercano igual sirve.
        return a in ("no_hay", "cualquiera") or isinstance(a, dict) and res[1][0] in sirven(a, rv)
    tipo, x = res
    if a == "cualquiera":
        return tipo == "ofrece"
    if a == "no_hay":
        return tipo == "no_hay"
    if a == "duda":
        return tipo == "duda" or duda_turno
    return tipo == "ofrece" and x in sirven(a, rv)


# ---------------------------------------------------------------- el corrector

def _set(x):
    return x if isinstance(x, list) else [x]


def _lugar(d):
    return nrm(d or "")


def _mismo_lugar(gd, ld):
    for g in _set(gd):
        if g == "?":
            return True
        a, b = _lugar(g), _lugar(ld)
        if a == b or (a and b and (a in b or b in a) and len(b.split()) <= 3):
            return True
    return False


def unidades(lineas, oro):
    out = []
    for j, x in enumerate(lineas):
        if not oro and x["e"] == "descartado":
            continue
        n = max(_set(x["n"])) if oro else x["n"]
        for _ in range(max(1, n)):
            out.append((j, x))
    return out


def emparejar(oro, luna, con_destino):
    """(faltan, sobran, pares) entre las unidades del oro y las de Luna. La cantidad del oro que acepta varias, [1, 2],
    exige la menor y acepta hasta la mayor."""
    g = []
    for j, x in enumerate(oro):
        ns = _set(x["n"])
        g += [(j, x, False) for _ in range(max(1, min(ns)))] + [(j, x, True) for _ in range(max(ns) - max(1, min(ns)))]
    lu = unidades(luna, False)
    usados, pares, faltan = set(), [], []

    def calza(x, y):
        return y["r"] in _set(x["r"]) and (not con_destino or _mismo_lugar(x["d"], y["d"]))

    for j, x, extra in sorted(g, key=lambda t: (t[1]["opc"] or t[2], t[1]["d"] == "?")):
        k = next((k for k, (_, y) in enumerate(lu) if k not in usados and calza(x, y)), None)
        if k is None:
            if not (x["opc"] or extra):
                faltan.append(x)
            continue
        usados.add(k)
        pares.append((j, lu[k][0]))
    sobran = [y for k, (_, y) in enumerate(lu) if k not in usados]
    return faltan, sobran, pares


CASILLEROS = ["rubro", "destino", "estado", "pago", "temas", "duda", "nombre", "dato2"]


def corregir(oro, lu):
    """{casillero: (cuenta, bien, detalle)} de un turno."""
    out = {}
    faltan, sobran, pares = emparejar(oro["lineas"], lu["lineas"], False)
    if oro["lineas"] or lu["lineas"]:
        out["rubro"] = (True, not faltan and not sobran,
                        f"falta {[x['r'] for x in faltan]} sobra {[y['r'] for y in sobran]}")
    fd, sd, pd = emparejar(oro["lineas"], lu["lineas"], True)
    if any(x["d"] not in ("", ["", "?"]) for x in oro["lineas"]) or any(y["d"] for y in lu["lineas"]):
        out["destino"] = (True, not fd and not sd,
                          f"falta {[(x['r'], x['d']) for x in fd]} sobra {[(y['r'], y['d']) for y in sd]}")
    if pares:
        mal = [(oro["lineas"][j]["r"], lu["lineas"][k]["e"]) for j, k in pares
               if lu["lineas"][k]["e"] not in oro["lineas"][j]["e"]]
        out["estado"] = (True, not mal, f"otro valor {mal}")
    if oro["pago"] != [[]] or lu["pago"]:
        canon = sorted(map(tuple, lu["pago"]))
        ok = any(sorted(map(tuple, op)) == canon for op in oro["pago"])
        out["pago"] = (True, ok, f"luna {lu['pago']} oro {oro['pago']}")
    if oro["temas"] or lu["temas"]:
        falta = set(oro["temas"]) - set(lu["temas"])
        sobra = set(lu["temas"]) - set(oro["temas"]) - set(oro["temas_ok"])
        out["temas"] = (True, not falta and not sobra, f"falta {sorted(falta)} sobra {sorted(sobra)}")
    if oro["duda"] or lu["duda"]:
        out["duda"] = (True, oro["duda"] == lu["duda"], f"luna {lu['duda']} oro {oro['duda']}")
    if oro["nombre"] or lu["nombre"]:
        out["nombre"] = (True, nrm(oro["nombre"]) == nrm(lu["nombre"]), f"luna {lu['nombre']!r} oro {oro['nombre']!r}")
    # El dato 2 empareja por rubro y destino, y lo que el destino no empareja, por rubro solo: un destino mal escrito
    # ya cuenta en el casillero destino, no se cuenta dos veces.
    d2 = dato2_turno(oro, lu, pd + [p for p in pares if p[0] not in {j for j, _ in pd}])
    if d2:
        out["dato2"] = (True, all(ok for ok, _ in d2), "; ".join(m for ok, m in d2 if not ok))
    return out


def dato2_turno(oro, lu, pares):
    """[(bien, motivo)] por cada linea del oro con productos que sirven."""
    return [(ok, m) for ok, m, _ in union(oro, lu, pares)]


def _igual(r1, r2):
    def clave(r):
        return (r[0], r[1] if r[0] == "ofrece" else r[1][0] if r[0] == "cercano" else None)
    return clave(r1) == clave(r2)


def con_lecturas(y, lu, prev):
    """Lo que el codigo hace con una linea de Luna, con la lectura que hereda, 30-nov. Un producto que aparece en este
    turno sin condiciones propias, "y teclados?", se lee tambien con las condiciones de los productos que ya estaban:
    "lo que el cliente dijo antes y no cambio sigue valiendo" puede ser o no para el producto nuevo. No se decide entre
    las dos: si el catalogo da lo mismo con las dos, se contesta; si da productos distintos, se muestran los dos y el
    cliente elige. La lectura que hereda algo que el rubro no trae no se usa: no es una lectura de ese producto."""
    res = codigo(y)
    # prev: la ficha de antes del turno en que aparecio el producto. Lo dicho en el mismo mensaje, "un mouse negro y un
    # teclado", no se hereda.
    if prev is None or y["conc"] or y["conds"]:
        return res
    viejas = [p for p in prev["lineas"] if p["r"] != y["r"] and (p["conc"] or p["conds"])]
    if not viejas:
        return res
    otra = codigo(dict(y, conc=sorted({c for p in viejas for c in p["conc"]}),
                       conds=list(dict.fromkeys(c for p in viejas for c in p["conds"]))))
    if otra[0] in ("sin_leer", "no_hay") or _igual(res, otra):
        return res
    return "dos", [res, otra]


def union(oro, lu, pares, prev=None):
    """[(bien, motivo, (clase, lo sin leer que el oro no tiene, resultado))] por linea del oro con productos que sirven.
    Lo sin leer que el oro no tiene en sus condiciones es de la interpretacion: Luna puso como condicion algo que no es
    del producto o lo partio de otra forma. Lo que el oro tambien tiene es del dato 2. prev: la ficha de Luna del turno
    anterior, para la lectura que hereda, `con_lecturas`."""
    out, de = [], collections.defaultdict(list)
    for j, k in pares:
        if k not in de[j]:
            de[j].append(k)
    for j, x in enumerate(oro["lineas"]):
        if x["a"] is None or x["opc"]:
            continue
        rv = _rubro(x["r"])
        if not de[j]:
            out.append((False, f"{x['r']} sin linea de Luna", ("sin linea", [], ("no_hay", None))))
            continue
        y = lu["lineas"][de[j][0]]
        res = con_lecturas(y, lu, prev(y) if prev else None)
        ok = acierta(x["a"], res, rv, lu["duda"], x.get("sl", False))
        c = clase(dict(y, a=x["a"], sl=x.get("sl", False)), res, lu["duda"])
        if c != "acierta":
            # A que proceso va: si el codigo hace lo mismo con la linea del oro, es del dato 2 y ya esta en la prueba
            # 0; si con el oro hace otra cosa, acierta o falla de otra forma, es de lo que le llego, la interpretacion.
            c = (c, "dato 2" if clase(x, codigo(x), oro["duda"]) == c else "interpretacion")

        def del_oro(t):
            return any(nrm(t) in nrm(o) or nrm(o) in nrm(t) for o in x.get("conds", []))
        de_luna = [t for t in res[1] if t in y["conds"] and not del_oro(t)] if res[0] == "sin_leer" else []
        out.append((ok, f"{x['r']} {x['nom'] or x['dice'][:30]!r}: codigo {res[0]} "
                        f"{res[1] if res[0] in ('ofrece', 'sin_leer') else ''} con nom={y['nom']!r} conc={y['conc']} "
                        f"conds={y['conds']} o={y['o']!r}", (c, de_luna, res)))
    return out


def union_turno(g, clave, prueba):
    """`union` de un turno grabado, con la ficha de Luna del turno anterior de la misma charla."""
    o, lu = ORO[clave], normal(g[clave], prueba)
    lu = orden_del_mensaje(g[clave]["mensaje"], lu, set((g[clave].get("turno") or {}).get("sobre") or []))
    cid, i = clave.split("|")
    fichas = [normal(g[f"{cid}|{t}"], prueba) for t in range(int(i))]

    def antes_de(y):
        """La ficha de antes del turno en que aparecio la linea y, por su id."""
        t = len(fichas)
        while t > 0 and y.get("id") in {p.get("id") for p in fichas[t - 1]["lineas"]}:
            t -= 1
        return fichas[t - 1] if t > 0 else None
    _, _, pd = emparejar(o["lineas"], lu["lineas"], True)
    _, _, pr = emparejar(o["lineas"], lu["lineas"], False)
    return union(o, lu, pd + [p for p in pr if p[0] not in {j for j, _ in pd}], antes_de)


def canon(lu):
    """La ficha en una forma comparable entre dos corridas."""
    us = sorted((y["r"], _lugar(y["d"]), y["e"]) for _, y in unidades(lu["lineas"], False))
    return json.dumps([us, sorted(map(tuple, lu["pago"])), lu["temas"], lu["duda"], nrm(lu["nombre"])])


# ---------------------------------------------------------------- las tablas

def tabla(prueba, ver):
    corridas = [g for g in (grabado(prueba, 1), grabado(prueba, 2), grabado(prueba, 3)) if g]
    if not corridas:
        raise SystemExit(f"{prueba}: sin corridas grabadas")
    print(f"\nPrueba {prueba}, {len(corridas)} corridas, {len(ORO)} turnos del oro")
    for n, g in enumerate(corridas, 1):
        faltan = sorted(set(ORO) - set(g))
        cuenta, bien, errores = collections.Counter(), collections.Counter(), collections.defaultdict(list)
        enteras = 0
        for clave in sorted(ORO):
            if clave not in g:
                continue
            res = corregir(ORO[clave], normal(g[clave], prueba))
            enteras += all(ok for _, ok, _ in res.values())
            for c, (_, ok, det) in res.items():
                cuenta[c] += 1
                bien[c] += ok
                if not ok:
                    errores[c].append(f"{clave}: {det}")
        hechos = len(set(ORO) & set(g))
        print(f"\n  corrida {n}: ficha entera bien {enteras} de {hechos}" + (f", faltan {faltan}" if faltan else ""))
        for c in CASILLEROS:
            if cuenta[c]:
                pc = 100 * bien[c] / cuenta[c]
                print(f"    {c:8} {bien[c]:>3} de {cuenta[c]:>3}  {pc:5.1f}  {'pasa' if pc >= 95 else 'no pasa'}")
        if ver:
            for c in CASILLEROS:
                for e in errores[c]:
                    print(f"      {c}: {e}")
        # La union, FICHA 117, seccion 4: lo que hace el codigo con la linea de Luna, por clase, y lo sin leer que es de
        # la interpretacion porque el oro no lo tiene.
        cs, de_luna, turnos = collections.Counter(), [], []
        for clave in sorted(set(ORO) & set(g)):
            u = union_turno(g, clave, prueba)
            for _, _, (c, dl, _) in u:
                cs[c] += 1
                de_luna += [f"{clave}: {t}" for t in dl]
            if u:
                turnos.append((clave, all((c if isinstance(c, str) else c[0]) in SEGURAS for _, _, (c, _, _) in u),
                               any(pregunta(r) for _, _, (_, _, r) in u)))
        print(f"    union, {sum(cs.values())} lineas: acierta {cs['acierta']}")
        for c, n_ in sorted(((c, n_) for c, n_ in cs.items() if c != "acierta"), key=str):
            print(f"      {c if isinstance(c, str) else c[0] + ', de ' + c[1]}: {n_}")
        print(f"    condiciones de Luna que no son del producto, {len(de_luna)}: " + "; ".join(de_luna))
        seg = sum(s for _, s, _ in turnos)
        print(f"    dato 2 bien para el cliente, lo que acierta, repregunta o dice que no puede confirmar: {seg} de "
              f"{len(turnos)} turnos, {100 * seg / len(turnos):.1f}, {'pasa' if 100 * seg / len(turnos) >= 95 else 'no pasa'}"
              f"; turnos con pregunta {sum(p for _, _, p in turnos)}"
              + (f"; mal: {', '.join(c for c, s, _ in turnos if not s)}" if ver else ""))
        rs = list(g.values())
        print(f"    costo {sum(r['dolares'] for r in rs) * 100:.2f} centavos, mediana "
              f"{sorted(r['seg'] for r in rs)[len(rs) // 2]:.2f} s, citas falsas {sum(bool(r['citas_falsas']) for r in rs)}")
    for a_, b_ in [(a_, b_) for a_ in range(len(corridas)) for b_ in range(a_ + 1, len(corridas))]:
        comunes = sorted(set(corridas[a_]) & set(corridas[b_]) & set(ORO))
        igual = [c for c in comunes if canon(normal(corridas[a_][c], prueba)) == canon(normal(corridas[b_][c], prueba))]
        pc = 100 * len(igual) / len(comunes)
        print(f"\n  las corridas {a_ + 1} y {b_ + 1} coinciden en {len(igual)} de {len(comunes)} turnos, {pc:.1f}, "
              f"{'pasa' if pc >= 90 else 'no pasa'}")
        if ver:
            print("    distintas:", ", ".join(c for c in comunes if c not in igual))


CLASES = ["acierta", "sin leer, honesto", "sin leer de mas", "ofrece lo que no sirve", "no hay de mas", "otro"]


def clase(x, res, duda_turno):
    """Lo que hizo el codigo con una linea, FICHA 117, seccion 3. Ofrecer lo que no sirve es lo que no puede pasar; sin
    leer de mas es repreguntar algo que sin la regla de la 117 se contestaba bien."""
    rv, sl = _rubro(x["r"]), x.get("sl", False)
    if acierta(x["a"], res, rv, duda_turno, sl):
        return "acierta"
    if res[0] == "sin_leer":
        return "sin leer de mas" if acierta(x["a"], codigo(x, False), rv, duda_turno) else "sin leer, honesto"
    if res[0] == "dos":
        return "las dos lecturas no sirven"
    return {"ofrece": "ofrece lo que no sirve", "no_hay": "no hay de mas", "cercano": "no hay de mas"}.get(res[0], "otro")


# Lo que se cuenta como bien para el cliente, Martin, 30-nov: lo que acierta, y lo que repregunta o dice que no puede
# confirmar sin ofrecer lo que no sirve. Las preguntas se cuentan aparte, para que el bot no se vuelva pregunton.
SEGURAS = {"acierta", "sin leer, honesto", "sin leer de mas"}


def pregunta(res):
    return res[0] in ("sin_leer", "dos", "duda")


def lineas_oro():
    """{(grupo, linea): (turno, linea, clase, resultado)}. La misma linea repetida en varios turnos de una charla cuenta
    una vez: K21 repite seis en siete turnos."""
    out = {}
    for clave, oro in sorted(ORO.items()):
        for x in oro["lineas"]:
            if x["a"] is None or x["opc"]:
                continue
            res = codigo(x)
            out[(clave[0], repr([x["r"], x["nom"], x["dice"], x["o"], x["a"]]))] = (clave, x, clase(x, res, oro["duda"]),
                                                                                   res)
    return out


def tabla_oro(ver):
    """Prueba 0: el dato 2 con la ficha perfecta, en la forma del contrato de la FICHA 117."""
    us = lineas_oro()
    print(f"Prueba 0, el dato 2 con la ficha perfecta: {len(us)} lineas distintas")
    for g, nombre in (("CK", "charlas"), ("D", "largos"), ("P", "reales"), ("CKDP", "total")):
        cs = collections.Counter(c for (k, _), (_, _, c, _) in us.items() if k in g)
        print(f"  {nombre:8} " + ", ".join(f"{c} {cs[c]}" for c in CLASES if cs[c]))
    for clave, x, c, res in us.values() if ver else []:
        if c != "acierta":
            print(f"   {c}: {clave} {x['r']} nom={x['nom']!r} conc={x['conc']} conds={x['conds']} o={x['o']!r}: "
                  f"codigo {res[0]} {res[1] if res[0] in ('ofrece', 'sin_leer') else ''}, sirven {x['a']}")


if __name__ == "__main__":
    a = sys.argv[1:]
    faltan = set(ORO) - {f"{c}|{i}" for c, ts in muestra().items() for i in range(len(ts))}
    sobran = {f"{c}|{i}" for c, ts in muestra().items() for i in range(len(ts))} - set(ORO)
    assert not faltan and not sobran, (faltan, sobran)
    if "--oro" in a:
        tabla_oro("--ver" in a)
    elif "--correr" in a:
        correr(a[0], int(a[a.index("--correr") + 1]))
    else:
        tabla(a[0], "--ver" in a)

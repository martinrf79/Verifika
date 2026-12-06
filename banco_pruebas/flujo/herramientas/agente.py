"""LUNA CON HERRAMIENTAS: EL SISTEMA LE PASA LA INFORMACION, COMO EN UN CHAT (30-nov-2026). Prueba de Martin.

Luna recibe el mensaje del cliente y cuatro herramientas: buscar en el catalogo, consultar la FAQ, hacer cuentas y
responder. Busca, mira las filas, vuelve a buscar si no sirven, y termina con responder: el texto para el cliente y, por
cada cosa que pidio, el rubro, los ids que ofrece y un veredicto. Todo queda grabado: cada llamada, cada resultado, el
tiempo y los tokens.

El control, `--control`: la misma Luna sin herramientas de busqueda, con la informacion correcta puesta delante, armada
por codigo desde el oro: por cada linea, hasta tres productos que sirven y tres del mismo rubro que no; para lo que la
tienda no tiene, las cinco filas mas parecidas, que no sirven. Si Luna acierta con el control y falla con herramientas,
el problema es buscar; si falla con las dos, es razonar.

El corrector, por linea del oro con productos que sirven o no hay: empareja por rubro en orden, como `ficha/medir.py`, y
juzga con `medir.acierta`. Bien para el cliente es acertar, preguntar o decir que no se puede confirmar sin ofrecer lo
que no sirve. Aparte cuenta los ids citados que no salieron de ninguna herramienta.

    python3 banco_pruebas/flujo/herramientas/agente.py --correr 1          # una corrida con herramientas, grabada
    python3 banco_pruebas/flujo/herramientas/agente.py --correr C --control
    python3 banco_pruebas/flujo/herramientas/agente.py --tabla [--ver]     # sin gasto, sobre lo grabado
"""
import collections, json, os, re, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import probar_catalogo as P  # noqa: E402
import buscador as B  # noqa: E402
import otras as O  # noqa: E402

M, ORO = P.M, P.ORO
MENSAJES = P.MESSAGES
MODELO, PRECIO_E, PRECIO_S = "gpt-6-luna", 0.10, 0.50
VUELTAS = 12
TOPE = 0.40  # dolares por corrida
VOC = B.vocabulario()
RUBROS = VOC["rubros"]
VEREDICTOS = ["ofrece", "no_hay", "pregunta", "no_se_puede_confirmar"]

SISTEMA = f"""Sos el vendedor de una tienda de tecnologia de Argentina. Contestas por WhatsApp, en castellano rioplatense.

Lo unico que sabes de la tienda es lo que te devuelven las herramientas. No supongas ningun dato de un producto: si una
fila no lo dice, no lo sabes.

Como trabajar:
1. Lee el mensaje y anota cada cosa que pide: cada producto, cada pregunta, lo que vale para todo el pedido.
2. Fijate que partes dependen de otras: "de la misma marca que el mouse" depende del mouse; "si no hay, el otro" depende
   de si hay; un total o un pago partido dependen de todos los productos. Resolve primero lo que no depende de nada.
3. Por cada producto, busca en el catalogo. Lo que la tienda trae como columna va en filtros, literal; lo demas va en el
   texto. Para "el mas barato", "el mas caro" o "el de mas capacidad" usa orden: ordena todo el rubro.
4. Mira las filas. Si ninguna sirve, busca otra vez de otra forma. Si despues de buscar bien no hay, es no_hay.
5. Si lo que pide no es una columna de la tienda, como "que no haga ruido", no lo confirmes: no_se_puede_confirmar.
6. Si no se puede saber que quiere, pregunta.
7. Las preguntas de envio, pago, factura, garantia y demas van a la FAQ. Los montos los pone hacer_cuentas, nunca vos.
8. Termina siempre con responder.

Rubros de la tienda: {", ".join(RUBROS)}. Lo que no esta en esa lista no se vende: rubro "fuera".
"""

FILTROS_DESC = ("Filtros exactos sobre columnas, literales. Listas, vale si tiene alguno: "
                + "; ".join(f"{c}: {', '.join(v)}" for c, v in VOC["valores"].items() if c in B.LISTAS)
                + ". Texto, vale si es igual a alguno: "
                + "; ".join(f"{c}: {', '.join(v)}" for c, v in VOC["valores"].items() if c in B.TEXTOS)
                + f". Si o no, true o false: {', '.join(B.SI_NO)}. Numeros, un valor exacto o {{\"min\": x, \"max\": y}}: "
                + ", ".join(B.NUMEROS) + ". Cualquier campo con _no al final excluye, por ejemplo marca_no.")

HERRAMIENTAS = [
    {"type": "function", "function": {
        "name": "buscar_catalogo", "description": "Busca productos de la tienda. Devuelve filas con id y datos.",
        "parameters": {"type": "object", "properties": {
            "texto": {"type": "string", "description": "lo que busca, en palabras; vacio si alcanza con filtros"},
            "rubro": {"type": "string", "enum": RUBROS + [""]},
            "filtros": {"type": "object", "description": FILTROS_DESC},
            "orden": {"type": "object", "properties": {"campo": {"type": "string", "enum": B.NUMEROS},
                                                        "sentido": {"type": "string", "enum": ["asc", "desc"]}}},
            "cuantos": {"type": "integer"}}, "required": ["texto", "rubro"]}}},
    {"type": "function", "function": {
        "name": "consultar_faq", "description": "Los tres temas de la FAQ de la tienda mas parecidos, con su respuesta.",
        "parameters": {"type": "object", "properties": {"texto": {"type": "string"}}, "required": ["texto"]}}},
    {"type": "function", "function": {
        "name": "hacer_cuentas", "description": "Subtotales, envio por destino, total y reparto del pago, con precios de la tienda.",
        "parameters": {"type": "object", "properties": {
            "renglones": {"type": "array", "items": {"type": "object", "properties": {
                "id": {"type": "string"}, "cantidad": {"type": "integer"}, "destino": {"type": "string"}},
                "required": ["id", "cantidad"]}},
            "pago": {"type": "array", "items": {"type": "object", "properties": {
                "medio": {"type": "string"}, "porcentaje": {"type": "integer"}}}}}, "required": ["renglones"]}}},
    {"type": "function", "function": {
        "name": "responder", "description": "La respuesta final al cliente. Termina el turno.",
        "parameters": {"type": "object", "properties": {
            "texto": {"type": "string", "description": "lo que lee el cliente"},
            "lineas": {"type": "array", "description": "una por cada producto que pidio, en el orden del mensaje",
                       "items": {"type": "object", "properties": {
                           "pedido": {"type": "string", "description": "lo que pidio, en sus palabras"},
                           "rubro": {"type": "string", "enum": RUBROS + ["fuera"]},
                           "cantidad": {"type": "integer"},
                           "ids": {"type": "array", "items": {"type": "string"},
                                   "description": "los ids que ofreces, el mejor primero"},
                           "veredicto": {"type": "string", "enum": VEREDICTOS}},
                           "required": ["pedido", "rubro", "ids", "veredicto"]}},
            "temas": {"type": "array", "items": {"type": "string"}, "description": "temas de la FAQ que contestas"}},
            "required": ["texto", "lineas"]}}},
]


# ---------------------------------------------------------------- las defensas de la primera etapa, FICHA 122
#
# Orden de Martin, 1-dic: Luna busca como un agente, FICHA 121, y la primera etapa no tenia defensas contra lo que Luna
# inventa al buscar. Cuatro defensas, todas por codigo, sin leer las palabras del cliente salvo la cuarta, que solo compara:
#   D1, el esquema: columnas en lista cerrada por la API, y el valor validado contra el indice del rubro.
#   D2, los ids: la respuesta solo lleva ids que trajo alguna busqueda del turno.
#   D3, lo pedido: Luna anota la lista de lo que pidio el cliente; cada producto tiene su linea, cada linea que ofrece o
#       dice no hay tiene su busqueda, y cada pregunta su respuesta.
#   D4, la cita, la forma B: cada filtro llevaba el pedazo literal del mensaje. Se saco el 2-dic: en veinte turnos no
#       rechazo nada, sumaba tokens y no cazaba un filtro mal justificado. Las corridas DB quedan grabadas.
#   D5, el texto, 2-dic: el texto no trae montos ni modelos de la tienda que no salieron de una herramienta del turno.
# Un rechazo se le devuelve a Luna con el motivo y cuenta como vuelta. Tres vueltas de busqueda como maximo; la cuarta
# llamada es responder, forzada.

def _indice():
    """Por rubro, cuantos productos y que columnas trae, con los valores que existen: lo que Luna ve de la tienda."""
    idx = {}
    for k in B.CLAVES:
        r = idx.setdefault(k[0], {"n": 0, "c": {}})
        r["n"] += 1
        v = B.FUENTE[k]
        for c in B.LISTAS + B.TEXTOS:
            # Un dato por color entra con el valor de cada color con stock, no solo con uno.
            for y in (list(v[c + "_por_color"].values()) if v.get(c + "_por_color") else
                      v.get(c) if isinstance(v.get(c), list) else [v.get(c)]):
                if y not in (None, ""):
                    r["c"].setdefault(c, set()).add(str(y))
        for c in B.SI_NO:
            if v.get(c) not in (None, ""):
                r["c"].setdefault(c, set()).add("si" if B.n(v[c]).startswith("si") else "no")
        for c in B.NUMEROS:
            for y in (list(v[c + "_por_color"].values()) if v.get(c + "_por_color") else [v.get(c)]):
                if y is not None:
                    r["c"].setdefault(c, set()).add(float(y))
    return idx


INDICE = _indice()
# Una busqueda en toda la tienda valida contra lo que tiene cualquier rubro: la union de los valores, no los del ultimo
# rubro que trae la columna. Sin la union, "origen estados unidos" se rechazaba porque el ultimo rubro no lo tenia.
TODA = {}
for _r in INDICE.values():
    for _c, _s in _r["c"].items():
        TODA.setdefault(_c, set()).update(_s)
COLUMNAS = B.LISTAS + B.SI_NO + B.TEXTOS + B.NUMEROS
# Un texto se lista con sus valores si son pocos y cortos; si no, el indice dice que se filtra por palabras que contiene.
LISTAR_HASTA, LARGO_HASTA = 15, 40


def _listable(s, total=None):
    """Un texto se lista si sus valores son pocos, cortos y agrupan productos: las dimensiones, una por modelo, no."""
    return len(s) <= LISTAR_HASTA and all(len(y) <= LARGO_HASTA for y in s) \
        and (total is None or len(s) <= max(2, total // 2))


def _num(x):
    return f"{x:.0f}" if x == int(x) else f"{x:g}"


def indice_texto():
    out = []
    for rb, r in sorted(INDICE.items()):
        ps, libres = [], []
        for c, s in r["c"].items():
            if c in B._COMUN[rb]:
                continue
            if c in B.NUMEROS:
                ps.append(f"{c} {_num(min(s))}" if min(s) == max(s) else f"{c} de {_num(min(s))} a {_num(max(s))}")
            elif c in B.SI_NO:
                ps.append(f"{c} {' o '.join(sorted(s))}")
            elif c in B.LISTAS or _listable(s, r["n"]):
                ps.append(f"{c}: {' | '.join(sorted(s))}")
            else:
                libres.append(c)
        if libres:
            ps.append(f"texto, se filtra por palabras que contiene: {', '.join(libres)}")
        comun = "; ".join(f"{c}: {x}" for c, x in B._COMUN[rb].items())
        out.append(f"- {rb}, {r['n']} productos. " + "; ".join(ps)
                   + (f". Igual en todos los productos del rubro, aunque no venga en cada fila: {comun}" if comun else ""))
    return "\n".join(out)


# ---------------------------------------------------------------- lo que recibe Luna, 5-dic, REFERENCIAS_ANTHROPIC
#
# Pedido de Martin, 5-dic: que la informacion que le llega al modelo sea completa y se vea desde el principio. Cada columna
# con su significado y su unidad, de `columnas.json` de la tienda, A2 y A5; las secciones con etiquetas, la tienda arriba
# y el mensaje al final, A8; la memoria de la charla en un bloque JSON con su explicacion, A7. Lo controla
# `lo_que_recibe.py` y su candado, `tests/test_lo_que_recibe.py`.
COLS = json.load(open(os.path.join(B.REPO, "data", "clientes", B.TIENDA, "columnas.json"), encoding="utf-8"))["columnas"]


def _frases(c):
    """Las frases que existen en una columna de texto largo, agrupadas por como empiezan: "Fabricado en China | Fabricado
    en Malasia o Vietnam segun linea". Un grupo se muestra si tiene de dos a diez frases cortas y cubre buena parte de la
    columna. Sale de la fuente, sin nada escrito por tienda."""
    segs = collections.Counter()
    for k in B.CLAVES:
        v = B.FUENTE[k].get(c)
        for s in {x.strip() for x in re.split(r"\.\s+|\.$", str(v or "")) if x.strip()}:
            segs[s] += 1
    grupos = collections.defaultdict(list)
    for s in segs:
        grupos[" ".join(s.split()[:2])].append(s)
    total = sum(segs.values()) or 1
    return [" | ".join(sorted(ss)) for ss in grupos.values()
            if 2 <= len(ss) <= 10 and all(len(s) <= 60 for s in ss) and sum(segs[s] for s in ss) >= 0.2 * total]


def glosario():
    """Cada columna que el modelo puede ver, con su significado, su unidad y, en los textos largos, las frases que existen."""
    vistas = {c for r in INDICE.values() for c in r["c"]} | {"precio", "peso", "dimensiones"}
    out = []
    for c in COLUMNAS:
        if c not in vistas:
            continue
        x = COLS.get(c) or {}
        linea = f"- {c}: {x.get('significado', 'sin significado en la fuente')}."
        if x.get("unidad"):
            linea += f" Unidad: {x['unidad']}."
        fr = _frases(c) if c in B.TEXTOS else []
        if fr:
            linea += " Frases que existen: " + "; ".join(fr) + "."
        out.append(linea)
    return "\n".join(out)


# Lo que Luna recibe de la charla, un bloque JSON al principio de cada turno. Los nombres son los de `MEMORIA` del bot,
# `app/core/flujo/agente.py`, y el historial; quedan fuera estado, fuente, lead y nombre_para, que son del ejecutor
# archivado y del cobro.
MEMORIA_LUNA = {
    "pedido": "lo que el cliente ya pidio en la charla: id, cantidad y destino de cada renglon",
    "mostrado": "los ids que ya le ofreciste, en orden; el primero es el que se le ofrecio antes",
    "pago": "como dijo que paga, si lo dijo",
    "tope": "la plata maxima que dijo para todo el pedido, en pesos; 0 si no dijo",
    "dicho": "los mensajes anteriores del cliente, en orden",
    "vistos": "los ids de productos que el cliente ya vio en la charla",
    "historial": "los ultimos turnos de la charla, cliente y vendedor, en orden",
}


def armar_entrada(texto, memoria):
    """La entrada del primer pedido al modelo: la memoria de la charla y despues el mensaje, que va al final, A8."""
    m = {c: (memoria or {}).get(c, [] if c not in ("pago", "tope") else ("" if c == "pago" else 0)) for c in MEMORIA_LUNA}
    return [{"role": "user", "content": "<memoria>\n" + json.dumps(m, ensure_ascii=False, indent=1) + "\n</memoria>\n\n"
             f"<mensaje_del_cliente>\n{texto}\n</mensaje_del_cliente>"}]


SISTEMA_D = f"""<tienda>
Lo que sabes de la tienda. Un filtro solo puede usar estas columnas y estos valores.

<columnas>
Que significa cada columna, en que unidad viene y que no dice.
{glosario()}
</columnas>

<rubros>
Cada rubro con sus columnas y los valores que existen. Lo que no esta en esta lista no se vende: rubro "fuera".
{indice_texto()}
</rubros>
</tienda>

<como_trabajar>
{SISTEMA.split("Rubros de la tienda:")[0].strip()}

Reglas para buscar:
- Hace todas las busquedas que no dependen de nada juntas, en la primera vuelta. Lo que depende de otra cosa, "de la misma
  marca que el mouse", va en la vuelta siguiente, con lo que ya encontraste. Para un "si no hay X, Y", busca X e Y juntos.
- Tenes tres vueltas de busqueda como maximo. Despues respondes con lo que tengas y preguntas lo que falte.
- Si el cliente pide varias unidades de algo, como "dos de 8 GB", busca el producto de una unidad y pone la cantidad en
  la linea y en las cuentas.
- En responder, la lista del pedido: cada producto y cada pregunta del cliente, numerados desde 1, en el orden del
  mensaje. Cada linea dice a que numero responde.
- No escribas montos, sumas, totales ni costos de envio en el texto: si hay que cotizar, llama a hacer_cuentas y el
  sistema pone el presupuesto debajo de tu texto, con los montos de la tienda.
- No compares numeros en el texto: ni que un precio esta por debajo o por encima de lo que dijo el cliente, ni que algo
  supera su presupuesto, ni que entra en el envio gratis. Para comparar un numero de un producto, llama a evaluar; para
  el total contra su tope, hacer_cuentas con tope. El sistema pone el resultado debajo de tu texto.
</como_trabajar>

<memoria_de_la_charla>
Cada turno empieza con la memoria de la charla, en JSON, y despues el mensaje del cliente. Sus campos:
""" + "\n".join(f"- {c}: {x}." for c, x in MEMORIA_LUNA.items()) + """
Si el cliente dice "el mismo", "el otro" o "el de antes", buscalo en la memoria. Si la memoria esta vacia, es el primer
mensaje de la charla.
</memoria_de_la_charla>
"""

_FILTRO = {"type": "object", "additionalProperties": False, "properties": {
    "campo": {"type": "string", "enum": COLUMNAS},
    "valor": {"type": ["string", "null"], "description": "el valor literal del indice; para si o no, si o no"},
    "min": {"type": ["number", "null"]}, "max": {"type": ["number", "null"]},
    "niega": {"type": "boolean", "description": "true excluye lo que cumple"}},
    "required": ["campo", "valor", "min", "max", "niega"]}
def herramientas_d(forma=None):
    f = _FILTRO
    buscar = {"type": "function", "function": {
        "name": "buscar_catalogo", "strict": True,
        "description": "Busca productos de la tienda con stock y devuelve sus filas: id, precio y cada columna con dato. "
                       "Lo que la tienda trae como columna va en filtros, con la columna y el valor literal del indice; "
                       "lo demas va en texto, que se busca por palabras y por significado. Un filtro con niega excluye; "
                       "min y max piden un rango de una columna de numeros. Un producto sin dato en una columna no pasa "
                       "un filtro sobre esa columna: la fuente no dice. No compara ni suma: para eso estan evaluar y "
                       "hacer_cuentas. Ejemplo, un mouse inalambrico que no sea Logitech, el mas barato primero: "
                       '{"texto": "", "rubro": "mouse", "filtros": [{"campo": "conexion", "valor": "inalambrico", '
                       '"min": null, "max": null, "niega": false}, {"campo": "marca", "valor": "Logitech", "min": null, '
                       '"max": null, "niega": true}], "orden": {"campo": "precio", "sentido": "asc"}, "cuantos": 10}.',
        "parameters": {"type": "object", "additionalProperties": False, "properties": {
            "texto": {"type": "string", "description": "lo que busca, en palabras; vacio si alcanza con filtros"},
            "rubro": {"type": "string", "enum": RUBROS + [""]},
            "filtros": {"type": "array", "items": f},
            "orden": {"type": ["object", "null"], "additionalProperties": False, "properties": {
                "campo": {"type": "string", "enum": B.NUMEROS}, "sentido": {"type": "string", "enum": ["asc", "desc"]}},
                "required": ["campo", "sentido"]},
            "cuantos": {"type": "integer"}},
            "required": ["texto", "rubro", "filtros", "orden", "cuantos"]}}}
    resp = json.loads(json.dumps(HERRAMIENTAS[3]))
    p = resp["function"]["parameters"]
    p["properties"]["lista"] = {"type": "array", "description": "todo lo que pidio el cliente, numerado desde 1 en el orden",
                                "items": {"type": "object", "properties": {
                                    "n": {"type": "integer"}, "que": {"type": "string"},
                                    "tipo": {"type": "string", "enum": ["producto", "pregunta"]}},
                                    "required": ["n", "que", "tipo"]}}
    p["properties"]["lineas"]["items"]["properties"]["item"] = {"type": "integer"}
    p["properties"]["lineas"]["items"]["required"].append("item")
    p["properties"]["preguntas"] = {"type": "array", "items": {"type": "integer"},
                                    "description": "los numeros de las preguntas de la lista que el texto contesta"}
    p["required"] += ["lista", "preguntas"]
    compat = {"type": "function", "function": {
        "name": "compatibles", "strict": True,
        "description": "Lo de un rubro que va con un producto de la tienda ya visto en este turno, por lo que uno requiere "
                       "y el otro provee. Devuelve los compatibles, los incompatibles con el motivo, y cuantos no tienen "
                       "dato para decidirlo. No sirve para un equipo del cliente que la tienda no vende: de ese no se "
                       "puede confirmar nada. Ejemplo, las memorias que van con una motherboard vista: "
                       '{"id": "motherboard | Asus | Prime B550M-A", "rubro": "memoria ram"}.',
        "parameters": {"type": "object", "additionalProperties": False, "properties": {
            "id": {"type": "string", "description": "el id de una fila que trajo una busqueda"},
            "rubro": {"type": "string", "enum": RUBROS}}, "required": ["id", "rubro"]}}}
    # Las comparaciones por herramienta, 4-dic, FICHA 124 punto 2: en dos rondas seguidas Luna comparo numeros en el texto y
    # se equivoco, P133|5 y D001. El campo es cerrado, la cuenta la hace el codigo y el veredicto lo escribe el codigo.
    cuentas = json.loads(json.dumps(HERRAMIENTAS[2]))
    cuentas["function"]["parameters"]["properties"]["tope"] = {
        "type": ["number", "null"], "description": "el tope de plata que dijo el cliente para todo el pedido, en pesos; "
                                                   "null si no dijo ninguno"}
    cuentas["function"]["description"] = (
        "Las cuentas del pedido con los precios de la tienda: subtotal de cada renglon, envio por destino con la regla de "
        "envio gratis, total, reparto del pago por medio con el descuento de la FAQ, y si el total se pasa del tope. El "
        "sistema escribe el presupuesto debajo de tu texto: vos no escribas ningun monto. Un producto agotado no se "
        "cotiza. Sin destino no se cotiza el envio. Ejemplo, tres unidades a Rosario con un tope de 50 mil: "
        '{"renglones": [{"id": "mouse | Logitech | M170", "cantidad": 3, "destino": "Rosario"}], "pago": [], '
        '"tope": 50000}.')
    evaluar = {"type": "function", "function": {
        "name": "evaluar", "strict": True,
        "description": "Compara por codigo un numero de productos ya vistos contra un valor: el precio contra lo que dijo "
                       "el cliente, la capacidad, las pulgadas y demas. Devuelve por cada id el valor de la tienda y si "
                       "cumple; si la tienda no tiene el dato, lo dice. Toda comparacion de un numero va por aca, nunca "
                       "en tu texto: el sistema escribe el resultado debajo. No suma productos: para un total, "
                       "hacer_cuentas con tope. Ejemplo, si el M170 sale menos de 15 mil: "
                       '{"ids": ["mouse | Logitech | M170"], "campo": "precio", "comparacion": "<", "valor": 15000}.',
        "parameters": {"type": "object", "additionalProperties": False, "properties": {
            "ids": {"type": "array", "items": {"type": "string"}, "description": "ids de filas que trajo una busqueda"},
            "campo": {"type": "string", "enum": B.NUMEROS},
            "comparacion": {"type": "string", "enum": list(COMPARA)},
            "valor": {"type": "number", "description": "el valor contra el que se compara, en pesos si es precio"}},
            "required": ["ids", "campo", "comparacion", "valor"]}}}
    # La FAQ por temas de la tienda, FICHA 124 ronda 1: con texto libre, Luna juntaba varias preguntas en una consulta y
    # volvian tres temas de una sola. Pasada del calibrador al agente el 5-dic.
    faq = {"type": "function", "function": {
        "name": "consultar_faq", "strict": True,
        "description": "Las respuestas literales de la FAQ de la tienda, por tema: envio, pago, cuotas, factura, garantia, "
                       "cambios, local, horario y demas. Pedi un tema por cada pregunta del cliente sobre la tienda; "
                       "varias preguntas van juntas en la misma llamada. No contesta nada de un producto: eso esta en "
                       "sus filas. Ejemplo, si envian a Cordoba y si hay cuotas: "
                       '{"temas": ["envios", "cuotas"]}. Los temas, con sus palabras clave: '
                       + "; ".join(f"{t} ({_claves_faq(t)})" for t in TEMAS_FAQ) + ".",
        "parameters": {"type": "object", "additionalProperties": False, "properties": {
            "temas": {"type": "array", "items": {"type": "string", "enum": TEMAS_FAQ}}}, "required": ["temas"]}}}
    resp["function"]["description"] = (
        "La respuesta final al cliente; termina el turno. El texto es lo que lee el cliente, sin montos ni comparaciones "
        "de numeros. La lista numera todo lo que pidio, productos y preguntas, en el orden del mensaje; cada producto "
        "tiene una linea con su numero en item, el rubro, los ids que ofreces y el veredicto: ofrece, no_hay, pregunta o "
        "no_se_puede_confirmar. Solo podes citar ids que trajo una herramienta en este turno. Ejemplo, un mouse "
        'ofrecido y una pregunta de envio contestada: {"texto": "...", "lista": [{"n": 1, "que": "mouse inalambrico", '
        '"tipo": "producto"}, {"n": 2, "que": "envio a Rosario", "tipo": "pregunta"}], "lineas": [{"pedido": "mouse '
        'inalambrico", "item": 1, "rubro": "mouse", "cantidad": 1, "ids": ["mouse | Logitech | M170"], "veredicto": '
        '"ofrece"}], "preguntas": [2], "temas": ["envios"]}.')
    return [buscar, compat, faq, cuentas, evaluar, resp]


TEMAS_FAQ = sorted(O._POR_TEMA)


def _claves_faq(t):
    k = O._POR_TEMA[t].get("keywords") or []
    return ", ".join(k if isinstance(k, list) else [str(k)])[:90]


COMPARA = {"<": ("menos de", lambda a, b: a < b), "<=": ("hasta", lambda a, b: a <= b),
           ">": ("mas de", lambda a, b: a > b), ">=": ("desde", lambda a, b: a >= b),
           "=": ("igual a", lambda a, b: a == b)}


def _cifra(campo, x):
    return O._pesos(x) if campo == "precio" else f"{x:g}"


def evaluar(args, vistos):
    """El nivel condicion del contrato, FICHA 123: evaluar(sobre, campo, comparacion, valor). El codigo dice si o no por
    cada id; sin dato en la fuente, no se puede confirmar. Rechazos D2 si un id no salio de una busqueda del turno."""
    malos = [i for i in args.get("ids") or [] if i not in vistos]
    if malos:
        return [("D2", f"los ids {malos} no salieron de ninguna busqueda de este turno")], None
    c, op, v = args["campo"], args["comparacion"], float(args["valor"])
    out = []
    for i in dict.fromkeys(args["ids"]):
        x = B.F.VISTA[tuple(i.split(" | "))].get(c)
        out.append({"id": i, "valor": x, "cumple": None if x is None else COMPARA[op][1](float(x), v)})
    return [], {"campo": c, "comparacion": op, "valor": v, "evaluado": out}


def _parecido(i, vistos):
    """El id visto del mismo rubro que mas palabras comparte con uno mal escrito: el que Luna quiso decir."""
    p = set(B.n(i).replace("|", " ").split())
    rub = B.n(i.split(" | ")[0])
    cand = [(len(p & set(B.n(v).replace("|", " ").split())), v) for v in vistos if B.n(v.split(" | ")[0]) == rub]
    return max(cand)[1] if cand and max(cand)[0] > 1 else None


def validar_cuentas(args, vistos):
    """C1, 6-dic, el gancho de antes de hacer_cuentas. Visto en lo grabado: W2 K20 y W2 P131 pasaron ids mal escritos o
    de turnos anteriores, y T2 D009 un pago que sumaba 10; la cuenta corria igual con errores, salia sin esos renglones o
    no salia, y el cliente se quedaba sin presupuesto sin que Luna lo supiera a tiempo. Ahora no se ejecuta: vuelve con
    el motivo, como D2 en evaluar."""
    rech = []
    for x in args.get("renglones") or []:
        i = x.get("id") or ""
        if i not in vistos:
            p = _parecido(i, vistos)
            rech.append(("C1", f"el id {i!r} no salio de ninguna busqueda de este turno: "
                         + (f"¿es {p!r}? usa el id tal cual vino en la fila" if p else
                            "busca el producto con buscar_catalogo y usa el id tal cual vino en la fila")))
        if int(x.get("cantidad") or 0) < 1:
            rech.append(("C1", f"el renglon {i!r} va sin cantidad: pone cuantas unidades pidio el cliente"))
    pago = [p for p in args.get("pago") or [] if p]
    if pago:
        suma = sum(float(p.get("porcentaje") or 0) for p in pago)
        if abs(suma - 100) > 0.5:
            rech.append(("C1", f"los porcentajes del pago suman {suma:g}, no 100: si el cliente dijo una proporcion, "
                               "pasala a porcentajes que sumen 100; si no dijo como reparte, manda el pago vacio"))
    return rech


def redactar_evaluar(res):
    """El veredicto en palabras, por codigo, debajo del texto, como el presupuesto."""
    c, op, v = res["campo"], res["comparacion"], res["valor"]
    lin = []
    for e in res["evaluado"]:
        k = tuple(e["id"].split(" | "))
        nom = f"{k[1]} {k[2]}"
        if e["cumple"] is None:
            lin.append(f"- {nom}: la tienda no tiene el dato de {c}, no se puede confirmar")
        else:
            lin.append(f"- {nom}, {c} {_cifra(c, e['valor'])}: {'si' if e['cumple'] else 'no'} es "
                       f"{COMPARA[op][0]} {_cifra(c, v)}")
    return "\n".join(lin)


def validar_busqueda(args, mensaje=None, forma=None):
    """D1. Los rechazos, [(defensa, motivo)], y los filtros como los lee `buscador.buscar`. mensaje y forma quedan por
    las llamadas viejas: D4, que leia el mensaje, se saco el 2-dic."""
    rech, filtros = [], {}
    rb = args.get("rubro") or ""
    cols = INDICE[rb]["c"] if rb in INDICE else TODA
    # El orden por una columna que el rubro no trae dejaba cero filas sin aviso: W1, W2 y DA1 D017, las tablets por
    # pulgadas. Ahora vuelve con el motivo, como un filtro, 6-dic.
    oc = (args.get("orden") or {}).get("campo")
    if oc and oc not in cols:
        rech.append(("D1", f"el rubro {rb or 'todos'} no trae la columna {oc}, asi que no se puede ordenar por ella: "
                           f"lo que el cliente pidio con eso la tienda no lo informa, es no_se_puede_confirmar. "
                           f"Ordena por otra columna o sin orden"))
    for x in args.get("filtros") or []:
        c = x.get("campo")
        if c in COLUMNAS and c not in B.NUMEROS and x.get("valor") in (None, ""):
            continue  # un filtro de texto o de lista sin valor no dice nada, como uno de numero vacio: se ignora
        if c not in COLUMNAS:
            rech.append(("D1", f"la columna {c} no existe; las del rubro: {', '.join(cols)}"))
            continue
        if c not in cols:
            rech.append(("D1", f"el rubro {rb or 'todos'} no trae la columna {c}; trae: {', '.join(cols)}"))
            continue
        clave = c + ("_no" if x.get("niega") else "")
        if c in B.NUMEROS:
            if x.get("min") is None and x.get("max") is None:
                if x.get("valor") in (None, ""):
                    continue  # un filtro vacio no dice nada: se ignora, no es un invento
                try:
                    filtros[clave] = float(x["valor"])
                except ValueError:
                    rech.append(("D1", f"el filtro {c} es un numero, no {x['valor']!r}"))
                continue
            filtros[clave] = {"min": x.get("min"), "max": x.get("max")}
        elif c in B.SI_NO:
            v = B.n(x.get("valor"))
            if v not in ("si", "no", "true", "false"):
                rech.append(("D1", f"el filtro {c} es si o no, no {x.get('valor')!r}"))
                continue
            filtros[clave] = v in ("si", "true")
        else:
            validos = {B.n(y): y for y in cols[c]}
            if c in B.TEXTOS and B.n(x.get("valor")) in ("si", "no"):
                v = B.n(x.get("valor"))  # si: la fuente trae el dato y no dice que no; no: dice que no
            elif c in B.TEXTOS and B.n(x.get("valor")) not in validos \
                    and any(B._contiene(y, x.get("valor")) for y in cols[c]):
                v = x.get("valor")  # un texto se filtra por las palabras que contiene, si alguna fila del rubro las tiene
            elif B.n(x.get("valor")) not in validos:
                muestra = ' | '.join(sorted(cols[c])) if c in B.LISTAS or _listable(cols[c]) else "es texto libre"
                rech.append(("D1", f"el valor {x.get('valor')!r} no existe en {c}; los que existen: "
                                   f"{muestra}. Si lo pidio el cliente, ningun producto del rubro lo tiene: es no_hay"))
                continue
            else:
                v = validos[B.n(x.get("valor"))]
            previo = filtros.get(clave)
            filtros[clave] = (previo if isinstance(previo, list) else [previo] if previo else []) + [v]
    return rech, filtros


def validar_respuesta(final, vistos, buscados):
    """D2 y D3 sobre responder. buscados: los rubros que tuvieron alguna busqueda, "" si fue en toda la tienda. Una linea
    que ofrece se sostiene con sus ids, D2; una que dice no hay, con una busqueda de su rubro o de toda la tienda. La
    primera version ataba cada busqueda a un numero de la lista, y Luna numeraba distinto al buscar y al responder."""
    rech = []
    lista = {int(x.get("n") or 0): x for x in final.get("lista") or []}
    lineas = final.get("lineas") or []
    for l in lineas:
        malos = [i for i in l.get("ids") or [] if i not in vistos]
        if malos:
            rech.append(("D2", f"los ids {malos} no salieron de ninguna busqueda de este turno"))
        # Un rubro de la tienda se sostiene con una busqueda en ese rubro; lo de afuera, con cualquier busqueda.
        if l.get("veredicto") == "no_hay" and not (buscados if l.get("rubro") == "fuera" else l.get("rubro") in buscados):
            rech.append(("D3", f"la linea {l.get('pedido')!r} dice no_hay sin ninguna busqueda en {l.get('rubro')}: "
                               "busca antes de decir que no hay"))
    con_linea = {l.get("item") for l in lineas}
    for nro, x in lista.items():
        if x.get("tipo") == "producto" and nro not in con_linea:
            rech.append(("D3", f"el producto {nro}, {x.get('que')!r}, no tiene linea en la respuesta"))
        if x.get("tipo") == "pregunta" and nro not in set(final.get("preguntas") or []) | con_linea:
            rech.append(("D3", f"la pregunta {nro}, {x.get('que')!r}, no esta contestada"))
    return rech


def nombra_en_texto(palabras, k):
    """El texto normalizado nombra el modelo k: las palabras del modelo seguidas, "king 95", o el modelo escrito pegado,
    "wh1000xm5". Un modelo de una sola palabra sin cifras, como "Hero", tiene que ir detras de su marca. Mas estricto que `buscador.nombra`, que es para textos de busqueda."""
    ws = B.n(k[2]).split()
    if not ws:
        return False
    pegado = "".join(ws)
    if len(pegado) > 3 and any(ch.isdigit() for ch in pegado) and pegado in palabras.split():
        return True
    frase = f" {palabras} "
    if len(ws) == 1 and not any(ch.isdigit() for ch in ws[0]):
        return f" {B.n(k[1])} {ws[0]} " in frase
    # Las palabras del modelo seguidas, como frase: "model o" no se confunde con la "o" de una oracion.
    return f" {' '.join(ws)} " in frase


def validar_texto(texto, traza, mensaje):
    """D5, 2-dic, FICHA 122 seccion 7: el texto que lee el cliente no trae montos que no salieron de una herramienta ni
    nombra modelos de la tienda que ninguna herramienta trajo en el turno. Un monto inventado o un modelo sin mirar su
    stock y su precio es alucinar. Lo que dijo el cliente se puede repetir."""
    rech = []
    malos = montos_inventados({"traza": traza, "control": False, "mensaje": mensaje, "final": {"texto": texto}})
    if malos:
        rech.append(("D5", f"el texto trae montos que no salieron de ninguna herramienta: {malos}. No escribas montos: "
                           "si hay que cotizar, llama a hacer_cuentas y el sistema pone el presupuesto"))
    vistos = {tuple(f["id"].split(" | ")) for t in traza for f in filas_de(t["resultado"])}
    palabras_t, palabras_m = B.n(texto), B.n(mensaje)
    # Un modelo visto cuyas palabras contienen las de otro, "G502 Hero" y "Hero", cubre al otro.
    cubiertas = [set(B.n(j[2]).split()) for j in vistos]
    sin_mirar = sorted(k[2] for k in B.TODAS if k not in vistos and nombra_en_texto(palabras_t, k)
                       and not nombra_en_texto(palabras_m, k)
                       and not any(set(B.n(k[2]).split()) <= c for c in cubiertas))
    if sin_mirar:
        rech.append(("D5", f"el texto nombra {sin_mirar}, que no trajo ninguna busqueda de este turno: buscalos antes "
                           "de nombrarlos, o sacalos del texto"))
    return rech


# E1, el producto nombrado, 5-dic, FICHA 125: el cliente nombra un modelo que la tienda tiene y la linea ofrece otro. Visto
# en R5 D004: pidio la IdeaPad 3 Ryzen 7, la tienda la tiene, y Luna ofrecio la LOQ 15 Ryzen 7 con la ficha de la LOQ. Por
# codigo, sin lista escrita: las palabras de modelo de cada rubro salen de la fuente; son las del nombre del modelo que no
# son marca, que no aparecen en ningun dato de ninguna ficha, como "bluetooth" o "ryzen", y que nombran a pocos modelos del
# rubro. Medido sobre 854 turnos grabados del banco: caza D004 y ninguna falsa alarma.
_MARCAS = {B.n(k[1]) for k in B.CLAVES}
_EN_FICHAS = {w for k in B.CLAVES for c, v in B.FUENTE[k].items() if c not in ("modelo", "nombre", "marca")
              for w in B.n(str(v)).split()}
PALABRAS_MODELO = {}
for _rb in {k[0] for k in B.CLAVES}:
    _ks = [k for k in B.CLAVES if k[0] == _rb]
    _cuenta = collections.Counter(w for k in _ks for w in set(B.n(k[2]).split()))
    PALABRAS_MODELO[_rb] = {w for w, x in _cuenta.items() if len(w) >= 3 and any(ch.isalpha() for ch in w)
                            and w not in _MARCAS and w not in _EN_FICHAS and x <= len(_ks) * 0.15}


def validar_nombrados(final):
    """E1. Una linea que ofrece, cuyo pedido nombra modelos de la tienda, tiene que ofrecer alguno de ellos: si el cliente
    nombro dos y Luna eligio uno, esta bien; si no ofrece ninguno y la tienda los tiene, vuelve a Luna con los ids."""
    rech = []
    for l in final.get("lineas") or []:
        rb, ids = l.get("rubro"), l.get("ids") or []
        if l.get("veredicto") != "ofrece" or not ids or rb not in PALABRAS_MODELO:
            continue
        ws = [w for w in dict.fromkeys(B.n(l.get("pedido") or "").split()) if w in PALABRAS_MODELO[rb]]
        ofrecidas = set().union(*[set(B.n(i.split(" | ")[-1]).split()) for i in ids])
        if not ws or any(w in ofrecidas for w in ws):
            continue
        tiene = [B.ident(k) for k in B.CLAVES if k[0] == rb and set(ws) <= set(B.n(k[2]).split())]
        if tiene:
            rech.append(("E1", f"la linea {l.get('pedido')!r} ofrece {ids}, pero el cliente nombro {ws} y la tienda "
                               f"tiene {tiene[:3]}: buscalo y ofrece el que nombro, con sus datos"))
    return rech


def ultima_cuenta(traza):
    """La ultima cuenta sin errores que pidio el modelo: la que el codigo pone debajo del texto."""
    return next((t for t in reversed(traza) if t["herramienta"] == "hacer_cuentas"
                 and not t["resultado"].get("errores") and t["resultado"].get("renglones")), None)


def validar_cantidades(final, traza):
    """N1, 5-dic, FICHA 125: el presupuesto que el codigo pone debajo lleva, de cada linea, la cantidad que la linea dice.
    Visto en T1 y T2 K07: el cliente pidio dos de cada uno, las lineas decian dos, y al repartir por destino las cuentas
    sumaron tres teclados o tres mouse. Solo se juzga una linea cuyos ids estan en la cuenta."""
    t = ultima_cuenta(traza)
    if not t:
        return []
    suma = collections.Counter()
    for x in t["args"].get("renglones") or []:
        suma[x.get("id")] += int(x.get("cantidad") or 0)
    rech = []
    for l in final.get("lineas") or []:
        ids, c = l.get("ids") or [], int(l.get("cantidad") or 0)
        en_cuenta = [i for i in ids if suma[i]]
        s_ = sum(suma[i] for i in en_cuenta)
        # Una linea con varios ids en la cuenta, "los dos mas baratos", no dice cuantos de cada uno: no se juzga.
        if c and len(en_cuenta) == 1 and s_ != c:
            rech.append(("N1", f"la linea {l.get('pedido')!r} dice {c} y las cuentas suman {s_} de {ids}: volve a "
                               f"llamar a hacer_cuentas con {c} en total, repartidos por destino como dijo el cliente"))
    return rech


SISTEMA_REVISION = """Revisas la respuesta de un vendedor antes de que la lea el cliente. Tu unico trabajo: encontrar
cada frase donde el vendedor dice que la tienda NO tiene, NO vende, NO encontro o NO puede ofrecer un producto, una
variante o una opcion que el cliente pidio, y traducir cada una a la busqueda que la comprobaria en el catalogo. No juzgas
si son ciertas: eso lo hace el sistema.

- Una negacion es de existencia cuando dice o da a entender que no hay un producto con una condicion: "no hay",
  "no tenemos", "no encontre", "solo hay X, no Y", "no puedo ofrecerte", "las que vi son todas X", "no puedo
  confirmarte un articulo que cumpla eso". Anotala aunque venga suavizada.
- No es de existencia lo que habla de un dato de un producto ya nombrado: "no tengo el dato de los dpi del G203", "la
  ficha no dice si trae parlantes", "no puedo garantizar el rendimiento". Tampoco lo que afirma algo: "los dos son QHD".
- La busqueda lleva todas las condiciones que el vendedor dice que no se cumplen, como filtros con las columnas y los
  valores de la tienda, y el rubro; vacio si la negacion es de toda la tienda. Si niega un modelo con nombre, el modelo
  va en modelo, tal como lo escribio el cliente o el vendedor. Si el cliente pide varias unidades, "dos de 8 GB", la
  busqueda es la de una unidad, capacidad 8.
- Lo que la tienda no vende como rubro, una mochila o un estuche, va con rubro vacio, sin filtros y el texto.
- Si el texto no niega nada, la lista va vacia.

""" + SISTEMA_D.split("</tienda>")[0] + "</tienda>"


ESFUERZO_REVISION = "low"
REVISORES = 2


def herramienta_revision():
    """La herramienta del revisor, con campos cerrados: hoy la clase E2 de la FICHA 125. F2 se probo el 5-dic y se saco:
    que la ficha traiga la columna no dice que conteste la frase, ver la ficha, seccion 9."""
    buscar = herramientas_d()[0]["function"]["parameters"]
    return [{"type": "function", "function": {
        "name": "verificar_afirmaciones", "strict": True,
        "description": "Las negaciones de existencia del texto del vendedor, cada una con la frase citada y la busqueda "
                       "que la comprueba. Ejemplo, si el texto dice que no hay mouse inalambrico Redragon: "
                       '{"negaciones": [{"dice": "no tenemos Redragon inalambrico", "modelo": "", "texto": "", '
                       '"rubro": "mouse", "filtros": [{"campo": "marca", "valor": "Redragon", "min": null, "max": null, '
                       '"niega": false}, {"campo": "conexion", "valor": "inalambrico", "min": null, "max": null, '
                       '"niega": false}]}]}.',
        "parameters": {"type": "object", "additionalProperties": False, "properties": {
            "negaciones": {"type": "array", "items": {
                "type": "object", "additionalProperties": False, "properties": {
                    "dice": {"type": "string", "description": "la frase del vendedor, citada"},
                    "modelo": {"type": "string", "description": "el modelo negado con su nombre; vacio si no hay"},
                    "texto": buscar["properties"]["texto"], "rubro": buscar["properties"]["rubro"],
                    "filtros": buscar["properties"]["filtros"]},
                "required": ["dice", "modelo", "texto", "rubro", "filtros"]}}},
            "required": ["negaciones"]}}}]


def juzgar_negacion(ng, texto, ofrecidos=()):
    """E2, la negacion de existencia: la busqueda cerrada no trae nada que la respuesta no presente, en el texto o en los
    ids que ofrecen sus lineas."""
    rb, modelo = ng.get("rubro") or "", (ng.get("modelo") or "").strip()
    if rb and rb not in RUBROS:
        return {"negacion": ng, "juicio": "fuera de la tienda: no se comprueba por codigo"}, None
    malos, filtros = validar_busqueda(ng)
    if malos:
        return {"negacion": ng, "juicio": "algun valor no existe en la tienda: la negacion se sostiene"}, None
    if not filtros and not modelo:
        return {"negacion": ng, "juicio": "sin filtros ni modelo: no se comprueba por codigo"}, None
    if not rb and not modelo and all(c.split("_no")[0] in B.NUMEROS for c in filtros):
        return {"negacion": ng, "juicio": "toda la tienda solo por numeros: no se comprueba por codigo"}, None
    res = B.buscar(modelo, rb, filtros, None, 20)
    filas = [f["id"] for f in res.get("filas", [])]
    if modelo:  # un modelo negado se refuta solo con una fila de ese modelo, no con otra del rubro
        filas = [i for i in filas if nombra_en_texto(B.n(modelo), tuple(i.split(" | ")))]
    # Si el texto presenta alguno de lo que trae la busqueda, no dice que no hay: "con cable y que no sean JBL" o "hay
    # dos QHD, no 4K" presentan productos de esa busqueda. Medido el 5-dic, V1: eran la mayoria de las falsas alarmas.
    # Un modelo que el texto nombra no refuta, aunque lo nombre en la frase misma: medido el 5-dic, V1, sacar la frase
    # daba falsas alarmas en "el LG tiene dos HDMI, pero no se especifica la version" y en "el G203 no tiene 12 meses".
    presenta = [i for i in filas if i in ofrecidos or nombra_en_texto(B.n(texto), tuple(i.split(" | ")))]
    filas = [] if presenta else filas[:5]
    rev = {"negacion": ng, "juicio": "falsa" if filas else "se sostiene", "filas": filas}
    if not filas:
        return rev, None
    return rev, ("D6", f"el texto dice {ng.get('dice')!r}, pero la tienda tiene "
                       f"{len(filas) if modelo else res.get('total', len(filas))} con eso, por ejemplo {filas}: "
                       "buscalos y ofrecelos, o corregi el texto")


def validar_afirmaciones(cli, llamar, texto, mensaje, ofrecidos=()):
    """D6, la revision de afirmaciones, FICHA 125 seccion 5: una sola llamada al modelo, que no escribio el texto, extrae
    las afirmaciones de las clases con verificador, cada una con campos cerrados, y el codigo juzga cada una: sostiene,
    falsa con la evidencia, o no se comprueba. Todas las falsas vuelven juntas a Luna en un rechazo. Hoy: E2, las
    negaciones de existencia. Es la forma que Anthropic recomienda: una instancia revisa lo que escribio otra, cada
    afirmacion con su respaldo o se retira, y lo exacto lo decide el codigo. ofrecidos: los ids de las lineas de la
    respuesta, que la presentan aunque el texto no los nombre. Devuelve los rechazos, la traza de la revision y los tokens."""
    entrada = [{"role": "user", "content": f"<mensaje_del_cliente>\n{mensaje}\n</mensaje_del_cliente>\n\n"
                                           f"<texto_del_vendedor>\n{texto}\n</texto_del_vendedor>"}]
    # Dos revisores en paralelo, y cuenta lo que marca cualquiera. Medido el 5-dic sobre lo grabado, revisar.py V1: uno
    # solo cazo 10 de 12 negaciones falsas con 3 falsas alarmas en 195 revisiones; la union de dos, 12 de 12 con 6 en 195.
    # FICHA 125, seccion 9.
    import concurrent.futures as cf
    with cf.ThreadPoolExecutor(REVISORES) as ex:
        rs = list(ex.map(lambda _: llamar(cli, entrada, herramienta_revision(), SISTEMA_REVISION, "required",
                                          esfuerzo=ESFUERZO_REVISION), range(REVISORES)))
    uso = (sum(getattr(r.usage, "input_tokens", 0) or 0 for r in rs),
           sum(getattr(r.usage, "output_tokens", 0) or 0 for r in rs))
    negs = []
    for r in rs:
        for c in [x for x in r.output if x.type == "function_call" and x.name == "verificar_afirmaciones"]:
            negs += (_args(c) or {}).get("negaciones") or []
    rech, revisadas, dichas = [], [], set()
    for ng in negs:
        rev, r6 = juzgar_negacion(ng, texto, set(ofrecidos))
        revisadas.append(rev)
        if r6 and (ng.get("dice") or "") not in dichas:  # la misma frase marcada por los dos vuelve una vez
            dichas.add(ng.get("dice") or "")
            rech.append(r6)
    return rech, revisadas, uso


def _cliente():
    from openai import OpenAI
    return OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=180, max_retries=0)


def _llamar(cli, entrada, herramientas, sistema=None, eleccion="required", esfuerzo="low"):
    """Por la interfaz responses: la de chat no deja usar herramientas con razonamiento en este modelo."""
    hs = [{"type": "function", **h["function"]} for h in herramientas]
    for intento in range(6):
        try:
            return cli.responses.create(model=MODELO, instructions=sistema or SISTEMA, input=entrada, tools=hs,
                                        tool_choice=eleccion, reasoning={"effort": esfuerzo})
        except Exception as ex:  # noqa: BLE001
            if intento == 5:
                raise
            print("reintento", str(ex)[:150])
            time.sleep(4 * (intento + 1))


def ejecutar(nombre, args):
    if nombre == "buscar_catalogo":
        return B.buscar(args.get("texto") or "", args.get("rubro") or "", args.get("filtros") or {},
                        args.get("orden") or None, min(int(args.get("cuantos") or 10), 20))
    if nombre == "consultar_faq":
        if "temas" in args:
            return {"temas": [{"tema": t, "respuesta": O._POR_TEMA[t]["respuesta"]}
                              for t in dict.fromkeys(args.get("temas") or []) if t in O._POR_TEMA]}
        return O.faq(args["texto"])
    if nombre == "hacer_cuentas":
        res = O.cuentas(args["renglones"], args.get("pago"))
        if args.get("tope"):
            res["tope"] = args["tope"]
            res["dentro_del_tope"] = res["total_productos"] <= args["tope"]
        return res
    if nombre == "compatibles":
        return B.compatibles(args["id"], args["rubro"])
    raise ValueError(nombre)


def filas_de(res):
    """Las filas de producto de un resultado de herramienta: las que puede citar la respuesta, D2."""
    return [f for c in ("filas", "compatibles", "casi") for f in res.get(c) or []]


def informacion_correcta(clave):
    """El control: por cada linea del oro, lo que sirve y lo que no, armado por codigo."""
    out = []
    for x in ORO[clave]["lineas"]:
        rv = M._rubro(x["r"])
        ks = [k for k in B.CLAVES if rv and k[0] == rv]
        ops = [a for a in (x["a"] if isinstance(x["a"], list) else [x["a"]]) if isinstance(a, dict)]
        sirve = sorted({k for a in ops for k in M.sirven(a, rv)}, key=lambda k: B.F.VISTA[k]["precio"])[:3]
        if x["a"] == "cualquiera":
            sirve = ks[:3]
        otras = [k for k in ks if k not in sirve][:3]
        if not sirve and not otras:
            otras = [tuple(f["id"].split(" | ")) for f in B.buscar(x["dice"] or x["nom"], cuantos=5)["filas"]]
        out += sirve + otras
    return [B.fila(k) for k in dict.fromkeys(out)]


def turno(cli, clave, control=False):
    texto = _texto(clave)
    usuario = f"MENSAJE DEL CLIENTE:\n{texto}"
    hs = HERRAMIENTAS
    if control:
        usuario += ("\n\nFILAS DE LA TIENDA QUE TE PASO EL SISTEMA, no hay otras:\n"
                    + "\n".join(json.dumps(f, ensure_ascii=False) for f in informacion_correcta(clave)))
        hs = [h for h in HERRAMIENTAS if h["function"]["name"] in ("hacer_cuentas", "consultar_faq", "responder")]
    entrada = [{"role": "user", "content": usuario}]
    traza, vistos, e, s, t0 = [], set(), 0, 0, time.time()
    if control:
        vistos |= {f["id"] for f in informacion_correcta(clave)}
    final = None
    for vuelta in range(VUELTAS):
        t1 = time.time()
        r = _llamar(cli, entrada, hs)
        e += r.usage.input_tokens or 0
        s += r.usage.output_tokens or 0
        entrada += [x.model_dump(exclude_none=True) for x in r.output]
        for c in [x for x in r.output if x.type == "function_call"]:
            args = json.loads(c.arguments or "{}")
            if c.name == "responder":
                final = args
                res = {"ok": True}
            else:
                try:
                    res = ejecutar(c.name, args)
                except Exception as ex:  # noqa: BLE001
                    res = {"error": str(ex)[:200]}
                vistos |= {f["id"] for f in res.get("filas", [])}
            traza.append({"vuelta": vuelta, "seg": round(time.time() - t1, 2), "herramienta": c.name,
                          "args": args, "resultado": res})
            entrada.append({"type": "function_call_output", "call_id": c.call_id,
                            "output": json.dumps(res, ensure_ascii=False)})
        if final:
            break
    return {"clave": clave, "mensaje": texto, "control": control, "final": final, "traza": traza,
            "vueltas": len({t["vuelta"] for t in traza}), "seg": round(time.time() - t0, 2), "entrada": e, "salida": s,
            "dolares": (e * PRECIO_E + s * PRECIO_S) / 1e6,
            "inventados": sorted({i for l in (final or {}).get("lineas", []) for i in l.get("ids", [])} - vistos)}


def _a_lista(filtros):
    """Los filtros grabados en la forma vieja, un diccionario, a la forma del esquema de la FICHA 122."""
    out = []
    for campo, x in (filtros or {}).items():
        campo, x = B._atajo(campo, x)
        niega = campo.endswith("_no")
        c = campo[:-3] if niega else campo
        base = {"campo": c, "valor": None, "min": None, "max": None, "niega": niega}
        if isinstance(x, dict):
            out.append({**base, "min": x.get("min"), "max": x.get("max")})
        elif isinstance(x, bool):
            out.append({**base, "valor": "si" if x else "no"})
        else:
            out += [{**base, "valor": str(y)} for y in (x if isinstance(x, list) else [x])]
    return out


def arnes():
    """Sin modelo, FICHA 122: las defensas sobre las busquedas y respuestas grabadas de agente_1 y agente_2, tal cual,
    para contar falsas alarmas, y con fallas inyectadas, para contar cuantas caza cada una."""
    reales, falsas, cazadas = 0, [], collections.Counter()
    inyectadas = collections.Counter()
    for et in ("1", "2"):
        for clave, r in grabado(et).items():
            msg = r["mensaje"]
            vistos = {f["id"] for t in r["traza"] for f in t["resultado"].get("filas", [])}
            for t in r["traza"]:
                if t["herramienta"] != "buscar_catalogo":
                    continue
                a = dict(t["args"], filtros=_a_lista(t["args"].get("filtros")))
                reales += 1
                rech, _ = validar_busqueda(a, msg, "A")
                falsas += [(clave, m) for _, m in rech]
                rb = a.get("rubro") or ""
                cols = INDICE[rb]["c"] if rb in INDICE else {}
                ajena = next((c for c in B.SI_NO + B.NUMEROS if c not in cols), None)
                pruebas = {
                    "D1 columna que no existe": [{"campo": "wifi6", "valor": "si", "min": None, "max": None, "niega": False}],
                    "D1 valor que no existe": [{"campo": "marca", "valor": "Logitec", "min": None, "max": None,
                                                "niega": False}],
                }
                if ajena and rb in INDICE:
                    pruebas["D1 columna de otro rubro"] = [{"campo": ajena, "valor": "si", "min": 1, "max": None,
                                                            "niega": False}]
                for nombre, extra in pruebas.items():
                    inyectadas[nombre] += 1
                    cazadas[nombre] += bool(validar_busqueda(dict(a, filtros=a["filtros"] + extra), msg, "A")[0])
            f = r["final"] or {}
            lineas = [dict(l, item=i + 1) for i, l in enumerate(f.get("lineas", []))]
            if not lineas:
                continue
            lista = [{"n": i + 1, "que": l["pedido"], "tipo": "producto"} for i, l in enumerate(lineas)]
            buscados = {t["args"].get("rubro") or "" for t in r["traza"] if t["herramienta"] == "buscar_catalogo"}
            base = {"lista": lista, "lineas": lineas, "preguntas": []}
            falsas += [(clave, m) for _, m in validar_respuesta(base, vistos, buscados)]
            otro = next(k for k in map(B.ident, B.CLAVES) if k not in vistos)
            casos = {
                "D2 id real no traido": dict(base, lineas=[dict(lineas[0], ids=[otro])] + lineas[1:]),
                "D2 id inventado": dict(base, lineas=[dict(lineas[0], ids=["mouse | Logitech | M999"])] + lineas[1:]),
                "D3 producto sin linea": dict(base, lineas=lineas[1:]),
                "D3 no hay sin busqueda": dict(base, lineas=lineas + [{"pedido": "x", "item": 99, "ids": [],
                                                                        "rubro": "cooler", "veredicto": "no_hay"}]),
                "D3 pregunta sin contestar": dict(base, lista=lista + [{"n": 99, "que": "envio", "tipo": "pregunta"}]),
            }
            for nombre, fin in casos.items():
                inyectadas[nombre] += 1
                cazadas[nombre] += bool(validar_respuesta(fin, vistos, buscados))
    # D5 sobre todas las respuestas grabadas con defensas o sin ellas: los rechazos sobre lo real, y fallas inyectadas.
    import random
    rnd, textos, d5 = random.Random(2), 0, []
    for f in sorted(os.listdir(AQUI)):
        if not (f.startswith("agente_") and f.endswith(".jsonl")) or f == "agente_C.jsonl":
            continue
        for clave, r in grabado(f[7:-6]).items():
            t = (r["final"] or {}).get("texto") or ""
            if not t:
                continue
            textos += 1
            rech = validar_texto(t, r["traza"], r["mensaje"])
            d5 += [(f[7:-6], clave, m) for _, m in rech]
            if rech:
                continue
            vistos5 = {tuple(x["id"].split(" | ")) for tr in r["traza"] for x in filas_de(tr["resultado"])}
            k = rnd.choice([k for k in B.TODAS if k not in vistos5])
            for nombre, extra in (("D5 modelo de la tienda sin buscar", f" Tambien esta el {k[2]}."),
                                  ("D5 monto inventado", " Te queda en $123.456 todo.")):
                inyectadas[nombre] += 1
                cazadas[nombre] += bool(validar_texto(t + extra, r["traza"], r["mensaje"]))
    print(f"D5 sobre {textos} textos grabados: {len(d5)} rechazos")
    for et, c, m in d5:
        print(f"   {et} {c}: {m[:120]}")
    print(f"busquedas grabadas reales {reales}; respuestas grabadas reales {len(grabado('1')) + len(grabado('2'))}; "
          f"rechazos sobre lo real {len(falsas)}")
    for c, m in falsas:
        print(f"   {c}: {m[:150]}")
    for nombre in inyectadas:
        print(f"{nombre}: caza {cazadas[nombre]} de {inyectadas[nombre]}")


VUELTAS_BUSQUEDA = 3


def _args(c):
    """Los argumentos de una llamada, o None si el JSON llego roto o cortado."""
    try:
        a = json.loads(c.arguments or "{}")
        return a if isinstance(a, dict) else None
    except ValueError:
        return None


# Lo que sale cuando el modelo no llega a una respuesta valida: vacio, como en el bot vivo, donde
# `flujo/turno.procesar_turno` pregunta en que puede ayudar. FICHA 122 F9: el turno termina sin inventar.
SIN_RESPUESTA = {"texto": "", "lineas": [], "lista": [], "preguntas": []}

# La salida, FICHA 125 seccion 6.1: Luna tiene dos respuestas rechazadas como maximo; la siguiente es forzada. Visto en R6
# D035: D3 rechazo cuatro veces la misma linea faltante, las busquedas no llegaban al tope y el turno salio vacio.
TOPE_RECHAZOS = 2


def _se_ve(k, leido):
    """El texto nombra el producto k aunque sea corto: alguna palabra propia de su modelo, "IdeaPad" o "DX-110", sin
    contar las que son datos de una ficha, como "16GB"."""
    propias = [w for w in B.n(k[2]).split() if w in PALABRAS_MODELO.get(k[0], set())
               or (len(w) >= 3 and any(ch.isdigit() for ch in w) and w not in _EN_FICHAS)]
    return any(w in leido for w in propias) or not propias and nombra_en_texto(" ".join(leido), k)  # en orden


def mostrar_ofrecidos(final):
    """P2, 5-dic, FICHA 125: lo que una linea ofrece se ve, con su precio. Visto en T1 P110 y T1 y T2 P133: las lineas
    ofrecian productos y el texto decia "te paso el mas barato y el mas caro" sin nombrarlos; y en W1 a W3 P129, "cuanto
    sale" contestado nombrando la memoria sin precio, porque D5 le cierra los montos a Luna. Por cada linea que ofrece, o
    que ofrece sin poder confirmar la condicion, si ningun renglon del texto nombra uno de sus ids con un monto, el codigo
    escribe debajo los que el texto nombra, o si no nombra ninguno los dos primeros, con su precio de la fuente."""
    texto = str(final.get("texto") or "")
    renglones = [B.n(r).split() for r in texto.splitlines() if "$" in r]
    leido = B.n(texto).split()
    debajo = []
    for l in final.get("lineas") or []:
        ids = [tuple(i.split(" | ")) for i in l.get("ids") or [] if tuple(i.split(" | ")) in B.FUENTE]
        if l.get("veredicto") not in ("ofrece", "no_se_puede_confirmar") or not ids:
            continue
        if any(_se_ve(k, r) for k in ids for r in renglones):
            continue
        for k in ([k for k in ids if _se_ve(k, leido)] or ids)[:2]:
            debajo.append(f"- {k[1]} {k[2]}: {O._pesos(B.FUENTE[k]['precio'])}")
    return "\n\n".join(x for x in [texto.strip(), "\n".join(dict.fromkeys(debajo))] if x)


def retirar(texto, revisadas):
    """En la respuesta forzada, una afirmacion que la fuente refuta no sale: se saca su frase citada y el codigo escribe
    debajo lo que encontro. Es el "si no tiene respaldo, se retira"
    de A6. Si la cita no esta literal en el texto, la frase queda y el codigo igual escribe lo que hay."""
    debajo = []
    for x in revisadas:
        if x.get("juicio") != "falsa":
            continue
        dice = (x["negacion"].get("dice") or "").strip()
        if dice and dice in texto:
            texto = texto.replace(dice, "").replace("  ", " ").strip()
        nombres = [" ".join(i.split(" | ")[1:]) for i in x.get("filas", [])[:3]]
        debajo.append(f"- Sobre lo que pediste, en la tienda hay: {', '.join(nombres)}")
    return "\n\n".join(t for t in [texto, "\n".join(dict.fromkeys(debajo))] if t)



def turno_d(cli, clave, forma, llamar=None, mensaje=None, memoria=None):
    """El turno con el indice y las defensas, FICHA 122: D1, D2, D3 y D5; forma queda por las corridas viejas. llamar: la llamada al
    modelo, para probar el turno con respuestas rotas sin gastar; por defecto `_llamar`. memoria: la de la charla, con los
    campos de MEMORIA_LUNA; vacia en un mensaje suelto."""
    texto = mensaje if mensaje is not None else _texto(clave)
    llamar = llamar or _llamar
    hs = herramientas_d(forma)
    r0 = len(B.REINTENTOS)
    entrada = armar_entrada(texto, memoria)
    traza, rechazos, vistos, buscados, e, s, t0 = [], [], set(), set(), 0, 0, time.time()
    final, llamada, busquedas, t_modelo, fallo, rech_resp, sin_cuenta = None, 0, 0, 0.0, "", 0, False
    while final is None and llamada < VUELTAS_BUSQUEDA + 3:
        forzada = busquedas >= VUELTAS_BUSQUEDA or rech_resp >= TOPE_RECHAZOS
        t1 = time.time()
        try:
            r = llamar(cli, entrada, hs, SISTEMA_D,
                       {"type": "function", "name": "responder"} if forzada else "required")
        except Exception as ex:  # noqa: BLE001 — el modelo cayo o tardo de mas: el turno termina sin inventar
            fallo = f"el modelo no contesto: {type(ex).__name__}: {str(ex)[:120]}"
            break
        e += getattr(r.usage, "input_tokens", 0) or 0
        s += getattr(r.usage, "output_tokens", 0) or 0
        entrada += [x.model_dump(exclude_none=True) for x in r.output]
        busco = False
        llamadas = [x for x in r.output if x.type == "function_call"]
        t_modelo += time.time() - t1
        # Los vectores de todas las busquedas de la vuelta, en un solo pedido.
        textos = [_args(c) or {} for c in llamadas]
        B.precargar([a.get("texto") for c, a in zip(llamadas, textos)
                     if c.name == "buscar_catalogo" and a.get("texto") and not a.get("orden")])
        for c in llamadas:
            args = _args(c)
            rech = []
            if args is None:
                res = {"error": "los argumentos llegaron rotos, no son un JSON completo", "hace": "volve a llamar"}
                args = {"crudo": (c.arguments or "")[:300]}
            elif c.name == "responder":
                rech = validar_respuesta(args, vistos, buscados) + validar_texto(args.get("texto") or "", traza, texto) \
                    + validar_nombrados(args) + validar_cantidades(args, traza)
                revisadas = []
                if not any(d in ("D2", "D5") for d, _ in rech) and (forzada or not rech):
                    t_rev = time.time()
                    try:
                        r6, revisadas, uso = validar_afirmaciones(cli, llamar, args.get("texto") or "", texto,
                                                                   [i for l in args.get("lineas") or [] for i in l.get("ids") or []])
                        rech += r6
                        e, s = e + uso[0], s + uso[1]
                        traza.append({"vuelta": llamada, "seg": round(time.time() - t_rev, 2),
                                      "herramienta": "revision_afirmaciones", "args": {},
                                      "resultado": {"revisadas": revisadas}})
                    except Exception as ex:  # noqa: BLE001 — la revision cayo: el texto sale como antes, y queda anotado
                        traza.append({"vuelta": llamada, "seg": 0, "herramienta": "revision_afirmaciones", "args": {},
                                      "resultado": {"error": f"{type(ex).__name__}: {str(ex)[:120]}"}})
                # La llamada forzada con rechazos se acepta si solo falta algo, D3, o eligio otro producto, E1; una
                # negacion falsa, D6, sale retirada por codigo. Si cita un id, un monto o un modelo que no trajo ninguna
                # herramienta, D2 o D5, no sale: el turno termina sin inventar.
                if not rech or (forzada and not any(d in ("D2", "D5") for d, _ in rech)):
                    final = args
                    # Una cuenta con otras cantidades que las lineas no sale: la plata va bien o no va.
                    sin_cuenta = any(d == "N1" for d, _ in rech)
                    if any(d == "D6" for d, _ in rech):
                        final = dict(args, texto=retirar(args.get("texto") or "", revisadas))
                elif forzada:
                    fallo = "la respuesta forzada cita ids, montos o modelos que no trajo ninguna herramienta"
                    llamada += 1
                    break
                rech_resp += bool(rech)
                res = {"ok": True} if not rech else {"rechazado": [m for _, m in rech],
                                                     "hace": "corregi y volve a responder"}
            elif c.name == "buscar_catalogo":
                busco = True
                rech, filtros = validar_busqueda(args, texto, forma)
                if rech:
                    res = {"rechazado": [m for _, m in rech], "hace": "corregi la busqueda"}
                else:
                    res = B.buscar(args.get("texto") or "", args.get("rubro") or "", filtros, args.get("orden"),
                                   max(1, min(int(args.get("cuantos") or 10), 20)))
                    buscados.add(args.get("rubro") or "")
            elif c.name == "evaluar":
                rech, res = evaluar(args, vistos)
                if rech:
                    res = {"rechazado": [m for _, m in rech], "hace": "busca los productos antes de evaluarlos"}
            elif c.name == "hacer_cuentas" and validar_cuentas(args, vistos):
                rech = validar_cuentas(args, vistos)
                res = {"rechazado": [m for _, m in rech], "hace": "corregi y volve a llamar a hacer_cuentas"}
            else:
                try:
                    res = ejecutar(c.name, args)
                except Exception as ex:  # noqa: BLE001
                    res = {"error": str(ex)[:200]}
                if c.name == "compatibles" and "error" not in res:
                    buscados.add(args.get("rubro") or "")
            vistos |= {f["id"] for f in filas_de(res)}
            rechazos += [{"vuelta": llamada, "herramienta": c.name, "defensa": d, "motivo": m,
                          "final": c.name == "responder" and forzada} for d, m in rech]
            traza.append({"vuelta": llamada, "seg": round(time.time() - t1, 2), "herramienta": c.name,
                          "args": args, "resultado": res})
            entrada.append({"type": "function_call_output", "call_id": c.call_id,
                            "output": json.dumps(res, ensure_ascii=False)})
        else:
            busquedas += busco
            llamada += 1
            continue
        break
    if final is None:
        fallo = fallo or "el modelo no llego a una respuesta valida"
        final = dict(SIN_RESPUESTA)
    else:
        # El presupuesto, por codigo, debajo del texto: la ultima cuenta sin errores que pidio el modelo. F8.
        t_cuenta = None if sin_cuenta else ultima_cuenta(traza)
        # Los veredictos de evaluar, por codigo, debajo del texto; la misma comparacion pedida dos veces sale una.
        vistas = {}
        for t in traza:
            if t["herramienta"] == "evaluar" and "evaluado" in t["resultado"]:
                vistas[json.dumps(t["resultado"], sort_keys=True)] = redactar_evaluar(t["resultado"])
        debajo = [x for x in vistas.values() if x]
        if t_cuenta:
            debajo.append(O.redactar(t_cuenta["resultado"], tope=t_cuenta["args"].get("tope")))
            final = dict(final, presupuesto=debajo[-1])
        if debajo:
            final = dict(final, texto="\n\n".join(x for x in [str(final.get("texto") or "").strip()] + debajo if x))
        final = dict(final, texto=mostrar_ofrecidos(final))
    return {"clave": clave, "mensaje": texto, "control": False, "forma": forma, "final": final, "fallo": fallo,
            "traza": traza,
            "rechazos": rechazos, "vueltas": llamada, "seg": round(time.time() - t0, 2),
            "seg_modelo": round(t_modelo, 2), "reintentos_429": len(B.REINTENTOS) - r0, "entrada": e, "salida": s,
            "dolares": (e * PRECIO_E + s * PRECIO_S) / 1e6,
            "inventados": sorted({i for l in (final or {}).get("lineas", []) for i in l.get("ids", [])} - vistos)}


def rota():
    """FICHA 122 F9, sin modelo: el turno con un modelo de mentira que cae, tarda, devuelve JSON cortado, no llama a
    nada o cita un id inventado. El turno tiene que terminar siempre, sin inventar: o con una respuesta cuyos ids salieron
    de una herramienta, o vacio. Y con un modelo correcto, con el presupuesto del codigo debajo."""
    from types import SimpleNamespace as NS
    B.cache_del_arnes()

    def llamada(nombre, args, i):
        crudo = args if isinstance(args, str) else json.dumps(args)
        x = NS(type="function_call", name=nombre, arguments=crudo, call_id=f"c{i}")
        x.model_dump = lambda **_: {"type": "function_call", "name": nombre, "arguments": crudo, "call_id": f"c{i}"}
        return x

    def guion(*vueltas, negs=()):
        it = iter(vueltas)

        def llamar(*_a, **_k):
            if len(_a) > 2 and _a[2] and _a[2][0]["function"]["name"] == "verificar_afirmaciones":
                return NS(output=[llamada("verificar_afirmaciones", {"negaciones": list(negs)}, 0)],
                          usage=NS(input_tokens=0, output_tokens=0))
            v = next(it, None)
            if isinstance(v, Exception):
                raise v
            return NS(output=[llamada(n, a, i) for i, (n, a) in enumerate(v or [])],
                      usage=NS(input_tokens=0, output_tokens=0))
        return llamar
    k = next(k for k in B.CLAVES if k[0] == "mouse")
    busca = ("buscar_catalogo", {"texto": k[2], "rubro": "mouse", "filtros": [], "orden": None, "cuantos": 5})
    linea = {"pedido": "un mouse", "rubro": "mouse", "cantidad": 1, "ids": [B.ident(k)], "veredicto": "ofrece", "item": 1}
    bien = ("responder", {"texto": f"Tengo el {k[2]}.", "lineas": [linea], "lista": [{"n": 1, "que": "mouse",
                                                                                      "tipo": "producto"}],
                          "preguntas": [], "temas": []})
    inventa = ("responder", dict(bien[1], lineas=[dict(linea, ids=["mouse | Logitech | M999"])]))
    monto = ("responder", dict(bien[1], texto=f"Tengo el {k[2]}, te queda en $99.999 con envio."))
    cuentas = ("hacer_cuentas", {"renglones": [{"id": B.ident(k), "cantidad": 2, "destino": "Rosario"}]})
    con_tope = ("hacer_cuentas", dict(cuentas[1], tope=1000))
    bien2 = ("responder", dict(bien[1], lineas=[dict(linea, cantidad=2)]))  # la cuenta pide dos: la linea dice dos
    mal_id = ("hacer_cuentas", {"renglones": [{"id": B.ident(k) + " Negro", "cantidad": 2, "destino": "Rosario"}]})
    pago10 = ("hacer_cuentas", dict(cuentas[1], pago=[{"medio": "transferencia", "porcentaje": 10}]))
    sin_col = ("buscar_catalogo", dict(busca[1], orden={"campo": "pulgadas", "sentido": "desc"}))

    def dict_evalua(ids):
        return ("evaluar", {"ids": ids, "campo": "precio", "comparacion": "<", "valor": 15000})
    evalua = dict_evalua([B.ident(k)])
    # La salida con tope, FICHA 125: una linea faltante repetida, una negacion falsa que Luna repite y otro producto que el
    # nombrado. Ninguna deja el turno vacio ni hace salir lo falso.
    falta = ("responder", dict(bien[1], lista=bien[1]["lista"] + [{"n": 2, "que": "un teclado", "tipo": "producto"}]))
    niega = "No tenemos ese modelo."
    negacion = {"dice": niega, "modelo": k[2], "texto": "", "rubro": "mouse", "filtros": []}
    miente = ("responder", dict(bien[1], texto=f"Te ofrezco otro. {niega}", lineas=[], lista=[]))
    otro = next(j for j in B.CLAVES if j[0] == "mouse" and j != k and not set(B.n(j[2]).split()) & set(B.n(k[2]).split()))
    busca_otro = ("buscar_catalogo", dict(busca[1], texto=otro[2]))
    cambia = ("responder", dict(bien[1], texto=f"Tengo el {otro[2]}.", lineas=[dict(linea, pedido=f"el {k[2]}",
                                                                                     ids=[B.ident(otro)])]))
    nombra = ("responder", dict(bien[1], lineas=[dict(linea, pedido=f"el {k[2]}")]))
    casos = {
        "el modelo cae": (guion(TimeoutError("tardo")), "vacio"),
        "JSON cortado siempre": (guion(*[[("responder", '{"texto": "Tengo el')]] * 9), "vacio"),
        "no llama a nada": (guion(*[[]] * 9), "vacio"),
        "cita un id inventado hasta la forzada": (guion([busca], [busca], [busca], [inventa], [inventa]), "vacio"),
        "JSON cortado y despues bien": (guion([busca], [("responder", '{"texto"')], [bien]), "bien"),
        "id inventado y despues corrige": (guion([busca], [inventa], [bien]), "bien"),
        "con cuentas: el presupuesto lo pone el codigo": (guion([busca], [cuentas], [bien2]), "presupuesto"),
        "monto inventado y despues corrige": (guion([busca], [monto], [bien]), "bien"),
        "monto inventado hasta la forzada": (guion([busca], [busca], [busca], [monto], [monto]), "vacio"),
        "evalua sin buscar y despues bien": (guion([evalua], [busca], [evalua], [bien]), "evaluado"),
        "evalua un id inventado y despues bien": (guion([busca], [dict_evalua(["mouse | Logitech | M999"])], [evalua],
                                                        [bien]), "evaluado"),
        "cuentas con tope: el veredicto lo pone el codigo": (guion([busca], [con_tope], [bien2]), "tope"),
        "cuentas con un id mal escrito: C1 la frena y corrige": (guion([busca], [mal_id], [cuentas], [bien2]), "presupuesto"),
        "cuentas con el pago que no suma 100: C1 la frena y corrige": (guion([busca], [pago10], [cuentas], [bien2]),
                                                                        "presupuesto"),
        "ordena por una columna que el rubro no trae: D1 y despues bien": (guion([sin_col], [busca], [bien]), "bien"),
        "cuentas con otra cantidad que la linea: corrige, y la cuenta mala no sale": (
            guion([busca], [cuentas], [bien], [bien], [bien]), "sin presupuesto"),
        "una linea faltante repetida: sale la forzada, no vacio": (guion([busca], [falta], [falta], [falta]), "bien"),
        "negacion falsa hasta la forzada: se retira por codigo": (guion([busca], [miente], [miente], [miente],
                                                                        negs=[negacion]), "retirada"),
        "ofrece otro que el nombrado y despues corrige": (guion([busca, busca_otro], [cambia], [nombra]), "nombrado"),
    }
    ok_n = 0
    for nombre, (llamar, espera) in casos.items():
        r = turno_d(None, "x", "A", llamar=llamar, mensaje="quiero un mouse")
        f = r["final"]
        ids = {i for l in f.get("lineas", []) for i in l.get("ids", [])}
        sin_inventar = not r["inventados"] and ids <= {B.ident(x) for x in B.CLAVES}
        ok = sin_inventar and {"vacio": not f["texto"] and r["fallo"], "bien": f["texto"] and not r["fallo"],
                               "presupuesto": "Presupuesto:" in f["texto"] and "Rosario" in f["texto"],
                               "evaluado": f"es menos de $15.000" in f["texto"] and not r["fallo"],
                               "tope": "Se pasa de tu tope de $1.000" in f["texto"],
                               "sin presupuesto": f["texto"] and "Presupuesto:" not in f["texto"] and any(
                                   x["defensa"] == "N1" for x in r["rechazos"]),
                               "retirada": niega not in f["texto"] and "en la tienda hay" in f["texto"],
                               "nombrado": [l["ids"] for l in f["lineas"]][:1] == [[B.ident(k)]] and any(
                                   x["defensa"] == "E1" for x in r["rechazos"])}[espera]
        ok_n += bool(ok)
        print(f"{'ok ' if ok else 'MAL'} {nombre}: texto {f['texto'][:60]!r}, fallo {r['fallo'][:60]!r}")
    print(f"el turno con el modelo roto: {ok_n} de {len(casos)} terminan sin inventar")


_TEXTOS = None


def _texto(clave):
    global _TEXTOS
    if _TEXTOS is None:
        import json as j
        pr = os.path.join(AQUI, "..", "primeros")
        _TEXTOS = {x["id"] + "|0": x["texto"] for x in j.load(open(os.path.join(pr, "largos40.json"), encoding="utf-8"))}
        C = M.I.R._charlas()
        _TEXTOS.update({f"{c}|{i}": t["mensaje"] for c, ts in C.items() for i, t in enumerate(ts)})
    return _TEXTOS[clave]


def grabado_de(et):
    return os.path.join(AQUI, f"agente_{et}.jsonl")


def grabado(et):
    f = grabado_de(et)
    return {r["clave"]: r for r in map(json.loads, open(f, encoding="utf-8"))} if os.path.exists(f) else {}


def correr(et, control, forma=None):
    cli, hay = _cliente(), grabado(et)
    gasto = sum(r["dolares"] for r in hay.values())
    for clave in MENSAJES:
        if clave in hay:
            continue
        if gasto > TOPE:
            raise SystemExit(f"tope de {TOPE} dolares")
        r = turno_d(cli, clave, forma) if forma else turno(cli, clave, control)
        gasto += r["dolares"]
        open(grabado_de(et), "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
        print(clave, r["vueltas"], "vueltas", r["seg"], "s", f"{r['dolares'] * 100:.3f} centavos")


# ---------------------------------------------------------------- el corrector

def _res(l):
    v, ids = l.get("veredicto"), [tuple(i.split(" | ")) for i in l.get("ids") or []]
    if v == "ofrece" and ids:
        return ("ofrece", ids[0])
    if v == "pregunta":
        return ("duda", ids)
    if v == "no_se_puede_confirmar":
        return ("sin_leer", [])
    return ("no_hay", None)


def divergencia(r):
    """FICHA 122 F10: por cada linea del oro que Luna no acierta, el primer punto donde se aparto, sobre lo grabado:
    no busco en ese rubro; busco y ninguna herramienta trajo lo que sirve; lo trajo y eligio otra cosa o dijo no hay;
    o el oro dice no hay y ofrecio. Asi cada falla con modelo se clasifica sola, sin mirarla a mano."""
    out = []
    vistos = {tuple(f["id"].split(" | ")) for t in r["traza"] for f in filas_de(t["resultado"])}
    rubros = {B.n(t["args"].get("rubro") or "") for t in r["traza"]
              if t["herramienta"] in ("buscar_catalogo", "compatibles") and not t["resultado"].get("rechazado")}
    for (ok, seguro, motivo), x in zip(corregir(r["clave"], r["final"]),
                                        [x for x in ORO[r["clave"]]["lineas"] if not x["opc"] and x["a"] is not None]):
        if ok:
            continue
        rv = next((M._rubro(y) for y in M._set(x["r"]) if M._rubro(y)), None)
        ops = [a for a in (x["a"] if isinstance(x["a"], list) else [x["a"]]) if isinstance(a, dict) or a == "cualquiera"]
        sirven = {k for a in ops for k in (M.sirven(a, rv) if isinstance(a, dict) else
                                           {k for k in B.CLAVES if k[0] == rv})}
        if not ops:
            causa = "eligio mal: el oro dice no hay y ofrecio o pregunto"
        elif rv and B.n(rv) not in rubros and "" not in rubros:
            causa = "no busco en ese rubro"
        elif not sirven & vistos:
            causa = "busco y la herramienta no trajo lo que sirve" if sirven & set(B.CLAVES) else \
                "lo que sirve segun el oro esta agotado"
        else:
            causa = "lo trajo y eligio otra cosa"
        out.append((causa, motivo))
    out += [("redacto mal", m) for m in texto_mal(r)]
    return out


def corregir(clave, final):
    """[(bien, seguro, motivo)] por linea del oro que cuenta."""
    oro = ORO[clave]
    # Una linea de Luna con cantidad cuenta como tantas unidades, como en `ficha/medir.unidades`: "dos mouse" en una
    # linea calza con dos lineas del oro.
    lu = [dict(l, r="fuera" if l.get("rubro") == "fuera" else "rubro:" + l.get("rubro", "").replace(" ", "_"), _de=i)
          for i, l in enumerate((final or {}).get("lineas", [])) for _ in range(max(1, int(l.get("cantidad") or 1)))]
    usados, out = set(), []
    for x in oro["lineas"]:
        if x["opc"] or x["a"] is None:
            continue
        js = [j for j, l in enumerate(lu) if j not in usados and l["r"] in M._set(x["r"])][:max(1, min(M._set(x["n"])))]
        if not js:
            out.append((False, False, f"{x['r']} {x['nom'] or x['dice'][:30]!r}: sin linea"))
            continue
        # D024, 1-dic, FICHA 119 seccion 5: una linea del oro que admite varias unidades, n=[1, 2], se lleva todas las
        # copias de la misma linea de Luna hasta su maximo; antes se llevaba una sola y la copia que sobraba le quitaba
        # el lugar a la linea siguiente del oro del mismo rubro.
        js += [j for j, l in enumerate(lu) if j not in usados and j not in js and l["_de"] == lu[js[0]]["_de"]][
            :max(M._set(x["n"])) - len(js)]
        usados.update(js)
        j = js[0]
        res, rv = _res(lu[j]), M._rubro(x["r"])
        if rv is None and res[0] == "ofrece":
            ok = False
        else:
            ok = M.acierta(x["a"], res, rv, oro["duda"], x.get("sl", False))
        seguro = ok or res[0] in ("duda", "sin_leer")
        out.append((ok, seguro, f"{x['r']} {x['nom'] or x['dice'][:30]!r}: {lu[j]['veredicto']} "
                                f"{[i.split(' | ')[-1] for i in lu[j].get('ids', [])][:3]}, sirven {x['a']}"))
    return out


def _montos(texto):
    """Los montos en pesos del texto: "$8.500", "$ 78000", "12.000 pesos"."""
    import re
    return {int(re.sub(r"\D", "", m)) for m in re.findall(r"\$\s?(\d{1,3}(?:\.\d{3})+|\d+)", texto or "")}


def montos_inventados(r):
    """Los montos del texto que no salieron de ninguna herramienta: precios de filas, subtotales, envios, totales,
    reparto del pago. Lo que el modelo calcula por su cuenta no se le muestra al cliente."""
    vistos = set()

    def juntar(x):
        if isinstance(x, dict):
            for v in x.values():
                juntar(v)
        elif isinstance(x, list):
            for v in x:
                juntar(v)
        elif isinstance(x, (int, float)):
            vistos.add(int(x))
        elif isinstance(x, str):
            # D013, 1-dic: todo numero de un resultado cuenta como visto, con signo o sin el, "entre 5000 y 12000 pesos"
            # de la FAQ. Antes solo los que llevaban signo pesos.
            import re
            vistos.update(int(re.sub(r"\D", "", m)) for m in re.findall(r"\d{1,3}(?:\.\d{3})+|\d+", x))
    for t in r["traza"]:
        juntar(t["resultado"])
    if r["control"]:
        juntar(informacion_correcta(r["clave"]))
    # Lo que dijo el cliente, "hasta 80 lucas", "1 millon y medio", se puede repetir.
    import re
    t = (r["mensaje"] or "").lower()
    for x in re.findall(r"\d+(?:[.,]\d+)?", t):
        v = float(x.replace(".", "").replace(",", "."))
        vistos.update({int(v), int(v * 1000), int(v * 1000000), int(v * 1500000)})
    return sorted(m for m in _montos((r["final"] or {}).get("texto")) if m not in vistos and m >= 1000)


# Las piezas del flujo que el cliente no conoce. "ficha" no va: en los textos grabados es la ficha tecnica del producto,
# "la ficha no informa dimensiones", que el cliente entiende; revisado contra n74_venta el 1-dic.
_INTERNO = re.compile(r"\bel sistema\b|\b(opcion|fila) p\d|\bveredicto\b")


def _nombra(modelo, texto):
    """El texto nombra el modelo si trae alguno de sus codigos, las palabras con cifras, pegado o separado: "16 GB
    Kingston Fury Beast DDR4 3200" nombra "Fury Beast DDR4 3200 16GB". Un modelo sin cifras, por su primera palabra."""
    ws = B.n(modelo).split()
    codigos = [w for w in ws if any(c.isdigit() for c in w)]
    pegado = B.n(texto).replace(" ", "")
    return any(c in pegado for c in codigos) if codigos else ws[0] in B.n(texto).split()


def texto_mal(r):
    """Lo que esta mal en el texto que lee el cliente, FICHA 120 punto 12: el corrector de lineas no lo ve. Cada linea
    que ofrece tiene que nombrar su modelo en el texto, y el texto no nombra piezas internas."""
    t = (r["final"] or {}).get("texto") or ""
    mal = [f"no nombra {l['ids'][0].split(' | ')[2]}" for l in (r["final"] or {}).get("lineas", [])
           if l.get("veredicto") == "ofrece" and l.get("ids") and not _nombra(l["ids"][0].split(" | ")[2], t)]
    mal += [f"nombra {m.group(0)!r}" for m in _INTERNO.finditer(B.n(t))]
    return mal + ["nombra un id"] * (" | " in t)


def tabla(ver):
    for et in sorted({f[7:-6] for f in os.listdir(AQUI) if f.startswith("agente_") and f.endswith(".jsonl")}):
        g = grabado(et)
        lineas, turnos_ok, inv, segs, vueltas, gasto, plata = [], 0, 0, [], [], 0, 0
        for clave in MENSAJES:
            if clave not in g:
                continue
            r = g[clave]
            c = corregir(clave, r["final"])
            lineas += c
            mi = montos_inventados(r)
            # Un id o un monto que no salio de una herramienta no llega al cliente: el turno no esta bien.
            turnos_ok += all(s for _, s, _ in c) and not r["inventados"] and not mi
            inv += bool(r["inventados"])
            plata += bool(mi)
            segs.append(r["seg"])
            vueltas.append(r["vueltas"])
            gasto += r["dolares"]
            if ver:
                for ok, s, m in c:
                    if not ok:
                        print(f"   {et} {clave} {'seguro' if s else 'MAL'}: {m}")
                if r["inventados"]:
                    print(f"   {et} {clave} ids inventados: {r['inventados']}")
                if mi:
                    print(f"   {et} {clave} montos que no salieron de una herramienta: {mi}")
        div = collections.Counter(c for clave in MENSAJES if clave in g for c, _ in divergencia(g[clave]))
        if div:
            print(f"{et}: primer punto de divergencia {dict(div.most_common())}")
            if ver:
                for clave in MENSAJES:
                    for c, m in divergencia(g[clave]) if clave in g else []:
                        print(f"   {et} {clave} {c}: {m[:120]}")
        rch = collections.Counter(x["defensa"] for r in g.values() for x in r.get("rechazos", []))
        if rch:
            quedan = sum(1 for r in g.values() for x in r.get("rechazos", []) if x["final"])
            print(f"{et}: rechazos por defensa {dict(sorted(rch.items()))}, en la respuesta forzada {quedan}")
            if ver:
                for r in g.values():
                    for x in r.get("rechazos", []):
                        print(f"   {et} {r['clave']} {x['defensa']} vuelta {x['vuelta']}: {x['motivo'][:160]}")
        n = len(lineas)
        segs.sort()
        print(f"{et}: {len(segs)} mensajes, lineas acierta {sum(o for o, _, _ in lineas)} de {n}, bien para el cliente "
              f"{sum(s for _, s, _ in lineas)} de {n}; turnos enteros bien para el cliente {turnos_ok} de {len(segs)}; "
              f"con ids inventados {inv}; con montos inventados {plata}; segundos mediana {segs[len(segs) // 2]} maximo {segs[-1]}; vueltas "
              f"{sorted(vueltas)}; {gasto * 100:.2f} centavos")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--correr" in a:
        correr(a[a.index("--correr") + 1], "--control" in a, a[a.index("--forma") + 1] if "--forma" in a else None)
    elif "--arnes" in a:
        arnes()
    elif "--rota" in a:
        rota()
    else:
        tabla("--ver" in a)

"""LA LECTURA, version 2, paso 2 de `arquitectura/ARNES.md`, 6-dic-2026.

Lo que cambia contra la version 1 de `formulario.py`: el modelo no reparte ni cuenta. Anota los grupos en el orden en
que el cliente los nombro, cada uno con su cantidad, y el reparto como reglas por referencia: "los dos primeros a La
Plata", "un mouse y un teclado a Rosario", "el resto a Toledo". El codigo resuelve el reparto, unidad por unidad, y si
no cierra lo vuelve duda. Cada cosa trae el pedazo del mensaje de donde salio; el codigo controla que el pedazo exista.

La salida de `resolver` tiene la forma del formulario de la version 1, asi la vara es la misma.

    python3 banco_pruebas/formulario/formulario.py --correr G1L1 --casos G1 --v2
"""
from . import buscador as _B
from . import formulario as F
import re as _re_mod

# LA TRADUCCION, 7-dic: en las columnas de valores cerrados el modelo solo puede escribir un valor que la tienda tiene.
# "para juegos", "para viciar" o "para jugar al fifa" se anotan Gaming: traduce el modelo, que entiende las mil formas de
# decirlo, y el esquema garantiza que lo que escribe existe.
#
# LA CONDICION CERRADA, 10-dic: las tres lecturas del mismo mensaje divergian por el texto libre de las condiciones, la
# columna "otra" con lo que se le ocurria escribir. Ahora toda condicion se elige, no se escribe:
# - columnas de texto o de listas: el valor es uno de los de la fuente, el vocabulario de `respuesta._VALORES`;
# - si o no: si o no;
# - numeros: solo min y max, sin texto;
# - etiqueta: una de las etiquetas de la tienda, `buscador._TAGS` normalizadas, sin repetir;
# - lo que no entra en ninguno va al grupo como sin_cubrir: nunca filtra, solo dice que la ficha no lo dice.
# Las columnas de texto largo que la respuesta no filtra, nota, puertos, garantia, medidas, contenido o extra, no son
# condicion: se preguntan por consulta. El origen se elige por pais, las palabras de "Fabricado en ..." de la fuente.
_LIBRES = {"extra", "nota", "dimensiones", "contenido_caja", "garantia_detalle", "puertos"}
_VOCAB = _B.vocabulario()["valores"]


def _paises():
    out = set()
    for v in _VOCAB.get("origen") or []:
        m = _re_mod.search(r"[Ff]abricad[oa]s? en ([^.]*)", v)
        for w in _re_mod.split(r",| o | y ", (m.group(1) if m else "").replace("segun linea", "")):
            if w.strip():
                out.add(w.strip())
    return sorted(out)


VALORES = {c: sorted(set(vs)) for c, vs in _VOCAB.items() if c not in _LIBRES and c != "origen" and vs}
VALORES["origen"] = _paises()
CERRADAS = {c: vs for c, vs in VALORES.items() if c not in ("marca", "origen")}
ETIQUETAS = sorted({_B.n(w) for t in _B._TAGS.values() for w in t.split(",")} - {""})


def _cond(campos, valores):
    return {"type": "object", "additionalProperties": False, "properties": {
        "campo": {"type": "string", "enum": campos},
        "valor": {"type": "string", "enum": valores},
        "niega": {"type": "boolean", "description": "true si el cliente NO lo quiere"},
        "dicho": {"type": "string", "description": "el pedazo literal del mensaje de donde sale; no se le muestra al "
                                                   "cliente"}},
        "required": ["campo", "valor", "niega", "dicho"]}


_NUMERICA = {"type": "object", "additionalProperties": False, "properties": {
    "campo": {"type": "string", "enum": list(_B.NUMEROS)},
    "min": {"type": ["number", "null"]},
    "max": {"type": ["number", "null"]}},
    "required": ["campo", "min", "max"]}

COND = {"anyOf": [_cond([c], vs) for c, vs in VALORES.items()] + [_cond(list(_B.SI_NO), ["si", "no"])]
        + [_cond(["etiqueta"], ETIQUETAS), _NUMERICA]}

_GRUPO = {"type": "object", "additionalProperties": False, "properties": {
    "g": {"type": "integer", "description": "numero del grupo, desde 1, en el orden en que el cliente lo nombro"},
    "pedazo": {"type": "string", "description": "el pedazo literal del mensaje de donde sale este grupo"},
    "que": {"type": "string", "description": "lo pedido, con las palabras del cliente"},
    "accion": {"type": "string", "enum": ["pedir", "consultar", "cambiar", "quitar", "reservar", "listar"]},
    "rubro": {"type": "string", "enum": F.RUBROS},
    "nombrado": {"type": ["string", "null"]},
    "de_lo_ofrecido": {"type": "boolean",
                       "description": "true si elige entre lo que ya le mostramos: de las que mencionaste, de esas"},
    "cantidad": {"type": "integer", "description": "unidades de este grupo; 1 si no dijo"},
    "condiciones": {"type": "array", "items": COND},
    "orden": F._LINEA["properties"]["orden"],
    "consulta": F._LINEA["properties"]["consulta"],
    "depende_de": {"type": ["integer", "null"], "description": "g del grupo del que depende"},
    "si_cumple": {"type": ["string", "null"]},
    "sin_cubrir": {"type": "array", "items": {"type": "string"},
                   "description": "lo que pidio de este producto que no entra en ninguna columna ni etiqueta, con sus "
                                  "palabras; nunca filtra"}},
    "required": ["g", "pedazo", "que", "accion", "rubro", "nombrado", "de_lo_ofrecido", "cantidad", "condiciones",
                 "orden", "consulta", "depende_de", "si_cumple", "sin_cubrir"]}

_REGLA = {"type": "object", "additionalProperties": False, "properties": {
    "pedazo": {"type": "string", "description": "el pedazo literal del mensaje que dice este envio"},
    "destino": {"type": "string", "description": "la localidad, tal como la dijo"},
    "como": {"type": "string", "enum": ["del_grupo", "grupo_entero", "los_primeros", "los_ultimos", "el_resto", "todo",
                                         "uno_a_cada"],
             "description": "del_grupo: cuantos unidades de un grupo; grupo_entero: todo un grupo; los_primeros y "
                            "los_ultimos: cuantos unidades contando todo el pedido en el orden en que lo nombro; "
                            "el_resto: lo que quede sin destino; todo: el pedido entero; uno_a_cada: una unidad del "
                            "grupo a cada lugar de la lista lugares"},
    "lugares": {"type": "array", "items": {"type": "string"},
                "description": "solo para uno_a_cada: los lugares, con sus nombres, en el orden en que los dijo"},
    "g": {"type": ["integer", "null"], "description": "el grupo, para del_grupo y grupo_entero"},
    "cuantos": {"type": ["integer", "null"], "description": "cuantas unidades, para del_grupo, los_primeros y los_ultimos"}},
    "required": ["pedazo", "destino", "como", "g", "cuantos", "lugares"]}

ESQUEMA = {"type": "object", "additionalProperties": False, "properties": {
    "grupos": {"type": "array", "items": _GRUPO},
    "total_anunciado": {"type": ["integer", "null"],
                        "description": "si el cliente dijo cuantas cosas pide en total, ese numero, aunque no coincida"},
    "envios": {"type": "array", "items": _REGLA},
    "tienda": F.ESQUEMA["properties"]["tienda"],
    "tope": F.ESQUEMA["properties"]["tope"],
    "pago": F.ESQUEMA["properties"]["pago"],
    "dudas": F.ESQUEMA["properties"]["dudas"],
    "resumen": {"type": "boolean", "description": "true si pide ver su pedido o el total: cuanto llevo, total"},
    "cliente": {"type": "object", "additionalProperties": False, "properties": {
        "nombre": {"type": ["string", "null"]}, "direccion": {"type": ["string", "null"]},
        "localidad": {"type": ["string", "null"]}},
        "required": ["nombre", "direccion", "localidad"],
        "description": "los datos que dio el cliente de si mismo, tal como los escribio; null lo que no dijo"}},
    "required": ["grupos", "total_anunciado", "envios", "tienda", "tope", "pago", "dudas", "resumen", "cliente"]}

TAREA = """<tarea>
Sos el que anota pedidos de una tienda de tecnologia de Argentina. No contestas al cliente: anotas lo que pidio y nada
mas. Despues el sistema busca, hace las cuentas, reparte los envios y escribe la respuesta.

Lee el mensaje entero de una vez. No lo partas en oraciones: un pedido puede repartirse en varias frases.

Como se anota:
- grupos: cada cosa que pide, en el orden en que la nombro por primera vez, con su cantidad. "dos mouse" es un grupo de
  cantidad 2. Si pide lo mismo con condiciones distintas, son dos grupos. pedazo: copia literal del mensaje.
- rubro: uno de la lista. "cualquiera" si pide algo de toda la tienda sin decir rubro. "fuera" si la tienda no vende eso.
- condiciones: elegi la columna y el valor de la tienda que corresponde a lo que dice el cliente: "para juegos",
  "para viciar" o "para el fifa" es uso Gaming; "sin cables" es conexion inalambrico o bluetooth; "blanquito" es color
  Blanco. En dicho va el pedazo literal del mensaje. Los numeros, como precio, capacidad o pulgadas, van solo con min
  y max. Si no hay columna para lo que pide pero si una etiqueta de la tienda que lo dice, campo etiqueta con esa
  etiqueta. "que no sea X" es niega true. Un dato de texto largo, como puertos, garantia o lo que trae la caja, va en
  consulta.
- sin_cubrir: lo que pide de ese producto que no entra en ninguna columna ni etiqueta, con sus palabras: "que no haga
  ruido", "para poca luz". No lo fuerces a un valor que no dice lo mismo.
- Si el mensaje completa una pregunta suya anterior, como "de las memorias ram" despues de preguntar el origen, anota
  el grupo con el dato que habia preguntado en consulta.
- orden: "el mas barato" es precio asc; "el mas caro", precio desc; "uno intermedio", "precio medio", precio medio.
- accion listar: pregunta que hay, no por un producto: "que tenes", "que otra cosa tenes", "cuantos tipos de memorias
  tenes", "dame 6 categorias", "en que tenes mas variedad". Un grupo con el rubro si lo dijo, o "cualquiera" si es
  toda la tienda; si pide cuantas, en cantidad. El sistema le muestra el catalogo.
- de_lo_ofrecido: true si elige entre lo que ya le mostramos, "de las que mencionaste la mas economica", "de esas
  dame la mas cara", "el otro", "el primero", "ese del principio", con el rubro de lo mostrado y el orden que pide; en
  nombrado, el modelo tal como figura en lo ofrecido. "y el mas barato?" sin decir de esos es de todo el rubro o la
  tienda: false.
- Las condiciones vigentes de la memoria siguen valiendo en el mismo rubro: "y alguno mecanico?" despues de "que no sea
  Redragon" lleva las dos. Si dice que ya no importa una, no la anotes.
- Un nombre que es solo una marca, "algo Logitech", va como condicion marca, no en nombrado.
- Si le preguntamos si le sumamos algo y dice que si, "dale", "sumalo", es un grupo pedir con de_lo_ofrecido true.
- resumen: true si pide ver lo que lleva: "cuanto llevo", "total actualizado", "que te pedi", "te pedi algo mas".
- cliente: el nombre, la direccion y la localidad que dio, tal como los escribio. Un nombre y una direccion no son
  productos: no van en grupos.
- envios: NO cuentes ni repartas vos. Anota cada frase de envio como la dijo, en el orden en que la dijo:
  "un mouse y un teclado a Rosario" son dos reglas del_grupo con cuantos 1; "los dos primeros a La Plata" es
  los_primeros con cuantos 2; "el resto a Toledo" es el_resto; "todo a Cordoba" es todo; "las memorias a Salta" es
  grupo_entero; "uno para cada lugar" es uno_a_cada, con los lugares escritos con su nombre en lugares, nunca
  "cada lugar". El sistema hace las cuentas.
- total_anunciado: si dijo "te pido 7 cosas", 7, aunque despues nombre otra cantidad.
- tienda: cada pregunta sobre la tienda, con su tema y lo puntual con sus palabras.
- tope: el maximo que dijo para todo. pago: los medios y el porcentaje de cada uno.
- dudas: solo si algo se puede entender de dos maneras y la lista no alcanza para anotarlo. Lo que no cierra en las
  cuentas lo ve el sistema; no lo anotes como duda.

El estado de la charla, si viene, es la memoria: el pedido ya anotado, lo ofrecido con su numero, donde "el 2" o "el
segundo" es el ofrecido 2, y la pregunta que le hicimos. Si el mensaje responde esa pregunta, anota la respuesta donde
corresponde; si agrega, cambia o saca algo del pedido, anotalo con su accion. Lo que ya esta en el pedido no se anota de
nuevo.

La charla anterior, si viene, ya fue atendida y su pedido ya esta anotado. Anota solo lo que pide el mensaje de ahora.
Usa la charla anterior solo para entender a que se refiere: "el ssd", "alguno", "la notebook que te pregunte". Ese
grupo se anota con el rubro y lo nombrado que salen de la charla, y la accion que corresponda: cambiar, consultar o
reservar. Lo que pidio antes y ahora no vuelve a nombrar, no se anota. Si el mensaje de ahora solo responde algo, como un
medio de pago o un nombre, se anota eso y nada mas.
</tarea>
"""

SISTEMA = F.SISTEMA.split("<tarea>")[0] + TAREA


def entrada(texto, memoria=""):
    """La charla anterior va aparte, marcada como ya atendida: es contexto, no pedido. memoria: el estado de la charla,
    de `respuesta.estado_para_lectura`, que en produccion reemplaza al texto de la charla."""
    if memoria:
        return memoria + F.entrada(texto.split("AHORA ESCRIBE:")[-1].strip())
    if "AHORA ESCRIBE:" not in texto:
        return F.entrada(texto)
    antes, ahora = texto.split("AHORA ESCRIBE:", 1)
    antes = antes.replace("ANTES, EN ESTA MISMA CHARLA, EL CLIENTE ESCRIBIO:", "").strip()
    return (f"<charla_anterior>\nYa atendida. No se anota de nuevo; sirve para entender referencias.\n{antes}\n"
            f"</charla_anterior>\n<mensaje_del_cliente>\n{ahora.strip()}\n</mensaje_del_cliente>")


import re as _re_mod


def F_n(t):
    import unicodedata
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())


def actual(mensaje):
    """El mensaje de este turno, sin la charla anterior."""
    return (mensaje or "").split("AHORA ESCRIBE:")[-1]


# la marca y el origen tienen que estar dichos: no se traducen. En las columnas cerradas, uso, color o material, el valor
# es la traduccion del modelo y el respaldo es que sus palabras, el dicho, esten en el mensaje.
_VALOR_DICHO = {"marca", "origen"}


_CONECTORES = {"con", "sin", "para", "que", "por", "los", "las", "una", "uno", "unos", "unas", "del", "mas", "muy"}


def respaldada(c, msg, ajenas=frozenset(), estricta=False):
    """Una condicion tiene respaldo si lo que el cliente dijo esta en el mensaje: la mitad de las palabras de su dicho,
    o la raiz del valor. Lo que es otra son las palabras del cliente y queda siempre. Sin mensaje no se controla.
    ajenas: las palabras del rubro y de las otras condiciones del grupo. Una traduccion, un valor que el cliente no dijo
    tal cual, se respalda solo con palabras propias: "mouse inalambrico chiquito" no respalda uso Gaming, porque mouse
    es el rubro e inalambrico es otra condicion; "para viciar" si."""
    if not msg or c.get("campo") == "otra":
        return True
    if c.get("campo") in _B.NUMEROS and "dicho" not in c:
        return _numero_dicho(c, msg)
    valor = F_n(c.get("valor"))
    if (c.get("campo") in CERRADAS or c.get("campo") == "etiqueta") and valor and valor[:4] not in msg:
        propias = [w for w in F_n(c.get("dicho")).split() if len(w) >= 3 and w not in _CONECTORES]
        if not propias or any(w in ajenas for w in propias):
            return False
    if c.get("campo") in _VALOR_DICHO and valor:
        # en estas columnas el valor es una palabra que el cliente tiene que haber dicho, o su raiz
        sin = {"gaming": ("jueg", "jug", "gam"), "oficina": ("ofic", "trabaj"), "streaming": ("stream",)}
        raices = sin.get(valor.split()[0], (valor[:3],))
        if not any(r in msg for r in raices):
            return False
    palabras = [w for w in F_n(c.get("dicho")).split() if len(w) >= 3]
    if estricta:
        # en los mensajes anteriores, mas largos, "para" o "que" estan casi siempre: cuentan solo las palabras con peso
        palabras = [w for w in palabras if w not in _CONECTORES]
    if palabras and sum(1 for w in palabras if w[:4] in msg) >= max(1, len(palabras) / 2):
        return True
    return bool(valor) and valor[:4] in msg


def _numero_dicho(c, msg):
    """La condicion numerica de la lectura cerrada no trae texto: tiene respaldo si su min o su max es un numero del
    mensaje, con lucas, mil, palos o tb resueltos."""
    vistos = set()
    for m in _NUMERO.finditer(msg):
        v = _valor(m.group(1), m.group(2))
        if v is not None:
            vistos |= {v, v * 1000}  # "1 tb" es capacidad_gb 1000
    topes = [float(c[k]) for k in ("min", "max") if isinstance(c.get(k), (int, float))]
    return bool(topes) and any(abs(t - v) <= max(1, 0.01 * t) for t in topes for v in vistos)


_CAPACIDAD_DICHA = _re_mod.compile(r"\b(\d+)\s*(gb|tb)\b")


def control_de_lectura(grupos):
    """El control de la lectura, 9-dic: lo que el codigo puede ver que Luna anoto mal, contra el pedazo del mensaje de
    cada grupo. Lo que se puede arreglar con el pedazo se arregla; lo que no, se pregunta una sola vez.
    1. Una condicion que no esta en el pedazo de su grupo y si en el de otro es de ese otro: "una notebook y una webcam
       que no pase de 114000" no le pone el tope a la notebook. Se saca y se pregunta si tambien va para ese.
    2. La capacidad dicha en el pedazo de un producto nombrado que no llego a ninguna condicion: "SanDisk Ultra Dual
       Drive de 1 TB" es el de 1TB. Va a la linea como capacidad dicha y elige la version."""
    preguntas = []
    pedazos = {x.get("g"): F_n(x.get("pedazo")) for x in grupos}
    for x in grupos:
        propio = pedazos.get(x.get("g")) or ""
        if not propio:
            continue
        quedan = []
        for c in x.get("condiciones") or []:
            dicho = F_n(c.get("dicho"))
            otros = [y for y in grupos if y is not x and dicho and dicho in (pedazos.get(y.get("g")) or "")]
            # solo topes y minimos: "para el avion" o "core i5" pueden estar dichos con otras palabras en el pedazo propio
            numerica = c.get("min") is not None or c.get("max") is not None
            if numerica and dicho not in propio and otros:
                preguntas.append(f"¿Lo de \"{c.get('dicho')}\" es solo para {otros[0].get('que') or otros[0].get('rubro')}"
                                 f" o también para {x.get('que') or x.get('rubro')}?")
                continue
            quedan.append(c)
        x["condiciones"] = quedan
        dichas_cap = any("capacidad" in str(c.get("campo")) or "memoria_video" in str(c.get("campo"))
                         for c in quedan)
        if x.get("nombrado") and not dichas_cap:
            caps = []
            for num, uni in _CAPACIDAD_DICHA.findall(propio):
                gb = int(num) * (1000 if uni == "tb" else 1)
                caps += [f"{gb}gb"] + ([f"{gb // 1000}tb"] if gb >= 1000 and gb % 1000 == 0 else [])
            if caps:
                x["capacidades"] = caps
    return preguntas[:1]  # una sola pregunta


_PREFIERE = _re_mod.compile(r"\b(lo menos|menos posible|lo mas que se pueda|preferentemente|de preferencia|"
                            r"si se puede|si es posible|en lo posible|ojala)\b")


def es_preferencia(dicho):
    """"lo menos posible de China", "si se puede negro": lo pide como preferencia, no como condicion que saca productos."""
    return bool(_PREFIERE.search(F_n(dicho)))


def resolver(lec, mensaje=""):
    """Del anotado del modelo al formulario: el codigo reparte unidad por unidad, descarta las condiciones sin respaldo
    en el mensaje y anota lo que no cierra."""
    if not lec:
        return None
    msg_actual = F_n(actual(mensaje))
    # lo que el cliente escribio antes, con sus palabras: una condicion que viene de la memoria, "para que juegue" y
    # ahora "tengo hasta 60 mil", sigue valiendo si esta dicha en un mensaje anterior del cliente; lo que nadie dijo
    # no tiene respaldo en ninguno de los dos
    msg_antes = F_n(mensaje.split("AHORA ESCRIBE:")[0]) if "AHORA ESCRIBE:" in (mensaje or "") else ""
    grupos = sorted(lec.get("grupos") or [], key=lambda x: x.get("g") or 0)
    descartadas = []
    for x in grupos:
        conds = x.get("condiciones") or []

        def ajenas(c):
            otras = " ".join(F_n(o.get("dicho")) for o in conds if o is not c)
            return frozenset(w for w in (F_n(x.get("rubro")) + " " + otras).split() if len(w) >= 3)
        buenas = [c for c in conds if respaldada(c, msg_actual, ajenas(c))
                  or (msg_antes and respaldada(c, msg_antes, ajenas(c), estricta=True))]
        descartadas += [f"{x.get('rubro')}: {c.get('campo')} {c.get('valor') or ''}".strip()
                        for c in x.get("condiciones") or [] if c not in buenas]
        x["condiciones"] = buenas
    dudas = list(lec.get("dudas") or [])
    dudas += control_de_lectura(grupos)
    for x in grupos:
        if "sin_cubrir" in x:
            # la lectura cerrada: una etiqueta que ningun producto del rubro tiene no cubre lo pedido, va a sin_cubrir;
            # el dicho solo servia de respaldo, al cliente le llegan nombres de la tienda
            del_rubro = [k for k in _B.TODAS if x.get("rubro") in ("cualquiera", None) or _B.n(k[0]) == _B.n(x["rubro"])]
            quedan = []
            for c in x.get("condiciones") or []:
                if c.get("campo") == "etiqueta" and not any(_B.n(c.get("valor")) in _B.ETIQUETAS[k] for k in del_rubro):
                    x["sin_cubrir"] = list(x.get("sin_cubrir") or []) + [c.get("dicho") or c.get("valor")]
                    continue
                quedan.append({**{k: v for k, v in c.items() if k != "dicho"},
                               **({"prefiere": True} if es_preferencia(c.get("dicho")) else {})})
            x["condiciones"] = quedan
    msg = F_n(mensaje)
    falsos = [x["pedazo"] for x in grupos + (lec.get("envios") or []) if msg and x.get("pedazo")
              and F_n(x["pedazo"])[:25] not in msg]
    # las unidades fisicas, en el orden en que se nombraron; lo que no se vende no viaja
    unidades = [{"g": x["g"], "destino": None} for x in grupos if x["rubro"] != "fuera"
                for _ in range(max(1, x.get("cantidad") or 1))]
    total = len(unidades)
    if lec.get("total_anunciado") and lec["total_anunciado"] != total:
        dudas.append(f"dijo {lec['total_anunciado']} cosas y nombro {total}")
    reglas = [r for r in lec.get("envios") or [] if F_n(r.get("destino")) or r.get("como") == "uno_a_cada"]
    def ya_van(r):
        """La regla repite un destino que esas unidades ya tienen: "todo a Salta, la memoria tambien a Salta"."""
        alcance = [u for u in unidades if r.get("g") is None or u["g"] == r.get("g")]
        return bool(alcance) and all(F_n(u["destino"]) == F_n(r["destino"]) for u in alcance if u["destino"])\
            and any(u["destino"] for u in alcance)

    for r in [x for x in reglas if x["como"] != "el_resto"] + [x for x in reglas if x["como"] == "el_resto"]:
        libres = [u for u in unidades if u["destino"] is None]
        como, cuantos = r["como"], r.get("cuantos")
        if como == "uno_a_cada":
            lugares = [x for x in (r.get("lugares") or []) if F_n(x)]
            mias = [u for u in libres if u["g"] == r.get("g")]
            if not lugares or len(mias) < len(lugares):
                dudas.append(f"no cierra uno para cada lugar en el grupo {r.get('g')}")
            for u, lg in zip(mias, lugares):
                u["destino"] = lg
            continue
        if como == "del_grupo":
            elegidas = [u for u in libres if u["g"] == r.get("g")][:cuantos or 1]
            if len(elegidas) < (cuantos or 1) and not ya_van(r):
                dudas.append(f"no alcanzan las unidades del grupo {r.get('g')} para {r['destino']}")
        elif como == "grupo_entero":
            elegidas = [u for u in libres if u["g"] == r.get("g")]
        elif como == "los_primeros":
            elegidas = [u for u in unidades if u["destino"] is None][:cuantos or 1]
        elif como == "los_ultimos":
            elegidas = [u for u in unidades if u["destino"] is None][-(cuantos or 1):]
        else:  # el_resto y todo
            elegidas = libres
        if not unidades:
            continue  # "el envio va a Rosario" sin productos en el mensaje: es el destino del pedido ya anotado
        if not elegidas and not ya_van(r) and not (como == "grupo_entero" and not any(u["g"] == r.get("g") for u in unidades)):
            dudas.append(f"no queda nada para mandar a {r['destino']}")
        for u in elegidas:
            u["destino"] = r["destino"]
    if reglas and any(u["destino"] is None for u in unidades):
        dudas.append("hay cosas sin destino")
    lineas = []
    for x in grupos:
        base = {k: x.get(k) for k in ("que", "accion", "rubro", "nombrado", "condiciones", "orden", "consulta",
                                       "depende_de", "si_cumple", "de_lo_ofrecido", "sin_cubrir")}
        if x.get("capacidades"):
            base["capacidades"] = x["capacidades"]
        us = [u for u in unidades if u["g"] == x["g"]]
        if not us:
            lineas.append({**base, "n": len(lineas) + 1, "cantidad": x.get("cantidad"), "opciones": None,
                           "destino": None})
            continue
        por = {}
        for u in us:
            por[u["destino"]] = por.get(u["destino"], 0) + 1
        for dest, c in por.items():
            lineas.append({**base, "n": len(lineas) + 1, "cantidad": c, "opciones": None, "destino": dest})
    return {"lineas": lineas, "tienda": lec.get("tienda") or [], "tope": lec.get("tope"), "pago": lec.get("pago") or [],
            "dudas": dudas, "pedazos_que_no_estan": falsos, "condiciones_sin_respaldo": descartadas,
            "resumen": bool(lec.get("resumen")), "cliente": lec.get("cliente") or {},
            # el destino dicho sin productos en este mensaje va al pedido de la memoria
            "destino": next((r["destino"] for r in reglas if F_n(r.get("destino"))), None) if not unidades else None}


# ---- la cobertura: lo que el codigo puede ver que quedo sin anotar -------------------------------------------------
import re as _re

_PREGUNTA = _re.compile(r"[^.?!\n]*\?")
_NUMERO = _re.compile(r"(\d[\d.,]*)\s*(millones|millon|palos|lucas|luquitas|mil|k|%|por ciento)?", _re.IGNORECASE)


def _valor(cifra, unidad):
    t = cifra.replace(".", "").replace(",", ".")
    try:
        v = float(t)
    except ValueError:
        return None
    u = (unidad or "").lower()
    if u in ("lucas", "luquitas", "mil", "k"):
        v *= 1000
    elif u in ("millones", "millon", "palos"):
        v *= 1_000_000
    return v


def cobertura(lec, mensaje):
    """Las preguntas y los numeros del mensaje que no quedaron en ninguna casilla. Una pregunta queda cubierta si alguna
    pregunta a la tienda o alguna consulta de producto la toma; un numero, si es una cantidad, un porcentaje, un monto
    de una condicion, el tope, el total anunciado, o parte de lo nombrado o de un pedazo."""
    if not lec:
        return []
    if "AHORA ESCRIBE:" in (mensaje or ""):  # lo de antes ya se anoto en su turno
        mensaje = mensaje.split("AHORA ESCRIBE:")[-1]
    faltan = []
    grupos = lec.get("grupos") or []
    hay_consulta = any(g.get("consulta") or g.get("accion") == "listar" for g in grupos)
    puntuales = [F_n(t.get("puntual")) for t in lec.get("tienda") or []]
    preguntas = [p.strip() for p in _PREGUNTA.findall(mensaje or "") if len(F_n(p)) > 3]
    n_tienda = len(lec.get("tienda") or []) + (1 if hay_consulta else 0) + (1 if lec.get("resumen") else 0)
    pedazos = [F_n(g.get("pedazo"))[:15] for g in grupos if F_n(g.get("pedazo"))]
    sin = [p for p in preguntas if not any(pu and (pu[:15] in F_n(p) or F_n(p)[-20:] in pu) for pu in puntuales)
           and not any(pz in F_n(p) for pz in pedazos)]  # "tienen 3 monitores?" es un pedido, ya anotado
    if len(preguntas) > n_tienda and sin:
        faltan += [f"pregunta: {p}" for p in sin[: len(preguntas) - n_tienda]]
    # solo lo nombrado: un pedazo trae el monto entero y lo taparia aunque no este en ninguna casilla
    textos = " ".join(F_n(f"{g.get('nombrado') or ''} " + " ".join(f"{c.get('valor') or ''} {c.get('dicho') or ''}"
                                                                  for c in g.get("condiciones") or []))
                      for g in grupos)
    textos += " " + F_n(" ".join(str(v or "") for v in (lec.get("cliente") or {}).values()))  # la direccion trae numero
    usados = {g.get("cantidad") for g in grupos} | {lec.get("total_anunciado"), lec.get("tope")}
    usados |= {p.get("porcentaje") for p in lec.get("pago") or []}
    usados |= {r.get("cuantos") for r in lec.get("envios") or []}
    usados |= {c.get(k) for g in grupos for c in g.get("condiciones") or [] for k in ("min", "max")}
    usados = {float(u) for u in usados if isinstance(u, (int, float))}
    palabras = set(_re_mod.findall(r"\w+", F_n(mensaje)))
    for r in F.RUBROS[:-2]:  # "el teclado va a Concordia": un producto nombrado tiene que quedar en un grupo
        w = r.split()[0][:-2] if r.split()[0].endswith("es") else r.split()[0]
        if palabras & {w, w + "s", w + "es"} and not any(F_n(g.get("rubro")) == F_n(r) for g in grupos):
            faltan.append(f"producto: {r}")
    for m in _NUMERO.finditer(mensaje or ""):
        v = _valor(m.group(1), m.group(2))
        if v is None:
            continue
        crudo = F_n(m.group(1)).rstrip(".,")
        v = _valor(crudo, m.group(2))
        if v is None or any(abs(v - u) <= max(1, 0.01 * u) for u in usados):
            continue
        if crudo in textos.replace(" ", "") or crudo in textos:  # parte de un modelo: G502, Z906, 850W, 32GB
            continue
        faltan.append(f"numero: {m.group(0).strip()}")
    return faltan


def revisar(texto, faltan):
    """Lo que se le agrega al mensaje en la segunda lectura, solo cuando la cobertura marco algo."""
    lista = "\n".join(f"- {f}" for f in faltan)
    return (f"{texto}\n</mensaje_del_cliente>\n<revisar>\nEn una lectura anterior de este mismo mensaje quedaron sin "
            f"anotar estas partes. Anota el mensaje entero de nuevo y ubicalas donde corresponda: una pregunta va a "
            f"tienda o a consulta, un monto va a condiciones o a tope, un producto va a su grupo.\n{lista}\n</revisar>\n<mensaje_del_cliente>")

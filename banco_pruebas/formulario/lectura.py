"""LA LECTURA, version 2, paso 2 de `arquitectura/ARNES.md`, 6-dic-2026.

Lo que cambia contra la version 1 de `formulario.py`: el modelo no reparte ni cuenta. Anota los grupos en el orden en
que el cliente los nombro, cada uno con su cantidad, y el reparto como reglas por referencia: "los dos primeros a La
Plata", "un mouse y un teclado a Rosario", "el resto a Toledo". El codigo resuelve el reparto, unidad por unidad, y si
no cierra lo vuelve duda. Cada cosa trae el pedazo del mensaje de donde salio; el codigo controla que el pedazo exista.

La salida de `resolver` tiene la forma del formulario de la version 1, asi la vara es la misma.

    python3 banco_pruebas/formulario/formulario.py --correr G1L1 --casos G1 --v2
"""
import formulario as F

_GRUPO = {"type": "object", "additionalProperties": False, "properties": {
    "g": {"type": "integer", "description": "numero del grupo, desde 1, en el orden en que el cliente lo nombro"},
    "pedazo": {"type": "string", "description": "el pedazo literal del mensaje de donde sale este grupo"},
    "que": {"type": "string", "description": "lo pedido, con las palabras del cliente"},
    "accion": {"type": "string", "enum": ["pedir", "consultar", "cambiar", "quitar", "reservar"]},
    "rubro": {"type": "string", "enum": F.RUBROS},
    "nombrado": {"type": ["string", "null"]},
    "cantidad": {"type": "integer", "description": "unidades de este grupo; 1 si no dijo"},
    "condiciones": {"type": "array", "items": F._COND},
    "orden": F._LINEA["properties"]["orden"],
    "consulta": F._LINEA["properties"]["consulta"],
    "depende_de": {"type": ["integer", "null"], "description": "g del grupo del que depende"},
    "si_cumple": {"type": ["string", "null"]}},
    "required": ["g", "pedazo", "que", "accion", "rubro", "nombrado", "cantidad", "condiciones", "orden", "consulta",
                 "depende_de", "si_cumple"]}

_REGLA = {"type": "object", "additionalProperties": False, "properties": {
    "pedazo": {"type": "string", "description": "el pedazo literal del mensaje que dice este envio"},
    "destino": {"type": "string", "description": "la localidad, tal como la dijo"},
    "como": {"type": "string", "enum": ["del_grupo", "grupo_entero", "los_primeros", "los_ultimos", "el_resto", "todo"],
             "description": "del_grupo: cuantos unidades de un grupo; grupo_entero: todo un grupo; los_primeros y "
                            "los_ultimos: cuantos unidades contando todo el pedido en el orden en que lo nombro; "
                            "el_resto: lo que quede sin destino; todo: el pedido entero"},
    "g": {"type": ["integer", "null"], "description": "el grupo, para del_grupo y grupo_entero"},
    "cuantos": {"type": ["integer", "null"], "description": "cuantas unidades, para del_grupo, los_primeros y los_ultimos"}},
    "required": ["pedazo", "destino", "como", "g", "cuantos"]}

ESQUEMA = {"type": "object", "additionalProperties": False, "properties": {
    "grupos": {"type": "array", "items": _GRUPO},
    "total_anunciado": {"type": ["integer", "null"],
                        "description": "si el cliente dijo cuantas cosas pide en total, ese numero, aunque no coincida"},
    "envios": {"type": "array", "items": _REGLA},
    "tienda": F.ESQUEMA["properties"]["tienda"],
    "tope": F.ESQUEMA["properties"]["tope"],
    "pago": F.ESQUEMA["properties"]["pago"],
    "dudas": F.ESQUEMA["properties"]["dudas"]},
    "required": ["grupos", "total_anunciado", "envios", "tienda", "tope", "pago", "dudas"]}

TAREA = """<tarea>
Sos el que anota pedidos de una tienda de tecnologia de Argentina. No contestas al cliente: anotas lo que pidio y nada
mas. Despues el sistema busca, hace las cuentas, reparte los envios y escribe la respuesta.

Lee el mensaje entero de una vez. No lo partas en oraciones: un pedido puede repartirse en varias frases.

Como se anota:
- grupos: cada cosa que pide, en el orden en que la nombro por primera vez, con su cantidad. "dos mouse" es un grupo de
  cantidad 2. Si pide lo mismo con condiciones distintas, son dos grupos. pedazo: copia literal del mensaje.
- rubro: uno de la lista. "cualquiera" si pide algo de toda la tienda sin decir rubro. "fuera" si la tienda no vende eso.
- condiciones: solo con columnas del indice y sus valores literales. Lo que no es columna va con campo "otra" y sus
  palabras en dicho. No inventes valores. "que no sea X" es niega true.
- orden: "el mas barato" es precio asc; "el mas caro", precio desc.
- envios: NO cuentes ni repartas vos. Anota cada frase de envio como la dijo, en el orden en que la dijo:
  "un mouse y un teclado a Rosario" son dos reglas del_grupo con cuantos 1; "los dos primeros a La Plata" es
  los_primeros con cuantos 2; "el resto a Toledo" es el_resto; "todo a Cordoba" es todo; "las memorias a Salta" es
  grupo_entero. El sistema hace las cuentas.
- total_anunciado: si dijo "te pido 7 cosas", 7, aunque despues nombre otra cantidad.
- tienda: cada pregunta sobre la tienda, con su tema y lo puntual con sus palabras.
- tope: el maximo que dijo para todo. pago: los medios y el porcentaje de cada uno.
- dudas: solo si algo se puede entender de dos maneras y la lista no alcanza para anotarlo. Lo que no cierra en las
  cuentas lo ve el sistema; no lo anotes como duda.
</tarea>
"""

SISTEMA = F.SISTEMA.split("<tarea>")[0] + TAREA


def F_n(t):
    import unicodedata
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())


def resolver(lec, mensaje=""):
    """Del anotado del modelo al formulario: el codigo reparte unidad por unidad y anota lo que no cierra."""
    if not lec:
        return None
    grupos = sorted(lec.get("grupos") or [], key=lambda x: x.get("g") or 0)
    dudas = list(lec.get("dudas") or [])
    msg = F_n(mensaje)
    falsos = [x["pedazo"] for x in grupos + (lec.get("envios") or []) if msg and x.get("pedazo")
              and F_n(x["pedazo"])[:25] not in msg]
    # las unidades fisicas, en el orden en que se nombraron; lo que no se vende no viaja
    unidades = [{"g": x["g"], "destino": None} for x in grupos if x["rubro"] != "fuera"
                for _ in range(max(1, x.get("cantidad") or 1))]
    total = len(unidades)
    if lec.get("total_anunciado") and lec["total_anunciado"] != total:
        dudas.append(f"dijo {lec['total_anunciado']} cosas y nombro {total}")
    reglas = lec.get("envios") or []
    for r in [x for x in reglas if x["como"] != "el_resto"] + [x for x in reglas if x["como"] == "el_resto"]:
        libres = [u for u in unidades if u["destino"] is None]
        como, cuantos = r["como"], r.get("cuantos")
        if como == "del_grupo":
            elegidas = [u for u in libres if u["g"] == r.get("g")][:cuantos or 1]
            if len(elegidas) < (cuantos or 1):
                dudas.append(f"no alcanzan las unidades del grupo {r.get('g')} para {r['destino']}")
        elif como == "grupo_entero":
            elegidas = [u for u in libres if u["g"] == r.get("g")]
        elif como == "los_primeros":
            elegidas = [u for u in unidades if u["destino"] is None][:cuantos or 1]
        elif como == "los_ultimos":
            elegidas = [u for u in unidades if u["destino"] is None][-(cuantos or 1):]
        else:  # el_resto y todo
            elegidas = libres
        if not elegidas:
            dudas.append(f"no queda nada para mandar a {r['destino']}")
        for u in elegidas:
            u["destino"] = r["destino"]
    if reglas and any(u["destino"] is None for u in unidades):
        dudas.append("hay cosas sin destino")
    lineas = []
    for x in grupos:
        base = {k: x.get(k) for k in ("que", "accion", "rubro", "nombrado", "condiciones", "orden", "consulta",
                                       "depende_de", "si_cumple")}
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
            "dudas": dudas, "pedazos_que_no_estan": falsos}

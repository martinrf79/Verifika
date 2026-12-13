"""LA FICHA COMPLETA, 12-dic-2026, pedido de Martin: que el pedido no se pierda y que la respuesta no invente datos.

Una sola llamada al modelo por turno. El modelo recibe la charla entera, hasta 40 turnos, cliente y tienda, y el
catalogo resumido, y devuelve la FICHA COMPLETA del pedido tal como esta ahora: cada linea con producto, cantidad y
destino, el pago, lo que hay que preguntar y un texto corto con huecos. No devuelve lo nuevo del turno: devuelve todo.
Asi no hay memoria que sumar de a pedazos.

El codigo hace tres cosas:
1. Controla: cada producto tiene que existir en el catalogo y tener stock. Lo que no, se pregunta.
2. Compara con la ficha anterior: una linea que desaparece sin que el cliente haya pedido sacarla vuelve a la ficha y se
   le pregunta. Lo ultimo que dijo el cliente manda, pero nada se borra en silencio.
3. Escribe los numeros: el pedido, las cuentas por destino, el envio y el reparto del pago los pone el codigo en los
   huecos {PEDIDO} y {CUENTAS}. Si el texto del modelo trae un numero, un producto o no esta en voseo, se descarta y
   sale un texto armado por el codigo.

Probada por el flujo entero el 12-dic: 24 de 27 charlas en 3 vueltas antes del control de cantidades. Contesta el turno
del formulario desde el 12-dic, con FORMULARIO_MOTOR=ficha; si falla, contesta la lectura vieja del formulario. Cuando
ande en WhatsApp, la lectura y el armado viejos salen y el techo de lineas vuelve a bajar.
"""
import json
import os
import re
import time
import unicodedata

from app.core.formulario import buscador as B

TURNOS = int(os.environ.get("FICHA_TURNOS", "40"))
MODELO = os.environ.get("FICHA_MODELO") or "gpt-6-luna"
ESFUERZO = os.environ.get("FICHA_ESFUERZO", "low")
LLAMADAS = []


def n(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", t)).strip()


def _pesos(x):
    return "$" + f"{int(round(x)):,}".replace(",", ".")


# ---------------------------------------------------------------- el catalogo que ve el modelo

def _origen_corto(v):
    o = str(v.get("origen") or "")
    m = re.search(r"[Ff]abricad[oa] en ([^.;]+)", o)
    return m.group(1).strip() if m else (o[:40] or "sin dato")


def catalogo_texto():
    """Un renglon por modelo con stock: id, precio y donde se fabrica. Ordenado por rubro y precio."""
    filas = []
    for k in B.CLAVES:
        v = B.F.VISTA.get(k) or {}
        if (B.FUENTE.get(k) or {}).get("stock", 0) <= 0:
            continue
        filas.append((k[0], v.get("precio") or 0, f"{B.ident(k)} ; {_pesos(v.get('precio') or 0)} ; "
                                                   f"fabricado en {_origen_corto(v)}"))
    filas.sort()
    out, rubro = [], None
    for r, _, t in filas:
        if r != rubro:
            out.append(f"## {r}")
            rubro = r
        out.append(t)
    return "\n".join(out)


def existe(pid):
    k = tuple(str(pid or "").split(" | "))
    return k in B.F.VISTA and (B.FUENTE.get(k) or {}).get("stock", 0) > 0


def _nombre(pid):
    k = tuple(pid.split(" | "))
    return f"{k[1]} {k[2]}"


def _precio(pid):
    return B.F.VISTA[tuple(pid.split(" | "))]["precio"]


# ---------------------------------------------------------------- lo que devuelve el modelo

_LINEA = {"type": "object", "additionalProperties": False, "properties": {
    "que": {"type": "string", "description": "lo pedido con las palabras del cliente"},
    "rubro": {"type": "string"},
    "producto": {"type": ["string", "null"],
                 "description": "el id exacto del catalogo, copiado tal cual; null si todavia no se puede elegir"},
    "elegido_por": {"type": "string", "enum": ["cliente", "propuesto"],
                    "description": "cliente: el cliente eligio ese modelo o acepto la propuesta; propuesto: lo propone "
                                   "la tienda y falta que el cliente lo acepte"},
    "cantidad": {"type": "integer"},
    "destino": {"type": ["string", "null"], "description": "la localidad a donde va, como la dijo; null si no dijo"}},
    "required": ["que", "rubro", "producto", "elegido_por", "cantidad", "destino"]}

ESQUEMA = {"type": "object", "additionalProperties": False, "properties": {
    "lineas": {"type": "array", "items": _LINEA},
    "quitados": {"type": "array", "items": {"type": "object", "additionalProperties": False, "properties": {
        "que": {"type": "string"},
        "palabras_del_cliente": {"type": "string", "description": "la frase literal del cliente que pide sacarlo"}},
        "required": ["que", "palabras_del_cliente"]},
        "description": "lo que estaba en la ficha anterior y el cliente pidio sacar o cambiar, con su frase literal"},
    "total_anunciado": {"type": ["integer", "null"], "description": "si el cliente dijo cuantos articulos son en total"},
    "cantidades_pedidas": {"type": "array", "items": {"type": "object", "additionalProperties": False, "properties": {
        "rubro": {"type": "string"}, "cantidad": {"type": "integer"}}, "required": ["rubro", "cantidad"]},
        "description": "cuantas unidades de cada rubro quiere el cliente en total, contadas de sus palabras y sus "
                       "correcciones, una entrada por rubro"},
    "pago": {"type": "array", "items": {"type": "object", "additionalProperties": False, "properties": {
        "medio": {"type": ["string", "null"], "description": "transferencia, tarjeta, efectivo, mercado pago; null si "
                                                             "dijo el porcentaje pero no el medio"},
        "porcentaje": {"type": "number"}}, "required": ["medio", "porcentaje"]}},
    "nombre_cliente": {"type": ["string", "null"]},
    "quiere_cerrar": {"type": "boolean", "description": "true si el cliente pide ordenar, confirmar o comprar"},
    "preguntas": {"type": "array", "items": {"type": "string"},
                  "description": "a lo sumo dos, solo lo que de verdad falta para avanzar, en voseo, sin numeros ni "
                                 "nombres de producto"},
    "texto": {"type": "string",
              "description": "la respuesta al cliente, corta, en voseo argentino, con los huecos {PEDIDO} y {CUENTAS} "
                             "donde van el pedido y las cuentas; sin numeros, sin precios, sin nombres de producto"}},
    "required": ["lineas", "quitados", "total_anunciado", "cantidades_pedidas", "pago", "nombre_cliente", "quiere_cerrar", "preguntas",
                 "texto"]}

SISTEMA = """Sos el vendedor de una tienda de tecnologia de Argentina que atiende por WhatsApp.

En cada turno lees la charla ENTERA y devolves la FICHA COMPLETA del pedido como esta AHORA, no solo lo nuevo:
- Cada cosa que el cliente pide es una linea, con su cantidad y su destino. Si dos unidades del mismo rubro van a
  lugares distintos, son dos lineas. Lo ultimo que dijo el cliente manda sobre lo anterior.
- producto: el id EXACTO del catalogo, copiado tal cual. Nunca inventes un id. Si el cliente no eligio modelo, propone
  uno con elegido_por propuesto: el mas barato del rubro, salvo que el cliente haya puesto una condicion, por ejemplo
  menos partes chinas, que se mira en "fabricado en". Si ya habias propuesto uno y el cliente lo acepto o pidio
  ordenar, pasa a elegido_por cliente.
- Si el cliente nombra algo que no estaba en lo que pidio antes, como un teclado que no estaba en la lista, anotalo con
  su destino y en el texto avisa que lo sumaste, sin preguntar si lo queres: el cliente lo saca si no va.
- total_anunciado: solo si el cliente escribio el numero total, como "6 articulos". Si no lo escribio, null.
- Destinos: reparti como lo dijo el cliente. Lo que queda sin destino despues de repartir lo nombrado va al destino
  que el cliente dio para "los otros", "el resto" o "lo demas", aunque la cuenta no cierre exacta. Solo si no hay
  ninguna pista deja destino null y pregunta.
- Un destino ya anotado cambia solo para lo que el cliente nombra en el mensaje nuevo. "Mas el teclado envio a Posadas"
  cambia solo el teclado; lo demas queda donde estaba.
- Si el cliente puso una condicion de origen, como menos partes chinas, elegi el mas barato entre los que no se fabrican
  en ese pais, y si no hay, el mas barato y avisalo en una pregunta. Si pide los mas baratos, el mas barato del rubro.
- cantidades_pedidas: contá de las palabras del cliente cuantas unidades quiere de cada rubro. Las lineas de cada rubro
  tienen que sumar exactamente eso: repartir en destinos nunca agrega unidades.
- quitados: solo si el cliente pidio sacar o cambiar algo, con su frase literal. Nada se saca sin que lo pida.
- pago: los porcentajes y medios que dijo. Si dijo un porcentaje sin medio, medio null.
- preguntas: a lo sumo dos, solo lo que falta de verdad. Si el cliente pidio ordenar y todo esta claro, ninguna.
- texto: corto, en voseo argentino (vos, tenes, queres, decime, confirmame). Una frase de entrada, despues {PEDIDO} y
  {CUENTAS}, cada uno solo en su renglon, y al final las preguntas. No escribas numeros, precios, cantidades ni nombres de producto: los pone el sistema.
  Las preguntas van al final del texto, con las mismas palabras que en preguntas."""


def _llamar(entrada):
    from openai import OpenAI
    cli = OpenAI(api_key=(os.environ.get("OPENAI_API_KEY") or "").split()[0], timeout=120, max_retries=1)
    t0 = time.time()
    r = cli.responses.create(model=MODELO, instructions=SISTEMA, input=entrada, reasoning={"effort": ESFUERZO},
                             text={"format": {"type": "json_schema", "name": "ficha", "schema": ESQUEMA,
                                              "strict": True}})
    del LLAMADAS[:-100]
    LLAMADAS.append({"modelo": MODELO, "entrada": r.usage.input_tokens, "salida": r.usage.output_tokens,
                     "seg": round(time.time() - t0, 1)})
    return json.loads(r.output_text)


def entrada(charla, ficha_anterior, mensaje):
    turnos = "\n".join(f"{quien}: {texto}" for quien, texto in charla[-TURNOS * 2:])
    ant = json.dumps(ficha_anterior.get("lineas") or [], ensure_ascii=False) if ficha_anterior else "ninguna"
    return (f"<catalogo>\nid ; precio ; donde se fabrica\n{catalogo_texto()}\n</catalogo>\n"
            f"<charla>\n{turnos or 'es el primer mensaje'}\n</charla>\n"
            f"<ficha_anterior>\n{ant}\n</ficha_anterior>\n"
            f"<mensaje_nuevo_del_cliente>\n{mensaje}\n</mensaje_nuevo_del_cliente>")


# ---------------------------------------------------------------- el control del codigo

def descuadres(ficha, charla_cliente=""):
    """Lo que no cierra entre las lineas y lo que el cliente pidio: unidades por rubro y total anunciado."""
    out = []
    suma = {}
    for l in ficha.get("lineas") or []:
        suma[_raiz(l.get("rubro"))] = suma.get(_raiz(l.get("rubro")), 0) + int(l.get("cantidad") or 0)
    for c in ficha.get("cantidades_pedidas") or []:
        r = _raiz(c.get("rubro"))
        if suma.get(r, 0) != int(c.get("cantidad") or 0):
            out.append(f"{c['rubro']}: el cliente quiere {c['cantidad']} y las lineas suman {suma.get(r, 0)}")
    total = sum(suma.values())
    if _total_dicho(ficha.get("total_anunciado"), charla_cliente) and ficha["total_anunciado"] != total:
        out.append(f"el cliente dijo {ficha['total_anunciado']} articulos en total y las lineas suman {total}")
    return out


def controlar(ficha, anterior, mensaje, charla_cliente=""):
    """Devuelve la ficha controlada y las preguntas que agrega el codigo."""
    extra = []
    lineas = []
    for l in ficha.get("lineas") or []:
        if l.get("producto") and not existe(l["producto"]):
            extra.append(f"No encontré «{l['que']}» en la tienda. ¿Me decís cuál querés?")
            l = dict(l, producto=None)
        if int(l.get("cantidad") or 0) <= 0:
            continue
        lineas.append(l)
    # nada se borra en silencio: lo que estaba y no esta, vuelve, salvo que el cliente lo haya pedido sacar
    msg = n(mensaje)
    pedidos_sacar = [n(q.get("palabras_del_cliente")) for q in ficha.get("quitados") or []]
    pedidos_sacar = [p for p in pedidos_sacar if p and p in msg]
    for viejo in (anterior or {}).get("lineas") or []:
        if not viejo.get("producto"):
            continue
        sigue = sum(int(l.get("cantidad") or 0) for l in lineas
                    if l.get("producto") == viejo["producto"] or n(l.get("rubro")) == n(viejo.get("rubro")))
        antes = sum(int(v.get("cantidad") or 0) for v in anterior["lineas"]
                    if n(v.get("rubro")) == n(viejo.get("rubro")))
        if sigue < antes and not pedidos_sacar:
            lineas.append(dict(viejo))
            extra.append(f"Mantengo {viejo['que']} como estaba. Si querés sacarlo, decime.")
    lineas = _cuidar_destinos(lineas, anterior, msg, extra)
    ficha["lineas"] = lineas
    total = sum(int(l.get("cantidad") or 0) for l in lineas)
    if _total_dicho(ficha.get("total_anunciado"), charla_cliente) and ficha["total_anunciado"] != total:
        extra.append(f"Me dijiste {_cuantos(ficha['total_anunciado'])} artículos y tengo anotados "
                     f"{_cuantos(total)}. ¿Me decís cuál falta o sobra?")
    return ficha, extra


_NUMEROS = "cero un dos tres cuatro cinco seis siete ocho nueve diez".split()


def _total_dicho(total, charla_cliente):
    """El total cuenta solo si el cliente lo escribio, como 6 articulos o los seis productos."""
    num = f"{total}|{_NUMEROS[total]}" if total and total < 11 else str(total)
    return bool(total) and bool(re.search(rf"\b({num}) (articulos|productos|cosas|items|unidades)\b", n(charla_cliente)))


def _raiz(rubro):
    return n(rubro)[:5]


def _cuidar_destinos(lineas, anterior, msg, extra):
    """Un rubro que el cliente no nombro en el mensaje nuevo queda con los mismos destinos, y lo que no tenia destino
    sigue sin destino. Solo "los otros", "el resto" o "lo demas" le dan destino a lo que faltaba."""
    viejas = [v for v in (anterior or {}).get("lineas") or [] if v.get("producto")]
    al_resto = re.search(r"\b(otros|otras|resto|demas)\b", msg)
    cuidados = []
    for r in sorted({_raiz(v.get("rubro")) for v in viejas}):
        if not r or r in msg:
            continue
        de_r = [l for l in lineas if _raiz(l.get("rubro")) == r]
        antes, ahora = {}, {}
        for x, lista in ((antes, [v for v in viejas if _raiz(v.get("rubro")) == r]), (ahora, de_r)):
            for l in lista:
                x[n(l.get("destino"))] = x.get(n(l.get("destino")), 0) + int(l.get("cantidad") or 0)
        if antes == ahora:
            continue
        sin_antes = {d: c for d, c in antes.items() if d}
        if al_resto and all(ahora.get(d, 0) >= c for d, c in sin_antes.items()) and sum(ahora.values()) == sum(antes.values()):
            continue
        cliente = any(l.get("elegido_por") == "cliente" for l in de_r)
        repuestas = [dict(v, elegido_por="cliente" if cliente else v.get("elegido_por")) for v in viejas
                     if _raiz(v.get("rubro")) == r]
        lineas = [l for l in lineas if _raiz(l.get("rubro")) != r] + repuestas
        cuidados.append(repuestas[0]["que"])
    if cuidados:
        extra.append(f"Dejo {' y '.join(cuidados)} como estaba. Si querés cambiarlo, decime.")
    return lineas


def _cuantos(x):
    return str(x)


def bloque_pedido(lineas):
    if not lineas:
        return ""
    por_destino = {}
    for l in lineas:
        por_destino.setdefault(l.get("destino") or "", []).append(l)
    out = []
    for d, ls in por_destino.items():
        out.append(f"Envío a {d}:" if d else "Sin destino todavía:")
        for l in ls:
            if l.get("producto"):
                marca = "" if l.get("elegido_por") == "cliente" else " (propuesto)"
                c, pu = int(l["cantidad"] or 0), _precio(l["producto"])
                out.append(f"- {c} {_nombre(l['producto'])}, {_pesos(pu)} c/u" + (f", {_pesos(c * pu)} los {c}" if c > 1 else "") + marca)
            else:
                out.append(f"- {l['cantidad']} {l['que']}: falta elegir el modelo")
    return "\n".join(out)


def bloque_cuentas(lineas, pago):
    from app.core.formulario.respuesta import _envio
    con = [l for l in lineas if l.get("producto")]
    if not con:
        return ""
    sub = {}
    for l in con:
        sub[l.get("destino") or ""] = sub.get(l.get("destino") or "", 0) + _precio(l["producto"]) * l["cantidad"]
    cant = {}
    for l in con:
        cant[l["producto"]] = cant.get(l["producto"], 0) + int(l["cantidad"] or 0)
    out, total = ["Por producto: " + "; ".join(f"{c} {_nombre(p)}, {_pesos(c * _precio(p))}" for p, c in cant.items())
                  + f". Total de productos: {_pesos(sum(sub.values()))}."], 0
    for d, s in sub.items():
        if not d:
            out.append(f"Sin destino: productos {_pesos(s)}, el envío cuando me digas a dónde va.")
            total += s
            continue
        e = _envio(d, s)
        if isinstance(e, int):
            out.append(f"{d}: productos {_pesos(s)}, envío {'gratis' if e == 0 else _pesos(e)}, total {_pesos(s + e)}.")
            total += s + e
        else:
            out.append(f"{d}: productos {_pesos(s)}, envío {e}.")
            total += s
    out.append(f"Total del pedido con envíos: {_pesos(total)}.")
    partes = [p for p in pago or [] if p.get("porcentaje")]
    if partes and all(p.get("medio") for p in partes):
        from app.core.pago_split import calcular_split
        from app.core.formulario.otras import _valores
        vd = _valores("descuento_transferencia")
        dv = next((v for v in vd.values() if (v.get("unidad") or "").lower() == "porcentaje"), {})
        s = calcular_split(total, partes, int(dv.get("monto") or 0), str(dv.get("condicion") or ""))
        if s.get("ok"):
            txt = [f"{p['porcentaje']:g}% {p['medio']}: {_pesos(p['monto_final_ars'])}"
                   + (f", con {_pesos(p['descuento_ars'])} de descuento" if p.get("descuento_ars") else "")
                   for p in s["partes"]]
            out.append("Pago: " + "; ".join(txt) + f". Total a pagar: {_pesos(s['total_final_ars'])}.")
            return "\n".join(out)
    if partes:
        txt = []
        for p in partes:
            txt.append(f"{p['porcentaje']:g}% {p.get('medio') or 'medio a definir'}: {_pesos(total * p['porcentaje'] / 100)}")
        out.append("Pago: " + "; ".join(txt) + ".")
    return "\n".join(out)


_NO_VOSEO = re.compile(r"\b(usted|ustedes|desea|deseas|indique|confirme|elija|digame|dígame|prefiere|puede usted|"
                       r"tiene usted|su pedido|tú|tienes|quieres|puedes|dime|confirmas)\b", re.I)


def texto_valido(t):
    sin_huecos = t.replace("{PEDIDO}", "").replace("{CUENTAS}", "")
    if re.search(r"\d", sin_huecos):
        return False
    if _NO_VOSEO.search(sin_huecos):
        return False
    marcas = {n(k[1]) for k in B.CLAVES}
    palabras = set(n(sin_huecos).split())
    if palabras & {m for m in marcas if len(m) > 3}:
        return False
    return "{PEDIDO}" in t


def redactar(ficha, extra):
    pedido = bloque_pedido(ficha["lineas"])
    cuentas = bloque_cuentas(ficha["lineas"], ficha.get("pago"))
    preguntas = [p for p in (ficha.get("preguntas") or []) if not re.search(r"\d", p)
                 and not _NO_VOSEO.search(p)][:2] + extra
    t = ficha.get("texto") or ""
    if texto_valido(t):
        marcas = [m for m in ("{PEDIDO}", "{CUENTAS}") if m in t]
        i = min(t.index(m) for m in marcas)
        j = max(t.rindex(m) + len(m) for m in marcas)
        entrada_ = re.sub(r"([\s,:;.]*\b(y|e|con|las|cuentas)\b)*[\s,:;.]*$", "", t[:i], flags=re.I).strip()
        resto = re.sub(r"^[\s,:;.]+", "", t[j:]).strip()
        partes = [entrada_ + ":" if entrada_ else "", pedido, cuentas, resto] + extra
        texto = "\n\n".join(x for x in partes if x)
    else:
        cab = "Listo, te anoto el pedido." if ficha.get("quiere_cerrar") else "Te paso cómo queda el pedido."
        texto = "\n\n".join(x for x in [cab, pedido, cuentas] + preguntas if x)
    return re.sub(r"\n{3,}", "\n\n", texto).strip()


# ---------------------------------------------------------------- el turno

def turno(mensaje, estado=None, leer=None):
    """estado: {"charla": [[quien, texto]...], "ficha": {...}}. leer: la llamada al modelo, para los tests."""
    estado = estado or {}
    charla = [tuple(x) for x in estado.get("charla") or []]
    anterior = estado.get("ficha") or {}
    dichos, pedido = " ".join(t for q, t in charla if q == "Cliente") + " " + mensaje, entrada(charla, anterior, mensaje)
    ficha = (leer or _llamar)(pedido)
    malos = descuadres(ficha, dichos)
    if malos:  # una sola revision: el modelo ve lo que no cierra y rehace la ficha
        ficha = (leer or _llamar)(pedido + "\n<control>\nTu ficha anterior no cierra: " + "; ".join(malos)
                                  + ". Volve a contar con las palabras del cliente y devolve la ficha completa corregida."
                                  "\n</control>")
    ficha, extra = controlar(ficha, anterior, mensaje, dichos)
    texto = redactar(ficha, extra)
    charla = (charla + [("Cliente", mensaje), ("Tienda", texto)])[-TURNOS * 2:]
    return {"texto": texto, "estado": {"charla": [list(x) for x in charla], "ficha": ficha}, "ficha": ficha}

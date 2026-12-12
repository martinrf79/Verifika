"""LUNA REDACTA SIN LLENAR DATOS, FICHA 132, cableada el 11-dic-2026 en el loop de mejora.

El codigo arma los bloques, como siempre: cada uno es texto ya escrito, con los datos de la tienda. Luna recibe el
mensaje del cliente tal cual, la charla reciente, el pedido anotado y la ficha del turno con un bloque por marca, y
devuelve el texto que lee el cliente con cada bloque puesto con su marca, {{B1}}, {{B2}}. Su texto propio solo une,
ordena, contesta que no tiene un dato cuando ningun bloque lo trae, y cierra.

El control es del codigo: cada bloque una vez, ninguna marca de mas, y fuera de las marcas ningun digito, ningun signo
de pesos ni ninguna marca de la tienda. Si no pasa, vuelve a Luna con el motivo, hasta dos veces; despues sale el texto
del armado, `respuesta.redactar`. Sin clave, o con FORMULARIO_REDACCION distinto de luna, no se llama a nadie.
"""
import json
import os
import re
import sys
import time
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, "..", ".."))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)

import formulario as F  # noqa: E402

VUELTAS = 2  # reintentos con el motivo, despues el texto del armado


def _n(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _marcas_de_la_tienda():
    import csv
    ruta = os.path.join(REPO, "data", "clientes", "verifika_prod", "productos.csv")
    return sorted({_n(r["marca"]) for r in csv.DictReader(open(ruta, encoding="utf-8")) if r["marca"].strip()},
                  key=len, reverse=True)


MARCAS = _marcas_de_la_tienda()

SISTEMA = """Sos el vendedor de una tienda de tecnologia de Argentina y le contestas a un cliente por chat.
El codigo de la tienda ya busco todo y escribio los datos en bloques. Vos escribis la respuesta que lee el cliente.

Recibis el mensaje del cliente tal cual, lo ultimo de la charla, el pedido anotado, la ficha del turno con cada bloque
y su marca, B1, B2, y la lista de lo que el cliente pidio y la tienda no informa.

Como escribis:
- Los bloques obligatorios van todos, cada uno una sola vez, con su marca, {{B1}}. Un bloque marcado opcional es un
  texto general de la tienda: ponelo solo si contesta algo que el cliente pregunto; si no, dejalo afuera.
- El bloque sale tal cual. No lo copies, no lo resumas y no repitas con tus palabras lo que ya dice un bloque. Un
  bloque opcional que dejas afuera no se nombra ni se cuenta con otras palabras.
- Cada marca va sola en su parrafo, y tus frases van completas en parrafos propios, nunca pegadas a una marca.
- Tu texto propio solo une y ordena: si hace falta, una frase corta al principio, no siempre la misma; alguna union
  entre bloques; y nada mas. Corto, como un vendedor por chat, en castellano rioplatense.
- Lo que el cliente pidio y la tienda no informa, y lo que pregunto y ningun bloque contesta, decilo una vez con tus
  palabras, en una frase: que ese dato no lo tenes. Si lo nombras con numeros, citalo entre comillas tal cual lo
  escribio el cliente. No lo inventes, no lo deduzcas y no prometas averiguarlo.
- En tu texto no va ningun numero, ni con cifras ni con letras, ningun signo de pesos, ninguna marca ni modelo de
  producto, y ninguna afirmacion sobre precio, stock, envio, plazos, garantia, compatibilidad, presupuesto,
  caracteristicas, condiciones de la tienda o lo que se anoto, cambio o quito del pedido: eso solo lo dicen los
  bloques.
- La pregunta al cliente, si hay, va al final.
- Sin saludo largo, sin listas con guiones, sin asteriscos ni negritas.

Devolve el texto en el campo texto."""

ESQUEMA = {"type": "object", "additionalProperties": False,
           "properties": {"texto": {"type": "string"}}, "required": ["texto"]}


_SIN_DATO = re.compile(r'(?:Sobre ("[^"]+"(?:, "[^"]+")*): la ficha no lo dice\.|Lo demás que pediste no figura en la ficha\.)')
OPCIONALES = {"faq"}  # los textos generales de la tienda; el resto de los bloques es dato del turno y va siempre


def piezas(bloques, pregunta=None):
    """Los bloques como los escribe `redactar`, uno por uno, sin la frase ya dicha en uno anterior. La pregunta, al
    final, es un bloque mas. Las frases de "la ficha no lo dice" salen del bloque a una lista aparte, para que Luna
    lo diga una vez con sus palabras. Devuelve las piezas y esa lista."""
    import respuesta as R
    dichas, out, sin_dato = set(), [], []
    for b in bloques:
        t = b["texto"]
        for m in _SIN_DATO.finditer(t):
            sin_dato += re.findall(r'"([^"]+)"', m.group(1) or "") or ["otras cosas que pidió"]
        t = _SIN_DATO.sub("", t)
        frases = [f for f in re.split(r"(?<=[.?!])\s+", t.strip()) if f.strip()]
        nuevas = [f for f in frases if not (len(f) > 25 and f in dichas)]
        dichas |= set(frases)
        if nuevas:
            out.append({"tipo": b.get("tipo", ""), "texto": R.redactar([{"texto": " ".join(nuevas)}])})
    if pregunta:
        out.append({"tipo": "pregunta", "texto": R.redactar([], pregunta)})
    return out, list(dict.fromkeys(sin_dato))


def ficha(mensaje, ps, charla=(), pedido=(), sin_dato=()):
    """Lo que entra a Luna: el mensaje, la charla, el pedido, un bloque por marca y lo que la tienda no informa."""
    ch = "\n".join(f"{q}: {t}" for q, t in charla) or "es el primer mensaje"
    ped = "\n".join(pedido) or "nada todavia"

    def rotulo(p):
        return " (la pregunta al cliente)" if p["tipo"] == "pregunta" else (
            " (opcional)" if p["tipo"] in OPCIONALES else " (obligatorio)")
    fi = "\n".join(f"B{i + 1}{rotulo(p)}: {p['texto']}" for i, p in enumerate(ps))
    sd = "\n".join(f"- {x}" for x in sin_dato) or "nada"
    return (f"<mensaje_del_cliente>\n{mensaje}\n</mensaje_del_cliente>\n<charla_reciente>\n{ch}\n</charla_reciente>\n"
            f"<pedido_anotado>\n{ped}\n</pedido_anotado>\n<ficha_del_turno>\n{fi}\n</ficha_del_turno>\n"
            f"<la_tienda_no_informa>\n{sd}\n</la_tienda_no_informa>")


_NUMEROS = re.compile(r"\b(dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|catorce|quince|dieci\w+|"
                      r"veinte|veinti\w+|treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa|cien|ciento\w*|"
                      r"\w+cientos|mil|millon\w*|docena\w*|mitad|doble|triple)\b")


def control(texto, n, opcionales=(), mensaje="", bloques_txt=()):
    """El motivo por el que no pasa, o None. Devuelve tambien lo de afuera de las marcas, para revisar."""
    usadas = re.findall(r"\{\{\s*B(\d+)\s*\}\}", texto)
    fuera = re.sub(r"\{\{\s*B\d+\s*\}\}", " ", texto)
    if re.search(r"\{\{|\}\}", fuera):
        return "hay una marca mal escrita: va {{B1}}, con dos llaves de cada lado"
    falta = [f"B{i}" for i in range(1, n + 1) if usadas.count(str(i)) == 0 and i not in opcionales]
    doble = sorted({f"B{u}" for u in usadas if usadas.count(u) > 1})
    sobra = sorted({f"B{u}" for u in usadas if not 1 <= int(u) <= n})
    if falta:
        return "faltan los bloques " + ", ".join(falta) + ": los obligatorios van todos"
    if doble:
        return "los bloques " + ", ".join(doble) + " estan mas de una vez: va cada uno una sola vez"
    if sobra:
        return "las marcas " + ", ".join(sobra) + " no existen"
    # lo que cita entre comillas y el cliente escribio tal cual no es texto de Luna: puede llevar sus numeros
    fuera = re.sub(r'["“«]([^"”»]+)["”»]', lambda m: " " if _n(m.group(1)).strip() and _n(m.group(1)).strip() in
                   _n(mensaje) else m.group(0), fuera)
    if re.search(r"\d", fuera):
        return "tu texto, fuera de las marcas, tiene numeros: los numeros solo van en los bloques"
    letras = _NUMEROS.search(_n(fuera))
    if letras:
        return f"tu texto, fuera de las marcas, dice \"{letras.group(0)}\": ningun numero, tampoco con letras"
    if "$" in fuera:
        return "tu texto, fuera de las marcas, tiene un signo de pesos"
    nf = " " + re.sub(r"[^a-z0-9]+", " ", _n(fuera)) + " "
    nombradas = [m for m in MARCAS if f" {re.sub(r'[^a-z0-9]+', ' ', m).strip()} " in nf]
    if nombradas:
        return "tu texto, fuera de las marcas, nombra " + ", ".join(nombradas) + ": las marcas solo van en los bloques"
    for i in opcionales:
        if f"B{i}" in usadas_set(texto):
            continue
        comunes = _palabras(fuera) & _palabras(bloques_txt[i - 1]) if bloques_txt else set()
        if len(comunes) >= 3:
            return (f"dejaste afuera B{i} pero escribiste lo mismo con tus palabras ({', '.join(sorted(comunes)[:4])}): "
                    f"o lo pones con su marca o no lo nombras")
    return None


def usadas_set(texto):
    return {"B" + u for u in re.findall(r"\{\{\s*B(\d+)\s*\}\}", texto)}


def _palabras(t):
    """Las palabras con contenido, de seis letras o mas, sin tildes."""
    return {w for w in re.findall(r"[a-z]+", _n(t)) if len(w) >= 6}


def llenar(texto, ps):
    out = re.sub(r"\{\{\s*B(\d+)\s*\}\}", lambda m: ps[int(m.group(1)) - 1]["texto"], texto)
    out = re.sub(r"[ \t]+\n", "\n", out)
    out = re.sub(r"\n[ \t]+", "\n", out)
    return re.sub(r"\n{3,}", "\n\n", out).strip()


def _llamar(entrada):
    from openai import OpenAI
    cli = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=180, max_retries=2)
    t0 = time.time()
    r = cli.responses.create(model=F.MODELO, instructions=SISTEMA, input=entrada,
                             reasoning={"effort": os.environ.get("REDACCION_ESFUERZO", "low")},
                             text={"format": {"type": "json_schema", "name": "redaccion", "schema": ESQUEMA,
                                              "strict": True}})
    F.LLAMADAS.append({"proveedor": "openai", "modelo": F.MODELO, "entrada": r.usage.input_tokens,
                       "salida": r.usage.output_tokens, "seg": round(time.time() - t0, 1), "modo": "redaccion"})
    return json.loads(r.output_text)["texto"]


def activa():
    return os.environ.get("FORMULARIO_REDACCION") == "luna" and bool(os.environ.get("OPENAI_API_KEY"))


def redactar(mensaje, bloques, pregunta, armado, charla=(), pedido=(), llamar=None):
    """El texto de Luna sobre los bloques, o el del armado si no pasa el control. Devuelve el texto y el detalle."""
    ps, sin_dato = piezas(bloques, pregunta)
    opc = {i + 1 for i, p in enumerate(ps) if p["tipo"] in OPCIONALES}
    if not ps:
        return armado, {"redaccion": "sin bloques"}
    llamar = llamar or _llamar
    base = ficha(mensaje, ps, charla, pedido, sin_dato)
    entrada, intentos = base, []
    for _ in range(VUELTAS + 1):
        try:
            crudo = llamar(entrada)
        except Exception as e:  # noqa: BLE001
            intentos.append({"error": type(e).__name__ + ": " + str(e)[:200]})
            break
        motivo = control(crudo, len(ps), opc, mensaje, [p["texto"] for p in ps])
        intentos.append({"crudo": crudo, "motivo": motivo})
        if motivo is None:
            return llenar(crudo, ps), {"redaccion": "luna", "intentos": intentos, "sin_dato": sin_dato,
                                       "omitidos": sorted(i for i in opc if f"B{i}" not in crudo.replace(" ", ""))}
        entrada = (base + f"\n<tu_respuesta_anterior>\n{crudo}\n</tu_respuesta_anterior>\n"
                   f"<no_paso_el_control>\n{motivo}. Escribila de nuevo.\n</no_paso_el_control>")
    return armado, {"redaccion": "armado", "intentos": intentos}

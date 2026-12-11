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

Recibis el mensaje del cliente tal cual, lo ultimo de la charla, el pedido anotado y la ficha del turno: cada bloque
con su marca, B1, B2, y el pedazo del mensaje al que responde cuando se sabe.

Como escribis:
- Pone cada bloque con su marca, {{B1}}, una sola vez cada uno, todos. El bloque sale tal cual; no lo copies ni lo
  resumas con tus palabras. Cada marca va sola en su parrafo, y tus frases van completas en parrafos propios, antes o
  despues de un bloque, nunca pegadas a una marca.
- Tu texto propio solo une y ordena: abre con la respuesta a lo que mas le importa al cliente, conecta un bloque con
  el siguiente cuando hace falta, y cierra. Corto, como un vendedor que escribe por chat, en castellano rioplatense.
- Si el cliente pregunto algo que ningun bloque contesta, decilo con tus palabras: que ese dato no lo tenes o que se lo
  confirmas. No lo inventes ni lo deduzcas.
- En tu texto no va ningun numero, ningun signo de pesos, ninguna marca ni modelo de producto, y ninguna afirmacion
  sobre precio, stock, envio, plazos, garantia, compatibilidad o caracteristicas: eso solo lo dicen los bloques.
- Si hay un bloque que es la pregunta al cliente, va al final.
- Sin saludo largo, sin listas con guiones, sin asteriscos ni negritas.

Devolve el texto en el campo texto."""

ESQUEMA = {"type": "object", "additionalProperties": False,
           "properties": {"texto": {"type": "string"}}, "required": ["texto"]}


def piezas(bloques, pregunta=None):
    """Los bloques como los escribe `redactar`, uno por uno, sin la frase ya dicha en uno anterior. La pregunta, al
    final, es un bloque mas."""
    import respuesta as R
    dichas, out = set(), []
    for b in bloques:
        frases = re.split(r"(?<=[.?!])\s+", b["texto"].strip())
        nuevas = [f for f in frases if not (len(f) > 25 and f in dichas)]
        dichas |= set(frases)
        if nuevas:
            out.append({"tipo": b.get("tipo", ""), "texto": R.redactar([{"texto": " ".join(nuevas)}])})
    if pregunta:
        out.append({"tipo": "pregunta", "texto": R.redactar([], pregunta)})
    return out


def ficha(mensaje, ps, charla=(), pedido=()):
    """Lo que entra a Luna: el mensaje, la charla, el pedido y un bloque por marca."""
    ch = "\n".join(f"{q}: {t}" for q, t in charla) or "es el primer mensaje"
    ped = "\n".join(pedido) or "nada todavia"
    fi = "\n".join(f"B{i + 1}{' (la pregunta al cliente)' if p['tipo'] == 'pregunta' else ''}: {p['texto']}"
                   for i, p in enumerate(ps))
    return (f"<mensaje_del_cliente>\n{mensaje}\n</mensaje_del_cliente>\n<charla_reciente>\n{ch}\n</charla_reciente>\n"
            f"<pedido_anotado>\n{ped}\n</pedido_anotado>\n<ficha_del_turno>\n{fi}\n</ficha_del_turno>")


def control(texto, n):
    """El motivo por el que no pasa, o None. Devuelve tambien lo de afuera de las marcas, para revisar."""
    usadas = re.findall(r"\{\{\s*B(\d+)\s*\}\}", texto)
    fuera = re.sub(r"\{\{\s*B\d+\s*\}\}", " ", texto)
    if re.search(r"\{\{|\}\}", fuera):
        return "hay una marca mal escrita: va {{B1}}, con dos llaves de cada lado"
    falta = [f"B{i}" for i in range(1, n + 1) if usadas.count(str(i)) == 0]
    doble = sorted({f"B{u}" for u in usadas if usadas.count(u) > 1})
    sobra = sorted({f"B{u}" for u in usadas if not 1 <= int(u) <= n})
    if falta:
        return "faltan los bloques " + ", ".join(falta) + ": van todos"
    if doble:
        return "los bloques " + ", ".join(doble) + " estan mas de una vez: va cada uno una sola vez"
    if sobra:
        return "las marcas " + ", ".join(sobra) + " no existen"
    if re.search(r"\d", fuera):
        return "tu texto, fuera de las marcas, tiene numeros: los numeros solo van en los bloques"
    if "$" in fuera:
        return "tu texto, fuera de las marcas, tiene un signo de pesos"
    nf = " " + re.sub(r"[^a-z0-9]+", " ", _n(fuera)) + " "
    nombradas = [m for m in MARCAS if f" {re.sub(r'[^a-z0-9]+', ' ', m).strip()} " in nf]
    if nombradas:
        return "tu texto, fuera de las marcas, nombra " + ", ".join(nombradas) + ": las marcas solo van en los bloques"
    return None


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
    ps = piezas(bloques, pregunta)
    if not ps:
        return armado, {"redaccion": "sin bloques"}
    llamar = llamar or _llamar
    base = ficha(mensaje, ps, charla, pedido)
    entrada, intentos = base, []
    for _ in range(VUELTAS + 1):
        try:
            crudo = llamar(entrada)
        except Exception as e:  # noqa: BLE001
            intentos.append({"error": type(e).__name__ + ": " + str(e)[:200]})
            break
        motivo = control(crudo, len(ps))
        intentos.append({"crudo": crudo, "motivo": motivo})
        if motivo is None:
            return llenar(crudo, ps), {"redaccion": "luna", "intentos": intentos}
        entrada = (base + f"\n<tu_respuesta_anterior>\n{crudo}\n</tu_respuesta_anterior>\n"
                   f"<no_paso_el_control>\n{motivo}. Escribila de nuevo.\n</no_paso_el_control>")
    return armado, {"redaccion": "armado", "intentos": intentos}

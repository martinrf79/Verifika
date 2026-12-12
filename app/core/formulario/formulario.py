"""LA PRUEBA DEL FORMULARIO, 6-dic-2026. Una sola llamada al modelo por mensaje, sin separar oraciones y sin buscar.

El modelo lee el mensaje entero, con lo que el cliente dijo antes, y devuelve el pedido completo en un formulario
cerrado: cada linea con rubro, cantidad, condiciones sobre columnas del indice, destino y de que otra linea depende; las
preguntas a la tienda por tema; el tope; el pago; y las dudas. Es la unica decision del modelo. Buscar, identidad,
cuentas y el texto al cliente quedan para el codigo que ya existe.

Lo que se mide aca es solo eso: si el formulario sale bien contra el oro, `oro.json`, con `vara.py`.
No toca el bot de produccion ni a la Luna con herramientas. No usa embeddings.

    python3 banco_pruebas/formulario/formulario.py --ver K20|0          # lo que recibe el modelo, sin gastar
    python3 banco_pruebas/formulario/formulario.py --correr F1          # los 30 mensajes, una corrida, unos 2 centavos
    python3 banco_pruebas/formulario/formulario.py --correr F1 K20|0    # uno solo
    python3 banco_pruebas/formulario/formulario.py --correr G1F1 --casos G1   # sobre los casos del generador
    python3 banco_pruebas/formulario/formulario.py --correr G1L1 --casos G1 --v2   # con la lectura 2, lectura.py
    python3 banco_pruebas/formulario/formulario.py --correr G1A1 --casos G1 --v3   # el arnes de la lectura: 3 lecturas,
                                                                                    # relectura y mayoria

La clave: OPENAI_API_KEY, la misma de la Luna del banco; si no esta, OPENROUTER_API_KEY. El proveedor es enchufable,
Martin, 11-dic: FORMULARIO_PROVEEDOR=gemini lee con Gemini por su puerta compatible con OpenAI y GEMINI_API_KEY. Se usa
desde el workflow de la sonda, `/arnes` en el issue 31, con el saldo que Martin autorizo; el resto del arnes no cambia.
"""
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, "..", ".."))
HERR = os.path.join(REPO, "banco_pruebas", "flujo", "herramientas")
sys.path.insert(0, REPO)
sys.path.insert(0, HERR)

import agente as A  # noqa: E402  el indice, el glosario y los temas de la tienda, los mismos que ve Luna
import buscador as B  # noqa: E402

# El proveedor: gemini, openai u openrouter. Vacio, como hasta el 11-dic: la clave de Luna que haya.
PROVEEDOR = os.environ.get("FORMULARIO_PROVEEDOR", "").lower()
MODELO = os.environ.get("FORMULARIO_MODELO") or ("gemini-3.1-flash-lite" if PROVEEDOR == "gemini" else "gpt-6-luna")
ESFUERZO = os.environ.get("FORMULARIO_ESFUERZO", "low")
GRABADO = os.path.join(AQUI, "grabado")
TOPE_DOLARES = 0.60  # por corrida: 300 casos del generador cuestan unos 35 centavos
# dolares por millon, entrada y salida, los de llamada0_modelos.py
PRECIO = (0.25, 1.50) if PROVEEDOR == "gemini" else (0.10, 0.50)
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
LLAMADAS = []  # cada llamada: modelo, tokens, segundos y si el esquema entro. La lee sonda_arnes.py
_SIN_ESQUEMA = set()  # los esquemas que Gemini no acepto: se piden en modo JSON, con el esquema escrito

RUBROS = list(A.RUBROS) + ["cualquiera", "fuera"]
CAMPOS = list(A.COLUMNAS) + ["otra"]
TEMAS = list(A.TEMAS_FAQ) + ["otra"]
NUMEROS = list(B.NUMEROS)


def mensajes():
    """Los treinta mensajes con respuestas de Luna grabadas, W1 y T1: los de la FICHA 126 seccion 6."""
    out = {}
    for f in ("calibrar_W1.jsonl", "calibrar_T1.jsonl"):
        for linea in open(os.path.join(HERR, f), encoding="utf-8"):
            d = json.loads(linea)
            out[d["clave"]] = d["mensaje"]
    return out


_COND = {"type": "object", "additionalProperties": False, "properties": {
    "campo": {"type": "string", "enum": CAMPOS},
    "valor": {"type": ["string", "null"], "description": "el valor literal del indice; para si o no, si o no"},
    "min": {"type": ["number", "null"]},
    "max": {"type": ["number", "null"]},
    "niega": {"type": "boolean", "description": "true si el cliente NO lo quiere"},
    "dicho": {"type": "string", "description": "como lo dijo el cliente, con sus palabras"}},
    "required": ["campo", "valor", "min", "max", "niega", "dicho"]}

_LINEA = {"type": "object", "additionalProperties": False, "properties": {
    "n": {"type": "integer", "description": "numero de la linea, desde 1"},
    "que": {"type": "string", "description": "lo pedido, con las palabras del cliente"},
    "accion": {"type": "string", "enum": ["pedir", "consultar", "cambiar", "quitar", "reservar"]},
    "rubro": {"type": "string", "enum": RUBROS},
    "nombrado": {"type": ["string", "null"], "description": "marca o modelo que nombro el cliente, tal cual"},
    "cantidad": {"type": ["integer", "null"], "description": "unidades de esta linea"},
    "opciones": {"type": ["integer", "null"], "description": "cuantos productos distintos quiere ver, si lo dijo"},
    "condiciones": {"type": "array", "items": _COND},
    "orden": {"type": "object", "additionalProperties": False, "properties": {
        "campo": {"type": "string", "enum": NUMEROS + [""]},
        "sentido": {"type": "string", "enum": ["asc", "desc", "medio", ""]}},
        "required": ["campo", "sentido"]},
    "consulta": {"type": "array", "items": {"type": "string", "enum": CAMPOS},
                 "description": "que dato pregunta de este producto"},
    "depende_de": {"type": ["integer", "null"], "description": "n de la linea de la que depende"},
    "si_cumple": {"type": ["string", "null"], "description": "condicion de compra que puso el cliente"},
    "destino": {"type": ["string", "null"], "description": "localidad de envio de esta linea"}},
    "required": ["n", "que", "accion", "rubro", "nombrado", "cantidad", "opciones", "condiciones", "orden", "consulta",
                 "depende_de", "si_cumple", "destino"]}

ESQUEMA = {"type": "object", "additionalProperties": False, "properties": {
    "lineas": {"type": "array", "items": _LINEA},
    "tienda": {"type": "array", "items": {"type": "object", "additionalProperties": False, "properties": {
        "tema": {"type": "string", "enum": TEMAS},
        "puntual": {"type": "string", "description": "lo puntual que pregunta, con sus palabras"}},
        "required": ["tema", "puntual"]}},
    "tope": {"type": ["number", "null"], "description": "plata maxima para todo el pedido, en pesos"},
    "pago": {"type": "array", "items": {"type": "object", "additionalProperties": False, "properties": {
        "medio": {"type": "string"}, "porcentaje": {"type": ["number", "null"]}},
        "required": ["medio", "porcentaje"]}},
    "dudas": {"type": "array", "items": {"type": "string"},
              "description": "lo que no cierra y hay que preguntarle al cliente antes de cotizar"}},
    "required": ["lineas", "tienda", "tope", "pago", "dudas"]}

SISTEMA = f"""<tienda>
<columnas>
Que significa cada columna, en que unidad viene y que no dice.
{A.glosario()}
</columnas>

<rubros>
Cada rubro con sus columnas y los valores que existen. Lo que no esta aca no se vende.
{A.indice_texto()}
</rubros>

<temas_de_la_tienda>
{", ".join(A.TEMAS_FAQ)}
</temas_de_la_tienda>
</tienda>

<tarea>
Sos el que anota pedidos de una tienda de tecnologia de Argentina. No contestas al cliente: llenas el formulario del
pedido y nada mas. Despues el sistema busca en el catalogo, hace las cuentas y escribe la respuesta.

Lee el mensaje entero de una vez, con lo que el cliente dijo antes en la charla. No lo partas en oraciones: un pedido
puede repartirse en varias frases y una frase puede referirse a otra.

Como se llena:
- Una linea por cada producto pedido y por cada destino. Si dos mouse van a lugares distintos, son dos lineas con
  cantidad 1. Resolve "los dos primeros", "el resto", "los otros" contando las unidades en el orden en que las nombro.
- rubro: uno de la lista. "cualquiera" si pide algo de toda la tienda sin decir rubro. "fuera" si la tienda no vende eso.
- condiciones: solo con columnas del indice y sus valores literales. Si lo que pide no es una columna, campo "otra",
  con sus palabras en dicho: el sistema le va a decir que la ficha no lo dice. No inventes un valor que no existe.
- orden: "el mas barato" es precio asc; "el mas caro", precio desc.
- consulta: los datos que pregunta de un producto, como garantia_meses o ram_ampliable.
- depende_de: "de la misma marca que el mouse", "si es la de 8 le agrego otra memoria", la linea de la que depende.
- tienda: cada pregunta sobre la tienda, con su tema y lo puntual con las palabras del cliente.
- tope: el maximo que dijo para todo. pago: los medios y el porcentaje de cada uno, si lo dijo.
- dudas: si las cantidades o los destinos no cierran, si nombra algo que no habia pedido, o si una referencia puede ser
  dos cosas, escribi la pregunta que hay que hacerle. Ante la duda se pregunta, no se adivina.
- Si dice "cambialo por", accion cambiar; "sacalo", quitar; "reservala", reservar; si solo pregunta, consultar.
</tarea>
"""


def entrada(texto):
    return f"<mensaje_del_cliente>\n{texto}\n</mensaje_del_cliente>"


def _llamar(texto, sistema=None, esquema=None):
    sistema = sistema or SISTEMA
    esquema = esquema or ESQUEMA
    prov = PROVEEDOR or ("openai" if os.environ.get("OPENAI_API_KEY") else
                         "openrouter" if os.environ.get("OPENROUTER_API_KEY") else "")
    t0 = time.time()
    if prov == "gemini":
        crudo, ent, sal, modo = _llamar_gemini(texto, sistema, esquema)
    elif prov == "openai":
        from openai import OpenAI
        cli = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=180, max_retries=2)
        r = cli.responses.create(model=MODELO, instructions=sistema, input=entrada(texto),
                                 reasoning={"effort": ESFUERZO},
                                 text={"format": {"type": "json_schema", "name": "formulario", "schema": esquema,
                                                  "strict": True}})
        crudo, ent, sal, modo = r.output_text, r.usage.input_tokens, r.usage.output_tokens, "esquema"
    elif prov == "openrouter":
        from openai import OpenAI
        cli = OpenAI(api_key=os.environ["OPENROUTER_API_KEY"], base_url="https://openrouter.ai/api/v1", timeout=180)
        r = cli.chat.completions.create(
            model="openai/" + MODELO, messages=[{"role": "system", "content": sistema},
                                                {"role": "user", "content": entrada(texto)}],
            response_format={"type": "json_schema", "json_schema": {"name": "formulario", "schema": esquema,
                                                                    "strict": True}},
            extra_body={"reasoning": {"effort": ESFUERZO}})
        crudo, ent, sal, modo = r.choices[0].message.content, r.usage.prompt_tokens, r.usage.completion_tokens, "esquema"
    else:
        raise SystemExit("Falta la clave: OPENAI_API_KEY u OPENROUTER_API_KEY, o FORMULARIO_PROVEEDOR=gemini con "
                         "GEMINI_API_KEY.")
    LLAMADAS.append({"proveedor": prov, "modelo": MODELO, "entrada": ent, "salida": sal,
                     "seg": round(time.time() - t0, 1), "modo": modo})
    return crudo, ent, sal


def _llamar_gemini(texto, sistema, esquema):
    """Gemini por su puerta compatible con OpenAI, como en `banco_pruebas/flujo/llamada0_modelos.py`. Si no acepta el
    esquema cerrado, se pide en modo JSON con el esquema escrito, y el control de la lectura lo revisa igual."""
    import re as _re
    from openai import BadRequestError, OpenAI
    cli = OpenAI(api_key=os.environ["GEMINI_API_KEY"], base_url=GEMINI_URL, timeout=180, max_retries=2)
    k = {"model": MODELO, "reasoning_effort": ESFUERZO,
         "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": entrada(texto)}]}
    modo = "esquema"
    r = None
    if id(esquema) not in _SIN_ESQUEMA:
        try:
            r = cli.chat.completions.create(**k, response_format={
                "type": "json_schema", "json_schema": {"name": "formulario", "schema": esquema, "strict": True}})
        except BadRequestError as e:
            _SIN_ESQUEMA.add(id(esquema))
            if len(_SIN_ESQUEMA) == 1:
                cuerpo = getattr(getattr(e, "response", None), "text", "") or str(e.body or "")
                print("Gemini no acepto el esquema cerrado, sigue en modo JSON:", str(e)[:100], cuerpo[:600])
    if r is None:
        modo = "json"
        k["messages"][0]["content"] = sistema + "\n\nDevolve solo el JSON, con este esquema:\n" + json.dumps(
            esquema, ensure_ascii=False)
        r = cli.chat.completions.create(**k, response_format={"type": "json_object"})
    crudo = (r.choices[0].message.content or "").strip()
    crudo = _re.sub(r"^```(?:json)?|```$", "", crudo, flags=_re.M).strip()
    return crudo, int(r.usage.prompt_tokens or 0), int(r.usage.completion_tokens or 0), modo


def leer_completo(texto, memoria=""):
    """El arnes de la lectura entero, pasos 2 y 3 de ARNES.md: tres lecturas en paralelo; a la que la cobertura le marca
    algo sin anotar se le pide una relectura; despues la mayoria casilla por casilla. Devuelve el formulario unido, lo
    de cada lectura y los tokens."""
    import concurrent.futures as cf
    import consenso
    import lectura

    def una(_):
        crudo, ent, sal = _llamar(lectura.entrada(texto, memoria), lectura.SISTEMA, lectura.ESQUEMA)
        try:
            lec = json.loads(crudo)
        except json.JSONDecodeError:
            lec = None
        faltan = lectura.cobertura(lec, texto)
        if faltan:
            crudo2, e2, s2 = _llamar(lectura.revisar(lectura.entrada(texto, memoria), faltan), lectura.SISTEMA,
                                     lectura.ESQUEMA)
            ent, sal = ent + e2, sal + s2
            try:
                lec2 = json.loads(crudo2)
                if len(lectura.cobertura(lec2, texto)) < len(faltan):
                    lec = lec2
            except json.JSONDecodeError:
                pass
        return lec, faltan, ent, sal

    with cf.ThreadPoolExecutor(3) as pool:
        res = list(pool.map(una, range(3)))
    forms = [lectura.resolver(json.loads(json.dumps(r[0])), texto) if r[0] else None for r in res]
    unido, acuerdo = consenso.unir_casilla(forms)
    return unido, {"lecturas": [r[0] for r in res], "formularios": forms, "cobertura": [r[1] for r in res],
                   "acuerdo": acuerdo}, sum(r[2] for r in res), sum(r[3] for r in res)


def correr(corrida, solo=None, casos=None, v2=False, v3=False):
    os.makedirs(GRABADO, exist_ok=True)
    ruta = os.path.join(GRABADO, corrida + ".jsonl")
    if casos:
        import generador
        textos = {k: m for k, (m, _) in generador.cargar(casos).items()}
    else:
        textos = mensajes()
    hechos = set()
    if os.path.exists(ruta):
        hechos = {json.loads(x)["clave"] for x in open(ruta, encoding="utf-8")}
    gastado = 0.0
    for clave, texto in textos.items():
        if (solo and clave not in solo) or clave in hechos:
            continue
        t0 = time.time()
        detalle = None
        if v3:
            form, detalle, ent, sal = leer_completo(texto)
            leido, crudo = detalle["lecturas"][0], "-"
        elif v2:
            import lectura
            crudo, ent, sal = _llamar(lectura.entrada(texto), lectura.SISTEMA, lectura.ESQUEMA)
        else:
            crudo, ent, sal = _llamar(texto)
        gastado += ent * PRECIO[0] / 1e6 + sal * PRECIO[1] / 1e6
        if not v3:
            try:
                leido = json.loads(crudo)
            except json.JSONDecodeError:
                leido = None
            form = lectura.resolver(leido, texto) if v2 else leido
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(json.dumps({"clave": clave, "modelo": MODELO, "esfuerzo": ESFUERZO, "seg": round(time.time() - t0, 1),
                                "tokens": [ent, sal], "formulario": form, "lectura": leido if (v2 or v3) else None,
                                "detalle": detalle,
                                "crudo": None if leido else crudo},
                               ensure_ascii=False) + "\n")
        print(f"{clave:14} {time.time() - t0:5.1f} s  {gastado:.4f} usd")
        if gastado > TOPE_DOLARES * (3 if v3 else 1):
            raise SystemExit(f"tope de {TOPE_DOLARES} dolares por corrida")
    print("grabado en", os.path.relpath(ruta, REPO))


def re_resolver(corrida, casos=None):
    """Vuelve a pasar por el resolver lo que el modelo ya leyo, sin llamarlo: sirve cuando cambia el codigo."""
    import lectura
    if casos:
        import generador
        textos = {k: m for k, (m, _) in generador.cargar(casos).items()}
    else:
        textos = mensajes()
    ruta = os.path.join(GRABADO, corrida + ".jsonl")
    filas = [json.loads(x) for x in open(ruta, encoding="utf-8")]
    import consenso
    for d in filas:
        if d["clave"] not in textos:
            continue
        if d.get("detalle"):  # el arnes de tres lecturas: se vuelve a unir
            forms = [lectura.resolver(json.loads(json.dumps(x)), textos[d["clave"]]) if x else None
                     for x in d["detalle"]["lecturas"]]
            d["detalle"]["formularios"] = forms
            d["formulario"] = consenso.unir_casilla(forms)[0]
        elif d.get("lectura") is not None:
            d["formulario"] = lectura.resolver(d["lectura"], textos[d["clave"]])
    with open(ruta, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(d, ensure_ascii=False) + "\n" for d in filas)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--re-resolver"]:
        a = sys.argv[2:]
        casos = a[a.index("--casos") + 1] if "--casos" in a else None
        re_resolver(a[0], casos)
        raise SystemExit
    a = sys.argv[1:]
    if a[:1] == ["--ver"]:
        print(SISTEMA)
        print(entrada(mensajes()[a[1]]))
        print(f"\n{len(SISTEMA)} caracteres de sistema")
    elif a[:1] == ["--correr"]:
        casos = a[a.index("--casos") + 1] if "--casos" in a else None
        resto = [x for x in a[2:] if x not in ("--casos", casos)]
        resto = [x for x in resto if x not in ("--v2", "--v3")]
        correr(a[1], set(resto) or None, casos, "--v2" in a, "--v3" in a)
    else:
        print(__doc__)

"""ETAPA 1: LA TRADUCCION DE LOS FRAGMENTOS DEL S3, CON EL MENSAJE ENTERO, CON CUATRO MOTORES (29-nov-2026). FICHA 113.

Cada fragmento de la primera corrida del s3 sobre los 40 largos, `primeros/separar_largos40.jsonl`, va con el mensaje
entero y la lista cerrada de `encargo.json` entera, cada concepto con lo que significa. El modelo devuelve el papel del
fragmento, los conceptos que pide, atados por esquema a la lista, y en "fuera" lo que pide y ninguno dice. Sin
embeddings: con la lista entera no hay candidato que falte. El juicio es a mano, `traducir_criterio.md`.

Motores: luna, Luna pensando bajo; luna-solo, Luna sin el mensaje entero, para ver cuanto suma el contexto; haiku,
Haiku 5.5 pensando bajo por la clave de Anthropic; terra, GPT 6.1 Terra pensando bajo, diez veces el precio de Luna.

    python3 jerga/traducir.py <motor> [--desde D001 --hasta D010] [--correr]
    python3 jerga/traducir.py --ver [--desde D001 --hasta D010]     # cada fragmento con lo de cada motor
"""
import concurrent.futures as cf, json, os, statistics, sys, threading, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.abspath(os.path.join(AQUI, "..", "..", ".."))]
_argv, sys.argv = sys.argv, ["x"]
import elegir as EL  # noqa: E402
import tabla as T  # noqa: E402
sys.argv = _argv

PRIMEROS = os.path.join(AQUI, "..", "primeros")
MOTORES = {"luna": ("openai", "gpt-6-luna", "low", 0.10, 0.50, True),
           "luna-solo": ("openai", "gpt-6-luna", "low", 0.10, 0.50, False),
           "haiku": ("anthropic", "claude-haiku-5-5", "low", 0.10, 0.50, True),
           "terra": ("openai", "gpt-6.1-terra", "low", 1.00, 5.00, True)}
TOPE = 0.30  # dolares por motor
PAPELES = ["pide", "pregunta", "equipo", "nada"]
IDS = list(T.ENCARGO["conceptos"]) + list(T.ENCARGO["campos"]) + list(T.ENCARGO["temas"])
LISTA = "\n".join(f"- {c}: {EL.significado(c)}" for c in IDS)
ESQUEMA = {"type": "object", "additionalProperties": False, "required": ["papel", "conceptos", "fuera"], "properties": {
    "papel": {"type": "array", "items": {"type": "string", "enum": PAPELES}},
    "conceptos": {"type": "array", "items": {"type": "string", "enum": IDS}},
    "fuera": {"type": "array", "items": {"type": "string"}}}}
SISTEMA = """Sos el traductor de una tienda online de tecnologia. Del mensaje de un cliente argentino ya se separo un fragmento. Tu tarea: decir que quiere el cliente en ESE fragmento, desde su punto de vista, con la lista de conceptos. No busques en el catalogo ni decidas si hay stock: eso viene despues.
- papel: pide, si pide un producto o una caracteristica de lo que compra; pregunta, si pregunta por un producto o a la tienda; equipo, si describe lo que ya tiene; nada, si es saludo, charla o comentario. Puede tener dos.
- conceptos: los de la lista que el fragmento pide o pregunta. Si pide un producto, su rubro, aunque lo nombre sin decir cual es, como "y otro igual" o "el de mi hermano": el mensaje entero te dice a que se refiere. Lo que el cliente ya tiene no es lo que pide. No pongas ninguno que el fragmento no pida.
- fuera: lo que el fragmento pide y ningun concepto de la lista dice, con las palabras del cliente: un producto que no esta en la lista o una condicion como "que no haga ruido". No lo fuerces a un concepto parecido.
LISTA DE CONCEPTOS:
""" + LISTA
_lock = threading.Lock()


def fragmentos(desde="D001", hasta="D040"):
    ms = {m["id"]: m["texto"] for m in json.load(open(os.path.join(PRIMEROS, "largos40.json"), encoding="utf-8"))}
    for d in map(json.loads, open(os.path.join(PRIMEROS, "separar_largos40.jsonl"), encoding="utf-8")):
        if d["corrida"] == "luna" and d["prompt"] == "s3" and desde <= d["id"] <= hasta:
            for i, f in enumerate(d["textos"]):
                if f.strip() and f.strip() not in ("y", "e"):
                    yield f"{d['id']}|{i}", ms[d["id"]], f.strip()


def pedir(motor, mensaje, fila):
    prov, modelo, esfuerzo, pe, ps, con = MOTORES[motor]
    usuario = (f"MENSAJE DEL CLIENTE: {mensaje}\n" if con else "") + f"FRAGMENTO: {fila}"
    t0 = time.time()
    for intento in range(6):
        try:
            if prov == "anthropic":
                import anthropic
                r = anthropic.Anthropic(api_key=os.environ["CLAUDE_API_KEY"]).messages.create(
                    model=modelo, max_tokens=4000, system=SISTEMA, messages=[{"role": "user", "content": usuario}],
                    output_config={"effort": esfuerzo, "format": {"type": "json_schema", "schema": ESQUEMA}})
                txt = next((b.text for b in r.content if b.type == "text"), "")
                e, s = r.usage.input_tokens, r.usage.output_tokens
            else:
                from openai import OpenAI
                r = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=120, max_retries=0).chat.completions.create(
                    model=modelo, reasoning_effort=esfuerzo,
                    messages=[{"role": "system", "content": SISTEMA}, {"role": "user", "content": usuario}],
                    response_format={"type": "json_schema", "json_schema": {"name": "t", "strict": True, "schema": ESQUEMA}})
                txt = r.choices[0].message.content or ""
                e, s = int(r.usage.prompt_tokens or 0), int(r.usage.completion_tokens or 0)
            break
        except Exception as ex:  # noqa: BLE001
            if intento == 5:
                raise
            print("reintento", motor, str(ex)[:120])
            time.sleep(3 * (intento + 1))
    sal = json.loads(txt[txt.find("{"):txt.rfind("}") + 1])
    return sal, {"seg": round(time.time() - t0, 2), "entrada": e, "salida": s, "dolares": (e * pe + s * ps) / 1e6}


def grabado_de(motor):
    return os.path.join(AQUI, f"traducir_{motor}.jsonl")


def grabado(motor):
    f = grabado_de(motor)
    return {r["clave"]: r for r in map(json.loads, open(f, encoding="utf-8"))} if os.path.exists(f) else {}


def correr(motor, desde, hasta):
    hay = grabado(motor)
    gasto = sum(r["dolares"] for r in hay.values())
    faltan = [x for x in fragmentos(desde, hasta) if x[0] not in hay]

    def uno(x):
        clave, msg, fila = x
        sal, uso = pedir(motor, msg, fila)
        r = {"clave": clave, "fila": fila, **sal, **uso}
        with _lock:
            open(grabado_de(motor), "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
        return r
    with cf.ThreadPoolExecutor(6) as ex:
        for r in ex.map(uno, faltan):
            gasto += r["dolares"]
            if gasto > TOPE:
                raise SystemExit(f"{motor}: tope de {TOPE} dolares")


def ver(desde, hasta):
    G = {m: grabado(m) for m in MOTORES}
    ult = None
    for clave, msg, fila in fragmentos(desde, hasta):
        if clave.split("|")[0] != ult:
            ult = clave.split("|")[0]
            print(f"\n=== {ult}  {msg}")
        print(f"  [{clave.split('|')[1]}] {fila}")
        for m in MOTORES:
            r = G[m].get(clave)
            if r:
                print(f"      {m:9} {'+'.join(r['papel']):15} {', '.join(r['conceptos'])}"
                      + (f"  FUERA: {' / '.join(r['fuera'])}" if r["fuera"] else ""))
    for m in MOTORES:
        rs = [r for k, r in G[m].items() if desde <= k.split("|")[0] <= hasta]
        if rs:
            s = sorted(r["seg"] for r in rs)
            print(f"{m:9} {len(rs)} fragmentos, mediana {statistics.median(s):.2f} s, p90 {s[int(len(s) * .9) - 1]:.2f} s,"
                  f" {sum(r['dolares'] for r in rs) * 100:.2f} centavos")


if __name__ == "__main__":
    a = sys.argv
    desde = a[a.index("--desde") + 1] if "--desde" in a else "D001"
    hasta = a[a.index("--hasta") + 1] if "--hasta" in a else "D040"
    if "--ver" in a:
        ver(desde, hasta)
    elif "--correr" in a:
        correr(a[1], desde, hasta)

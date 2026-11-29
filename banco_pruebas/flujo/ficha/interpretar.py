"""PASO 2: LA INTERPRETACION POR TURNO, CON LA CHARLA Y LA FICHA DEL PEDIDO (29-nov-2026). FICHA 113.

El paso 1 mostro que 9 de los 18 turnos que fallan en las 26 charlas fallan porque la llamada 0 del bot interpreta el
mensaje solo, sin la charla: "el otro tiene stock?" queda "el otro". Aca una sola llamada por turno recibe el mensaje,
la charla anterior grabada y la ficha que devolvio este mismo paso en el turno anterior, y devuelve la ficha
actualizada y lo que hace este turno, atado por esquema a la lista cerrada de `jerga/encargo.json`. Cada turno trae
citas literales del mensaje; el codigo verifica que esten. No busca en la tienda ni redacta. El juicio es a mano, con
`interpretar_criterio.md`.

    python3 ficha/interpretar.py <motor> --correr [C44 K21 ...]
    python3 ficha/interpretar.py --ver [C44 ...]          # cada turno con lo de cada motor
"""
import concurrent.futures as cf, json, os, re, statistics, sys, threading, time, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
sys.path[:0] = [os.path.join(AQUI, "..", "jerga"), REPO]
_argv, sys.argv = sys.argv, ["x"]
import elegir as EL  # noqa: E402
import tabla as T  # noqa: E402
sys.argv = _argv
from banco_pruebas import agente_replay as R  # noqa: E402

MOTORES = {"luna": ("openai", "gpt-6-luna", "low", 0.10, 0.50),
           "terra": ("openai", "gpt-6.1-terra", "low", 1.00, 5.00),
           "dspro": ("deepseek", "deepseek-v4-pro", "low", 0.89, 1.50),
           # 29-nov, orden de Martin: un modelo de primera linea en la misma llamada, para ver si el 69 de 75 es del
           # modelo o de la informacion. Por la clave de Anthropic, con la parte fija del prompt en cache.
           "sonnet": ("anthropic", "claude-sonnet-5-5", "low", 2.00, 10.00)}
TOPE = 0.60  # dolares por motor
E = T.ENCARGO
RUBROS = [c for c in E["conceptos"] if c.startswith("rubro:")] + ["fuera"]
CONCEPTOS = [c for c in E["conceptos"] if not c.startswith(("rubro:", "orden:"))]
ORDEN = [c for c in E["conceptos"] if c.startswith("orden:")] + [""]
CAMPOS, TEMAS = list(E["campos"]), list(E["temas"])
ACCIONES = ["pide_nuevo", "pregunta_producto", "cambia", "saca", "confirma", "pregunta_tienda", "da_dato", "charla"]
LISTA = "\n".join(f"- {c}: {EL.significado(c)}" for c in RUBROS[:-1] + CONCEPTOS + ORDEN[:-1] + CAMPOS + TEMAS)
S, I, A = {"type": "string"}, {"type": "integer"}, lambda x: {"type": "array", "items": x}
EN = lambda v: {"type": "string", "enum": v}  # noqa: E731


def obj(p):
    return {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}


ESQUEMA = obj({
    "productos": A(obj({"id": S, "producto": S, "rubro": EN(RUBROS), "nombrado": S, "cantidad": I, "destino": S,
                        "conceptos": A(EN(CONCEPTOS)), "condiciones": A(S),
                        "estado": EN(["pedido", "consultado", "descartado"])})),
    "pedido": obj({"destino": S, "pago": S, "reparto_pago": S, "presupuesto": S, "nombre": S}),
    "turno": obj({"acciones": A(EN(ACCIONES)), "sobre": A(S), "orden": EN(ORDEN), "temas": A(EN(TEMAS)),
                  "campos": A(EN(CAMPOS)), "duda": S, "citas": A(S)})})

SISTEMA = """Sos el interprete de una tienda online de tecnologia de Argentina. En cada turno recibis la charla anterior, la ficha del pedido como quedo en el turno anterior y el mensaje nuevo del cliente. Tu unica tarea es entender que quiere el cliente y devolver la ficha actualizada. No contestas, no buscas en el catalogo ni decidis si hay stock.

La ficha:
- productos: cada producto que el cliente pidio o por el que pregunto en toda la charla. id corto y estable, "p1", "p2": un producto que ya estaba conserva su id. producto: como lo dice el cliente. rubro: de la lista, o "fuera" si no esta. nombrado: marca o modelo que el cliente nombro o eligio de lo que se le mostro, como "Logitech G203"; vacio si no. cantidad: 0 si no la dijo. destino: si va a un lugar distinto del resto. conceptos: los de la lista que pide para ese producto. condiciones: lo que pide y la lista no dice, en sus palabras. estado: pedido si lo quiere, consultado si solo pregunto, descartado si lo saco o lo cambio por otro.
- pedido: lo que vale para todo: destino, pago, reparto del pago, presupuesto, nombre del cliente.
- turno: lo que hace este mensaje. acciones: pide_nuevo, pregunta_producto, cambia, saca, confirma, pregunta_tienda, da_dato, charla. sobre: los id de los productos a los que se refiere. orden, temas y campos: de la lista, lo que pregunta en este turno. duda: si no se puede saber a que se refiere, decilo; si no, vacio. citas: los pedazos del mensaje nuevo, copiados letra por letra, que justifican lo que entendiste.

Las reglas:
- El mensaje se entiende con la charla. "el otro", "ese", "de esos", "y en blanco?", "y teclados?" o "mejor 2" se refieren a lo anterior: resolvelo con la charla y la ficha. Lo que el cliente dijo antes y no cambio sigue valiendo para lo que pide ahora; lo que descarta, como "ya no importa la marca", sale.
- Un cambio modifica la ficha: "el teclado era una memoria" saca el teclado y suma una memoria; "mejor 2" cambia la cantidad.
- No inventes nada que el cliente no dijo. Si no se puede saber, ponelo en duda en vez de elegir.

LISTA:
""" + LISTA
_lock = threading.Lock()


def nrm(t):
    t = unicodedata.normalize("NFKD", t.lower())
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in t if not unicodedata.combining(c))))


def citas_falsas(mensaje, citas):
    m = nrm(mensaje)
    return [c for c in citas if nrm(c) and nrm(c) not in m]


def pedir(motor, sistema, usuario):
    prov, modelo, esfuerzo, pe, ps = MOTORES[motor]
    if prov == "anthropic":
        return pedir_anthropic(modelo, esfuerzo, pe, ps, sistema, usuario)
    from openai import OpenAI
    k = {"model": modelo, "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],
         "reasoning_effort": esfuerzo}
    if prov == "deepseek":
        cli = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com", timeout=180)
        k["response_format"] = {"type": "json_object"}
        k["messages"][0]["content"] += "\nDevolve solo el JSON, con este esquema: " + json.dumps(ESQUEMA)
    else:
        cli = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=180, max_retries=0)
        k["response_format"] = {"type": "json_schema", "json_schema": {"name": "ficha", "strict": True, "schema": ESQUEMA}}
    t0 = time.time()
    for intento in range(6):
        try:
            r = cli.chat.completions.create(**k)
            break
        except Exception as ex:  # noqa: BLE001
            if intento == 5:
                raise
            print("reintento", motor, str(ex)[:150])
            time.sleep(4 * (intento + 1))
    txt = r.choices[0].message.content or ""
    e, s = int(r.usage.prompt_tokens or 0), int(r.usage.completion_tokens or 0)
    sal = json.loads(txt[txt.find("{"):txt.rfind("}") + 1])
    return sal, {"seg": round(time.time() - t0, 2), "entrada": e, "salida": s, "dolares": (e * pe + s * ps) / 1e6}


def pedir_anthropic(modelo, esfuerzo, pe, ps, sistema, usuario):
    import anthropic
    cli = anthropic.Anthropic(api_key=os.environ["CLAUDE_API_KEY"], max_retries=0)
    t0 = time.time()
    for intento in range(6):
        try:
            r = cli.messages.create(
                model=modelo, max_tokens=8000, messages=[{"role": "user", "content": usuario}],
                system=[{"type": "text", "text": sistema, "cache_control": {"type": "ephemeral"}}],
                output_config={"effort": esfuerzo, "format": {"type": "json_schema", "schema": ESQUEMA}})
            break
        except anthropic.APIStatusError as ex:
            if ex.status_code in (400, 401, 402, 403):  # sin saldo o rechazado: se corta, lo grabado queda
                raise SystemExit(f"anthropic {ex.status_code}: {str(ex)[:200]}")
            if intento == 5:
                raise
            time.sleep(4 * (intento + 1))
        except Exception:  # noqa: BLE001
            if intento == 5:
                raise
            time.sleep(4 * (intento + 1))
    txt = next((b.text for b in r.content if b.type == "text"), "")
    u = r.usage
    e, cw, cr, s = u.input_tokens, u.cache_creation_input_tokens or 0, u.cache_read_input_tokens or 0, u.output_tokens
    dol = (e * pe + cw * pe * 1.25 + cr * pe * 0.1 + s * ps) / 1e6
    sal = json.loads(txt[txt.find("{"):txt.rfind("}") + 1])
    return sal, {"seg": round(time.time() - t0, 2), "entrada": e + cw + cr, "cache_leida": cr, "salida": s, "dolares": dol}


def usuario(charla, i, ficha):
    previo = "\n".join(f"CLIENTE: {t['mensaje']}\nTIENDA: {t['respuesta'][:700]}" for t in charla[:i]) or "(es el primer mensaje)"
    return (f"CHARLA ANTERIOR:\n{previo}\n\nFICHA DEL PEDIDO HASTA AHORA:\n"
            f"{json.dumps(ficha, ensure_ascii=False) if ficha else '(vacia)'}\n\nMENSAJE NUEVO DEL CLIENTE: {charla[i]['mensaje']}")


def grabado_de(motor):
    return os.path.join(AQUI, f"interpretar_{motor}.jsonl")


def grabado(motor):
    f = grabado_de(motor)
    return {r["clave"]: r for r in map(json.loads, open(f, encoding="utf-8"))} if os.path.exists(f) else {}


def correr(motor, ids):
    C, hay = R._charlas(), grabado(motor)
    gasto = [sum(r["dolares"] for r in hay.values())]

    def charla(cid):
        ficha = None
        for i, t in enumerate(C[cid]):
            clave = f"{cid}|{i}"
            if clave in hay:
                ficha = {k: hay[clave][k] for k in ("productos", "pedido")}
                continue
            if gasto[0] > TOPE:
                raise SystemExit(f"{motor}: tope de {TOPE} dolares")
            sal, uso = pedir(motor, SISTEMA, usuario(C[cid], i, ficha))
            r = {"clave": clave, "mensaje": t["mensaje"], **sal, **uso,
                 "citas_falsas": citas_falsas(t["mensaje"], (sal.get("turno") or {}).get("citas") or [])}
            with _lock:
                gasto[0] += uso["dolares"]
                open(grabado_de(motor), "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
            ficha = {k: sal.get(k) for k in ("productos", "pedido")}
    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(charla, ids or sorted(C)))


def corto(r):
    t = r.get("turno") or {}
    ps = "; ".join(f"{p['id']} {p['rubro'].replace('rubro:', '')} {p['nombrado']} x{p['cantidad']} {p['estado'][:4]}"
                   + (f" a {p['destino']}" if p["destino"] else "")
                   + (f" [{', '.join(p['conceptos'] + p['condiciones'])}]" if p["conceptos"] or p["condiciones"] else "")
                   for p in r.get("productos") or [])
    pd = {k: v for k, v in (r.get("pedido") or {}).items() if v}
    return (f"{'+'.join(t.get('acciones') or [])} sobre {','.join(t.get('sobre') or [])} {t.get('orden') or ''} "
            f"{' '.join(t.get('temas') or [])} {' '.join(t.get('campos') or [])}"
            + (f" DUDA: {t['duda']}" if t.get("duda") else "") + (f" CITA FALSA {r['citas_falsas']}" if r.get("citas_falsas") else "")
            + f"\n          productos: {ps}" + (f"\n          pedido: {pd}" if pd else ""))


def ver(ids):
    C, G = R._charlas(), {m: grabado(m) for m in MOTORES}
    for cid in ids or sorted(C):
        print(f"\n===== {cid}")
        for i, t in enumerate(C[cid]):
            print(f"\n  t{i} > {t['mensaje']}")
            for m in MOTORES:
                r = G[m].get(f"{cid}|{i}")
                if r:
                    print(f"    {m:6} {corto(r)}")
    for m in MOTORES:
        rs = list(G[m].values())
        if rs:
            s = sorted(r["seg"] for r in rs)
            print(f"{m:6} {len(rs)} turnos, mediana {statistics.median(s):.2f} s, p90 {s[int(len(s) * .9) - 1]:.2f} s, "
                  f"{sum(r['dolares'] for r in rs) * 100:.2f} centavos, citas falsas {sum(bool(r['citas_falsas']) for r in rs)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    ids = [x for x in a if re.fullmatch(r"[A-Z]\d+", x)]
    if "--ver" in a:
        ver(ids)
    elif "--correr" in a:
        correr(a[0], ids)

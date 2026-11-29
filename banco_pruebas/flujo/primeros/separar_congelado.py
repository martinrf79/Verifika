"""El s3 con su control sobre el conjunto congelado, `congelado.json`, tres corridas con razonamiento bajo. Graba en
`separar_congelado.jsonl`. El juicio es a mano, con `congelado_criterio.md`. 29-nov, FICHA 113.

    python3 primeros/separar_congelado.py --correr   # las tres corridas, retoma lo grabado
    python3 primeros/separar_congelado.py largos40.json --correr   # otro conjunto, graba en separar_largos40.jsonl
    python3 primeros/separar_congelado.py largos40.json --prompt g1 --correr   # agrupar en vez de cortar
    python3 primeros/separar_congelado.py largos40.json --modelo or-haiku --correr   # otro modelo
    python3 primeros/separar_congelado.py            # cada mensaje con sus tres cortes, latencia y costo
"""
import concurrent.futures as cf, json, os, statistics, sys, threading, time
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
_argv, sys.argv = sys.argv, ["x"]
import separar as S, llamada0_modelos as L  # noqa: E402
sys.argv = _argv
OUT = os.path.join(AQUI, "separar_congelado.jsonl")
PROMPT = sys.argv[sys.argv.index("--prompt") + 1] if "--prompt" in sys.argv else "s3"
MOD = sys.argv[sys.argv.index("--modelo") + 1] if "--modelo" in sys.argv else "luna"
CORRIDAS = [(MOD, PROMPT), (MOD, PROMPT + "#2"), (MOD, PROMPT + "#3")]
lock = threading.Lock()


def uno(c, p, m):
    intentos, seg, dol = [], 0, 0
    for _ in range(2):
        for r in range(4):
            try:
                sal, _e, _s, sg, dl, _ = L.pedir(c, p, m["texto"])
                break
            except Exception:  # noqa: BLE001
                if r == 3:
                    raise
                time.sleep(2 ** r)
        gs = [g for g in (sal or {}).get("grupos") or [] if isinstance(g, dict)]
        frs = [f for f in (sal or {}).get("fragmentos") or [] if isinstance(f, dict)]
        if frs:
            gs = [{"tipo": "grupo", "pedazos": g} for g in S.unir(frs)]
        ts = (sal or {}).get("textos") or [x for g in gs for x in g.get("pedazos") or []]
        if frs:
            ts = [f.get("texto") or "" for f in frs]
        pr = S.control(m["texto"], ts)
        seg += sg; dol += dl or 0
        intentos.append({"textos": ts, "grupos": gs, "problemas": pr, "seg": sg})
        if not pr:
            break
    cayo = bool(intentos[-1]["problemas"])
    d = {"corrida": c, "prompt": p, "id": m["id"], "intentos": intentos,
         "textos": [m["texto"]] if cayo else intentos[-1]["textos"],
         "grupos": [] if cayo else intentos[-1]["grupos"], "seg": round(seg, 2), "dolares": dol, "cayo": cayo}
    with lock:
        open(OUT, "a", encoding="utf-8").write(json.dumps(d, ensure_ascii=False) + "\n")
    return d


def grabado():
    if not os.path.exists(OUT):
        return {}
    return {(d["prompt"], d["id"]): d for d in map(json.loads, open(OUT, encoding="utf-8")) if d["corrida"] == MOD}


CONJ = next((a for a in sys.argv[1:] if a.endswith(".json")), "congelado.json")
ms = json.load(open(os.path.join(AQUI, CONJ), encoding="utf-8"))
OUT = os.path.join(AQUI, "separar_" + CONJ.replace(".json", ".jsonl"))
if "--correr" in sys.argv:
    hay = grabado()
    for c, p in CORRIDAS:
        with cf.ThreadPoolExecutor(6) as ex:
            list(ex.map(lambda m: uno(c, p, m), [m for m in ms if (p, m["id"]) not in hay]))
hay = grabado()
for m in ms:
    print(f"\n{m['id']}  {m['texto']}")
    for _, p in CORRIDAS:
        d = hay.get((p, m["id"]))
        if d:
            extra = " CAYO" if d["cayo"] else (" segundo pedido" if len(d["intentos"]) > 1 else "")
            if d.get("grupos"):
                print(f"  {p:5}{extra}:")
                for g in d["grupos"]:
                    print(f"      {g['tipo']:9} " + " + ".join(x.strip() for x in g["pedazos"]))
            else:
                print(f"  {p:5}{extra}: " + " | ".join(d["textos"]))
ds = [d for (p, _), d in hay.items() if p.split("#")[0] == PROMPT]
if ds:
    s = sorted(d["seg"] for d in ds)
    print(f"\n{len(ds)} cortes, mediana {statistics.median(s):.2f} s, p90 {s[int(len(s) * .9) - 1]:.2f} s, "
          f"maximo {s[-1]:.2f} s, segundo pedido {sum(len(d['intentos']) > 1 for d in ds)}, cayo {sum(d['cayo'] for d in ds)}, "
          f"costo {sum(d['dolares'] for d in ds) * 100:.2f} centavos")

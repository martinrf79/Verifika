"""LA LECTURA DE LUNA CONTRA LA PERFECTA, 13-dic-2026, pedido de Martin: solo la lectura, sin la redaccion.

En cada turno de las 89 charlas de vara_58, Luna recibe lo mismo que en el camino perfecto: la charla, el pedido y lo
mostrado que dejo la lectura perfecta en los turnos anteriores. Asi un error de un turno no arrastra a los siguientes y
cada turno se mide solo. Se graba su lectura, y el codigo resuelve las dos, la de Luna y la perfecta: se comparan el
pedido que queda y los productos que muestra cada una. La comparacion marca; la revision la hace una persona.

    python3 lectura_luna.py ETIQUETA [C01,C02 | todo]       tope en dolares: DOLARES, por defecto 0.45
    GRABADA=l1 python3 lectura_luna.py l1r todo            sin clave: las lecturas de Luna grabadas en luna_l1.jsonl
"""
import json, os, re, sys, time
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, REPO); sys.path.insert(0, REPO + "/banco_pruebas"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(REPO)
from app.core.formulario import ficha as FI
from lecturas_perfectas import LECTURAS
import costo

etq, pedidas = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "todo")
tope = float(os.environ.get("DOLARES") or 0.45)
vara = json.load(open(REPO + "/banco_pruebas/vara_58.json", encoding="utf-8"))["charlas"]
sel = [c for c in vara if pedidas == "todo" or c["id"] in pedidas.split(",")]
salida = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"luna_{etq}.jsonl")


def gastado():
    return sum(costo.dolares(x["entrada"], x["salida"], x["modelo"]) for x in FI.LLAMADAS)


def _numero(patron, filas):
    p, _, k = str(patron).partition("#")
    hall = [int(a) for a, b in filas if p.lower() in b.lower()]
    return hall[int(k or 1) - 1] if len(hall) >= int(k or 1) else None


def perfecta(cid, i, entrada):
    lec = json.loads(json.dumps(LECTURAS[cid][i]))
    mos = re.findall(r"^M(\d+): (.+)$", entrada.split("<mostrado>")[1].split("</mostrado>")[0], re.M)
    ren = re.findall(r"^R(\d+): (.+)$", entrada.split("<pedido_anotado>")[1].split("</pedido_anotado>")[0], re.M)
    for l in lec["lineas"]:
        l["mostrados"] = [x for x in (_numero(m, mos[::-1]) for m in l["mostrados"]) if x is not None]
    for o in lec["operaciones"]:
        o["renglon"] = _numero(o["renglon"], ren) if o["renglon"] is not None else None
    return lec


def pedido(ficha):
    return sorted(f"{r['cantidad']} {r['producto']} {r.get('color') or ''} > {FI.n(r.get('destino'))}"
                  for r in ficha["lineas"])


def mostrados(det):
    return sorted({" | ".join(k) for v in det["resultados"].values() for k in v.get("ks") or []})


def temas(lec):
    return sorted({t for l in lec["lineas"] for t in l.get("temas") or []})


GRABADA = {}
if os.environ.get("GRABADA"):
    GRABADA = {(f["id"], f["turno"]): f["luna"] for f in map(json.loads, open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)), f"luna_{os.environ['GRABADA']}.jsonl"), encoding="utf-8"))}
hechos = set()
if os.path.exists(salida):
    hechos = {json.loads(x)["id"] for x in open(salida, encoding="utf-8")}
with open(salida, "a", encoding="utf-8") as fh:
    for c in sel:
        if c["id"] in hechos:
            continue
        if gastado() >= tope:
            print("TOPE", flush=True)
            break
        charla, anterior = [], {}
        for i, t in enumerate(c["turnos"]):
            msg = t["texto"]
            entrada = FI.entrada(charla, anterior, msg)
            t0 = time.time()
            try:
                luna = (GRABADA[(c["id"], i)] if GRABADA
                        else FI._llamar(entrada, FI.SISTEMA, FI.ESQUEMA, "ficha"))
                error = None
            except Exception as e:  # noqa: BLE001
                luna, error = None, f"{type(e).__name__}: {e}"[:300]
            perf = perfecta(c["id"], i, entrada)
            fp, bp, dp = FI.resolver(json.loads(json.dumps(perf)), anterior, msg)
            fila = {"id": c["id"], "turno": i, "cliente": msg, "casillas": [x.get("n") for x in t.get("casillas") or []],
                    "seg": round(time.time() - t0, 1), "error": error, "luna": luna, "perfecta": perf,
                    "perfecta_bloques": [b["texto"] for b in bp]}
            if luna is not None:
                try:
                    fl, bl, dl = FI.resolver(json.loads(json.dumps(luna)), anterior, msg)
                    fila["luna_bloques"] = [b["texto"] for b in bl]
                    fila["igual_pedido"] = pedido(fl) == pedido(fp)
                    fila["igual_mostrado"] = mostrados(dl) == mostrados(dp)
                    fila["igual_temas"] = temas(luna) == temas(perf)
                    fila["luna_pedido"], fila["perfecta_pedido"] = pedido(fl), pedido(fp)
                    fila["luna_mostrado"], fila["perfecta_mostrado"] = mostrados(dl), mostrados(dp)
                except Exception as e:  # noqa: BLE001 — una lectura que rompe el codigo es un error del codigo
                    fila["error_codigo"] = f"{type(e).__name__}: {e}"[:300]
            fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"{c['id']} t{i + 1} {fila['seg']}s pedido={fila.get('igual_pedido')} mostrado={fila.get('igual_mostrado')}"
                  f" temas={fila.get('igual_temas')} gasto {gastado():.3f}", flush=True)
            # el turno siguiente arranca de lo que dejo la lectura perfecta
            charla = charla + [("Cliente", msg), ("Tienda", FI.armado(bp))]
            anterior = fp
print(f"FIN gasto {gastado():.3f} dolares, llamadas {len(FI.LLAMADAS)}", flush=True)

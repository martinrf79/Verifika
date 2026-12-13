"""Muestra cada turno donde la lectura de Luna deja otro pedido, otros productos mostrados u otros temas que la perfecta.

    python3 comparar_luna.py ETIQUETA [--breve]
"""
import json, os, sys

etq = sys.argv[1]
breve = "--breve" in sys.argv
filas = [json.loads(x) for x in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"luna_{etq}.jsonl"), encoding="utf-8")]
cuenta = {"turnos": len(filas), "error": 0, "error_codigo": 0, "pedido": 0, "mostrado": 0, "temas": 0, "igual": 0}
for f in filas:
    if f.get("error"):
        cuenta["error"] += 1
    if f.get("error_codigo"):
        cuenta["error_codigo"] += 1
    difs = [k for k in ("pedido", "mostrado", "temas") if f.get(f"igual_{k}") is False]
    for k in difs:
        cuenta[k] += 1
    if not difs and not f.get("error") and not f.get("error_codigo"):
        cuenta["igual"] += 1
        continue
    print(f"=== {f['id']} t{f['turno'] + 1}: {', '.join(difs) or f.get('error') or f.get('error_codigo')}")
    print("cliente:", f["cliente"])
    if breve:
        continue
    for nombre in ("luna", "perfecta"):
        lec = f.get(nombre) or {}
        for l in lec.get("lineas") or []:
            print(f"  {nombre[:4]} {l['tipo']} | {l['rubro']} | nom={l.get('nombrados')} mos={l.get('mostrados')} dep={l.get('depende_de')}"
                  f" fil={[(x['campo'], x.get('valor'), x.get('min'), x.get('max')) for x in l.get('filtros') or []]}"
                  f" ord={l.get('orden')} datos={l.get('datos')} temas={l.get('temas')} rep={l.get('reparto')} cond={l.get('condicion')}"
                  f" aclarar={l.get('aclarar')}")
        for o in lec.get("operaciones") or []:
            print(f"  {nombre[:4]} OP {o}")
    if "pedido" in difs:
        print("  pedido luna:", f.get("luna_pedido"))
        print("  pedido perf:", f.get("perfecta_pedido"))
    if "mostrado" in difs:
        print("  mostrado luna:", f.get("luna_mostrado"))
        print("  mostrado perf:", f.get("perfecta_mostrado"))
print(json.dumps(cuenta))

import json, sys
for x in open(sys.argv[1], encoding="utf-8"):
    r = json.loads(x)
    if len(sys.argv) > 2 and r["id"] not in sys.argv[2].split(","):
        continue
    print(f"\n===== {r['id']} {r['clase']} t{r['turno']+1}  {r['seg']}s")
    print("CLIENTE:", r["cliente"])
    print("CASILLAS:", r["casillas"])
    for i, l in enumerate(r.get("llamadas") or []):
        s = l["salida"]
        print(f" LUNA{i}: lineas=" + json.dumps([(a['que'], a['producto'], a['elegido_por'], a['cantidad'], a['destino']) for a in s['lineas']], ensure_ascii=False))
        print(f"        cant={s['cantidades_pedidas']} total={s['total_anunciado']} pago={s['pago']} quitados={s['quitados']} cerrar={s['quiere_cerrar']}")
        print(f"        preguntas={s['preguntas']} texto={s['texto']!r}")
    c = r.get("control") or {}
    if c.get("extra") or c.get("antes") != c.get("despues"):
        print(" CODIGO: extra=", c.get("extra"), " cambio lineas:", c.get("antes") != c.get("despues"))
    if r.get("error"):
        print(" ERROR:", r["error"])
    print(" LEYO:", r["leyo"].replace("\n", " | ")[:900])

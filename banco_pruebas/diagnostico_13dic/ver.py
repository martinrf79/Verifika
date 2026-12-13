"""Lee una corrida de diag.py turno por turno: python3 ver.py diag_d2.jsonl [C01,C02]. Lee la d1, de la ficha
anterior, y las de la ficha rehecha el 13-dic, con su lectura por lineas, lo resuelto, los bloques y la redaccion."""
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
        if "lineas" in s and "operaciones" in s:
            for a in s["lineas"]:
                print(f" LINEA {a['id']} {a['tipo']} {a['rubro']} «{a['frase']}» -> «{a['reescrita']}» nombrados={a['nombrados']}"
                      f" M={a['mostrados']} dep={a['depende_de']} filtros={[(f['campo'], f['valor'], f['min'], f['max'], 'no' if f['niega'] else '', 'pref' if f['preferente'] else '') for f in a['filtros']]}"
                      f" orden={a['orden']} cuantos={a['cuantos']} datos={a['datos']} temas={a['temas']} equipo={a['equipo_del_cliente']}"
                      f" reparto={a['reparto']} cond={a['condicion']} aclarar={a['aclarar']}")
            for o in s["operaciones"]:
                print(f" OP {o}")
            print(f"        pago={s['pago']} nombre={s['nombre_cliente']} tope={s['tope']} cerrar={s['quiere_cerrar']} total={s['total_anunciado']}")
        elif "texto" in s and len(s) == 1:
            print(f" REDACCION{i}: {s['texto']!r}")
        else:  # la ficha anterior, corrida d1
            print(f" LUNA{i}: lineas=" + json.dumps([(a['que'], a['producto'], a['elegido_por'], a['cantidad'], a['destino']) for a in s['lineas']], ensure_ascii=False))
            print(f"        texto={s.get('texto')!r}")
    if r.get("resultados"):
        print(" RESUELTO:", json.dumps(r["resultados"], ensure_ascii=False))
    if r.get("redaccion"):
        print(" REDACCION:", r["redaccion"].get("redaccion"), [i.get("motivo") for i in r["redaccion"].get("intentos") or []])
    if r.get("pedido") is not None:
        print(" PEDIDO:", [(p["cantidad"], p["producto"], p.get("color"), p["destino"], p["elegido_por"]) for p in r["pedido"]])
    if r.get("error"):
        print(" ERROR:", r["error"])
    print(" LEYO:", r["leyo"].replace("\n", " | ")[:1500])

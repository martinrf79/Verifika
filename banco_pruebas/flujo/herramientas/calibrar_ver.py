import json, sys
f = sys.argv[1]
solo = sys.argv[2].split(",") if len(sys.argv) > 2 else None
for r in map(json.loads, open(f)):
    if solo and r["clave"] not in solo:
        continue
    print("=" * 100)
    print(r["clave"], "|", r["mensaje"].replace("\n", " / ")[-420:])
    for t in r["traza"]:
        a = dict(t["args"])
        if t["herramienta"] == "responder":
            continue
        if t["herramienta"] == "buscar_catalogo":
            fs = [f"{'NO ' if x.get('niega') else ''}{x['campo']}={x.get('valor')}" + (f"[{x.get('min')},{x.get('max')}]" if x.get('min') is not None or x.get('max') is not None else "") for x in a.get("filtros") or []]
            res = t["resultado"]
            filas = [x["id"].split(" | ", 1)[1] for x in res.get("filas", [])][:4]
            extra = {k: v for k, v in res.items() if k not in ("filas",)}
            print(f"  v{t['vuelta']} buscar rubro={a.get('rubro')!r} texto={a.get('texto')!r} filtros={fs} orden={a.get('orden')} -> {len(res.get('filas', []))} {filas} {str(extra)[:200]}")
        elif t["herramienta"] == "consultar_faq":
            temas = [x.get("tema") for x in t["resultado"].get("temas", [])] if isinstance(t["resultado"], dict) else t["resultado"]
            print(f"  v{t['vuelta']} faq {a.get('temas') or a.get('texto')!r} -> {temas or str(t['resultado'])[:200]}")
        else:
            print(f"  v{t['vuelta']} {t['herramienta']} {json.dumps(a, ensure_ascii=False)[:300]} -> {json.dumps(t['resultado'], ensure_ascii=False)[:300]}")
    for x in r.get("rechazos", []):
        print("  RECHAZO", x["defensa"], x["motivo"][:200])
    fin = r["final"] or {}
    for x in fin.get("lista", []):
        print(f"  lista {x['n']} {x['tipo']}: {x['que']}")
    for l in fin.get("lineas", []):
        print(f"  linea item{l.get('item')} {l['rubro']} {l['veredicto']} x{l.get('cantidad')} {[i.split(' | ',1)[1] for i in l['ids']]} <- {l['pedido']}")
    print("  preguntas", fin.get("preguntas"), "temas", fin.get("temas"))
    print("  TEXTO:", (fin.get("texto") or "").replace("\n", " / ")[:1500])

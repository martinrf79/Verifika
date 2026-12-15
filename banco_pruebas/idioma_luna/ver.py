"""Muestra, por pregunta, lo que leyo Luna con cada forma y el pedido que quedo. uso: python3 ver.py ETIQUETA [K20,...]"""
import json, os, sys
filas = [json.loads(x) for x in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"formas_{sys.argv[1]}.jsonl"))]
pedidas = sys.argv[2].split(",") if len(sys.argv) > 2 else None
def linea(l):
    rep = ",".join(f"{r.get('cantidad')}>{r.get('destino')}" for r in l.get("reparto") or [])
    fil = ",".join(f"{f.get('campo')}{'!' if f.get('niega') else ''}={f.get('valor') or ''}{f.get('min') or ''}-{f.get('max') or ''}{'(pref)' if f.get('preferente') else ''}" for f in l.get("filtros") or [])
    o = l.get("orden") or {}
    partes = [l["tipo"], l["rubro"], f"rep[{rep}]" if rep else "", f"fil[{fil}]" if fil else "",
              f"ord[{o.get('campo')} {o.get('sentido')}]" if o else "", f"cuantos {l['cuantos']}" if l.get("cuantos") else "",
              f"mos{l['mostrados']}" if l.get("mostrados") else "", f"datos{l['datos']}" if l.get("datos") else "",
              f"dicho:{l['dato_dicho']}" if l.get("dato_dicho") else "", f"temas{l['temas']}" if l.get("temas") else "",
              f"cond:{json.dumps(l['condicion'], ensure_ascii=False)}" if l.get("condicion") else "",
              f"dep:{l['depende_de']}" if l.get("depende_de") else "", f"ACLARAR:{l['aclarar']}" if l.get("aclarar") else ""]
    return " ".join(p for p in partes if p)
for f in filas:
    if pedidas and f["id"] not in pedidas: continue
    s = f.get("salida") or {}
    print(f"--- {f['id']} t{f['turno']+1} [{f['forma']}]" + (f" ERROR {f['error']}" if f.get("error") else ""))
    for l in s.get("lineas") or []: print("   ", linea(l))
    for o in s.get("operaciones") or []: print("    OP", json.dumps(o, ensure_ascii=False))
    extra = {k: s.get(k) for k in ("pago", "tope", "quiere_cerrar", "total_anunciado", "nombre_cliente") if s.get(k)}
    if extra: print("   ", json.dumps(extra, ensure_ascii=False))
    print("    PEDIDO:", "; ".join(f"{r['cantidad']} {r.get('producto') or r.get('que')} > {r.get('destino')}" for r in f.get("pedido") or []) or "vacio")

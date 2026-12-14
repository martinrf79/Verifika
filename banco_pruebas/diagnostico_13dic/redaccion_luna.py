"""LA REDACCION DE LUNA, PROBADA DE A DIEZ, 13-dic-2026, pedido de Martin.

En cada turno el codigo arma los bloques con la lectura perfecta, desde el estado que deja la lectura perfecta en los
turnos anteriores, y Luna redacta con `ficha.redactar`: une los bloques con sus marcas y el control mira solo su texto.
Se muestra lo que lee el cliente, si salio la redaccion de Luna o el armado, y por que no paso el control.

    python3 redaccion_luna.py ETIQUETA K21:2,C17:0
"""
import json, os, sys
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, REPO); sys.path.insert(0, REPO + "/banco_pruebas"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(REPO)
from app.core.formulario import ficha as FI
from lista_cerrada import perfecta
import costo

etq, casos = sys.argv[1], [(c.split(":")[0], int(c.split(":")[1])) for c in sys.argv[2].split(",")]
vara = {c["id"]: c for c in json.load(open(REPO + "/banco_pruebas/vara_58.json", encoding="utf-8"))["charlas"]}
salida = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"redaccion_{etq}.jsonl")
with open(salida, "a", encoding="utf-8") as fh:
    for cid, ti in casos:
        charla, anterior = [], {}
        for i, t in enumerate(vara[cid]["turnos"][:ti + 1]):
            ent = FI.entrada(charla, anterior, t["texto"])
            fp, bp, _ = FI.resolver(json.loads(json.dumps(perfecta(cid, i, ent))), anterior, t["texto"])
            if i < ti:
                charla += [("Cliente", t["texto"]), ("Tienda", FI.armado(bp))]
                anterior = fp
                continue
            texto, det = FI.redactar(t["texto"], charla, bp, FI._llamar)
            faltan = [b["texto"][:60] for b in bp if b["texto"] not in texto]
            fila = {"id": cid, "turno": ti, "cliente": t["texto"], "casillas": [c.get("n") for c in t.get("casillas") or []],
                    "bloques": [b["texto"] for b in bp], "texto": texto, "detalle": det, "faltan": faltan}
            fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
            print(f"=== {cid} t{ti + 1}: {t['texto'][:160]}")
            print(f"  salio: {det.get('redaccion')}, intentos {len(det.get('intentos') or [])}, bloques {len(bp)},"
                  f" bloques que faltan: {len(faltan)}")
            for x in det.get("intentos") or []:
                if x.get("motivo") or x.get("error"):
                    print("  no paso:", x.get("motivo") or x.get("error"))
                    print("    lo que escribio:", (x.get("crudo") or "").replace("\n", " / ")[:300])
            print("  LEE EL CLIENTE:", texto.replace("\n", " / ")[:700])
g = sum(costo.dolares(x["entrada"], x["salida"], x["modelo"]) for x in FI.LLAMADAS)
print(f"FIN gasto {g:.3f} dolares, llamadas {len(FI.LLAMADAS)}")

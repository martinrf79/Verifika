"""Paso 1: cada turno grabado de Luna pasa por el codigo de hoy, con la memoria turno a turno, y se vuelca por dentro."""
import json, os, random, sys
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); AQ = REPO + "/banco_pruebas/formulario"
sys.path.insert(0, AQ)
import respuesta as R
random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
turnos = []
for nom in ["M1", "M2", "M3", "V1"]:
    charla, estado = None, None
    for x in open(f"{AQ}/grabado/{nom}.jsonl", encoding="utf-8"):
        d = json.loads(x)
        if d["charla"] != charla:
            charla, estado = d["charla"], R.estado_vacio()
        antes = R.estado_para_lectura(estado)
        res = R.armar(d["formulario"] or {"lineas": [], "dudas": ["las lecturas no coinciden"]}, estado)
        estado = res["estado"]
        turnos.append((nom, d, antes, res))
print("turnos en total", len(turnos))
for nom, d, antes, res in random.sample(turnos, 30):
    f = d["formulario"] or {}
    print(f"\n===== {nom} {d['charla']} turno {d['turno']}\nCLIENTE: {d['cliente']}")
    print("MEMORIA QUE VIO LUNA:", antes.replace("\n", " | ")[:600] or "vacia")
    for l in f.get("lineas") or []:
        print(f"  LUNA linea {l.get('n')}: {l.get('accion')} rubro={l.get('rubro')} nombrado={l.get('nombrado')} "
              f"cant={l.get('cantidad')} dest={l.get('destino')} conds={[c.get('campo')+':'+str(c.get('valor') or c.get('max') or c.get('min') or c.get('dicho')) for c in l.get('condiciones') or []]} consulta={l.get('consulta')}")
    print("  LUNA tienda:", f.get("tienda"), "tope:", f.get("tope"), "pago:", f.get("pago"), "dudas:", f.get("dudas"), "resumen:", f.get("resumen"))
    print("BOT:", res["texto"] or "VACIO")
    print("PEDIDO DESPUES:", [p["id"] + " x" + str(p["cantidad"]) for p in res["estado"]["pedido"]])

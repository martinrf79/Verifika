"""EL RECORRIDO POR DENTRO, 8-dic-2026: los 100 mensajes mas complejos, tres lecturas grabadas de Luna cada uno, 300
procesos, pasados por el codigo de hoy sin modelo y sin gastar.

Por cada proceso se guarda lo que leyo Luna, lo que hizo el codigo con cada linea y lo que leyo el cliente, para la
revision a mano contra la fuente: bien, repregunta justificada, repregunta innecesaria o mal.

Los 100: los 30 reales con RA1 a RA3, los 40 turnos con memoria con M1 a M3 rearmados turno a turno, y los 30 G mas
complejos con G1L1 a G1L3.

    python3 banco_pruebas/formulario/recorrido.py                 # los 300 a recorrido/procesos.jsonl
    python3 banco_pruebas/formulario/recorrido.py --ver 1         # la tanda 1, de a 25 procesos, legible
"""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import formulario as F  # noqa: E402
import respuesta as R  # noqa: E402

SALIDA = os.path.join(AQUI, "recorrido")
TANDA = 25


def _grabado(nombre):
    return [json.loads(x) for x in open(os.path.join(AQUI, "grabado", nombre + ".jsonl"), encoding="utf-8")]


def _complejidad(caso):
    plan = caso.get("plan") or {}
    lineas = plan.get("lineas") or []
    return (len(lineas) + sum(len(l.get("condiciones") or []) for l in lineas)
            + sum(len(l.get("destinos") or {}) for l in lineas) + len(plan.get("pago") or [])
            + len(plan.get("tienda") or []))


def elegir():
    """Los 100 mensajes: clave, texto del cliente, de donde sale cada lectura."""
    reales = F.mensajes()
    casos = json.load(open(os.path.join(AQUI, "casos", "G1.json"), encoding="utf-8"))
    g = sorted(casos, key=lambda c: (-_complejidad(c), c["clave"]))[:30]
    return reales, {c["clave"]: c["mensaje"] for c in g}


def _seguir(linea_res):
    return {k: v for k, v in linea_res.items() if k != "linea" and v not in (None, [], {})}


def _corto(form):
    if not form:
        return form
    lineas = [{k: v for k, v in l.items() if v not in (None, [], {}, "", False) and k not in ("que",)}
              for l in form.get("lineas") or []]
    otros = {k: v for k, v in form.items() if k not in ("lineas", "lectura") and v not in (None, [], {}, "", False)}
    return {"lineas": lineas, **otros}


def procesar(form, estado):
    vistos = []
    original = R.resolver_linea

    def espia(linea, *resto, **otros):
        r = original(linea, *resto, **otros)
        vistos.append(_seguir(r))
        return r

    R.resolver_linea = espia
    try:
        res = R.armar(form or {"lineas": [], "dudas": ["las lecturas no coinciden"]}, estado)
    finally:
        R.resolver_linea = original
    return res, vistos


def correr():
    os.makedirs(SALIDA, exist_ok=True)
    reales, gs = elegir()
    filas = []
    for corrida in ("RA1", "RA2", "RA3"):
        leidas = {d["clave"]: d.get("formulario") for d in _grabado(corrida)}
        for clave, m in reales.items():
            form = leidas.get(clave)
            res, vistos = procesar(form, None)
            filas.append({"mensaje": clave, "tipo": "real", "lectura": corrida,
                          "cliente": m.split("AHORA ESCRIBE:")[-1].strip(),
                          "antes": m.split("AHORA ESCRIBE:")[0].strip() if "AHORA ESCRIBE:" in m else "",
                          "leyo": _corto(form), "codigo": vistos, "bot": res["texto"],
                          "pedido": [p["id"] + " x" + str(p["cantidad"]) + (" a " + p["destino"] if p.get("destino") else "")
                                     for p in res["estado"]["pedido"]]})
    for corrida in ("M1", "M2", "M3"):
        charla, estado = None, None
        for d in _grabado(corrida):
            if d["charla"] != charla:
                charla, estado = d["charla"], R.estado_vacio()
            res, vistos = procesar(d["formulario"], estado)
            estado = res["estado"]
            filas.append({"mensaje": f"{d['charla']} t{d['turno']}", "tipo": "memoria", "lectura": corrida,
                          "cliente": d["cliente"], "leyo": _corto(d["formulario"]), "codigo": vistos,
                          "bot": res["texto"],
                          "pedido": [p["id"] + " x" + str(p["cantidad"]) + (" a " + p["destino"] if p.get("destino") else "")
                                     for p in estado["pedido"]]})
    for corrida in ("G1L1", "G1L2", "G1L3"):
        leidas = {d["clave"]: d.get("formulario") for d in _grabado(corrida)}
        for clave, m in gs.items():
            res, vistos = procesar(leidas.get(clave), None)
            filas.append({"mensaje": clave, "tipo": "generado", "lectura": corrida, "cliente": m,
                          "leyo": _corto(leidas.get(clave)), "codigo": vistos, "bot": res["texto"],
                          "pedido": [p["id"] + " x" + str(p["cantidad"]) + (" a " + p["destino"] if p.get("destino") else "")
                                     for p in res["estado"]["pedido"]]})
    # ordenado por mensaje, las tres lecturas juntas, para revisar de a un mensaje
    orden = {}
    for f in filas:
        orden.setdefault((f["tipo"], f["mensaje"]), []).append(f)
    filas = [f for k in orden for f in orden[k]]
    with open(os.path.join(SALIDA, "procesos.jsonl"), "w", encoding="utf-8") as out:
        for i, f in enumerate(filas):
            out.write(json.dumps({"n": i + 1, **f}, ensure_ascii=False, default=str) + "\n")
    print(len(filas), "procesos en", os.path.relpath(os.path.join(SALIDA, "procesos.jsonl"), AQUI))


def _linea(l):
    conds = ", ".join(f"{'no ' if c.get('niega') else ''}{c.get('campo')}="
                      f"{c.get('valor') if c.get('valor') is not None else str(c.get('min')) + '..' + str(c.get('max'))}"
                      for c in l.get("condiciones") or [])
    o = l.get("orden") or {}
    return (f"{l.get('n')}:{l.get('accion')} {l.get('cantidad')} {l.get('rubro')}"
            f"{' «' + l['nombrado'] + '»' if l.get('nombrado') else ''}{' [' + conds + ']' if conds else ''}"
            f"{' orden ' + o['campo'] + ' ' + o['sentido'] if o.get('campo') else ''}"
            f"{' -> ' + l['destino'] if l.get('destino') else ''}{' dep ' + str(l['depende_de']) if l.get('depende_de') else ''}"
            f"{' consulta ' + ','.join(l['consulta']) if l.get('consulta') else ''}"
            f"{' de_lo_ofrecido' if l.get('de_lo_ofrecido') else ''}")


def ver(desde, hasta=None):
    """Los mensajes desde..hasta, numerados de 1 a 100: el cliente una vez, y por lectura lo leido, lo que hizo el
    codigo y la respuesta; una respuesta igual a la de otra lectura se nombra, no se repite."""
    filas = [json.loads(x) for x in open(os.path.join(SALIDA, "procesos.jsonl"), encoding="utf-8")]
    grupos = {}
    for f in filas:
        grupos.setdefault((f["tipo"], f["mensaje"]), []).append(f)
    for i, (k, fs) in enumerate(grupos.items(), 1):
        if i < desde or i > (hasta or desde):
            continue
        print(f"\n######## M{i} {k[1]} ({k[0]})\nCliente: {fs[0]['cliente']}")
        if fs[0].get("antes"):
            print("Antes:", fs[0]["antes"][-600:].replace("\n", " | "))
        textos = {}
        for f in fs:
            leyo = f["leyo"] or {}
            print(f"--- {f['lectura']}")
            for l in leyo.get("lineas") or []:
                print("  L", _linea(l))
            otros = {x: y for x, y in leyo.items() if x != "lineas"}
            if otros:
                print("  +", json.dumps(otros, ensure_ascii=False)[:500])
            for c in f["codigo"]:
                print("  C", json.dumps({x: y for x, y in c.items() if x in ("elegidos", "opciones", "no_hay", "casi",
                                                                        "veredicto", "no_cumple", "aparte")},
                                        ensure_ascii=False, default=str))
            if f["bot"] in textos:
                print("  BOT igual a", textos[f["bot"]])
            else:
                textos[f["bot"]] = f["lectura"]
                print("  BOT:", f["bot"].replace("\n\n", " // "))
            print("  PEDIDO:", f["pedido"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--ver"]:
        ver(int(a[1]), int(a[2]) if len(a) > 2 else None)
    else:
        correr()

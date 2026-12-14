"""Lo del banco de consenso: se agrega al modulo de app al importarlo desde el banco. Ver banco_pruebas/enlace_app.py."""
import json
import os
import sys

AQUI = AQUI_BANCO  # la carpeta del banco, la pone banco_pruebas/enlace_app.py
import vara as V  # noqa: E402
CASILLA = True

def firma(form):
    """Lo que hace distinto a un pedido: rubros, cantidades, destinos, condiciones, orden, fuera, temas, tope, pago."""
    if not form:
        return None
    por = {}
    for x in form.get("lineas") or []:
        r = x.get("rubro")
        d = por.setdefault(r, {"c": 0, "dest": {}, "cond": set(), "ord": set(), "nom": set()})
        c = 1 if x.get("cantidad") is None else x["cantidad"]
        d["c"] += c
        if x.get("destino"):
            d["dest"][_raiz(x["destino"]) + V.n(x["destino"])[-3:]] = d["dest"].get(V.n(x["destino"]), 0) + c
        for k in x.get("condiciones") or []:
            if k.get("campo") != "otra":
                d["cond"].add((k.get("campo"), bool(k.get("niega")), _raiz(k.get("valor")), k.get("min"), k.get("max")))
        o = x.get("orden") or {}
        if o.get("campo"):
            d["ord"].add(f"{o['campo']}:{o.get('sentido')}")
        if x.get("nombrado"):
            d["nom"].add(_raiz(x["nombrado"]))
    rubros = tuple(sorted((r, d["c"], tuple(sorted(d["dest"].items())), tuple(sorted(d["cond"], key=str)),
                           tuple(sorted(d["ord"])), tuple(sorted(d["nom"]))) for r, d in por.items()))
    temas = tuple(sorted({x.get("tema") for x in form.get("tienda") or []}))
    pago = tuple(sorted((_raiz(p.get("medio")), p.get("porcentaje")) for p in form.get("pago") or []))
    return (rubros, temas, form.get("tope"), pago, bool(form.get("dudas")))


def unir(forms):
    """La lectura que sigue y si hubo acuerdo."""
    validos = [f for f in forms if f]
    fs = [firma(f) for f in validos]
    for i, a in enumerate(fs):
        if sum(1 for b in fs if b == a) >= 2:
            return validos[i], True
    if not validos:
        return None, False
    f = dict(validos[0])
    f["dudas"] = list(f.get("dudas") or []) + ["las lecturas no coinciden"]
    return f, False


def main(corridas, casos, como):
    tablas = [V.cargar(c) for c in corridas]
    claves = sorted(set.intersection(*[set(t) for t in tablas]))
    acuerdo = 0
    with open(os.path.join(AQUI, "grabado", como + ".jsonl"), "w", encoding="utf-8") as out:
        for k in claves:
            f, ok = (unir_casilla if CASILLA else unir)([t[k] for t in tablas])
            acuerdo += ok
            out.write(json.dumps({"clave": k, "formulario": f, "acuerdo": ok, "de": corridas}, ensure_ascii=False) + "\n")
    print(f"{como}: {acuerdo} de {len(claves)} con al menos dos lecturas iguales")


def _cli():
    a = sys.argv[1:]
    como = a[a.index("--como") + 1]
    casos = a[a.index("--casos") + 1] if "--casos" in a else None
    corridas = [x for x in a if x not in ("--como", como, "--casos", casos)]
    main(corridas, casos, como)

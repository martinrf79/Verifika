"""LA VARA DEL FORMULARIO, 6-dic-2026. Califica por codigo, sin leer a mano y sin gastar, lo que grabo `formulario.py`.

Por mensaje: bien, repregunta o mal. Por casillero: cuantos bien. Con varias corridas, cuantos mensajes salen bien en
todas, que es la medida que pide Anthropic en demystifying evals: acertar siempre, no una vez.

    python3 banco_pruebas/formulario/vara.py F1 F2 F3      # las corridas grabadas en grabado/
    python3 banco_pruebas/formulario/vara.py F1 --ver      # cada casillero que fallo, por mensaje
    python3 banco_pruebas/formulario/vara.py --oro         # el formulario perfecto armado desde el oro: tiene que dar 30 de 30
    python3 banco_pruebas/formulario/vara.py G1F1 --casos G1          # sobre los casos del generador
    python3 banco_pruebas/formulario/vara.py G1F1 --casos G1 --clases # cuantas veces falla cada clase de casillero

Veredictos: bien, todo casillero acierta y pregunta si hacia falta. repregunta, algo no acierta pero el modelo dejo una
duda: el sistema pregunta antes de cotizar y no inventa. mal, algo no acierta y no pregunta: eso le llega mal al cliente.
"""
import json
import os
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
ORO = json.load(open(os.path.join(AQUI, "oro.json"), encoding="utf-8"))["oro"]


def n(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn").strip()


def _igual(a, b):
    """Iguales o con la misma raiz: blanca y blanco, iphone y iphones, camara y camaras."""
    a, b = n(a), n(b)
    if not a or not b:
        return False
    return a in b or b in a or (len(a) >= 4 and len(b) >= 4 and a[:4] == b[:4])


# una pregunta por la garantia de un producto se anota como consulta de ese producto, y tambien vale
TEMA_COMO_CONSULTA = {"garantia": {"garantia_meses", "garantia_detalle"}, "garantia_como_usar": {"garantia_detalle"}}


def _alts(k):
    return k.split("|")


def _cond_ok(g, conds):
    for c in conds:
        if any(n(p) in n(c.get("dicho")) for p in g.get("dicho", [])):
            return True
        if c.get("campo") not in g["campos"]:
            continue
        if "niega" in g and bool(c.get("niega")) != g["niega"]:
            continue
        if "valores" in g and not any(_igual(v, c.get("valor")) for v in g["valores"]):
            if not ("min" in g and c.get("min") is not None):
                continue
        if "min" in g and c.get("min") is not None and abs(c["min"] - g["min"]) > 0.15 * g["min"]:
            continue
        if "max" in g and (c.get("max") is None or abs(c["max"] - g["max"]) > 0.15 * g["max"]):
            continue
        if "min" in g and c.get("min") is None and "valores" not in g:
            continue
        return True
    return False


def _unidades(lineas):
    return sum(1 if x.get("cantidad") is None else x["cantidad"] for x in lineas)


def _por_lugar(lineas, lugar):
    return [x for x in lineas if n(lugar) in n(x.get("destino"))]


def calificar(oro, form):
    """Devuelve el veredicto y la lista de casilleros, cada uno con su nombre y si acerto."""
    cas = []
    if not form:
        return "mal", [("el formulario no se pudo leer", False)]
    lineas = form.get("lineas") or []
    dudas = [d for d in (form.get("dudas") or []) if n(d)]
    validos = {"fuera"} | set(oro.get("opcionales", []))
    if any("cualquiera" in _alts(k) for k in oro.get("rubros", {})):
        validos |= {x.get("rubro") for x in lineas}
    for k, g in oro.get("rubros", {}).items():
        validos |= set(_alts(k))
        ls = [x for x in lineas if x.get("rubro") in _alts(k)]
        if "cualquiera" in _alts(k) and not ls:  # algo de toda la tienda: vale tambien con el rubro de cada producto
            ls = [x for x in lineas if x.get("rubro") != "fuera"]
        cas.append((f"{k}: tiene linea", bool(ls)))
        if not ls:
            continue
        if g.get("cantidad") is not None:
            quiere = g["cantidad"] if isinstance(g["cantidad"], list) else [g["cantidad"]]
            cas.append((f"{k}: cantidad {quiere}, anoto {_unidades(ls)}", _unidades(ls) in quiere))
        texto = n(" ".join(f"{x.get('nombrado') or ''} {x.get('que') or ''}" for x in ls))
        for t in g.get("nombrado", []):
            cas.append((f"{k}: nombra {t}", n(t) in texto))
        if g.get("accion") and any("accion" in x for x in ls):  # la linea de base no tiene esa casilla
            cas.append((f"{k}: accion {g['accion']}", any(x.get("accion") in g["accion"] for x in ls)))
        conds = [c for x in ls for c in (x.get("condiciones") or [])]
        # la marca que el cliente nombro va como nombrado: el codigo la resuelve igual que una condicion de marca
        conds += [{"campo": "marca", "valor": x["nombrado"], "niega": False, "dicho": ""} for x in ls if x.get("nombrado")]
        for c in g.get("condiciones", []):
            cas.append((f"{k}: condicion {c.get('campos')} {c.get('valores') or c.get('dicho') or ''}"
                        f"{' niega' if c.get('niega') else ''}", _cond_ok(c, conds)))
        if g.get("orden"):
            hay = {f"{(x.get('orden') or {}).get('campo')}:{(x.get('orden') or {}).get('sentido')}" for x in ls}
            for o in g["orden"].split("+"):
                cas.append((f"{k}: orden {o}", o in hay))
        for lugar, cuantos in (g.get("destinos") or {}).items():
            u = _unidades(_por_lugar(ls, lugar))
            cas.append((f"{k}: a {lugar} {cuantos if cuantos is not None else 'alguno'}, anoto {u}",
                        u >= 1 if cuantos is None else u == cuantos))
    demas = sorted({x.get("rubro") for x in lineas} - validos)
    cas.append((f"sin lineas de mas {demas}" if demas else "sin lineas de mas", not demas))
    fuera = n(" ".join(f"{x.get('nombrado') or ''} {x.get('que') or ''}" for x in lineas if x.get("rubro") == "fuera"))
    for t in oro.get("fuera", []):
        cas.append((f"fuera: {t}", n(t)[:5] in fuera))
    for lugar, cuantos in (oro.get("destinos_totales") or {}).items():
        u = _unidades(_por_lugar(lineas, lugar))
        cas.append((f"a {lugar} en total {cuantos if cuantos is not None else 'alguno'}, anoto {u}",
                    u >= 1 if cuantos is None else u == cuantos))
    temas = {x.get("tema") for x in form.get("tienda") or []}
    consultas = {c for x in lineas for c in (x.get("consulta") or [])}
    for grupo in oro.get("temas", []):
        como_consulta = set().union(*[TEMA_COMO_CONSULTA.get(t, set()) for t in grupo])
        cas.append((f"tema {grupo[0]}", bool(temas & set(grupo)) or bool(consultas & como_consulta)))
    puntual = n(" ".join(x.get("puntual") or "" for x in form.get("tienda") or []))
    for t in oro.get("puntual", []):
        cas.append((f"lo puntual: {t}", n(t) in puntual))
    if oro.get("tope"):
        tope = form.get("tope") or 0
        cas.append((f"tope {oro['tope']}, anoto {tope}", abs(tope - oro["tope"]) <= 0.01 * oro["tope"]))
    pagos = form.get("pago") or []
    for p in oro.get("pago", []):
        ok = any(n(p["medio"]) in n(x.get("medio")) and (p.get("porcentaje") is None or x.get("porcentaje") == p["porcentaje"])
                 for x in pagos)
        cas.append((f"pago {p['medio']} {p.get('porcentaje') or ''}", ok))
    if oro.get("preguntar") == "si":
        cas.append(("deja una duda para preguntar", bool(dudas)))
    fallas = [c for c in cas if not c[1]]
    if not fallas:
        return ("repregunta" if dudas and oro.get("preguntar") == "no" else "bien"), cas
    return ("repregunta" if dudas else "mal"), cas


def cargar(corrida):
    ruta = os.path.join(AQUI, "grabado", corrida + ".jsonl")
    return {d["clave"]: d.get("formulario") for d in map(json.loads, open(ruta, encoding="utf-8"))}


def desde_oro(oro):
    """El formulario perfecto armado desde el oro: prueba que la vara no esta rota."""
    lineas, k = [], 0
    for rubro, g in oro.get("rubros", {}).items():
        conds = [{"campo": c["campos"][0], "valor": (c.get("valores") or [None])[0], "min": c.get("min"),
                  "max": c.get("max"), "niega": c.get("niega", False), "dicho": (c.get("dicho") or [""])[0]}
                 for c in g.get("condiciones", [])]
        ordenes = (g.get("orden") or ":").split("+")
        cant = g.get("cantidad")
        cant = cant[0] if isinstance(cant, list) else cant
        destinos = [(lugar, c) for lugar, c in (g.get("destinos") or {}).items()] or [(None, cant)]
        for i, (lugar, c) in enumerate(destinos):
            for j, o in enumerate(ordenes):
                k += 1
                lineas.append({"n": k, "que": " ".join(g.get("nombrado", [])), "accion": (g.get("accion") or ["pedir"])[0],
                               "rubro": _alts(rubro)[0], "nombrado": " ".join(g.get("nombrado", [])) or None,
                               "cantidad": (c if c is not None else cant) if j == 0 else 1, "condiciones": conds,
                               "orden": {"campo": o.split(":")[0], "sentido": o.split(":")[1]}, "destino": lugar})
    for t in oro.get("fuera", []):
        k += 1
        lineas.append({"n": k, "que": t, "rubro": "fuera", "cantidad": 1, "condiciones": [], "destino": None})
    for lugar, c in (oro.get("destinos_totales") or {}).items():
        sin = [x for x in lineas if x["rubro"] != "fuera" and not x.get("destino")]
        if c is None:
            for x in sin:
                x["destino"] = lugar
            continue
        c -= _unidades(_por_lugar(lineas, lugar))
        for x in sin:
            if c <= 0:
                break
            u = x.get("cantidad") or 1
            if u > c:  # se parte la linea: c unidades a este lugar, el resto queda sin destino
                k += 1
                lineas.append({**x, "n": k, "cantidad": u - c, "destino": None})
                x["cantidad"] = c
            x["destino"] = lugar
            c -= x["cantidad"]
    return {"lineas": lineas, "tienda": [{"tema": g[0], "puntual": " ".join(oro.get("puntual", []))}
                                         for g in oro.get("temas", [])] or
            ([{"tema": "otra", "puntual": " ".join(oro["puntual"])}] if oro.get("puntual") else []),
            "tope": oro.get("tope"), "pago": [{"medio": p["medio"], "porcentaje": p.get("porcentaje")} for p in oro.get("pago", [])],
            "dudas": ["pregunta"] if oro.get("preguntar") == "si" else []}


def informe(corridas, ver=False, oros=None):
    global ORO
    if oros is not None:
        ORO = oros
    tablas = {c: cargar(c) if c != "--oro" else {k: desde_oro(g) for k, g in ORO.items()} for c in corridas}
    siempre = 0
    nunca_mal = 0
    for c, forms in tablas.items():
        cuenta = {"bien": 0, "repregunta": 0, "mal": 0, "sin correr": 0}
        ok = tot = 0
        for clave, oro in ORO.items():
            if clave not in forms:
                cuenta["sin correr"] += 1
                continue
            v, cas = calificar(oro, forms[clave])
            cuenta[v] += 1
            ok += sum(1 for x in cas if x[1])
            tot += len(cas)
            if ver and v != "bien":
                print(f"  {c} {clave}: {v}")
                for nombre, bien in cas:
                    if not bien:
                        print(f"      falla: {nombre}")
        print(f"{c}: bien {cuenta['bien']}, repregunta {cuenta['repregunta']}, mal {cuenta['mal']}, "
              f"sin correr {cuenta['sin correr']}, de {len(ORO)} mensajes; casilleros {ok} de {tot}")
    if len(tablas) > 1:
        for clave, oro in ORO.items():
            vs = [calificar(oro, f.get(clave))[0] for f in tablas.values() if clave in f]
            if len(vs) == len(tablas) and all(v == "bien" for v in vs):
                siempre += 1
            if len(vs) == len(tablas) and "mal" not in vs:
                nunca_mal += 1
        print(f"bien en las {len(tablas)} corridas: {siempre} de {len(ORO)}; "
              f"ninguna mal en las {len(tablas)}: {nunca_mal} de {len(ORO)}")
    return tablas


def resumen_fallas(corridas, oros=None):
    """Cuantas veces falla cada clase de casillero, sumadas todas las corridas: dice donde trabajar."""
    import collections
    import re
    oros = oros if oros is not None else ORO
    cuenta = collections.Counter()
    for c in corridas:
        forms = cargar(c)
        for clave, oro in oros.items():
            if clave in forms:
                for nombre, ok in calificar(oro, forms[clave])[1]:
                    if not ok:
                        cuenta[re.sub(r"^[^:]*: ", "", re.sub(r"[0-9\[\]'].*", "", nombre)).strip()] += 1
    for clase, n in cuenta.most_common():
        print(f"{n:4}  {clase}")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x not in ("--ver", "--clases")]
    oros = None
    if "--casos" in a:
        i = a.index("--casos")
        sys.path.insert(0, AQUI)
        import generador
        oros = {k: o for k, (_, o) in generador.cargar(a[i + 1]).items()}
        a = a[:i] + a[i + 2:]
    if not a:
        print(__doc__)
    elif "--clases" in sys.argv:
        resumen_fallas(a, oros)
    else:
        informe(a, ver="--ver" in sys.argv, oros=oros)

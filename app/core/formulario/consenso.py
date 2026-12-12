"""LAS TRES LECTURAS, paso 3 de `arquitectura/ARNES.md`, 7-dic-2026.

Se comparan tres formularios del mismo mensaje por su firma: lo que importa para el pedido, sin las palabras. Si al
menos dos coinciden, sigue esa lectura. Si las tres difieren, sigue la primera con una duda: el sistema pregunta antes de
cotizar. Con lo ya grabado se mide sin gastar:

    python3 banco_pruebas/formulario/consenso.py G1L1 G1L2 G1L3 --casos G1 --como G1C
    python3 banco_pruebas/formulario/vara.py G1C --casos G1
"""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import vara as V  # noqa: E402


def _raiz(t):
    return V.n(t)[:4]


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


_POR_VALOR = {"marca", "color", "plataformas", "conecta_por"}  # puede haber varias del mismo campo


def _cond_clave(k):
    """La misma condicion aunque se escriba distinto: 1tb y min 1000 son capacidad_gb las dos."""
    campo = k.get("campo")
    return (campo, bool(k.get("niega")), _raiz(k.get("valor")) if campo in _POR_VALOR else "")


def _reparto(lineas):
    por = {}
    for x in lineas:
        c = 1 if x.get("cantidad") is None else x["cantidad"]
        d = V.n(x.get("destino"))
        por[d] = por.get(d, 0) + c
    return tuple(sorted(por.items()))


def _tiene_columna(rubro, campo):
    import buscador as B
    return any(B.tiene_dato(B.FUENTE[k], campo) for k in B.TODAS if B.n(k[0]) == B.n(rubro))


def _misma_frase(a, b):
    """Dos lecturas anotaron la misma frase del cliente, aunque una la copie con un error de tipeo o mas larga."""
    sa, sb = set(V.n(a).split()), set(V.n(b).split())
    return bool(sa and sb) and len(sa & sb) / min(len(sa), len(sb)) >= 0.6


def _mayoria(valores):
    for v in valores:
        if sum(1 for w in valores if w == v) >= 2:
            return v, True
    return valores[0] if valores else None, False


def _votar(r, presentes):
    """Las condiciones y el orden que vieron al menos dos lecturas, de las lineas que se le pasan."""
    cuenta = {}
    for ls in presentes:
        for k in {_cond_clave(c) for x in ls for c in (x.get("condiciones") or []) if c.get("campo") != "otra"}:
            cuenta[k] = cuenta.get(k, 0) + 1
    todas = {}
    for ls in presentes:  # la primera version que aparece de cada condicion, con numero si alguna lo tiene
        for x in ls:
            for c in x.get("condiciones") or []:
                k = _cond_clave(c)
                if k not in todas or (todas[k].get("min") is None and todas[k].get("max") is None
                                      and (c.get("min") is not None or c.get("max") is not None)):
                    todas[k] = c
    conds = [todas[k] for k, n in cuenta.items() if n >= 2]
    # la misma frase del cliente anotada en columnas distintas, "de 16" en capacidad_gb y en ram_gb, no se pierde:
    # si dos lecturas la anotaron, sigue la columna que tiene el rubro
    por_dicho = {}
    for ls in presentes:
        for c in {id(c): c for x in ls for c in (x.get("condiciones") or [])
                  if c.get("campo") != "otra" and cuenta.get(_cond_clave(c), 0) < 2}.values():
            por_dicho.setdefault(V.n(c.get("dicho"))[:10], []).append(c)
    for vs in por_dicho.values():
        if len(vs) >= 2 and not any(_cond_clave(v) in {_cond_clave(x) for x in conds} for v in vs):
            del_rubro = [v for v in vs if _tiene_columna(r, v.get("campo"))]
            if del_rubro:
                conds.append(del_rubro[0])
    otras = {}  # lo que no es columna son palabras del cliente: se junta de todas las lecturas, sin repetir
    for ls in presentes:
        for x in ls:
            for c in x.get("condiciones") or []:
                if c.get("campo") == "otra" and V.n(c.get("dicho")):
                    otras.setdefault(V.n(c.get("dicho"))[:12], c)
    conds += list(otras.values())
    ordenes = {}
    for ls in presentes:
        for o in {f"{(x.get('orden') or {}).get('campo')}:{(x.get('orden') or {}).get('sentido')}" for x in ls}:
            ordenes[o] = ordenes.get(o, 0) + 1
    orden_ok = [o for o, n in ordenes.items() if n >= 2 and not o.startswith(":") and not o.startswith("None")]
    return conds, orden_ok


def unir_casilla(forms):
    """Casilla por casilla: cada dato sigue si lo vieron al menos dos lecturas. Solo se pregunta cuando no hay mayoria
    en lo que cuesta plata o se manda: cantidades, destinos, tope y pago, y eso sin mayoria nunca se anota como dato.
    Las preguntas a la tienda siguen aunque las vea una sola lectura."""
    validos = [f for f in forms if f]
    if len(validos) < 2:
        return (validos[0] if validos else None), False
    dudas = []
    en_duda = []
    rubros = {}
    for i, f in enumerate(validos):
        for x in f.get("lineas") or []:
            rubros.setdefault(x.get("rubro"), [[] for _ in validos])[i].append(x)
    lineas = []
    for r, por_lectura in rubros.items():
        presentes = [ls for ls in por_lectura if ls]
        if len(presentes) < 2:
            continue  # lo vio una sola lectura
        if r == "fuera":
            lineas += presentes[0]
            continue
        reparto, ok = _mayoria([_reparto(ls) for ls in presentes])
        if not ok:
            en_duda.append(r)
        base = next(ls for ls in presentes if _reparto(ls) == reparto)
        if not ok:
            # cantidades o destinos sin mayoria: lo que no cierra es duda y nunca dato. Queda una sola linea que se
            # consulta, sin destino, con la cantidad solo si todas las lecturas suman lo mismo, y no entra a la cuenta
            totales = {sum(1 if x.get("cantidad") is None else x["cantidad"] for x in ls) for ls in presentes}
            base = [{**base[0], "cantidad": totales.pop() if len(totales) == 1 else None, "destino": None,
                     "accion": "consultar", "en_duda": True}]
        def _propias(ls):
            """Cada linea trae lo suyo, condiciones u orden, y no son lo mismo: no es una linea que se apoya en otra."""
            firmas = [(tuple(sorted(str(_cond_clave(c)) for c in x.get("condiciones") or [])),
                       (x.get("orden") or {}).get("campo") or "") for x in ls]
            return len(set(firmas)) == len(firmas) and all(a or b for a, b in firmas)
        if ok and len(base) > 1 and all(len(ls) == len(base) for ls in presentes) \
                and sum(1 for ls in presentes if _propias(ls)) >= 2:
            # dos lineas del mismo rubro, "el mio gamer y el de ella blanco": cada una vota sus condiciones y su orden
            # con la linea de la misma posicion de las otras lecturas; juntarlas le ponia a las dos lo de las dos. Si
            # una linea no trae nada propio, "la que te pregunte primero", hereda las del rubro como antes
            for j, x in enumerate(base):
                conds, orden_ok = _votar(r, [[ls[j]] for ls in presentes])
                o = orden_ok[0] if orden_ok else ":"
                lineas.append({**x, "condiciones": conds, "orden": {"campo": o.split(":")[0], "sentido": o.split(":")[1]}})
            continue
        conds, orden_ok = _votar(r, presentes)
        for j, x in enumerate(base):
            o = orden_ok[j % len(orden_ok)] if orden_ok else ":"
            lineas.append({**x, "condiciones": conds, "orden": {"campo": o.split(":")[0], "sentido": o.split(":")[1]}})
    if en_duda:
        dudas.append("no hay acuerdo en cantidad o destino de " + " y de ".join(en_duda))
    # una pregunta a la tienda que vieron dos lecturas sigue. La que vio una sola tambien, porque perderla deja al
    # cliente sin respuesta, salvo que su frase ya la contesta otro tema o que otra lectura le puso otro tema a la misma
    # frase: ahi las lecturas no coinciden en que pregunto, y contestar el tema de una sola es adivinar
    cuenta_t = {}
    for f in validos:
        for t in {x.get("tema") for x in f.get("tienda") or []}:
            cuenta_t[t] = cuenta_t.get(t, 0) + 1
    tienda = []
    for f in validos:
        for x in f.get("tienda") or []:
            if cuenta_t.get(x.get("tema"), 0) >= 2 and x["tema"] not in {t["tema"] for t in tienda}:
                tienda.append(x)
    solos = [(i, x) for i, f in enumerate(validos) for x in f.get("tienda") or []
             if x.get("tema") and cuenta_t.get(x["tema"], 0) < 2]
    frases = [y.get("puntual") for f in validos for y in f.get("tienda") or [] if cuenta_t.get(y.get("tema"), 0) >= 2]
    for i, x in solos:
        if any(_misma_frase(x.get("puntual"), y) for y in frases):
            continue
        if any(j != i and y["tema"] != x["tema"] and _misma_frase(x.get("puntual"), y.get("puntual")) for j, y in solos):
            continue
        tienda.append(x)
    # el tope y el pago sin mayoria no se anotan: se pregunta
    tope, ok = _mayoria([f.get("tope") for f in validos])
    if not ok:
        dudas.append("no hay acuerdo en el tope")
        tope = None
    pago, ok = _mayoria([tuple(sorted((_raiz(p.get("medio")), p.get("porcentaje")) for p in f.get("pago") or []))
                         for f in validos])
    if ok:
        pago_f = next(f.get("pago") or [] for f in validos
                      if tuple(sorted((_raiz(p.get("medio")), p.get("porcentaje")) for p in f.get("pago") or [])) == pago)
    else:
        dudas.append("no hay acuerdo en el pago")
        # si dos lecturas dicen la misma proporcion, la proporcion sigue sin los medios: se pregunta el medio de cada parte
        pcts, ok = _mayoria([tuple(p.get("porcentaje") or 0 for p in f.get("pago") or []) for f in validos])
        pago_f = [{"medio": None, "porcentaje": p} for p in pcts] if ok else []
    con_duda = [f for f in validos if f.get("dudas")]
    if len(con_duda) >= 2:
        dudas += list(con_duda[0]["dudas"])
    # el resumen y los datos del cliente no cuestan plata: siguen si los vieron dos lecturas, sin preguntar
    resumen = sum(1 for f in validos if f.get("resumen")) >= 2
    clientes = [f.get("cliente") or {} for f in validos]
    cliente = {}
    for campo in ("nombre", "direccion", "localidad"):
        vals = [c.get(campo) for c in clientes if c.get(campo)]
        if len(vals) >= 2:
            cliente[campo] = vals[0]
    destinos = [f.get("destino") for f in validos if f.get("destino")]
    destino = destinos[0] if len({V.n(d) for d in destinos}) == 1 and len(destinos) >= 2 else None
    return {"lineas": lineas, "tienda": tienda, "tope": tope, "pago": pago_f, "dudas": dudas, "resumen": resumen,
            "cliente": cliente, "destino": destino}, not dudas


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


CASILLA = True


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


if __name__ == "__main__":
    a = sys.argv[1:]
    como = a[a.index("--como") + 1]
    casos = a[a.index("--casos") + 1] if "--casos" in a else None
    corridas = [x for x in a if x not in ("--como", como, "--casos", casos)]
    main(corridas, casos, como)

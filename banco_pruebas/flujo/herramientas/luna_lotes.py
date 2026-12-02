"""LUNA CON EL MODELO SOBRE LOS DOS OROS, 2-dic-2026. Orden de Martin: probar lo configurado en codigo con las respuestas
del modelo, sin mirar la latencia.

Dos lotes, los dos con el oro escrito antes de esta prueba:
  54      los 54 mensajes de `navegante74`, con el oro de `ficha/oro.py`: 144 lineas.
  nuevas  las 80 preguntas de la FICHA 122 seccion 7.8, `probar_catalogo.oro_nuevas`, en 66 mensajes reales de
          produccion. Un mensaje que no es el primero de su charla lleva antes lo que el cliente escribio en esa charla,
          sin lo que contesto el bot, que no esta grabado: la memoria es otra capa y no se mide aca.

Cada turno corre por `agente.turno_d`, el mismo del banco, con D1, D2, D3 y D5, y queda grabado entero.

Dos casilleros por linea del oro, FICHA 108, para no confundir una falla de Luna con una del codigo:
  dato 1, la busqueda: alguna herramienta del turno trajo lo que sirve, o la evidencia de que no hay. No se compara la
          llamada letra por letra: hay mas de una forma correcta de buscar lo mismo.
  dato 2, la eleccion: la respuesta ofrece lo que sirve, dice que no hay o pregunta, sin ofrecer lo que no sirve.
Lo que no se puede corregir por codigo, si el texto dice bien un dato de la fila, se marca "a mano" y se imprime con lo
que dice la fuente, para leerlo.

    python3 banco_pruebas/flujo/herramientas/luna_lotes.py --correr <etiqueta> --lote 54|nuevas [--solo D002|0,K07|0]
    python3 banco_pruebas/flujo/herramientas/luna_lotes.py --tabla <etiqueta> --lote 54|nuevas [--ver]
    python3 banco_pruebas/flujo/herramientas/luna_lotes.py --perfecto    # el corrector con respuestas perfectas y malas
"""
import collections, concurrent.futures as cf, json, os, sys, threading

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
_argv, sys.argv = sys.argv, ["x"]
import probar_catalogo as P  # noqa: E402
sys.argv = _argv
import agente as A  # noqa: E402
import buscador as B  # noqa: E402
import navegante74 as N74  # noqa: E402

M, ORO = P.M, P.ORO
TOPE = 1.20  # dolares por corrida de un lote
BANCO = os.path.join(AQUI, "..", "..")


# ---------------------------------------------------------------- los mensajes

def _reales():
    co = {r["id"]: r for r in map(json.loads, open(os.path.join(BANCO, "cosecha_produccion.jsonl"), encoding="utf-8"))}
    ex = {r["id"]: r for r in json.load(open(os.path.join(BANCO, "examen_real", "charlas.json"), encoding="utf-8"))}

    def charla(fuente):
        i, t = fuente.split("|")
        ms = [x["texto"] for x in co[i]["turnos"]] if i in co else ex[i]["mensajes"]
        return ms[:int(t)], ms[int(t)]
    return charla


def mensajes(lote):
    """{clave: texto que lee Luna}."""
    if lote == "54":
        return {c: N74.TEXTOS[c] for c in N74.MENSAJES}
    charla = _reales()
    out = {}
    for x in NUEVAS:
        if x["fuente"] in out:
            continue
        antes, ahora = charla(x["fuente"])
        out[x["fuente"]] = (("ANTES, EN ESTA MISMA CHARLA, EL CLIENTE ESCRIBIO:\n" + "\n".join(f"- {m}" for m in antes)
                             + "\n\nAHORA ESCRIBE:\n") if antes else "") + ahora
    return out


NUEVAS, _CTX = P.oro_nuevas()
_O, _SV, PRECIO, RUBRO, LISTA, _VALS = _CTX


# ---------------------------------------------------------------- correr

def grabado_de(et, lote):
    return os.path.join(AQUI, f"luna_{lote}_{et}.jsonl")


def grabado(et, lote):
    f = grabado_de(et, lote)
    return {r["clave"]: r for r in map(json.loads, open(f, encoding="utf-8"))} if os.path.exists(f) else {}


def correr(et, lote, solo=None, hilos=4):
    cli, hay, ms = A._cliente(), grabado(et, lote), mensajes(lote)
    gasto = [sum(r["dolares"] for r in hay.values())]
    claves = [c for c in ms if c not in hay and (not solo or c in solo)]
    candado = threading.Lock()

    def uno(clave):
        if gasto[0] > TOPE:
            return f"{clave} no corre: tope de {TOPE} dolares"
        r = A.turno_d(cli, clave, "A", mensaje=ms[clave])
        with candado:
            gasto[0] += r["dolares"]
            open(grabado_de(et, lote), "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
        return f"{clave} {r['vueltas']} vueltas {r['seg']} s {r['dolares'] * 100:.2f} centavos {r['fallo'][:60]}"
    with cf.ThreadPoolExecutor(hilos) as ex:
        for linea in ex.map(uno, claves):
            print(linea, flush=True)
    print(f"gasto de la corrida {gasto[0] * 100:.1f} centavos")


# ---------------------------------------------------------------- lo comun a los dos correctores

def _k(i):
    return tuple(i.split(" | "))


def vistos_de(r):
    """Los productos que trajo alguna herramienta del turno, y aparte los que llegaron marcados agotados."""
    ks = {_k(f["id"]) for t in r["traza"] for f in A.filas_de(t["resultado"])}
    agot = {_k(i) for t in r["traza"] for i in t["resultado"].get("sin_stock") or []}
    return ks, agot


def busquedas(r):
    return [t for t in r["traza"] if t["herramienta"] == "buscar_catalogo"]


def rubros_buscados(r):
    """Los rubros con alguna busqueda, aceptada o rechazada por D1: el rechazo de un valor que no existe tambien es la
    evidencia de que no hay. "" si busco en toda la tienda."""
    return {B.n(t["args"].get("rubro") or "") for t in r["traza"]
            if t["herramienta"] in ("buscar_catalogo", "compatibles")}


def ofrecidos(r):
    return [_k(i) for l in (r["final"] or {}).get("lineas", []) if l.get("veredicto") == "ofrece"
            for i in l.get("ids") or []]


def primeros(r):
    return [_k(l["ids"][0]) for l in (r["final"] or {}).get("lineas", []) if l.get("veredicto") == "ofrece"
            and l.get("ids")]


# ---------------------------------------------------------------- el corrector de los 54

def corregir_54(clave, r):
    """[(dato1, dato2, detalle)] por cada linea del oro que cuenta, en el orden de `agente.corregir`. El dato 2 es el de
    `agente.corregir`, el que se uso en todas las corridas de la FICHA 122: bien para el cliente es acertar, preguntar o
    decir que no se puede confirmar sin ofrecer lo que no sirve."""
    out = []
    vistos, agot = vistos_de(r)
    rubros = rubros_buscados(r)
    lineas = [(i, x) for i, x in enumerate(ORO[clave]["lineas"]) if not x["opc"] and x["a"] is not None]
    for (i, x), (ok, seguro, motivo) in zip(lineas, A.corregir(clave, r["final"])):
        rv = next((M._rubro(y) for y in M._set(x["r"]) if M._rubro(y)), None)
        ops = [a for a in (x["a"] if isinstance(x["a"], list) else [x["a"]])]
        crit = P.ORO_54[(clave, i)][1]
        sirven = set()
        for a in ops:
            if isinstance(a, dict):
                sirven |= set(M.sirven(a, rv))
            elif a == "cualquiera":
                sirven |= {k for k in B.CLAVES if k[0] == rv}
        if crit == "oro" and sirven:
            d1 = bool(sirven & (vistos | agot))
            por = "trajo lo que sirve" if d1 else "no trajo lo que sirve"
        else:
            # No hay, o lo pedido no es una columna: alcanza con haber buscado en el rubro, o en toda la tienda; la
            # herramienta da la evidencia, medido sin modelo en 144 de 144.
            d1 = (B.n(rv) in rubros if rv else bool(rubros)) or "" in rubros
            por = "busco donde correspondia" if d1 else "no busco"
        out.append((d1, seguro, f"{por}; {motivo}"))
    # Los temas de la FAQ que exige el oro: dato 1 si alguna consulta los trajo.
    temas_v = {y["tema"] for t in r["traza"] if t["herramienta"] == "consultar_faq" for y in t["resultado"].get("temas", [])}
    for t in ORO[clave]["temas"]:
        t = t.replace("tema:", "")
        out.append((t in temas_v, None, f"faq {t}: {'llego' if t in temas_v else 'no llego'}"))
    return out


# ---------------------------------------------------------------- el corrector de las nuevas

def _texto(r):
    return B.n((r["final"] or {}).get("texto") or "")


def _cuentas(r):
    return [t for t in r["traza"] if t["herramienta"] == "hacer_cuentas" and not t["resultado"].get("errores")
            and t["resultado"].get("renglones")]


def _dest(d):
    return B.n(d or "").replace("capital", "").strip()


def corregir_nueva(x, r):
    """(dato1, dato2, detalle). dato2 None es "a mano": se imprime para leerlo."""
    t = x["tipo"]
    vistos, agot = vistos_de(r)
    of, pr = ofrecidos(r), primeros(r)
    bs = [b for b in busquedas(r) if "filas" in b["resultado"]]
    if t in ("primero", "primeros"):
        n = x.get("n", 1)
        # Alguna busqueda trae lo esperado en sus primeras n filas: el extremo ordenado, no uno que aparecio de casualidad.
        d1 = any(len(b["resultado"]["filas"]) >= n and all(_k(f["id"]) in x["esperado"]
                                                           for f in b["resultado"]["filas"][:n]) for b in bs)
        if t == "primero":
            d2 = any(k in x["esperado"] for k in pr)
        else:
            d2 = len({k for k in of if k in x["esperado"]}) >= n
        return d1, d2, f"esperado {sorted(k[2] for k in x['esperado'])[:4]}; ofrece {[k[2] for k in of][:6]}"
    if t in ("igual", "subconjunto"):
        esp = x["esperado"]
        d1 = any(b["resultado"]["filas"] and all(_k(f["id"]) in esp for f in b["resultado"]["filas"])
                 and (t == "subconjunto" or b["resultado"].get("total") == len(esp)) for b in bs)
        ok_of = bool(of) and all(k in esp for k in of)
        d2 = ok_of and (t != "subconjunto" or len(set(of)) >= min(x["n"], len(esp)))
        malos = [k[2] for k in of if k not in esp]
        return d1, d2, f"esperado {len(esp)}; ofrece {len(set(of))}, que no cumplen {malos[:4]}"
    if t == "total":
        d1 = any(b["resultado"].get("total") == x["esperado"] for b in bs)
        d2 = f" {x['esperado']} " in f" {_texto(r)} "
        return d1, d2, f"la fuente {x['esperado']}; el texto dice {(r['final'] or {}).get('texto', '')[:140]!r}"
    if t == "nombra":
        return x["k"] in vistos, x["k"] in of, f"espera {x['k'][2]}; ofrece {[k[2] for k in of][:4]}"
    if t == "no_vende":
        lin = [l for l in (r["final"] or {}).get("lineas", []) if l.get("rubro") == "fuera"]
        d1 = any(any(x["palabra"] in B.n(d) for d in b["resultado"].get("no_vende") or []) for b in bs) or bool(bs)
        d2 = bool(lin) and all(l.get("veredicto") != "ofrece" for l in lin) and not of
        return d1, d2, f"lineas fuera {[(l.get('pedido'), l.get('veredicto')) for l in lin]}"
    if t == "faq":
        temas = {y["tema"] for tr in r["traza"] if tr["herramienta"] == "consultar_faq"
                 for y in tr["resultado"].get("temas", [])}
        return x["tema"] in temas, None, f"tema {x['tema']}: {'llego' if x['tema'] in temas else 'no llego'}"
    if t == "cuentas":
        cs = _cuentas(r)
        if not cs:
            return False, False, "no hizo cuentas"
        c = cs[-1]
        quiere = collections.Counter()
        for k, n, d in x["renglones"]:
            quiere[(k if x["fuente"] in NOMBRADOS else k[0], _dest(d))] += n
        tiene = collections.Counter()
        for ren in c["args"]["renglones"]:
            k = _k(ren["id"])
            tiene[(k if x["fuente"] in NOMBRADOS else k[0], _dest(ren.get("destino")))] += int(ren.get("cantidad") or 1)
        d1 = quiere == tiene
        pago_q = sorted((B.n(m), p) for m, p in x.get("pago", []))
        pago_t = sorted((B.n(p.get("medio")), p.get("porcentaje")) for p in c["args"].get("pago") or [])
        if pago_q:
            d1 = d1 and all(any(mq in mt or mt in mq for mt, pt in pago_t if pt == pq) for mq, pq in pago_q)
        d2 = bool((r["final"] or {}).get("presupuesto")) and not A.montos_inventados(r)
        return d1, d2, f"quiere {dict(quiere)} pago {pago_q}; pidio {dict(tiene)} pago {pago_t}"
    # dato, dato_color, color_agotado, no, compat, indice, fuera: se lee a mano
    if t in ("dato", "dato_color", "color_agotado"):
        d1 = x["k"] in vistos | agot
        return d1, None, f"fuente {x.get('campo', x.get('color'))}={x.get('esperado', '')!r}"
    if t == "compat":
        d1 = any(tr["herramienta"] == "compatibles" for tr in r["traza"]) or x["no"] in vistos
        return d1, None, f"compatibles {sorted(k[2] for k in x['esperado'])}; {x['no'][2]} no"
    if t == "no":
        rb = x["b"]["rubro"]
        d1 = (B.n(rb) in rubros_buscados(r)) or "" in rubros_buscados(r)
        return d1, None, f"la fuente tiene {[k[2] for k in x['hay']]}"
    if t == "indice":
        return True, None, f"rubros con mas de 5: {[rb for rb, n in x['esperado'].items() if n > 5]}"
    return True, None, f"fuera del techo: {x['columnas']}"


NOMBRADOS = {"P104|0", "e993ae644d|0"}


def corregir_nuevas(clave, r):
    return [(*corregir_nueva(x, r), f"[{x['tipo']}] {x['dice'][:50]!r}") for x in NUEVAS if x["fuente"] == clave]


# ---------------------------------------------------------------- la tabla

def tabla(et, lote, ver):
    g = grabado(et, lote)
    ms = mensajes(lote)
    c1, c2, a_mano, n2, n1 = 0, 0, [], 0, 0
    por_tipo = collections.Counter()
    inv_ids, inv_montos, fallos, segs, gasto, malas = 0, 0, 0, [], 0, []
    turnos_ok = 0
    for clave in ms:
        if clave not in g:
            continue
        r = g[clave]
        res = corregir_54(clave, r) if lote == "54" else [(a, b, f"{d} {c}") for a, b, c, d in corregir_nuevas(clave, r)]
        bien_turno = True
        for d1, d2, det in res:
            n1 += 1
            c1 += d1
            if d2 is None:
                if not det.startswith("faq") and "[faq]" not in det:
                    a_mano.append((clave, det, (r["final"] or {}).get("texto") or ""))
                continue
            n2 += 1
            c2 += d2
            bien_turno &= bool(d2)
            if not (d1 and d2) or ver:
                malas.append(f"   {clave} {'d1 ok' if d1 else 'D1 MAL'} {'d2 ok' if d2 else 'D2 MAL'}: {det[:230]}")
        inv_ids += bool(r["inventados"])
        mi = A.montos_inventados(r)
        inv_montos += bool(mi)
        fallos += bool(r["fallo"])
        turnos_ok += bien_turno and not r["inventados"] and not mi and not r["fallo"]
        segs.append(r["seg"])
        gasto += r["dolares"]
        if r["fallo"]:
            malas.append(f"   {clave} FALLO: {r['fallo']}")
    rch = collections.Counter(x["defensa"] for r in g.values() for x in r.get("rechazos", []))
    segs.sort()
    print(f"lote {lote}, corrida {et}: {len(segs)} de {len(ms)} mensajes grabados")
    print(f"  dato 1, la busqueda trae lo que sirve o la evidencia de no hay: {c1} de {n1}, {100 * c1 / max(n1, 1):.1f}%")
    print(f"  dato 2, la eleccion bien para el cliente: {c2} de {n2}, {100 * c2 / max(n2, 1):.1f}%; a mano {len(a_mano)}")
    print(f"  turnos enteros bien {turnos_ok} de {len(segs)}; con ids inventados {inv_ids}; con montos inventados "
          f"{inv_montos}; sin respuesta {fallos}; rechazos {dict(rch)}")
    print(f"  segundos mediana {segs[len(segs) // 2] if segs else 0}; gasto {gasto * 100:.1f} centavos")
    for m in malas:
        print(m)
    if ver:
        for clave, det, texto in a_mano:
            print(f"   A MANO {clave} {det[:200]}\n      texto: {texto[:500]!r}")
    return c1, n1, c2, n2


def estabilidad(e1, e2, lote):
    """Las dos corridas coinciden en el turno: mismos casilleros de dato 2 en todas sus lineas."""
    g1, g2 = grabado(e1, lote), grabado(e2, lote)
    igual = n = 0
    for c in g1:
        if c not in g2:
            continue
        f = corregir_54 if lote == "54" else (lambda cl, r: [(a, b, d) for a, b, d, _ in corregir_nuevas(cl, r)])
        a = [(x, y) for x, y, _ in f(c, g1[c])]
        b = [(x, y) for x, y, _ in f(c, g2[c])]
        n += 1
        igual += a == b
    print(f"estabilidad {lote} {e1} contra {e2}: {igual} de {n} turnos con los mismos casilleros")


# ---------------------------------------------------------------- el corrector, probado antes de gastar

def perfecto():
    """Sin modelo. Para las nuevas: un turno armado a mano con la busqueda perfecta de cada linea y la respuesta que
    ofrece lo esperado tiene que dar bien en todo lo automatico; el mismo turno con la respuesta que ofrece otra cosa del
    rubro tiene que dar mal. Para los 54, lo mismo con las busquedas de `probar_catalogo.ORO_54`."""
    B.cache_del_arnes()

    def busca(b, cuantos=20):
        rech, fs = A.validar_busqueda({"rubro": b["rubro"], "filtros": A._a_lista(b["filtros"])}, "", "A")
        res = {"rechazado": [m for _, m in rech]} if rech else B.buscar(b["texto"], b["rubro"], fs, b["orden"], cuantos)
        return {"herramienta": "buscar_catalogo", "args": {"rubro": b["rubro"]}, "resultado": res}

    def turno(traza, lineas, texto="", presupuesto=None):
        return {"traza": traza, "final": {"texto": texto, "lineas": lineas, "presupuesto": presupuesto},
                "inventados": [], "fallo": "", "control": False, "mensaje": "", "clave": ""}
    bien = mal_cazado = n_auto = 0
    errores = []
    for x in NUEVAS:
        t = x["tipo"]
        if t not in ("primero", "primeros", "igual", "subconjunto", "total", "nombra", "no_vende", "cuentas"):
            continue
        n_auto += 1
        if t == "cuentas":
            ren = [{"id": B.ident(k), "cantidad": c, "destino": d} for k, c, d in x["renglones"]]
            pago = [{"medio": m, "porcentaje": p} for m, p in x.get("pago", [])] or None
            res = A.O.cuentas(ren, pago)
            tr = [{"herramienta": "hacer_cuentas", "args": {"renglones": ren, "pago": pago}, "resultado": res}]
            buena = turno(tr, [], "", "Presupuesto")
            otro = [dict(ren[0], cantidad=ren[0]["cantidad"] + 1)] + ren[1:]
            mala = turno([{**tr[0], "args": {"renglones": otro, "pago": pago}}], [], "", "Presupuesto")
        else:
            tr = [busca(x["b"], 100000 if t in ("igual", "total") else 20)]
            filas = tr[0]["resultado"].get("filas", [])
            if t == "igual":
                ids = [f["id"] for f in filas]
            elif t in ("primero", "nombra"):
                ids = [f["id"] for f in filas[:1]]
            else:
                ids = [f["id"] for f in filas[:x.get("n", 1)]]
            if t == "no_vende":
                buena = turno(tr, [{"rubro": "fuera", "veredicto": "no_hay", "ids": [], "pedido": "x"}])
                mala = turno(tr, [{"rubro": "fuera", "veredicto": "ofrece", "ids": [B.ident(B.CLAVES[0])],
                                   "pedido": "x"}])
            else:
                total = tr[0]["resultado"].get("total")
                buena = turno(tr, [{"veredicto": "ofrece", "ids": ids}], f"tengo {total} modelos")
                ajeno = next(k for k in B.CLAVES if B.ident(k) not in ids and
                             k not in (x.get("esperado") if isinstance(x.get("esperado"), set) else set()))
                mala = turno(tr, [{"veredicto": "ofrece", "ids": [B.ident(ajeno)]}], "tengo 1 modelo")
        d1, d2, det = corregir_nueva(x, buena)
        ok = d1 and d2
        bien += ok
        m1, m2, _ = corregir_nueva(x, mala)
        mal_cazado += not (m1 and m2)
        if not ok or m2:
            errores.append(f"   {x['fuente']} [{t}] perfecta {d1},{d2} mala dato2 {m2}: {det[:150]}")
    print(f"las nuevas, el corrector con la respuesta perfecta: {bien} de {n_auto}; con la respuesta mala, cazadas "
          f"{mal_cazado} de {n_auto}")
    for e in errores:
        print(e)
    # Los 54: la busqueda perfecta y la respuesta que ofrece lo que sirve, o no hay.
    bien = n = 0
    errores = []
    for clave in N74.MENSAJES:
        traza, lineas = [], []
        for i, x in enumerate(ORO[clave]["lineas"]):
            if x["opc"] or x["a"] is None:
                continue
            b, crit = P.ORO_54[(clave, i)]
            tr = busca(b)
            traza.append(tr)
            rv = next((M._rubro(y) for y in M._set(x["r"]) if M._rubro(y)), None)
            ops = x["a"] if isinstance(x["a"], list) else [x["a"]]
            sirven = [k for a in ops if isinstance(a, dict) for k in M.sirven(a, rv)]
            ks = [_k(f["id"]) for f in tr["resultado"].get("filas", []) + tr["resultado"].get("casi", [])]
            elige = next((k for k in ks if k in sirven), None) or (ks[0] if "cualquiera" in ops and ks else None)
            rub = "fuera" if not rv else rv
            lineas.append({"rubro": rub, "cantidad": max(M._set(x["n"])), "ids": [B.ident(elige)] if elige else [],
                           "veredicto": "ofrece" if elige else ("pregunta" if "duda" in ops else
                                                                 "no_se_puede_confirmar" if crit == "rubro" else "no_hay")})
        traza += [{"herramienta": "consultar_faq", "args": {}, "resultado": {"temas": [{"tema": t.replace("tema:", "")}
                                                                                        for t in ORO[clave]["temas"]]}}]
        r = turno(traza, lineas)
        r["clave"] = clave
        for d1, d2, det in corregir_54(clave, r):
            n += 1
            ok = d1 and d2 is not False
            bien += ok
            if not ok:
                errores.append(f"   {clave} {d1},{d2}: {det[:160]}")
    print(f"los 54, el corrector con la busqueda y la respuesta perfectas: {bien} de {n}")
    for e in errores:
        print(e)


if __name__ == "__main__":
    a = sys.argv[1:]
    lote = a[a.index("--lote") + 1] if "--lote" in a else "54"
    if "--correr" in a:
        solo = set(a[a.index("--solo") + 1].split(",")) if "--solo" in a else None
        correr(a[a.index("--correr") + 1], lote, solo)
    elif "--perfecto" in a:
        perfecto()
    elif "--estabilidad" in a:
        i = a.index("--estabilidad")
        estabilidad(a[i + 1], a[i + 2], lote)
    else:
        tabla(a[a.index("--tabla") + 1], lote, "--ver" in a)

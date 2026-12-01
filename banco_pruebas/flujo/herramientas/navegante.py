"""EL NAVEGANTE: LUNA TRADUCE, EL SISTEMA LE ACERCA LA INFORMACION PERFECTA, LUNA ELIGE Y VENDE (30-nov-2026). Prueba de
Martin, para saber el techo del flujo de dos llamadas antes de configurar los embeddings de cada nexo.

1. Llamada 1, la traduccion: la ficha que Luna ya devolvio en la prueba H, grabada en `ficha/medir_H*.jsonl` y
   `medir_HV*.jsonl`, con su tiempo. Corrida 1 usa H1 y HV1; corrida 2, H2 y HV2. No se toca.
2. El navegante, en lugar de los embeddings: por cada fila de la ficha de Luna, las opciones que daria un nexo perfecto.
   Reglas escritas antes de correr:
   - solo filas reales del catalogo, con el formato de `buscador.fila`, y la respuesta de la FAQ tal cual;
   - la fila de Luna se empareja con la linea del oro por rubro, en orden; si no hay linea, o el oro no dice que sirve,
     las cinco mas parecidas del buscador con lo que escribio Luna en esa fila;
   - con linea del oro: hasta tres que sirven y tres del mismo rubro que no, siempre mezcladas por id, para que Luna
     elija de verdad; si la fila pide un orden, el codigo ordena todo el rubro y se le dice;
   - la FAQ: los temas del oro y los que marco Luna, con su respuesta;
   - no se mira la respuesta de Luna antes de armar las opciones, ni se toca lo que decide.
3. Llamada 2, la venta: Luna recibe el mensaje, su ficha y las opciones, y contesta con responder: el texto y por fila
   el id elegido y el veredicto. No escribe subtotales ni totales.
4. El codigo: el presupuesto con `otras.cuentas`, con los ids elegidos y los destinos de la ficha, se agrega al texto.

El corrector es el de `agente.py`, linea por linea del oro, y cuenta ids y montos que no salieron del sistema.

    python3 banco_pruebas/flujo/herramientas/navegante.py --correr 1
    python3 banco_pruebas/flujo/herramientas/navegante.py --tabla [--ver]
"""
import json, os, sys, time, zlib

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import agente as AG  # noqa: E402
import informacion2 as I2  # noqa: E402

P, B, O, M, ORO = AG.P, AG.B, AG.O, AG.M, AG.ORO
FICHA = os.path.join(AQUI, "..", "ficha")
TOPE = 0.20

SISTEMA = f"""Sos el vendedor de una tienda de tecnologia de Argentina. Contestas por WhatsApp, en castellano rioplatense.

Te llega el mensaje del cliente, la ficha que armo el sistema con cada cosa que pidio, y por cada fila de la ficha las
opciones de la tienda que encontro el sistema. Lo unico que sabes de la tienda es eso: si una opcion no dice un dato, no
lo sabes.

Como trabajar:
1. Por cada fila, elegi la opcion que cumple lo que pidio el cliente; si pidio el mas barato o el mas caro, la que
   corresponde por precio entre las que cumplen. Cada opcion trae en "cumple" lo que pidio el cliente que el sistema
   pudo comprobar en los datos, si o no: no lo contradigas. Si ninguna cumple, no_hay, y ofrece la mas cercana diciendo
   que le falta. Si lo que pide no figura en los datos de las opciones, no lo confirmes: no_se_puede_confirmar, y ofrece
   lo que cumple todo lo demas. Si una fila depende de otra, como "de la misma marca que el mouse", resolvela con lo
   que elegiste para esa otra. Si no se puede saber que quiere, pregunta.
2. Las preguntas de envio, pago, factura y demas se contestan con las respuestas de la tienda que te pasa el sistema.
3. Vende: se breve, ofrece con el precio de cada producto, y cerra con una pregunta que lleve a la compra.
4. No escribas sumas, subtotales, totales, costos de envio ni si el pedido entra en el presupuesto del cliente: el
   sistema agrega debajo de tu texto el presupuesto con esos montos.
5. Si hay algo que preguntar, preguntalo en una linea al final y contesta igual todo lo demas: una duda no frena el
   resto de la respuesta.
6. El cliente no sabe como trabaja el sistema: no nombres la ficha, el sistema, las opciones, las filas ni los ids.
7. Termina con responder, una linea por fila de la ficha, con su id de fila.

Rubros de la tienda: {", ".join(AG.RUBROS)}. Lo que no esta en esa lista no se vende: rubro "fuera".
"""

RESPONDER = {"type": "function", "function": {
    "name": "responder", "description": "La respuesta final al cliente.",
    "parameters": {"type": "object", "properties": {
        "texto": {"type": "string", "description": "lo que lee el cliente, sin subtotales ni totales"},
        "lineas": {"type": "array", "items": {"type": "object", "properties": {
            "fila": {"type": "string", "description": "el id de la fila de la ficha, p1, p2..."},
            "pedido": {"type": "string"},
            "rubro": {"type": "string", "enum": AG.RUBROS + ["fuera"]},
            "cantidad": {"type": "integer"},
            "ids": {"type": "array", "items": {"type": "string"}, "description": "los ids que ofreces, el mejor primero"},
            "veredicto": {"type": "string", "enum": AG.VEREDICTOS}},
            "required": ["fila", "pedido", "rubro", "ids", "veredicto"]}},
        "temas": {"type": "array", "items": {"type": "string"}}},
        "required": ["texto", "lineas"]}}}


def _ficha(clave, n):
    f = os.path.join(FICHA, f"medir_H{'' if clave.startswith('K') or clave in ('D002|0',) else 'V'}{n}.jsonl")
    for r in map(json.loads, open(f, encoding="utf-8")):
        if r["clave"] == clave:
            return r
    raise KeyError(clave)


def _mezcla(ks):
    return sorted(ks, key=lambda k: zlib.crc32(B.ident(k).encode()))


def opciones(clave, ficha):
    """{fila: {"opciones": [...], "nota": ...}} y los temas de la FAQ, armados por las reglas del docstring."""
    oro, usados, out = ORO[clave], set(), {}
    lineas = [x for x in oro["lineas"] if not x["opc"]]
    for p in ficha["productos"]:
        if p.get("estado") == "descartado":
            continue
        rv = M._rubro(p.get("rubro") or "fuera") if p.get("rubro") else None
        cand = [j for j, x in enumerate(lineas) if rv and rv in [M._rubro(r) for r in M._set(x["r"])]]
        j = next((j for j in cand if j not in usados), cand[-1] if cand else None)
        nota = ""
        texto = " ".join([p.get("producto") or "", p.get("nombrado") or ""] + list(p.get("condiciones") or []))
        a = lineas[j]["a"] if j is not None else None
        if j is not None:
            usados.add(j)
        ops = [a] if isinstance(a, dict) else [x for x in a if isinstance(x, dict)] if isinstance(a, list) else []
        if a == "cualquiera" or ops:
            ks = [k for k in B.CLAVES if k[0] == rv]
            sirve = ks if a == "cualquiera" else sorted({k for o in ops for k in M.sirven(o, rv)})
            sirve = sorted(sirve, key=lambda k: B.F.VISTA[k]["precio"])[:3]
            otras = _mezcla([k for k in ks if k not in sirve])[:3]
            ks = _mezcla(sirve + otras)
        else:
            ks = [tuple(f["id"].split(" | ")) for f in B.buscar(texto, rv or "", cuantos=5)["filas"]]
        if p.get("orden") in M.ORDENES:
            campo, sentido = M.ORDENES[p["orden"]]
            ks = sorted(ks, key=lambda k: B.F.VISTA[k][campo] * (-1 if sentido == "desc" else 1))
            nota = f"el sistema ordeno por {campo}, {'de menor a mayor' if sentido == 'asc' else 'de mayor a menor'}"
        out[p["id"]] = {"opciones": [B.fila(k) for k in ks], "nota": nota}
    temas = list(dict.fromkeys([t.replace("tema:", "") for t in oro.get("temas") or []]
                               + [t.replace("tema:", "") for t in (ficha.get("turno") or {}).get("temas") or []]))
    faq = [{"tema": t, "respuesta": O._POR_TEMA[t]["respuesta"]} for t in temas if t in O._POR_TEMA]
    return out, faq


# ---------------------------------------------------------------- 1. la traduccion sin segunda pasada, 30-nov
# La prueba E, que es H sin la devolucion: una sola llamada. El validador de la cuenta corre igual, pero lo que marca no
# vuelve a Luna: pasa a la venta, que se lo pregunta al cliente en una linea.

def traducir(n):
    f, hay = os.path.join(AQUI, f"navegante_trad_{n}.jsonl"), {}
    if os.path.exists(f):
        hay = {r["clave"]: r for r in map(json.loads, open(f, encoding="utf-8"))}
    for clave in AG.MENSAJES:
        if clave in hay:
            continue
        texto = AG._texto(clave)
        sal, uso = M.pedir(M.ESQUEMA_B, M.SISTEMA_E, M.usuario("E", [{"mensaje": texto, "respuesta": ""}], 0, None))
        r = {"clave": clave, "mensaje": texto, **sal, **uso, "revision": M.validar(texto, M.normal(sal, "E"))}
        open(f, "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
        print(clave, "traduccion", uso["seg"], "s", r["revision"])


def _trad(clave, n):
    for r in map(json.loads, open(os.path.join(AQUI, f"navegante_trad_{n}.jsonl"), encoding="utf-8")):
        if r["clave"] == clave:
            return r
    raise KeyError(clave)


# ---------------------------------------------------------------- 2. el sistema en lugar del navegante, 30-nov
# Las reglas de cada nexo, escritas antes de correr:
# - fila con rubro de la tienda: el texto es lo que escribio Luna, producto, nombrado y condiciones. Con orden, las tres
#   primeras del rubro entero ordenado por el codigo y, si hay nombrado o condiciones, las tres primeras por texto;
#   sin eso, seis del orden. Sin orden, las seis primeras por texto dentro del rubro: palabras y embeddings fundidos.
# - fila fuera o sin rubro: las cinco primeras por texto en toda la tienda, y lo que la tienda declara que no vende.
# - la FAQ: los temas que marco Luna y los dos mas parecidos al mensaje por embeddings y palabras.
# Nada sale del oro.

def sistema(mensaje, ficha):
    """Desde el 1-dic, la informacion 2 con lo literal atado, `informacion2.traer`, FICHA 120. Lo que hacia antes, el
    rubro ordenado sin filtrar y el tope del pedido aplicado a cada fila, esta en git y en las corridas S y n74."""
    return I2.traer(mensaje, ficha)


def seg_embeddings(mensaje, ficha):
    """Lo que tarda el pedido de embeddings del turno, todo junto y sin guardado: lo que pagaria el bot."""
    textos = [mensaje] + [" ".join([p.get("producto") or "", p.get("nombrado") or ""] + list(p.get("condiciones") or []))
                          + f" {time.time()}" for p in ficha["productos"]]
    t0 = time.time()
    B.consultas(textos)
    return round(time.time() - t0, 2)


def arnes(n):
    """Sin modelo: en cuantas filas con algo que sirve, lo que sirve llega entre las opciones del sistema."""
    llega, total, faltan = 0, 0, []
    for clave in AG.MENSAJES:
        t = _trad(clave, n)
        ficha = {k: t[k] for k in ("productos", "pedido", "turno")}
        ops, _ = sistema(t["mensaje"], ficha)
        lineas, usados = [x for x in ORO[clave]["lineas"] if not x["opc"]], set()
        for p in ficha["productos"]:
            if p["id"] not in ops:
                continue
            rv = M._rubro(p["rubro"]) if p.get("rubro") and p["rubro"] != "fuera" else None
            cand = [j for j, x in enumerate(lineas) if rv and rv in [M._rubro(r) for r in M._set(x["r"])]]
            j = next((j for j in cand if j not in usados), None)
            if j is None:
                continue
            usados.add(j)
            a = lineas[j]["a"]
            ops_a = [a] if isinstance(a, dict) else [x for x in a if isinstance(x, dict)] if isinstance(a, list) else []
            if not ops_a:
                continue
            sirve = {B.ident(k) for o in ops_a for k in M.sirven(o, rv)}
            if a == "cualquiera" or not sirve:
                continue
            total += 1
            if sirve & {f["id"] for f in ops[p["id"]]["opciones"]}:
                llega += 1
            else:
                faltan.append(f"{clave} {p['id']} {rv} {p.get('nombrado')!r} {p.get('condiciones')}: sirven "
                              f"{sorted(sirve)[:3]}, llegan {[f['modelo'] for f in ops[p['id']]['opciones']]}")
    print(f"corrida {n}: lo que sirve llega en {llega} de {total} filas")
    for x in faltan:
        print("   falta", x)


def turno(cli, clave, n, modo="navegante"):
    if modo == "navegante":
        h = _ficha(clave, n)
    else:
        h = _trad(clave, n)
        # Las cantidades que el codigo puede cerrar solo, FICHA 120: la sin decir es 1, y "un par" son 2 si el rubro
        # tiene una sola fila. El validador vuelve a mirar la ficha ajustada y marca lo que queda.
        h = dict(h, productos=I2.ajustar(h["mensaje"], h["productos"], M.cantidades(h["mensaje"])))
        h["revision"] = M.validar(h["mensaje"], M.normal(h, "E"))
    ficha = {k: h[k] for k in ("productos", "pedido", "turno")}
    ops, faq = opciones(clave, ficha) if modo == "navegante" else sistema(h["mensaje"], ficha)
    seg_emb = seg_embeddings(h["mensaje"], ficha) if modo != "navegante" else 0
    aviso = ""
    if h.get("revision") and modo != "navegante":
        aviso = ("\n\nEL SISTEMA NO PUDO CERRAR LA CUENTA DEL PEDIDO:\n" + "\n".join(f"- {e}" for e in h["revision"])
                 + "\nNo lo resuelvas por tu cuenta: preguntaselo al cliente en una linea, al final, y contesta igual todo "
                   "lo demas.")
    usuario = (f"MENSAJE DEL CLIENTE:\n{h['mensaje']}\n\nLA FICHA:\n{json.dumps(ficha['productos'], ensure_ascii=False)}"
               f"\nPEDIDO: {json.dumps(ficha['pedido'], ensure_ascii=False)}\n\nLAS OPCIONES POR FILA, no hay otras:\n"
               + "\n".join(f"{f}: {('(' + o['nota'] + ') ') if o['nota'] else ''}"
                           + json.dumps(o["opciones"], ensure_ascii=False) for f, o in ops.items())
               + "\n\nRESPUESTAS DE LA TIENDA:\n" + json.dumps(faq, ensure_ascii=False) + aviso)
    old, AG.SISTEMA = AG.SISTEMA, SISTEMA
    t0 = time.time()
    try:
        r = AG._llamar(cli, [{"role": "user", "content": usuario}], [RESPONDER])
    finally:
        AG.SISTEMA = old
    seg = round(time.time() - t0, 2)
    final = next((json.loads(c.arguments or "{}") for c in r.output if c.type == "function_call"), None)
    # Un id mal escrito se ata por codigo, 1-dic, FICHA 120, D036: "mouse | Cobra M711" es "mouse | Redragon | Cobra M711"
    # si una sola opcion pasada tiene ese rubro y ese modelo. Si no calza con una sola, queda y cuenta como inventado.
    pasados = [f["id"] for o in ops.values() for f in o["opciones"]]
    for l in (final or {}).get("lineas", []):
        ids = []
        for i in l.get("ids") or []:
            ps = i.split(" | ")
            mismo = list(dict.fromkeys(x for x in pasados if x.split(" | ")[0] == ps[0] and x.split(" | ")[-1] == ps[-1]))
            ids.append(mismo[0] if i not in pasados and len(mismo) == 1 else i)
        l["ids"] = ids
    # El codigo: el presupuesto con los elegidos y el destino de cada fila de la ficha.
    por_fila = {p["id"]: p for p in ficha["productos"]}
    reng = [{"id": l["ids"][0], "cantidad": int(l.get("cantidad") or por_fila.get(l.get("fila"), {}).get("cantidad") or 1),
             "destino": (por_fila.get(l.get("fila"), {}).get("destino") or ficha["pedido"].get("destino") or "")}
            for l in (final or {}).get("lineas", []) if l.get("veredicto") == "ofrece" and l.get("ids")]
    cuentas = O.cuentas(reng, ficha["pedido"].get("pago") or None) if reng else None
    # La redaccion, paso 4 de la FICHA 119: el presupuesto lo escribe el codigo debajo del texto de la venta, con el tope
    # del pedido entero si el cliente lo dijo. Asi la suma y la comparacion con el tope nunca las escribe el modelo.
    presupuesto = O.redactar(cuentas, I2.tope([ficha["pedido"].get("presupuesto") or ""]))
    if final and presupuesto:
        final = dict(final, texto_venta=final.get("texto", ""), texto=(final.get("texto") or "") + "\n\n" + presupuesto)
    vistos = {f["id"] for o in ops.values() for f in o["opciones"]}
    traza = [{"herramienta": "navegante", "resultado": {"filas": [f for o in ops.values() for f in o["opciones"]],
                                                         "faq": faq}},
             {"herramienta": "cuentas", "resultado": cuentas or {}},
             {"herramienta": "redaccion", "resultado": {"presupuesto": presupuesto}}]
    e, s = r.usage.input_tokens or 0, r.usage.output_tokens or 0
    return {"clave": clave, "mensaje": h["mensaje"], "control": False, "ficha": ficha, "opciones": ops, "final": final,
            "cuentas": cuentas, "traza": traza, "seg_traduccion": h["seg"], "seg_venta": seg, "seg_embeddings": seg_emb,
            "seg": round(h["seg"] + seg + seg_emb, 2), "entrada": e, "salida": s, "dolares": (e * AG.PRECIO_E + s * AG.PRECIO_S) / 1e6,
            "inventados": sorted({i for l in (final or {}).get("lineas", []) for i in l.get("ids", [])} - vistos)}


def grabado_de(n):
    return os.path.join(AQUI, f"navegante_{n}.jsonl")


def grabado(n):
    f = grabado_de(n)
    return {r["clave"]: r for r in map(json.loads, open(f, encoding="utf-8"))} if os.path.exists(f) else {}


def correr(n, modo="navegante"):
    """n "1" o "2" con el navegante; "S1" o "S2" con el sistema sobre la traduccion sin segunda pasada."""
    cli, hay = AG._cliente(), grabado(n)
    gasto = sum(r["dolares"] for r in hay.values())
    for clave in AG.MENSAJES:
        if clave in hay:
            continue
        if gasto > TOPE:
            raise SystemExit(f"tope de {TOPE} dolares")
        r = turno(cli, clave, str((int(n.lstrip("S")) - 1) % 2 + 1) if modo != "navegante" else n, modo)
        gasto += r["dolares"]
        open(grabado_de(n), "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
        print(clave, "traduccion", r["seg_traduccion"], "s, embeddings", r["seg_embeddings"], "s, venta", r["seg_venta"],
              "s,", f"{r['dolares'] * 100:.3f} centavos")


def tabla(ver):
    for n in ("1", "2", "S1", "S2", "S3", "S4"):
        g = grabado(n)
        if not g:
            continue
        lineas, ok, inv, plata, st, sv = [], 0, 0, 0, [], []
        for clave in AG.MENSAJES:
            if clave not in g:
                continue
            r = g[clave]
            c = AG.corregir(clave, r["final"])
            mi = AG.montos_inventados(r)
            lineas += c
            ok += all(s for _, s, _ in c) and not r["inventados"] and not mi
            inv += bool(r["inventados"])
            plata += bool(mi)
            st.append(r["seg"])
            sv.append(r["seg_venta"])
            if ver:
                for b, s, m in c:
                    if not b:
                        print(f"   {n} {clave} {'seguro' if s else 'MAL'}: {m}")
                if r["inventados"]:
                    print(f"   {n} {clave} ids inventados: {r['inventados']}")
                if mi:
                    print(f"   {n} {clave} montos que no salieron del sistema: {mi}")
        st.sort(), sv.sort()
        k = len(lineas)
        print(f"navegante {n}: {len(st)} mensajes, acierta {sum(b for b, _, _ in lineas)} de {k}, bien para el cliente "
              f"{sum(s for _, s, _ in lineas)} de {k}, mensajes enteros bien {ok} de {len(st)}, ids inventados {inv}, "
              f"montos inventados {plata}; venta mediana {sv[len(sv) // 2]} s maximo {sv[-1]} s; las dos llamadas "
              f"mediana {st[len(st) // 2]} s maximo {st[-1]} s")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--traducir" in a:
        traducir(a[a.index("--traducir") + 1])
    elif "--arnes" in a:
        arnes(a[a.index("--arnes") + 1])
    elif "--correr" in a:
        n = a[a.index("--correr") + 1]
        correr(n, "sistema" if n.startswith("S") else "navegante")
    else:
        tabla("--ver" in a)

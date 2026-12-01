"""LUNA CON HERRAMIENTAS: EL SISTEMA LE PASA LA INFORMACION, COMO EN UN CHAT (30-nov-2026). Prueba de Martin.

Luna recibe el mensaje del cliente y cuatro herramientas: buscar en el catalogo, consultar la FAQ, hacer cuentas y
responder. Busca, mira las filas, vuelve a buscar si no sirven, y termina con responder: el texto para el cliente y, por
cada cosa que pidio, el rubro, los ids que ofrece y un veredicto. Todo queda grabado: cada llamada, cada resultado, el
tiempo y los tokens.

El control, `--control`: la misma Luna sin herramientas de busqueda, con la informacion correcta puesta delante, armada
por codigo desde el oro: por cada linea, hasta tres productos que sirven y tres del mismo rubro que no; para lo que la
tienda no tiene, las cinco filas mas parecidas, que no sirven. Si Luna acierta con el control y falla con herramientas,
el problema es buscar; si falla con las dos, es razonar.

El corrector, por linea del oro con productos que sirven o no hay: empareja por rubro en orden, como `ficha/medir.py`, y
juzga con `medir.acierta`. Bien para el cliente es acertar, preguntar o decir que no se puede confirmar sin ofrecer lo
que no sirve. Aparte cuenta los ids citados que no salieron de ninguna herramienta.

    python3 banco_pruebas/flujo/herramientas/agente.py --correr 1          # una corrida con herramientas, grabada
    python3 banco_pruebas/flujo/herramientas/agente.py --correr C --control
    python3 banco_pruebas/flujo/herramientas/agente.py --tabla [--ver]     # sin gasto, sobre lo grabado
"""
import collections, json, os, re, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import probar_catalogo as P  # noqa: E402
import buscador as B  # noqa: E402
import otras as O  # noqa: E402

M, ORO = P.M, P.ORO
MENSAJES = P.MESSAGES
MODELO, PRECIO_E, PRECIO_S = "gpt-6-luna", 0.10, 0.50
VUELTAS = 12
TOPE = 0.40  # dolares por corrida
VOC = B.vocabulario()
RUBROS = VOC["rubros"]
VEREDICTOS = ["ofrece", "no_hay", "pregunta", "no_se_puede_confirmar"]

SISTEMA = f"""Sos el vendedor de una tienda de tecnologia de Argentina. Contestas por WhatsApp, en castellano rioplatense.

Lo unico que sabes de la tienda es lo que te devuelven las herramientas. No supongas ningun dato de un producto: si una
fila no lo dice, no lo sabes.

Como trabajar:
1. Lee el mensaje y anota cada cosa que pide: cada producto, cada pregunta, lo que vale para todo el pedido.
2. Fijate que partes dependen de otras: "de la misma marca que el mouse" depende del mouse; "si no hay, el otro" depende
   de si hay; un total o un pago partido dependen de todos los productos. Resolve primero lo que no depende de nada.
3. Por cada producto, busca en el catalogo. Lo que la tienda trae como columna va en filtros, literal; lo demas va en el
   texto. Para "el mas barato", "el mas caro" o "el de mas capacidad" usa orden: ordena todo el rubro.
4. Mira las filas. Si ninguna sirve, busca otra vez de otra forma. Si despues de buscar bien no hay, es no_hay.
5. Si lo que pide no es una columna de la tienda, como "que no haga ruido", no lo confirmes: no_se_puede_confirmar.
6. Si no se puede saber que quiere, pregunta.
7. Las preguntas de envio, pago, factura, garantia y demas van a la FAQ. Los montos los pone hacer_cuentas, nunca vos.
8. Termina siempre con responder.

Rubros de la tienda: {", ".join(RUBROS)}. Lo que no esta en esa lista no se vende: rubro "fuera".
"""

FILTROS_DESC = ("Filtros exactos sobre columnas, literales. Listas, vale si tiene alguno: "
                + "; ".join(f"{c}: {', '.join(v)}" for c, v in VOC["valores"].items() if c in B.LISTAS)
                + ". Texto, vale si es igual a alguno: "
                + "; ".join(f"{c}: {', '.join(v)}" for c, v in VOC["valores"].items() if c in B.TEXTOS)
                + f". Si o no, true o false: {', '.join(B.SI_NO)}. Numeros, un valor exacto o {{\"min\": x, \"max\": y}}: "
                + ", ".join(B.NUMEROS) + ". Cualquier campo con _no al final excluye, por ejemplo marca_no.")

HERRAMIENTAS = [
    {"type": "function", "function": {
        "name": "buscar_catalogo", "description": "Busca productos de la tienda. Devuelve filas con id y datos.",
        "parameters": {"type": "object", "properties": {
            "texto": {"type": "string", "description": "lo que busca, en palabras; vacio si alcanza con filtros"},
            "rubro": {"type": "string", "enum": RUBROS + [""]},
            "filtros": {"type": "object", "description": FILTROS_DESC},
            "orden": {"type": "object", "properties": {"campo": {"type": "string", "enum": B.NUMEROS},
                                                        "sentido": {"type": "string", "enum": ["asc", "desc"]}}},
            "cuantos": {"type": "integer"}}, "required": ["texto", "rubro"]}}},
    {"type": "function", "function": {
        "name": "consultar_faq", "description": "Los tres temas de la FAQ de la tienda mas parecidos, con su respuesta.",
        "parameters": {"type": "object", "properties": {"texto": {"type": "string"}}, "required": ["texto"]}}},
    {"type": "function", "function": {
        "name": "hacer_cuentas", "description": "Subtotales, envio por destino, total y reparto del pago, con precios de la tienda.",
        "parameters": {"type": "object", "properties": {
            "renglones": {"type": "array", "items": {"type": "object", "properties": {
                "id": {"type": "string"}, "cantidad": {"type": "integer"}, "destino": {"type": "string"}},
                "required": ["id", "cantidad"]}},
            "pago": {"type": "array", "items": {"type": "object", "properties": {
                "medio": {"type": "string"}, "porcentaje": {"type": "integer"}}}}}, "required": ["renglones"]}}},
    {"type": "function", "function": {
        "name": "responder", "description": "La respuesta final al cliente. Termina el turno.",
        "parameters": {"type": "object", "properties": {
            "texto": {"type": "string", "description": "lo que lee el cliente"},
            "lineas": {"type": "array", "description": "una por cada producto que pidio, en el orden del mensaje",
                       "items": {"type": "object", "properties": {
                           "pedido": {"type": "string", "description": "lo que pidio, en sus palabras"},
                           "rubro": {"type": "string", "enum": RUBROS + ["fuera"]},
                           "cantidad": {"type": "integer"},
                           "ids": {"type": "array", "items": {"type": "string"},
                                   "description": "los ids que ofreces, el mejor primero"},
                           "veredicto": {"type": "string", "enum": VEREDICTOS}},
                           "required": ["pedido", "rubro", "ids", "veredicto"]}},
            "temas": {"type": "array", "items": {"type": "string"}, "description": "temas de la FAQ que contestas"}},
            "required": ["texto", "lineas"]}}},
]


def _cliente():
    from openai import OpenAI
    return OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=180, max_retries=0)


def _llamar(cli, entrada, herramientas):
    """Por la interfaz responses: la de chat no deja usar herramientas con razonamiento en este modelo."""
    hs = [{"type": "function", **h["function"]} for h in herramientas]
    for intento in range(6):
        try:
            return cli.responses.create(model=MODELO, instructions=SISTEMA, input=entrada, tools=hs,
                                        tool_choice="required", reasoning={"effort": "low"})
        except Exception as ex:  # noqa: BLE001
            if intento == 5:
                raise
            print("reintento", str(ex)[:150])
            time.sleep(4 * (intento + 1))


def ejecutar(nombre, args):
    if nombre == "buscar_catalogo":
        return B.buscar(args.get("texto") or "", args.get("rubro") or "", args.get("filtros") or {},
                        args.get("orden") or None, min(int(args.get("cuantos") or 10), 20))
    if nombre == "consultar_faq":
        return O.faq(args["texto"])
    if nombre == "hacer_cuentas":
        return O.cuentas(args["renglones"], args.get("pago"))
    raise ValueError(nombre)


def informacion_correcta(clave):
    """El control: por cada linea del oro, lo que sirve y lo que no, armado por codigo."""
    out = []
    for x in ORO[clave]["lineas"]:
        rv = M._rubro(x["r"])
        ks = [k for k in B.CLAVES if rv and k[0] == rv]
        ops = [a for a in (x["a"] if isinstance(x["a"], list) else [x["a"]]) if isinstance(a, dict)]
        sirve = sorted({k for a in ops for k in M.sirven(a, rv)}, key=lambda k: B.F.VISTA[k]["precio"])[:3]
        if x["a"] == "cualquiera":
            sirve = ks[:3]
        otras = [k for k in ks if k not in sirve][:3]
        if not sirve and not otras:
            otras = [tuple(f["id"].split(" | ")) for f in B.buscar(x["dice"] or x["nom"], cuantos=5)["filas"]]
        out += sirve + otras
    return [B.fila(k) for k in dict.fromkeys(out)]


def turno(cli, clave, control=False):
    texto = _texto(clave)
    usuario = f"MENSAJE DEL CLIENTE:\n{texto}"
    hs = HERRAMIENTAS
    if control:
        usuario += ("\n\nFILAS DE LA TIENDA QUE TE PASO EL SISTEMA, no hay otras:\n"
                    + "\n".join(json.dumps(f, ensure_ascii=False) for f in informacion_correcta(clave)))
        hs = [h for h in HERRAMIENTAS if h["function"]["name"] in ("hacer_cuentas", "consultar_faq", "responder")]
    entrada = [{"role": "user", "content": usuario}]
    traza, vistos, e, s, t0 = [], set(), 0, 0, time.time()
    if control:
        vistos |= {f["id"] for f in informacion_correcta(clave)}
    final = None
    for vuelta in range(VUELTAS):
        t1 = time.time()
        r = _llamar(cli, entrada, hs)
        e += r.usage.input_tokens or 0
        s += r.usage.output_tokens or 0
        entrada += [x.model_dump(exclude_none=True) for x in r.output]
        for c in [x for x in r.output if x.type == "function_call"]:
            args = json.loads(c.arguments or "{}")
            if c.name == "responder":
                final = args
                res = {"ok": True}
            else:
                try:
                    res = ejecutar(c.name, args)
                except Exception as ex:  # noqa: BLE001
                    res = {"error": str(ex)[:200]}
                vistos |= {f["id"] for f in res.get("filas", [])}
            traza.append({"vuelta": vuelta, "seg": round(time.time() - t1, 2), "herramienta": c.name,
                          "args": args, "resultado": res})
            entrada.append({"type": "function_call_output", "call_id": c.call_id,
                            "output": json.dumps(res, ensure_ascii=False)})
        if final:
            break
    return {"clave": clave, "mensaje": texto, "control": control, "final": final, "traza": traza,
            "vueltas": len({t["vuelta"] for t in traza}), "seg": round(time.time() - t0, 2), "entrada": e, "salida": s,
            "dolares": (e * PRECIO_E + s * PRECIO_S) / 1e6,
            "inventados": sorted({i for l in (final or {}).get("lineas", []) for i in l.get("ids", [])} - vistos)}


_TEXTOS = None


def _texto(clave):
    global _TEXTOS
    if _TEXTOS is None:
        import json as j
        pr = os.path.join(AQUI, "..", "primeros")
        _TEXTOS = {x["id"] + "|0": x["texto"] for x in j.load(open(os.path.join(pr, "largos40.json"), encoding="utf-8"))}
        C = M.I.R._charlas()
        _TEXTOS.update({f"{c}|{i}": t["mensaje"] for c, ts in C.items() for i, t in enumerate(ts)})
    return _TEXTOS[clave]


def grabado_de(et):
    return os.path.join(AQUI, f"agente_{et}.jsonl")


def grabado(et):
    f = grabado_de(et)
    return {r["clave"]: r for r in map(json.loads, open(f, encoding="utf-8"))} if os.path.exists(f) else {}


def correr(et, control):
    cli, hay = _cliente(), grabado(et)
    gasto = sum(r["dolares"] for r in hay.values())
    for clave in MENSAJES:
        if clave in hay:
            continue
        if gasto > TOPE:
            raise SystemExit(f"tope de {TOPE} dolares")
        r = turno(cli, clave, control)
        gasto += r["dolares"]
        open(grabado_de(et), "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
        print(clave, r["vueltas"], "vueltas", r["seg"], "s", f"{r['dolares'] * 100:.3f} centavos")


# ---------------------------------------------------------------- el corrector

def _res(l):
    v, ids = l.get("veredicto"), [tuple(i.split(" | ")) for i in l.get("ids") or []]
    if v == "ofrece" and ids:
        return ("ofrece", ids[0])
    if v == "pregunta":
        return ("duda", ids)
    if v == "no_se_puede_confirmar":
        return ("sin_leer", [])
    return ("no_hay", None)


def corregir(clave, final):
    """[(bien, seguro, motivo)] por linea del oro que cuenta."""
    oro = ORO[clave]
    # Una linea de Luna con cantidad cuenta como tantas unidades, como en `ficha/medir.unidades`: "dos mouse" en una
    # linea calza con dos lineas del oro.
    lu = [dict(l, r="fuera" if l.get("rubro") == "fuera" else "rubro:" + l.get("rubro", "").replace(" ", "_"), _de=i)
          for i, l in enumerate((final or {}).get("lineas", [])) for _ in range(max(1, int(l.get("cantidad") or 1)))]
    usados, out = set(), []
    for x in oro["lineas"]:
        if x["opc"] or x["a"] is None:
            continue
        js = [j for j, l in enumerate(lu) if j not in usados and l["r"] in M._set(x["r"])][:max(1, min(M._set(x["n"])))]
        if not js:
            out.append((False, False, f"{x['r']} {x['nom'] or x['dice'][:30]!r}: sin linea"))
            continue
        # D024, 1-dic, FICHA 119 seccion 5: una linea del oro que admite varias unidades, n=[1, 2], se lleva todas las
        # copias de la misma linea de Luna hasta su maximo; antes se llevaba una sola y la copia que sobraba le quitaba
        # el lugar a la linea siguiente del oro del mismo rubro.
        js += [j for j, l in enumerate(lu) if j not in usados and j not in js and l["_de"] == lu[js[0]]["_de"]][
            :max(M._set(x["n"])) - len(js)]
        usados.update(js)
        j = js[0]
        res, rv = _res(lu[j]), M._rubro(x["r"])
        if rv is None and res[0] == "ofrece":
            ok = False
        else:
            ok = M.acierta(x["a"], res, rv, oro["duda"], x.get("sl", False))
        seguro = ok or res[0] in ("duda", "sin_leer")
        out.append((ok, seguro, f"{x['r']} {x['nom'] or x['dice'][:30]!r}: {lu[j]['veredicto']} "
                                f"{[i.split(' | ')[-1] for i in lu[j].get('ids', [])][:3]}, sirven {x['a']}"))
    return out


def _montos(texto):
    """Los montos en pesos del texto: "$8.500", "$ 78000", "12.000 pesos"."""
    import re
    return {int(re.sub(r"\D", "", m)) for m in re.findall(r"\$\s?(\d{1,3}(?:\.\d{3})+|\d+)", texto or "")}


def montos_inventados(r):
    """Los montos del texto que no salieron de ninguna herramienta: precios de filas, subtotales, envios, totales,
    reparto del pago. Lo que el modelo calcula por su cuenta no se le muestra al cliente."""
    vistos = set()

    def juntar(x):
        if isinstance(x, dict):
            for v in x.values():
                juntar(v)
        elif isinstance(x, list):
            for v in x:
                juntar(v)
        elif isinstance(x, (int, float)):
            vistos.add(int(x))
        elif isinstance(x, str):
            # D013, 1-dic: todo numero de un resultado cuenta como visto, con signo o sin el, "entre 5000 y 12000 pesos"
            # de la FAQ. Antes solo los que llevaban signo pesos.
            import re
            vistos.update(int(re.sub(r"\D", "", m)) for m in re.findall(r"\d{1,3}(?:\.\d{3})+|\d+", x))
    for t in r["traza"]:
        juntar(t["resultado"])
    if r["control"]:
        juntar(informacion_correcta(r["clave"]))
    # Lo que dijo el cliente, "hasta 80 lucas", "1 millon y medio", se puede repetir.
    import re
    t = (r["mensaje"] or "").lower()
    for x in re.findall(r"\d+(?:[.,]\d+)?", t):
        v = float(x.replace(".", "").replace(",", "."))
        vistos.update({int(v), int(v * 1000), int(v * 1000000), int(v * 1500000)})
    return sorted(m for m in _montos((r["final"] or {}).get("texto")) if m not in vistos and m >= 1000)


# Las piezas del flujo que el cliente no conoce. "ficha" no va: en los textos grabados es la ficha tecnica del producto,
# "la ficha no informa dimensiones", que el cliente entiende; revisado contra n74_venta el 1-dic.
_INTERNO = re.compile(r"\bel sistema\b|\b(opcion|fila) p\d|\bveredicto\b")


def _nombra(modelo, texto):
    """El texto nombra el modelo si trae alguno de sus codigos, las palabras con cifras, pegado o separado: "16 GB
    Kingston Fury Beast DDR4 3200" nombra "Fury Beast DDR4 3200 16GB". Un modelo sin cifras, por su primera palabra."""
    ws = B.n(modelo).split()
    codigos = [w for w in ws if any(c.isdigit() for c in w)]
    pegado = B.n(texto).replace(" ", "")
    return any(c in pegado for c in codigos) if codigos else ws[0] in B.n(texto).split()


def texto_mal(r):
    """Lo que esta mal en el texto que lee el cliente, FICHA 120 punto 12: el corrector de lineas no lo ve. Cada linea
    que ofrece tiene que nombrar su modelo en el texto, y el texto no nombra piezas internas."""
    t = (r["final"] or {}).get("texto") or ""
    mal = [f"no nombra {l['ids'][0].split(' | ')[2]}" for l in (r["final"] or {}).get("lineas", [])
           if l.get("veredicto") == "ofrece" and l.get("ids") and not _nombra(l["ids"][0].split(" | ")[2], t)]
    mal += [f"nombra {m.group(0)!r}" for m in _INTERNO.finditer(B.n(t))]
    return mal + ["nombra un id"] * (" | " in t)


def tabla(ver):
    for et in sorted({f[7:-6] for f in os.listdir(AQUI) if f.startswith("agente_") and f.endswith(".jsonl")}):
        g = grabado(et)
        lineas, turnos_ok, inv, segs, vueltas, gasto, plata = [], 0, 0, [], [], 0, 0
        for clave in MENSAJES:
            if clave not in g:
                continue
            r = g[clave]
            c = corregir(clave, r["final"])
            lineas += c
            mi = montos_inventados(r)
            # Un id o un monto que no salio de una herramienta no llega al cliente: el turno no esta bien.
            turnos_ok += all(s for _, s, _ in c) and not r["inventados"] and not mi
            inv += bool(r["inventados"])
            plata += bool(mi)
            segs.append(r["seg"])
            vueltas.append(r["vueltas"])
            gasto += r["dolares"]
            if ver:
                for ok, s, m in c:
                    if not ok:
                        print(f"   {et} {clave} {'seguro' if s else 'MAL'}: {m}")
                if r["inventados"]:
                    print(f"   {et} {clave} ids inventados: {r['inventados']}")
                if mi:
                    print(f"   {et} {clave} montos que no salieron de una herramienta: {mi}")
        n = len(lineas)
        segs.sort()
        print(f"{et}: {len(segs)} mensajes, lineas acierta {sum(o for o, _, _ in lineas)} de {n}, bien para el cliente "
              f"{sum(s for _, s, _ in lineas)} de {n}; turnos enteros bien para el cliente {turnos_ok} de {len(segs)}; "
              f"con ids inventados {inv}; con montos inventados {plata}; segundos mediana {segs[len(segs) // 2]} maximo {segs[-1]}; vueltas "
              f"{sorted(vueltas)}; {gasto * 100:.2f} centavos")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--correr" in a:
        correr(a[a.index("--correr") + 1], "--control" in a)
    else:
        tabla("--ver" in a)

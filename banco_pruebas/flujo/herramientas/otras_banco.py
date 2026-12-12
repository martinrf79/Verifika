"""Lo del banco de otras: se agrega al modulo de app al importarlo desde el banco. Ver banco_pruebas/enlace_app.py."""

def _raiz(w):
    """La palabra sin plural ni genero, para que "usada" encuentre la clave "usados" y "cuota" la clave "cuotas": la
    comparacion de palabras clave no depende de como se flexiona la palabra. 2-dic, FICHA 122 F7."""
    if len(w) > 4 and w.endswith("es") and w[-3] not in "aeiou":
        w = w[:-2]
    elif len(w) > 3 and w.endswith("s"):
        w = w[:-1]
    if len(w) > 3 and w[-1] in "aoe":
        w = w[:-1]
    return w


def faq(texto, cuantos=3):
    q = B._vector(texto)
    pos = B.V.indice(B.TIENDA)[0]
    mejor = {}
    for t, d in _TD:
        if d in pos:
            mejor[t] = max(mejor.get(t, -1.0), B._coseno(q, d))
    palabras = {_raiz(w) for w in B._tokens(texto)}
    for t, f in _POR_TEMA.items():
        claves = {_raiz(w) for k in str(f.get("keywords") or "").strip("[]").replace("'", "").split(",")
                  for w in B._tokens(k)}
        if palabras & claves:
            mejor[t] = mejor.get(t, -1.0) + 0.05 * len(palabras & claves)
    temas = sorted(mejor, key=lambda t: -mejor[t])[:cuantos]
    return {"temas": [{"tema": t, "respuesta": _POR_TEMA[t]["respuesta"]} for t in temas]}


def _pesos(x):
    return "$" + f"{int(x):,}".replace(",", ".")


def redactar(c, tope=None):
    """El presupuesto en palabras, con los montos de `cuentas`: el paso 4 de la FICHA 119, la redaccion por codigo. La
    venta no escribe sumas ni costos de envio; los pone esto, debajo de su texto. tope: el del pedido entero, si lo dijo."""
    if not c or not c.get("renglones"):
        return ""
    lin = ["Presupuesto:"]
    destinos = list(c["subtotal_por_destino"])
    for d in destinos:
        if len(destinos) > 1:
            lin.append(f"A {d}:" if d else "Sin destino:")
        for r in [r for r in c["renglones"] if r["destino"] == d]:
            k = tuple(r["id"].split(" | "))
            lin.append(f"- {r['cantidad']} x {k[1]} {k[2]}: {_pesos(r['subtotal'])}")
        env = c["envio_por_destino"].get(d)
        if isinstance(env, int):
            lin.append(f"- Envio{' a ' + d if d else ''}: {'gratis' if env == 0 else _pesos(env)}")
        elif isinstance(env, str) and env.startswith("entre"):
            a, b = [int(x) for x in env.split(",")[0].replace("entre", "").split(" y ")]
            lin.append(f"- Envio a {d}: entre {_pesos(a)} y {_pesos(b)} segun la localidad")
        elif d and env:
            lin.append(f"- Envio a {d}: para cotizarlo necesito la provincia o el codigo postal")
    abierto = any(isinstance(v, str) for d, v in c["envio_por_destino"].items() if d)
    lin.append(f"Total{' de productos' if abierto else ''}: {_pesos(c['total_productos'] if abierto else c['total_con_envios_fijos'])}"
               + (" mas el envio" if abierto else ""))
    for p in c.get("pago") or []:
        lin.append(f"- {p['medio'].capitalize()} {p['porcentaje']:g}%{' de los productos' if abierto else ''}: "
                   f"{_pesos(p['monto'])}" + (f", ya con {_pesos(p['descuento'])} de descuento" if p.get("descuento")
                                              else ""))
    if any(p.get("descuento") for p in c.get("pago") or []):
        lin.append(f"Total a pagar{' de los productos' if abierto else ''}: {_pesos(c['total_a_pagar'])}")
    if tope:
        total = c["total_productos"]
        lin.append(f"Queda dentro de tu tope de {_pesos(tope)}." if total <= tope else
                   f"Se pasa de tu tope de {_pesos(tope)} por {_pesos(total - tope)}.")
    return "\n".join(lin)


def _cli():
    print(json.dumps(faq("hacen factura a?"), ensure_ascii=False)[:400])
    print(json.dumps(faq("si compro dos me hacen precio?"), ensure_ascii=False)[:300])
    print(json.dumps(cuentas([{"id": "mouse | Genius | DX-110", "cantidad": 1, "destino": "Rosario"},
                              {"id": "teclado | Genius | KB-110X", "cantidad": 1, "destino": "Lanus"}],
                             [{"medio": "transferencia", "porcentaje": 50}, {"medio": "mercado pago", "porcentaje": 50}]),
                     ensure_ascii=False))

"""LAS OTRAS DOS HERRAMIENTAS: LA FAQ Y LAS CUENTAS (30-nov-2026). Las usa `agente.py` junto con `buscador.py`.

faq(texto): los tres temas de la FAQ de la tienda mas parecidos al texto, con su respuesta tal cual esta en la FAQ. Junta
palabras clave y embeddings de los alias de cada tema, los mismos documentos del indice que usa el bot vivo, `nuevo/tema`.

cuentas(renglones, pago): el subtotal de cada destino con los precios de la fuente, el envio de cada destino segun la zona
que da el codigo del bot, `app/core/envio.clasificar_zona`, y la tarifa de la FAQ de costo de envio, y el total con el
reparto del pago. El modelo pasa ids y cantidades; los montos los pone el codigo.
"""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import buscador as B  # noqa: E402
from app.core.flujo.nuevo import tema as NT  # noqa: E402

_FAQ, _TALIAS = NT.fuente(B.TIENDA)
_TD = NT.docs(_FAQ, _TALIAS)
_POR_TEMA = {f["tema"]: f for f in _FAQ}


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


def _valores(tema):
    vs = _POR_TEMA.get(tema, {}).get("valores") or []
    vs = vs if isinstance(vs, list) else json.loads(str(vs).replace("'", '"'))
    return {v["concepto"]: v for v in vs}


def _envio_faq():
    return _valores("costo_envio")


def cuentas(renglones, pago=None):
    """renglones: [{"id", "cantidad", "destino"}]; pago: [{"medio", "porcentaje"}]."""
    from app.core.envio import clasificar_zona
    env = _envio_faq()
    gratis = env["envio_gratis"]["umbral_ars"]
    por_destino, detalle, errores = {}, [], []
    for r in renglones:
        k = tuple(r["id"].split(" | "))
        if k not in B.F.VISTA:
            errores.append(f"no existe el producto {r['id']}")
            continue
        if B.FUENTE[k]["stock"] <= 0:
            errores.append(f"el producto {r['id']} esta agotado: no se cotiza")
            continue
        sub = B.F.VISTA[k]["precio"] * int(r.get("cantidad") or 1)
        d = (r.get("destino") or "").strip()
        por_destino[d] = por_destino.get(d, 0) + sub
        detalle.append({"id": r["id"], "cantidad": int(r.get("cantidad") or 1), "subtotal": sub, "destino": d})
    envios = {}
    for d, sub in por_destino.items():
        if not d:
            envios[d] = "sin destino: no se cotiza envio"
            continue
        zona = clasificar_zona(d)
        if zona is None:
            envios[d] = "no se reconoce el lugar: pedir provincia o codigo postal"
        elif sub > gratis:
            envios[d] = 0
        elif zona in ("caba", "gba"):
            envios[d] = env["envio_caba_gba"]["monto"]
        else:
            i = env["envio_interior"]
            envios[d] = f"entre {i['monto_min']} y {i['monto_max']}, segun localidad"
    productos = sum(por_destino.values())
    fijos = sum(v for v in envios.values() if isinstance(v, int))
    out = {"renglones": detalle, "subtotal_por_destino": por_destino, "envio_por_destino": envios,
           "total_productos": productos, "total_con_envios_fijos": productos + fijos, "errores": errores}
    if pago:
        # El reparto y el descuento por transferencia los hace la funcion del bot vivo, `app/core/pago_split`, con el
        # porcentaje y la condicion de la FAQ: antes esto repartia sin descuento y cotizaba mas caro que lo que la tienda
        # promete. 2-dic, FICHA 122 seccion 7.7.
        from app.core.pago_split import calcular_split
        vd = _valores("descuento_transferencia")
        dv = next((v for v in vd.values() if (v.get("unidad") or "").lower() == "porcentaje"), {})
        s = calcular_split(productos + fijos, pago, int(dv.get("monto") or 0), str(dv.get("condicion") or ""))
        if not s["ok"]:
            out["errores"].append(f"el pago no se puede repartir: {s['motivo']}")
        else:
            out["pago"] = [{"medio": p["medio"], "porcentaje": p["porcentaje"], "monto": p["monto_final_ars"],
                            "descuento": p["descuento_ars"]} for p in s["partes"]]
            out["total_a_pagar"] = s["total_final_ars"]
    return out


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


if __name__ == "__main__":
    print(json.dumps(faq("hacen factura a?"), ensure_ascii=False)[:400])
    print(json.dumps(faq("si compro dos me hacen precio?"), ensure_ascii=False)[:300])
    print(json.dumps(cuentas([{"id": "mouse | Genius | DX-110", "cantidad": 1, "destino": "Rosario"},
                              {"id": "teclado | Genius | KB-110X", "cantidad": 1, "destino": "Lanus"}],
                             [{"medio": "transferencia", "porcentaje": 50}, {"medio": "mercado pago", "porcentaje": 50}]),
                     ensure_ascii=False))

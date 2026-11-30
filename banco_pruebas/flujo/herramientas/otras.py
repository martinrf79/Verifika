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


def faq(texto, cuantos=3):
    q = B._vector(texto)
    pos = B.V.indice(B.TIENDA)[0]
    mejor = {}
    for t, d in _TD:
        if d in pos:
            mejor[t] = max(mejor.get(t, -1.0), B._coseno(q, d))
    palabras = set(B._tokens(texto))
    for t, f in _POR_TEMA.items():
        claves = {w for k in str(f.get("keywords") or "").strip("[]").replace("'", "").split(",") for w in B._tokens(k)}
        if palabras & claves:
            mejor[t] = mejor.get(t, -1.0) + 0.05 * len(palabras & claves)
    temas = sorted(mejor, key=lambda t: -mejor[t])[:cuantos]
    return {"temas": [{"tema": t, "respuesta": _POR_TEMA[t]["respuesta"]} for t in temas]}


def _envio_faq():
    vs = _POR_TEMA["costo_envio"]["valores"]
    vs = vs if isinstance(vs, list) else json.loads(str(vs).replace("'", '"'))
    return {v["concepto"]: v for v in vs}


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
        if sum(int(p.get("porcentaje") or 0) for p in pago) != 100:
            out["errores"].append("los porcentajes del pago no suman 100")
        else:
            out["pago"] = [{"medio": p["medio"], "porcentaje": p["porcentaje"],
                            "monto": round((productos + fijos) * int(p["porcentaje"]) / 100)} for p in pago]
    return out


if __name__ == "__main__":
    print(json.dumps(faq("hacen factura a?"), ensure_ascii=False)[:400])
    print(json.dumps(faq("si compro dos me hacen precio?"), ensure_ascii=False)[:300])
    print(json.dumps(cuentas([{"id": "mouse | Genius | DX-110", "cantidad": 1, "destino": "Rosario"},
                              {"id": "teclado | Genius | KB-110X", "cantidad": 1, "destino": "Lanus"}],
                             [{"medio": "transferencia", "porcentaje": 50}, {"medio": "mercado pago", "porcentaje": 50}]),
                     ensure_ascii=False))

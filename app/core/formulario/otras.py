"""LAS OTRAS DOS HERRAMIENTAS: LA FAQ Y LAS CUENTAS (30-nov-2026). Las usa `agente.py` junto con `buscador.py`.

faq(texto): los tres temas de la FAQ de la tienda mas parecidos al texto, con su respuesta tal cual esta en la FAQ. Junta
palabras clave y embeddings de los alias de cada tema, los mismos documentos del indice que usa el bot vivo, `nuevo/tema`.

cuentas(renglones, pago): el subtotal de cada destino con los precios de la fuente, el envio de cada destino segun la zona
que da el codigo del bot, `app/core/envio.clasificar_zona`, y la tarifa de la FAQ de costo de envio, y el total con el
reparto del pago. El modelo pasa ids y cantidades; los montos los pone el codigo.
"""
import json

from app.core.flujo.nuevo import tema as NT

from . import buscador as B

_FAQ, _TALIAS = NT.fuente(B.TIENDA)
_TD = NT.docs(_FAQ, _TALIAS)
_POR_TEMA = {f["tema"]: f for f in _FAQ}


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


def envio(destino, subtotal):
    """El envio a un lugar, como lo cobra el bot vivo: gratis sobre el umbral, la tarifa fija de CABA y GBA, y en el
    interior la tarifa exacta de la provincia, con la misma tabla que el cotizador, `fuente._tabla_interior`: la de la
    tienda en Firestore pisa a `ENVIO_INTERIOR_POR_PROVINCIA` de config. El rango, solo si no se sabe. Venia de
    `respuesta.py`, archivado el 14-dic en `archivo/formulario_viejo_14dic/`."""
    from app.core.envio import clasificar_provincia, clasificar_zona
    from app.core.fuente import _tabla_interior
    from app.core.formulario.ficha_base import _pesos
    env = _envio_faq()
    zona = clasificar_zona(destino)
    if zona is None:
        return "no reconozco el lugar: decime la provincia o el código postal"
    if subtotal > env["envio_gratis"]["umbral_ars"]:
        return 0
    if zona in ("caba", "gba"):
        return int(env["envio_caba_gba"]["monto"])
    prov = clasificar_provincia(destino)
    monto = _tabla_interior(B.TIENDA).get(prov) if prov else None
    if monto:
        return int(monto)
    i = env["envio_interior"]
    return f"entre {_pesos(i['monto_min'])} y {_pesos(i['monto_max'])}, según la localidad"


def faq_texto(f):
    """La respuesta curada con sus valores puestos, como la usa el bot vivo; si no se puede, la respuesta seca."""
    from app.core.curadas import estampar_valores
    cur = f.get("respuesta_curada")
    if cur and "{{" in cur:
        cur = estampar_valores(cur, f)
    return cur or f["respuesta"]

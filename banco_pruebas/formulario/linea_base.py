"""LA LINEA DE BASE, sin gastar: lo que ya grabo la Luna con herramientas en W1 a W3 y T1 a T3, pasado al formulario.

Toma de cada respuesta grabada lo estructurado que le entrega Luna al codigo, no su texto: las lineas de responder con
rubro, cantidad y veredicto; los renglones de hacer_cuentas con destino; los filtros y el orden de buscar_catalogo; los
temas de consultar_faq; el tope y el pago. Lo que Luna solo dijo en su texto no cuenta: el codigo no lo puede usar.

    python3 banco_pruebas/formulario/linea_base.py          # escribe grabado/L1, L2 y L3
    python3 banco_pruebas/formulario/vara.py L1 L2 L3
"""
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
HERR = os.path.join(AQUI, "..", "flujo", "herramientas")


def _rubro_de(id_):
    return id_.split(" | ")[0].strip()


def formulario(d):
    fin = d.get("final") or {}
    traza = d.get("traza") or []
    busq = [t["args"] for t in traza if t["herramienta"] == "buscar_catalogo"]
    cuentas = [t["args"] for t in traza if t["herramienta"] == "hacer_cuentas"]
    faq = [t["args"] for t in traza if t["herramienta"] == "consultar_faq"]
    conds, ordenes = {}, {}
    for b in busq:
        r = b.get("rubro") or "cualquiera"
        for f in b.get("filtros") or []:
            conds.setdefault(r, []).append({**f, "dicho": ""})
        o = b.get("orden") or {}
        if o.get("campo"):
            ordenes.setdefault(r, []).append(o)
    lineas, dudas = [], []
    pedido_de = {}
    for x in fin.get("lineas") or []:
        pedido_de.setdefault(x.get("rubro"), []).append(x.get("pedido") or "")
        if x.get("veredicto") == "pregunta":
            dudas.append(x.get("pedido") or "pregunta")
    renglones = cuentas[-1].get("renglones") if cuentas else []
    cubiertos = set()
    for r in renglones or []:
        rub = _rubro_de(r.get("id") or "")
        cubiertos.add(rub)
        lineas.append({"rubro": rub, "cantidad": r.get("cantidad"), "destino": r.get("destino"), "nombrado": r.get("id"),
                       "que": " ".join(pedido_de.get(rub, []))})
    for x in fin.get("lineas") or []:
        if x.get("rubro") in cubiertos:
            continue
        lineas.append({"rubro": x.get("rubro"), "cantidad": x.get("cantidad"), "destino": None,
                       "nombrado": " ".join(x.get("ids") or []), "que": x.get("pedido") or ""})
    if any(not (x.get("rubro") or "") for x in busq):  # Luna busco en toda la tienda y lo anoto como fuera
        for ln in lineas:
            generico = any(p in (ln.get("que") or "").lower() for p in ("articulo", "artículo", "producto"))
            if ln["rubro"] == "fuera" and (ln.get("nombrado") or generico):
                ln["rubro"] = "cualquiera"
    vistos = set()
    for ln in lineas:
        r = ln["rubro"]
        texto = ln.get("que") or ""
        # lo que no es columna: Luna no tiene casilla; cuenta si su linea lo nombra
        ln["condiciones"] = list(conds.get(r, [])) + [{"campo": "otra", "dicho": texto}]
        ln["orden"] = (ordenes.get(r) or [{}])[0] if r not in vistos else {}
        if r in vistos and len(ordenes.get(r) or []) > 1:
            ln["orden"] = ordenes[r][1]
        vistos.add(r)
    # dos ordenes del mismo rubro en una sola linea: se suma una linea para el segundo
    for r, os_ in ordenes.items():
        usados = [ln for ln in lineas if ln["rubro"] == r]
        if len(os_) > 1 and len(usados) == 1:
            lineas.append({**usados[0], "orden": os_[1], "cantidad": 0})
    # lo que Luna busco en toda la tienda con un orden queda como linea de toda la tienda, sin unidades
    if not any(ln["rubro"] == "cualquiera" for ln in lineas):
        for o in ordenes.get("cualquiera", []):
            lineas.append({"rubro": "cualquiera", "cantidad": 0, "destino": None, "nombrado": "", "que": "",
                           "condiciones": list(conds.get("cualquiera", [])), "orden": o})
    lista = fin.get("lista") or []
    tienda = [{"tema": t, "puntual": " ".join(x.get("que") or "" for x in lista if x.get("tipo") == "pregunta")}
              for a in faq for t in (a.get("temas") or [])]
    ult = cuentas[-1] if cuentas else {}
    return {"lineas": lineas, "tienda": tienda, "tope": ult.get("tope"), "pago": ult.get("pago") or [], "dudas": dudas}


def main():
    os.makedirs(os.path.join(AQUI, "grabado"), exist_ok=True)
    for i in (1, 2, 3):
        with open(os.path.join(AQUI, "grabado", f"L{i}.jsonl"), "w", encoding="utf-8") as out:
            for f in (f"calibrar_W{i}.jsonl", f"calibrar_T{i}.jsonl"):
                for linea in open(os.path.join(HERR, f), encoding="utf-8"):
                    d = json.loads(linea)
                    out.write(json.dumps({"clave": d["clave"], "modelo": "luna con herramientas, grabado",
                                          "formulario": formulario(d)}, ensure_ascii=False) + "\n")
        print(f"grabado/L{i}.jsonl")


if __name__ == "__main__":
    main()

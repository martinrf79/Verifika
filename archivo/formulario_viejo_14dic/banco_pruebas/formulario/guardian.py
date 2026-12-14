"""EL GUARDIAN DEL REDACTOR, 9-dic-2026: controles automaticos de la respuesta escrita, sobre todo lo grabado.

Las lecturas grabadas de Luna hacen de clon del modelo: cada formulario grabado de todas las corridas pasa por el codigo
de hoy, sin modelo, y cada respuesta se controla por clase. Una clase es una forma de escribir mal que no depende del
mensaje: si un arreglo la cubre, cubre todos los mensajes. Nada se mira a ojo hasta que un control lo marca.

Las clases:
- hueco: queda algo sin llenar, None, nan, llaves, un campo con guion bajo.
- monto: un precio en pesos que no sale de la fuente ni de la cuenta del codigo.
- perdido: una linea del formulario que no aparece en la respuesta, ni dicha ni preguntada.
- repetido: la misma frase dos veces en la misma respuesta.
- concordancia: articulo que no concuerda con el rubro, "el memoria ram".
- forma: doble punto, renglon que empieza en minuscula, espacio antes de coma.
- largo: mas de 1.500 caracteres, que en WhatsApp es mas de tres pantallas.
- contradiccion: dice que no lo vende y en la misma respuesta lo ofrece.
- no_lo_dice: cada frase que se contesta con "la ficha no lo dice"; no es error por si, es donde mirar.

    python3 banco_pruebas/formulario/guardian.py               # cuantos por clase, sobre todo lo grabado
    python3 banco_pruebas/formulario/guardian.py --ver monto   # los casos de una clase, con su texto
"""
import contextlib
import glob
import io
import json
import logging
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
logging.disable(logging.CRITICAL)
with contextlib.redirect_stdout(io.StringIO()):
    import respuesta as R  # noqa: E402
    import buscador as B  # noqa: E402

CLASES = ("hueco", "monto", "perdido", "repetido", "concordancia", "forma", "largo", "contradiccion", "no_lo_dice")
LARGO = 1500
_FEMENINOS = R.FEMENINOS


def casos():
    """(corrida, clave, formulario, estado previo) de cada formulario grabado; las charlas, con el estado de su turno."""
    for f in sorted(glob.glob(os.path.join(AQUI, "grabado", "*.jsonl"))):
        corrida = os.path.basename(f)[:-6]
        for i, x in enumerate(open(f, encoding="utf-8")):
            d = json.loads(x)
            form = d.get("formulario")
            if not form or not (form.get("lineas") or form.get("tienda") or form.get("pago")):
                continue
            clave = d.get("clave") or f"{d.get('charla')}#{d.get('turno')}"
            yield corrida, clave, form


_FAQ = open(os.path.join(R.REPO, "data", "clientes", B.TIENDA, "faq.json"), encoding="utf-8").read()
# los montos de la FAQ, como estan escritos ahi: "$3.000", "3000 pesos", "250000"
_DE_LA_FAQ = {int(m.replace(".", "")) for m in re.findall(r"\d{1,3}(?:\.\d{3})+|\d{4,}", _FAQ)}


def _pesos(texto):
    return [int(m.replace(".", "")) for m in re.findall(r"\$(\d{1,3}(?:\.\d{3})*|\d+)", texto)]


def _montos_validos(res, form):
    """Todo monto que la respuesta puede decir: precios de la fuente de lo que nombra, con y sin el descuento por
    transferencia, y cada numero de las cuentas del codigo."""
    ok = set(_DE_LA_FAQ)
    texto = res["texto"]
    for k in B.CLAVES:
        if f"{k[1]} {k[2]}" in texto:
            p = B.FUENTE[k]["precio"]
            ok |= {int(p), int(round(p * 0.9))}

    def junta(x):
        if isinstance(x, dict):
            for v in x.values():
                junta(v)
        elif isinstance(x, list):
            for v in x:
                junta(v)
        elif isinstance(x, (int, float)) and not isinstance(x, bool):
            ok.add(int(round(x)))
    for b in res["bloques"]:
        junta(b.get("cuentas"))
    total = next((b["cuentas"].get("total_productos") for b in res["bloques"] if b.get("cuentas")), None)
    if total:
        ok.add(int(round(total * 0.9)))
    junta(res["estado"].get("tope"))
    for x in form.get("lineas") or []:  # lo que dijo el cliente, "hasta 114 mil", se repite tal cual
        for c in x.get("condiciones") or []:
            junta([c.get("min"), c.get("max")])
            try:
                ok.add(int(float(str(c.get("valor")).replace(".", ""))))
            except ValueError:
                pass
    for k in B.CLAVES:  # el catalogo de un rubro se dice "de $X a $Y": el mas barato y el mas caro
        if B.n(k[0]) in B.n(texto):
            ok.add(int(B.FUENTE[k]["precio"]))
    return ok


def controlar(form, res):
    """{clase: [detalle]} de una respuesta."""
    t = res["texto"]
    out = {c: [] for c in CLASES}
    for patron in (r"\bNone\b", r"\bnan\b", r"\{|\}", r"\b[a-z]+_[a-z_]+\b"):
        out["hueco"] += re.findall(patron, t)
    validos = _montos_validos(res, form)
    out["monto"] = [m for m in _pesos(t) if m not in validos]
    tn = B.n(t)
    for x in form.get("lineas") or []:
        if x.get("accion") in ("quitar",) or x.get("rubro") in ("cualquiera", None):
            continue
        palabras = [B.n(p) for p in (x.get("nombrado"), x.get("que"), x.get("rubro")) if p and x.get("rubro") != "fuera"
                    or (p and x.get("rubro") == "fuera" and p != "fuera")]
        if not any(w and (w in tn or all(y in tn.split() for y in w.split() if len(y) > 3)) for w in palabras):
            out["perdido"].append(x.get("nombrado") or x.get("que") or x.get("rubro"))
    frases = [s.strip() for s in re.split(r"(?<=[.?!])\s+", t) if len(s.strip()) > 25]
    vistas = set()
    for s in frases:
        if s in vistas:
            out["repetido"].append(s[:60])
        vistas.add(s)
    for rub in _FEMENINOS:
        out["concordancia"] += re.findall(rf"\b(?:el|un|del|al) {rub}\b", t, flags=re.I)
    out["concordancia"] += re.findall(r"\b(?:sirven|hay|quedan|vienen) 1 [A-Z]", t)  # "te sirven 1 Dell"
    out["forma"] += re.findall(r"\.\.|\s,|:\s*\.", t)
    out["forma"] += [r[:30] for r in t.split("\n\n") if r and r[0].islower()
                     and r.split(" ", 1)[0][1:] == r.split(" ", 1)[0][1:].lower()]  # "iPhone" va asi
    if len(t) > LARGO:
        out["largo"].append(len(t))
    for m in re.findall(r"([^.\n]+): no lo vendemos", t):
        rub = B.n(m).split()[0] if B.n(m) else ""
        if rub and any(B.n(k[0]).startswith(rub) and f"{k[1]} {k[2]}" in t for k in B.CLAVES):
            out["contradiccion"].append(m)
    # "Sobre X: la ficha no lo dice": cada frase citada, para ver cuales son datos que faltan y cuales ruido
    for m in re.findall(r"Sobre ((?:\"[^\"]+\"(?:, )?)+): la ficha no lo dice", t):
        out["no_lo_dice"] += re.findall(r"\"([^\"]+)\"", m)
    return {c: v for c, v in out.items() if v}


def correr():
    """{clase: [(corrida, clave, detalle)]} y cuantas respuestas se controlaron."""
    por, n = {c: [] for c in CLASES}, 0
    for corrida, clave, form in casos():
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                res = R.armar(form)
            except Exception as e:  # una respuesta que no se arma es la peor falla: va como hueco
                por["hueco"].append((corrida, clave, f"error {type(e).__name__}: {e}"))
                continue
        n += 1
        for c, v in controlar(form, res).items():
            por[c].append((corrida, clave, v))
    return por, n


if __name__ == "__main__":
    por, n = correr()
    if "--ver" in sys.argv:
        c = sys.argv[sys.argv.index("--ver") + 1]
        for x in por[c][:int(sys.argv[sys.argv.index("--ver") + 2]) if len(sys.argv) > sys.argv.index("--ver") + 2 else 15]:
            print(x)
    else:
        print(f"{n} respuestas controladas")
        for c in CLASES:
            claves = {(x[0], x[1]) for x in por[c]}
            print(f"  {c}: {len(claves)}")

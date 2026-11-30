"""LAS REGLAS DEL LEXICO NO SE PISAN (30-nov-2026, orden de Martin). Politica en `primeros/condicion.py`, junto al lexico.

Antes ganaba la primera regla de la lista sin que nadie lo decidiera: "bluetooth" queria decir cualquier inalambrico,
"la play 5" quedaba PS4 o PS5 y "por usb c" perdia el USB C. Estos controles cubren toda regla nueva, no solo las de hoy:

  un significado   ninguna expresion del lexico con dos salidas distintas.
  leida sola       cada expresion, leida sola, da su propio significado: ninguna otra regla la tapa.
  solapes          dos expresiones que pueden tocar el mismo texto, el final de una es el comienzo de otra, y no se
                   pueden cumplir a la vez en el catalogo, tienen la frase que las junta decidida en
                   `condicion.SOLAPES_DECIDIDOS`.
  piso             el dato 2 con la ficha perfecta, `ficha/medir.py --oro`, y los casos escritos de `condicion.py`, no
                   bajan de lo medido el 30-nov.
"""
import collections
import os
import sys

import pytest

FL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco_pruebas", "flujo")
sys.path[:0] = [os.path.join(FL, "primeros")]

PISO_ORO_LINEAS, PISO_CASOS = 57, 13


@pytest.fixture(scope="module")
def K():
    argv, sys.argv = sys.argv, ["x"]
    try:
        import condicion
    finally:
        sys.argv = argv
    return condicion


def _salidas(K):
    out = collections.defaultdict(set)
    for e, t, d in K.LEX:
        out[e].add((t, repr(d)))
    return out


def test_un_significado(K):
    out = _salidas(K)
    dos = {e: v for e, v in out.items() if len(v) > 1}
    print(f"\n  {len(out)} expresiones, {len(dos)} con dos significados")
    assert not dos


def test_leida_sola(K):
    tapadas = []
    for e, t, d in K.LEX:
        leidas = K.resolver_solapes(e)
        if not any(c[2] == t and repr(c[3]) == repr(d) for c in leidas):
            tapadas.append((e, [c[1] for c in leidas]))
    print(f"\n  {len(K.LEX)} reglas leidas solas, {len(tapadas)} tapadas por otra")
    assert not tapadas


def test_solapes_decididos(K):
    out = _salidas(K)
    sin_decidir, vistos = [], 0
    for a in out:
        wa = a.split()
        for b in out:
            wb = b.split()
            if a == b:
                continue
            for k in range(1, min(len(wa), len(wb))):
                if wa[-k:] != wb[:k]:
                    continue
                vistos += 1
                frase = " ".join(wa + wb[k:])
                ca = [(None, a, t, eval(d)) for t, d in out[a]]  # noqa: S307 — repr de tuplas propias
                cb = [(None, b, t, eval(d)) for t, d in out[b]]  # noqa: S307
                if any(not K.compatibles(x, y) for x in ca for y in cb) and frase not in K.SOLAPES_DECIDIDOS:
                    sin_decidir.append(frase)
    print(f"\n  {vistos} solapes posibles entre expresiones, {len(sin_decidir)} que se contradicen sin decidir")
    assert not sin_decidir


def test_piso(K, capsys):
    import importlib.util
    # Por su ruta: `primeros/medir.py` tiene el mismo nombre.
    spec = importlib.util.spec_from_file_location("ficha_medir", os.path.join(FL, "ficha", "medir.py"))
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    unicas = {}
    for clave, oro in M.ORO.items():
        for x in oro["lineas"]:
            if x["a"] is None or x["opc"]:
                continue
            ok = M.acierta(x["a"], M.codigo(x), M._rubro(x["r"]), oro["duda"], x.get("sl", False))
            unicas[(clave[0], repr([x["r"], x["nom"], x["dice"], x["o"], x["a"]]))] = ok
    K.casos()
    casos = capsys.readouterr().out.splitlines()[-1]
    bien_casos = int(casos.split()[0])
    print(f"\n  dato 2 con la ficha perfecta: {sum(unicas.values())} de {len(unicas)} lineas distintas; casos: {casos}")
    assert sum(unicas.values()) >= PISO_ORO_LINEAS
    assert bien_casos >= PISO_CASOS

"""LO DETERMINISTA DEL AGENTE NO SE DESARMA SIN QUE SE NOTE — 2-dic-2026, FICHA 122 seccion 7.

POR QUE. El arnes entero, `banco_pruebas/flujo/herramientas/probar_catalogo.py --fuente`, tarda minutos y pide vectores.
Aca va lo rapido que lo sostiene, sin red ni modelo:
- ninguna linea del oro pide ofrecer algo sin stock: el 2-dic el oro de D026 pedia el G24F 2, agotado, y ofrecer un
  agotado es afirmar algo falso;
- toda columna de los tres archivos de la tienda tiene tipo en la herramienta, o es interna: una columna nueva no queda
  invisible;
- lo que la herramienta ofrece tiene stock.
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "banco_pruebas", "flujo", "herramientas"))


def _p():
    argv, sys.argv = sys.argv, ["x"]
    try:
        import probar_catalogo as P
    finally:
        sys.argv = argv
    return P


def test_ninguna_linea_del_oro_pide_un_agotado():
    P = _p()
    B, M = P.CA, P.M
    con_stock, opciones, malas = set(B.CLAVES), 0, []
    for c, o in P.ORO.items():
        for i, x in enumerate(o["lineas"]):
            if x.get("opc") or x["a"] is None:
                continue
            rv = next((M._rubro(y) for y in M._set(x["r"]) if M._rubro(y)), None)
            for a in (x["a"] if isinstance(x["a"], list) else [x["a"]]):
                if isinstance(a, dict) and M.sirven(a, rv):
                    opciones += 1
                    if not M.sirven(a, rv) & con_stock:
                        malas.append((c, i, a))
    print(f"\n{opciones} opciones del oro con producto, todas con alguno con stock")
    assert opciones > 100 and not malas, malas


def test_toda_columna_de_la_fuente_tiene_tipo_y_lo_ofrecido_tiene_stock():
    P = _p()
    B = P.CA
    O = P.Oraculo()
    tipadas = set(B.LISTAS + B.SI_NO + B.TEXTOS + B.NUMEROS) | set(B._NUM_DE) | B.INTERNAS | {
        "marca", "modelo", "categoria", "garantia_meses"}
    cols = set(next(iter(O.prod.values()))[0]) | set(next(iter(O.compat.values()))) | set(next(iter(O.specs.values())))
    print(f"\n{len(cols)} columnas, {len(B.CLAVES)} modelos ofrecibles")
    assert cols <= tipadas, sorted(cols - tipadas)
    assert B.CLAVES and all(k in O.con_stock for k in B.CLAVES)
    assert all(not set(B.FUENTE[k]["color"]) - {v["color"] for v in O.prod[k] if int(v["stock"]) > 0}
               for k in B.CLAVES)

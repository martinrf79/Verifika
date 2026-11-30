"""LO NO LEIDO NO SE OFRECE COMO SI CUMPLIERA (30-nov-2026). FICHA 117, clase D0 del registro de la FICHA 116.

Con la ficha perfecta, en la forma del contrato de la 117, `ficha/oro.PARTES`, el dato 2 nunca ofrece un producto que no
sirve: lo que ninguna regla lee, o que la tienda no trae como campo en el rubro, da sin leer, y se repregunta o se dice
que no se puede confirmar. Tampoco repregunta lo que sin esa regla se contestaba bien.
"""
import collections
import importlib.util
import os

import pytest

FL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco_pruebas", "flujo")


@pytest.fixture(scope="module")
def M():
    # Por su ruta: `primeros/medir.py` tiene el mismo nombre.
    spec = importlib.util.spec_from_file_location("ficha_medir_d0", os.path.join(FL, "ficha", "medir.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_toda_linea_con_su_contrato(M):
    sin = [(c, x["dice"]) for c, o in M.ORO.items() for x in o["lineas"]
           if x["a"] is not None and M._rubro(x["r"]) is not None and "conds" not in x]
    assert not sin


def test_nada_sin_leer_se_ofrece(M):
    us = M.lineas_oro()
    cs = collections.Counter(c for _, _, c, _ in us.values())
    print(f"\n  {len(us)} lineas distintas: " + ", ".join(f"{c} {n}" for c, n in cs.items()))
    malas = [(k, x["dice"], res) for k, x, c, res in us.values() if c in ("ofrece lo que no sirve", "sin leer de mas")]
    assert not malas


def test_el_modelo_que_calza_a_medias_no_se_cambia_por_otro(M):
    """D4: "Kumara Pro" sin la marca no se ofrece como otro teclado inalambrico; "Kumara" solo es el K552."""
    base = dict(r="rubro:teclado", conc=["atributo:inalambrico"], conds=[], o="")
    assert M.codigo(dict(base, nom="Kumara Pro teclado", nombrado="Kumara Pro"))[0] == "no_hay"
    tipo, k = M.codigo(dict(base, conc=[], nom="Kumara", nombrado="Kumara"))
    assert tipo == "ofrece" and "Kumara" in k[2]


def test_el_numero_con_su_modo(M):
    """D1: "no el de 24" saca el de 24 en lugar de exigirlo."""
    x = dict(r="rubro:monitor", nom="LG 27 de 165hz", nombrado="LG 27 de 165hz", conc=[],
             conds=["27 pulgadas", "165 hz", "no el de 24"], o="")
    tipo, k = M.codigo(x)
    assert tipo == "ofrece" and M.F.VISTA[k]["pulgadas"] != 24


def test_el_mouse_que_no_hace_ruido(M):
    """D004: silencioso existe en la lista, pero su campo es del teclado; el mouse no lo trae."""
    x = next(x for x in M.ORO["D004|0"]["lineas"] if x["r"] == "rubro:mouse")
    tipo, falta = M.codigo(x)
    assert tipo == "sin_leer" and "silencioso" in falta and "chiquito" in falta

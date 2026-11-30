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


def test_nada_cumple_ofrece_lo_cercano_con_lo_que_no_cumple(M):
    """D001: "16 de ram" y "2 de 8" no los cumple ningun modulo a la vez: no hay, con lo mas cercano y lo que no cumple."""
    x = next(x for x in M.ORO["D001|0"]["lineas"] if x["r"] == "rubro:memoria_ram")
    tipo, (k, falta) = M.codigo(x)
    assert tipo == "cercano" and falta and M.acierta(x["a"], (tipo, (k, falta)), "memoria ram")


def _linea(i, r, conds=(), o=""):
    return dict(id=i, r=r, nom="", nombrado="", conc=[], conds=list(conds), o=o)


def test_dos_lecturas_cuando_el_catalogo_las_separa(M):
    """K17: "y teclados?" despues de "un mouse que no sea Genius ni Logitech". No se decide si la condicion pasa al
    teclado: con y sin ella el catalogo da teclados distintos, y se muestran los dos."""
    antes = dict(lineas=[_linea("p1", "rubro:mouse", ["que no sea Genius ni Logitech"])])
    tecl = _linea("p2", "rubro:teclado")
    r = M.con_lecturas(tecl, None, antes)
    assert r[0] == "dos" and any(x[0] == "ofrece" and x[1][1] not in ("Genius", "Logitech") for x in r[1])
    # Lo dicho en el mismo mensaje no se hereda, y lo que el rubro nuevo no trae como campo no es una lectura suya.
    assert M.con_lecturas(tecl, None, None)[0] == "ofrece"
    mic = dict(lineas=[dict(_linea("p1", "rubro:auriculares"), conc=["atributo:con_microfono"])])
    assert M.con_lecturas(_linea("p2", "rubro:cargador"), None, mic)[0] != "dos"


def test_el_orden_del_mensaje_que_la_ficha_no_anoto(M):
    lu = dict(lineas=[_linea("p1", "rubro:mouse"), _linea("p2", "rubro:teclado")])
    con = M.orden_del_mensaje("cual es el mas barato de esos teclados?", lu, {"p2"})
    assert "orden_msg" in con["lineas"][1] and "orden_msg" not in con["lineas"][0]
    assert "orden_msg" not in M.orden_del_mensaje("el mas barato y el mas caro", lu, {"p2"})["lineas"][1]


def test_el_validador_de_la_cuenta(M):
    """I1: la ficha que no cierra contra el mensaje se marca; la que cierra, y lo que el cliente ya tiene, no."""
    def lu(*ls, duda=False):
        return dict(lineas=[dict(id=f"p{j}", r="rubro:" + r, n=n, d=d, e="pedido") for j, (r, n, d) in enumerate(ls)],
                    duda=duda)
    msg = "tres mouse, dos teclados y un par de auriculares. dos mouse y un teclado a Rosario, el resto a Neuquen"
    bien = lu(("mouse", 2, "Rosario"), ("teclado", 1, "Rosario"), ("mouse", 1, "Neuquen"), ("teclado", 1, "Neuquen"),
              ("auriculares", 2, "Neuquen"))
    assert M.validar(msg, bien) == []
    falta = lu(("mouse", 2, "Rosario"), ("teclado", 1, "Rosario"), ("mouse", 1, "Neuquen"), ("teclado", 1, "Neuquen"),
               ("auriculares", 1, "Neuquen"))
    assert any("auriculares" in e for e in M.validar(msg, falta))
    sin = lu(("mouse", 2, "Rosario"), ("teclado", 1, "Rosario"), ("mouse", 1, ""), ("teclado", 1, "Neuquen"),
             ("auriculares", 2, "Neuquen"))
    assert any("sin destino" in e for e in M.validar(msg, sin))
    assert M.validar("tengo una pc con una mother asus y quiero una placa", lu(("placa de video", 1, ""))) == []
    perdio = M.validar("quiero los mas economicos", lu(("mouse", 1, "")), lu(("mouse", 1, "Rosario")))
    assert any("perdio" in e for e in perdio)


def test_el_mouse_que_no_hace_ruido(M):
    """D004: silencioso existe en la lista, pero su campo es del teclado; el mouse no lo trae."""
    x = next(x for x in M.ORO["D004|0"]["lineas"] if x["r"] == "rubro:mouse")
    tipo, falta = M.codigo(x)
    assert tipo == "sin_leer" and "silencioso" in falta and "chiquito" in falta

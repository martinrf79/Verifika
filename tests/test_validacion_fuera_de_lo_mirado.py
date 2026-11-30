"""LO QUE LA VALIDACION ENCONTRO FUERA DE LO MIRADO (30-nov-2026). FICHA 117, seccion 10; registro de la FICHA 116.

D011 a D040 de `primeros/largos40.json`, con el oro escrito antes de correr, `ficha/oro.ORO_VAL`. Cada clase que
aparecio y no esta cubierta queda aca como un test que falla, con el caso real que la mostro. Cuando el arreglo de la
clase entra, el test pasa y se le saca el xfail.
"""
import importlib.util
import os

import pytest

FL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco_pruebas", "flujo")


@pytest.fixture(scope="module")
def M():
    # Por su ruta: `primeros/medir.py` tiene el mismo nombre.
    spec = importlib.util.spec_from_file_location("ficha_medir_val", os.path.join(FL, "ficha", "medir.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def linea(r, nom="", conc=(), conds=(), o=""):
    return dict(r=r, nom=nom, conc=list(conc), conds=list(conds), o=o)


def test_la_validacion_tiene_su_oro_entero(M):
    """Los treinta turnos con oro, y toda linea que cuenta en el dato 2 con su contrato."""
    import oro
    assert sorted(oro.ORO_VAL) == [f"D0{i}|0" for i in range(11, 41)]
    sin = [(c, x["dice"]) for c, t in oro.ORO_VAL.items() for x in t["lineas"]
           if x["a"] is not None and (x["r"][0] if isinstance(x["r"], list) else x["r"]) != "fuera" and "conc" not in x]
    assert not sin, sin


@pytest.mark.xfail(strict=True, reason="PLAN: R1 ampliada, FICHA 116. 'red' se lee como el color rojo y 'blanco y "
                   "negro' como dos colores: D033, 'una impresora laser blanco y negro para compartir en red', ofrece una "
                   "EcoTank de color.")
def test_red_y_blanco_y_negro_no_son_colores(M):
    for frase in ("para compartir en red entre las dos", "laser blanco y negro"):
        leidas = [d for d in M.K.escanear(frase, "impresora") if d["tipo"] == "color"]
        assert not leidas, (frase, leidas)


@pytest.mark.xfail(strict=True, reason="PLAN: R1 ampliada, la expresion leida a medias, FICHA 116. 'wifi 6' se lee como "
                   "'wifi' y el 6 se pierde sin avisar: D020 ofrece el Archer C6, que es WiFi 5. Tiene que leer el WiFi 6 "
                   "o quedar sin leer.")
def test_wifi_6_no_se_lee_a_medias(M):
    res = M.codigo(linea("rubro:router", conds=["wifi 6"]))
    assert res[0] != "ofrece" or "WiFi 6" in M.F.VISTA[res[1]]["extra"], res


@pytest.mark.xfail(strict=True, reason="PLAN: D5, el nombrado, FICHA 116. El modelo escrito junto, 'wh1000xm5', como lo "
                   "escribio el cliente en D035, da no hay para el WH-1000XM5 que la tienda tiene.")
def test_el_modelo_escrito_junto_se_encuentra(M):
    res = M.codigo(linea("rubro:auriculares", nom="Sony WH1000XM5"))
    assert res[0] == "ofrece" and res[1][2] == "WH-1000XM5", res


@pytest.mark.xfail(strict=True, reason="PLAN: D5, el nombrado, FICHA 116. 'rtx' esta en el vocabulario de modelos de toda "
                   "la tienda, por las placas, y en el nombrado de una notebook exige que el modelo lo traiga: D015, la "
                   "Asus TUF Gaming F15 'con la RTX 4050' da no hay. El vocabulario del nombrado es el del rubro.")
def test_el_nombrado_se_lee_con_el_vocabulario_del_rubro(M):
    res = M.codigo(linea("rubro:notebook", nom="Asus TUF Gaming F15 con RTX 4050"))
    assert res[0] != "no_hay", res


@pytest.mark.xfail(strict=True, reason="PLAN: D5, el nombrado, FICHA 116. Lo que el nombrado dice y no es un modelo se "
                   "pierde sin avisar: D019, 'teclado ergonomico partido', ofrece un G915 TKL; D033, 'impresora laser', "
                   "ofrece una EcoTank. Lo no leido del nombrado queda sin leer, como en las condiciones, FICHA 117.")
def test_lo_que_el_nombrado_dice_y_no_es_modelo_queda_sin_leer(M):
    for r, nom in (("rubro:teclado", "teclado ergonomico partido"), ("rubro:impresora", "impresora laser")):
        res = M.codigo(linea(r, nom=nom))
        assert res[0] != "ofrece", (nom, res)


@pytest.mark.xfail(strict=True, reason="PLAN: D6, el equipo donde va, FICHA 116. D017, 'auriculares con cable comunes' "
                   "para la tablet del padre: con la ficha perfecta el codigo ofrece el Zeus X, que es USB y no entra en "
                   "la tablet. El equipo del cliente no llega como condicion del producto.")
def test_el_producto_entra_en_el_equipo_donde_va(M):
    import oro
    x = next(x for x in oro.ORO_VAL["D017|0"]["lineas"] if x["r"] == "rubro:auriculares")
    res = M.codigo(x)
    assert res[0] != "ofrece" or "jack_35" in (M.F.VISTA[res[1]]["conecta_por"] or []), res

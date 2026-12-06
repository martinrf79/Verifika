"""La vara del formulario no esta rota: el formulario perfecto armado desde el oro da 30 de 30, y uno vacio o sin la
duda que hace falta da mal. Sin modelo y sin red. Ver banco_pruebas/formulario/README.md."""
import importlib.util
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("vara_formulario", os.path.join(RAIZ, "banco_pruebas", "formulario", "vara.py"))
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)


def test_el_oro_perfecto_da_todo_bien():
    vs = [V.calificar(o, V.desde_oro(o))[0] for o in V.ORO.values()]
    assert len(vs) == 30
    assert vs.count("bien") == 30


def test_un_formulario_vacio_da_mal_en_todos():
    vacio = {"lineas": [], "tienda": [], "tope": None, "pago": [], "dudas": []}
    vs = [V.calificar(o, vacio)[0] for o in V.ORO.values()]
    assert vs.count("bien") == 0, "un oro que acepta un formulario vacio no mide nada"


def test_k20_sin_duda_da_mal():
    oro = V.ORO["K20|0"]
    f = V.desde_oro(oro)
    f["dudas"] = []
    assert V.calificar(oro, f)[0] == "mal"


def test_una_cantidad_cambiada_se_ve():
    oro = V.ORO["K07|0"]
    f = V.desde_oro(oro)
    f["lineas"][0]["cantidad"] += 1
    v, cas = V.calificar(oro, f)
    assert v == "mal" and any("cantidad" in c[0] and not c[1] for c in cas)

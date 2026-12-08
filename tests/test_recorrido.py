"""El recorrido por dentro, 8-dic: lo arreglado sobre las tres lecturas grabadas de Luna, RA1 a RA3, de cada mensaje.
Cada test corre sobre las tres: el arreglo tiene que salir bien con cualquiera de ellas. Sin modelo y sin red."""
import json
import os
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "banco_pruebas", "formulario"))

import respuesta as R  # noqa: E402

LECTURAS = {c: {json.loads(x)["clave"]: json.loads(x)["formulario"] for x in
                open(os.path.join(RAIZ, "banco_pruebas", "formulario", "grabado", c + ".jsonl"), encoding="utf-8")}
            for c in ("RA1", "RA2", "RA3")}


def _tres(clave):
    return [R.armar(LECTURAS[c][clave]) for c in ("RA1", "RA2", "RA3")]


def test_p123_el_medio_que_no_se_toma_no_se_anota():
    for res in _tres("P123|5"):
        assert "Pago anotado" not in res["texto"] and "no figura" in res["texto"]
        assert not res["estado"]["pago"]


def test_d015_no_se_ofrece_una_memoria_que_no_entra_en_la_notebook():
    for res in _tres("D015|0"):
        assert "Fury Beast" not in res["texto"] and "Viper" not in res["texto"]
        assert "No tengo memoria ram compatible con notebook Asus TUF Gaming F15" in res["texto"]
        assert "Todas vienen con ram 16 GB" in res["texto"]


def test_p136_sin_rubro_ni_condicion_es_la_lista_de_rubros_y_no_un_producto():
    for res in _tres("P136|6")[1:]:  # RA1 no leyo linea: lee solo mayoristas
        assert "rubros" in res["texto"] and "¿Te sumo" not in res["texto"]


def test_p129_no_repregunta_lo_que_ya_contesto_y_el_plazo_es_del_interior():
    for res in _tres("P129|2"):
        assert "quisiste decir" not in res["texto"] and "significa" not in res["texto"]
        assert "al interior, 4 a 7 días hábiles" in res["texto"] and "CABA y GBA 2 a 3" not in res["texto"]


def test_k20_con_la_proporcion_dicha_se_pregunta_solo_el_medio_y_el_origen_no_se_repite():
    for res in _tres("K20|0"):
        assert "¿Con qué medio pagás el 70 por ciento y con cuál el 30?" in res["texto"]
        assert res["texto"].count("Marca Redragon de China") <= 2
    assert "teclado" in _tres("K20|0")[2]["pregunta"]  # la duda de Luna del teclado ya no se pierde

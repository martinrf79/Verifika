"""La respuesta armada por el codigo y la memoria como estado, ARNES.md pasos 4 a 7, sobre lecturas grabadas de Luna,
RA1 del 7-dic. Sin modelo y sin red: los numeros salen de la fuente y de `otras.cuentas`."""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "banco_pruebas", "formulario"))

import formulario as F  # noqa: E402
import respuesta as R  # noqa: E402

RA1 = {json.loads(x)["clave"]: json.loads(x) for x in
       open(os.path.join(RAIZ, "banco_pruebas", "formulario", "grabado", "RA1.jsonl"), encoding="utf-8")}


def test_k07_las_cuentas_por_destino_salen_del_codigo():
    res = R.armar(RA1["K07|0"]["formulario"])
    c = next(b for b in res["bloques"] if b["tipo"] == "cuentas")["cuentas"]
    por = {R.B.n(d): s for d, s in c["subtotal_por_destino"].items()}
    assert por == {"rosario": 20500, "concordia": 69500, "rio cuarto": 66000}
    assert any(b.get("tema") == "formas_pago" for b in res["bloques"])


def test_p131_cambiar_reemplaza_en_el_pedido_de_la_memoria():
    estado = R.estado_vacio()
    estado["pedido"] = [{"id": "ssd | Samsung | 980 1TB", "rubro": "ssd", "cantidad": 1, "destino": "", "reservado": False},
                        {"id": "mouse | Logitech | G203 Lightsync", "rubro": "mouse", "cantidad": 1, "destino": "",
                         "reservado": False}]
    res = R.armar(RA1["P131|9"]["formulario"], estado)
    ids = [p["id"] for p in res["estado"]["pedido"]]
    assert "ssd | Samsung | 980 2TB" in ids and "ssd | Samsung | 980 1TB" not in ids
    assert "mouse | Logitech | G203 Lightsync" in ids


def test_quitar_saca_del_pedido():
    estado = R.estado_vacio()
    estado["pedido"] = [{"id": "mouse | Genius | DX-110", "rubro": "mouse", "cantidad": 2, "destino": "Rosario",
                         "reservado": False}]
    form = {"lineas": [{"rubro": "mouse", "accion": "quitar", "cantidad": 1, "condiciones": []}], "dudas": []}
    assert R.armar(form, estado)["estado"]["pedido"] == []


def test_p123_un_medio_que_no_figura_se_dice_con_la_faq():
    res = R.armar(RA1["P123|5"]["formulario"])
    assert "no figura" in res["texto"] and any(b.get("tema") == "formas_pago" for b in res["bloques"])


def test_la_memoria_llega_a_la_lectura_como_estado(monkeypatch):
    vistos = []

    def leer(mensaje, memoria=""):
        vistos.append(memoria)
        return RA1["P131|9"]["formulario"], None
    estado = R.estado_vacio()
    estado["pedido"] = [{"id": "ssd | Samsung | 980 1TB", "rubro": "ssd", "cantidad": 1, "destino": "", "reservado": False}]
    estado["ofrecidos"] = ["ssd | Samsung | 980 1TB"]
    res = R.turno("el ssd cambialo por el de 2tb", estado, leer)
    assert "<estado_de_la_charla>" in vistos[0] and "1) ssd | Samsung | 980 1TB" in vistos[0]
    assert [p["id"] for p in res["estado"]["pedido"]] == ["ssd | Samsung | 980 2TB"]


def test_todas_las_respuestas_grabadas_se_arman_sin_error():
    hechos = 0
    for corrida in ("RA1", "RA2", "G1A1"):
        for x in open(os.path.join(RAIZ, "banco_pruebas", "formulario", "grabado", corrida + ".jsonl"), encoding="utf-8"):
            d = json.loads(x)
            if d.get("formulario"):
                res = R.armar(d["formulario"])
                assert isinstance(res["texto"], str)
                hechos += 1
    assert hechos >= 320

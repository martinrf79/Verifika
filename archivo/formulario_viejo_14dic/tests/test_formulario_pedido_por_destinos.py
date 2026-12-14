"""El pedido repartido por destinos a lo largo de la charla, 12-dic-2026, de la charla real de Martin por WhatsApp,
caso R01 del banco. Cada test es una clase de falla con un caso parecido, no el de la charla: lecturas armadas a mano,
sin modelo y sin red.

  propuesta    lo propuesto y no contestado sigue cuando el cliente suma cosas al mismo pedido
  total        "son 7 en total" se cuenta contra el pedido entero, no contra lo que nombro en ese mensaje
  destino      el mismo lugar con otra mayuscula es un destino, y lo aceptado de la propuesta conserva su destino
  pago         "el 60 por transferencia" despues de "sesenta cuarenta" completa el reparto, no lo reemplaza
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "banco_pruebas", "formulario"))

import respuesta as R  # noqa: E402

MOUSE = "mouse | Genius | DX-110"
TECLADO = "teclado | Genius | KB-110X"
RAM = "memoria ram | Kingston | Fury Beast DDR4 3200 8GB"


def _linea(**k):
    return {"accion": "pedir", "condiciones": [], "orden": {"campo": "", "sentido": ""}, "consulta": [], "cantidad": 1,
            "nombrado": None, "de_lo_ofrecido": False, "depende_de": None, "si_cumple": None, **k}


def _con_propuesta():
    estado = R.estado_vacio()
    estado["propuesta"] = [{"id": MOUSE, "rubro": "mouse", "cantidad": 1, "destino": "Salta"},
                           {"id": MOUSE, "rubro": "mouse", "cantidad": 1, "destino": "Mendoza"}]
    estado["ofrecidos"] = [MOUSE, TECLADO, RAM]
    return estado


def test_propuesta_sigue_cuando_suma_al_mismo_pedido_y_el_total_cuenta_todo():
    form = {"lineas": [_linea(rubro="teclado", n=1, destino="salta")], "dudas": ["dijo 3 cosas y nombro 1"],
            "tienda": [], "pago": []}
    res = R.armar(form, _con_propuesta())
    prop = res["estado"]["propuesta"]
    assert sum(p["cantidad"] for p in prop if p["id"] == MOUSE) == 2
    assert any(p["rubro"] == "teclado" for p in prop)
    assert "conté" not in res["texto"]
    assert "Genius DX-110" in res["pregunta"]
    destinos = res["bloques"][[b["tipo"] for b in res["bloques"]].index("cuentas")]["cuentas"]["subtotal_por_destino"]
    assert sorted(destinos) == ["Mendoza", "Salta"]


def test_propuesta_del_mismo_rubro_se_reemplaza():
    form = {"lineas": [_linea(rubro="mouse", n=1, destino="Salta", orden={"campo": "precio", "sentido": "desc"})],
            "dudas": [], "tienda": [], "pago": []}
    prop = R.armar(form, _con_propuesta())["estado"]["propuesta"]
    assert all(p["destino"] == "Salta" for p in prop)


def test_lo_aceptado_de_la_propuesta_conserva_su_destino():
    estado = R.estado_vacio()
    estado["propuesta"] = [{"id": RAM, "rubro": "memoria ram", "cantidad": 2, "destino": "Mendoza"},
                           {"id": MOUSE, "rubro": "mouse", "cantidad": 1, "destino": "Salta"}]
    estado["ofrecidos"] = [MOUSE, RAM]
    estado["ultimos"] = [MOUSE, RAM]
    form = {"lineas": [_linea(rubro="memoria ram", n=1, nombrado="Kingston Fury Beast DDR4 3200 8GB",
                              de_lo_ofrecido=True, cantidad=2, destino=None),
                       _linea(rubro="mouse", n=2, nombrado="Genius DX-110", de_lo_ofrecido=True, destino="salta")],
            "dudas": [], "tienda": [], "pago": []}
    res = R.armar(form, estado)
    assert "dónde mando" not in res["texto"]
    assert {(p["id"], p["destino"]) for p in res["estado"]["pedido"]} == {(RAM, "Mendoza"), (MOUSE, "Salta")}


def test_el_pago_parcial_completa_el_reparto():
    estado = R.estado_vacio()
    form0 = {"lineas": [], "dudas": [], "tienda": [], "pago": [{"medio": "", "porcentaje": 60},
                                                               {"medio": "", "porcentaje": 40}]}
    estado = R.armar(form0, estado)["estado"]
    form1 = {"lineas": [], "dudas": [], "tienda": [], "pago": [{"medio": "transferencia", "porcentaje": 60}]}
    res = R.armar(form1, estado)
    assert "40 por ciento queda" in res["texto"]
    form2 = {"lineas": [], "dudas": [], "tienda": [], "pago": [{"medio": "mercado pago", "porcentaje": 40}]}
    pago = R.armar(form2, res["estado"])["estado"]["pago"]
    assert sorted((p["medio"], p["porcentaje"]) for p in pago) == [("mercado pago", 40), ("transferencia", 60)]


def test_un_producto_nombrado_sin_grupo_pide_relectura():
    """"El teclado va a Concordia" sin grupo de teclado: la cobertura lo marca y la lectura se repite."""
    from app.core.formulario import lectura as L
    lec = {"grupos": [{"rubro": "mouse", "cantidad": 2, "pedazo": "dos mouse"}], "tienda": [], "pago": []}
    assert "producto: teclado" in L.cobertura(lec, "dos mouse, y el teclado va a Concordia.")
    lec["grupos"].append({"rubro": "teclado", "cantidad": 1, "pedazo": "el teclado"})
    assert not [f for f in L.cobertura(lec, "dos mouse, y el teclado va a Concordia.") if f.startswith("producto")]


def test_lo_cotizado_con_destino_queda_en_la_memoria():
    """"Pasame precio de dos mouse a Salta y una memoria a Jujuy" es un presupuesto: el turno siguiente lo tiene, y si
    el cliente suma un teclado y el pago, sigue todo."""
    form = {"lineas": [_linea(accion="consultar", rubro="mouse", n=1, cantidad=2, destino="Salta", consulta=["precio"]),
                       _linea(accion="consultar", rubro="memoria ram", n=2, destino="Jujuy", consulta=["precio"])],
            "dudas": [], "tienda": [], "pago": []}
    res = R.armar(form, R.estado_vacio())
    assert {p["rubro"] for p in res["estado"]["propuesta"]} == {"mouse", "memoria ram"}
    form2 = {"lineas": [_linea(rubro="teclado", n=1, destino="Salta")], "dudas": [], "tienda": [],
             "pago": [{"medio": "transferencia", "porcentaje": 100}]}
    prop = R.armar(form2, res["estado"])["estado"]["propuesta"]
    assert {p["rubro"] for p in prop} == {"mouse", "memoria ram", "teclado"}

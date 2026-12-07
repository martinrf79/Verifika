"""El arnes de la lectura entero, sin modelo: tres lecturas, relectura cuando la cobertura marca, mayoria casilla por
casilla, la charla anterior aparte y las condiciones sin respaldo afuera. La llamada al modelo se reemplaza por
lecturas armadas a mano."""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "banco_pruebas", "formulario"))

import formulario as F  # noqa: E402
import lectura as L  # noqa: E402
import vara as V  # noqa: E402

K07 = F.mensajes()["K07|0"]


def _g(g, rubro, cant, conds=()):
    return {"g": g, "pedazo": "", "que": rubro, "accion": "pedir", "rubro": rubro, "nombrado": None,
            "cantidad": cant, "condiciones": list(conds), "orden": {"campo": "precio", "sentido": "asc"},
            "consulta": [], "depende_de": None, "si_cumple": None}


def _r(dest, como, g=None, cuantos=None):
    return {"pedazo": "", "destino": dest, "como": como, "g": g, "cuantos": cuantos, "lugares": []}


def _k07(con_tema=True, reparto_malo=False):
    envios = [_r("Rosario", "del_grupo", 1, 1), _r("Rosario", "del_grupo", 2, 1), _r("Concordia", "del_grupo", 2, 1),
              _r("Concordia", "del_grupo", 3, 1), _r("Rio cuarto", "el_resto")]
    if reparto_malo:
        envios = [_r("Rosario", "todo")]
    return {"grupos": [_g(1, "mouse", 2), _g(2, "teclado", 2), _g(3, "auriculares", 2)], "total_anunciado": None,
            "envios": envios, "tienda": [{"tema": "formas_pago", "puntual": "Cuáles serían las modalidades de pagos"}]
            if con_tema else [], "tope": None, "pago": [], "dudas": []}


def test_tres_lecturas_una_mala_gana_la_mayoria(monkeypatch):
    salidas = iter([_k07(), _k07(reparto_malo=True), _k07()])
    monkeypatch.setattr(F, "_llamar", lambda *a, **k: (json.dumps(next(salidas)), 10, 5))
    form, det, ent, sal = F.leer_completo(K07)
    assert V.calificar(V.ORO["K07|0"], form)[0] == "bien"
    assert det["acuerdo"] is True


def test_la_pregunta_olvidada_pide_relectura(monkeypatch):
    pedidos = []

    def llamar(texto, *a, **k):
        pedidos.append(texto)
        relectura = "<revisar>" in texto
        return json.dumps(_k07(con_tema=relectura)), 10, 5
    monkeypatch.setattr(F, "_llamar", llamar)
    K = K07 + " ¿hacen factura?"
    form, det, *_ = F.leer_completo(K)
    assert any("<revisar>" in p for p in pedidos)
    assert any(t["tema"] == "formas_pago" for t in form["tienda"])


def test_la_charla_anterior_va_aparte():
    m = F.mensajes()["P131|9"]
    e = L.entrada(m)
    assert "<charla_anterior>" in e and e.index("el ssd cambialo") > e.index("</charla_anterior>")


def test_la_condicion_inventada_se_descarta():
    lec = {"grupos": [_g(1, "mouse", 1, [{"campo": "uso", "valor": "Gaming", "min": None, "max": None, "niega": False,
                                          "dicho": "mouse inalambrico chiquito"},
                                         {"campo": "conexion", "valor": "inalambrico", "min": None, "max": None,
                                          "niega": False, "dicho": "inalambrico"}])],
           "total_anunciado": None, "envios": [], "tienda": [], "tope": None, "pago": [], "dudas": []}
    form = L.resolver(lec, "un mouse inalambrico chiquito que no haga ruido porque estudio en la biblioteca")
    campos = [c["campo"] for c in form["lineas"][0]["condiciones"]]
    assert campos == ["conexion"] and form["condiciones_sin_respaldo"] == ["mouse: uso Gaming"]

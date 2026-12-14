"""El reparto lo hace el codigo, ARNES.md paso 2: la lectura perfecta pasa por `lectura.resolver` y la vara la da por
buena; las referencias "los dos primeros" y "el resto" se resuelven bien; lo que no cierra vuelve como duda.
Sin modelo y sin red."""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "banco_pruebas", "formulario"))

import generador as G  # noqa: E402
import lectura as L  # noqa: E402
import vara as V  # noqa: E402


def _grupo(g, rubro, cant, **k):
    return {"g": g, "pedazo": "", "que": rubro, "accion": "pedir", "rubro": rubro, "nombrado": k.get("nombrado"),
            "cantidad": cant, "condiciones": k.get("condiciones", []),
            "orden": {"campo": "precio", "sentido": "asc"} if k.get("barato") else {"campo": "", "sentido": ""},
            "consulta": [], "depende_de": None, "si_cumple": None}


def _regla(destino, como, g=None, cuantos=None):
    return {"pedazo": "", "destino": destino, "como": como, "g": g, "cuantos": cuantos}


def _lectura(grupos, envios, **k):
    return {"grupos": grupos, "total_anunciado": k.get("total"), "envios": envios, "tienda": k.get("tienda", []),
            "tope": None, "pago": [], "dudas": []}


def test_k07_un_mouse_y_un_teclado_a_rosario_y_lo_demas_a_rio_cuarto():
    lec = _lectura([_grupo(1, "mouse", 2, barato=True), _grupo(2, "teclado", 2, barato=True),
                    _grupo(3, "auriculares", 2, barato=True)],
                   [_regla("Rosario", "del_grupo", 1, 1), _regla("Rosario", "del_grupo", 2, 1),
                    _regla("Concordia", "del_grupo", 2, 1), _regla("Concordia", "del_grupo", 3, 1),
                    _regla("Rio Cuarto", "el_resto")],
                   tienda=[{"tema": "formas_pago", "puntual": "modalidades de pago"}])
    v, cas = V.calificar(V.ORO["K07|0"], L.resolver(lec))
    assert v == "bien", [c for c in cas if not c[1]]


def test_p067_los_dos_primeros_dos_y_el_resto():
    lec = _lectura([_grupo(1, "notebook", 2), _grupo(2, "microfono", 1), _grupo(3, "memoria ram", 4)],
                   [_regla("La Plata", "los_primeros", cuantos=2), _regla("Villa Maria", "los_primeros", cuantos=2),
                    _regla("Toledo", "el_resto")],
                   tienda=[{"tema": "promociones", "puntual": "cupon"}, {"tema": "plazo_envio", "puntual": "4 dias"}])
    form = L.resolver(lec)
    por = {}
    for ln in form["lineas"]:
        por[ln["destino"]] = por.get(ln["destino"], 0) + ln["cantidad"]
    assert por == {"La Plata": 2, "Villa Maria": 2, "Toledo": 3}
    assert V.calificar(V.ORO["P067|0"], form)[0] == "bien"


def test_lo_anunciado_que_no_da_vuelve_como_duda():
    lec = _lectura([_grupo(1, "mouse", 2), _grupo(2, "teclado", 2)], [], total=5)
    assert any("dijo 5" in d for d in L.resolver(lec)["dudas"])


def test_lo_que_queda_sin_destino_vuelve_como_duda():
    lec = _lectura([_grupo(1, "mouse", 3)], [_regla("Rosario", "del_grupo", 1, 1)])
    assert "hay cosas sin destino" in L.resolver(lec)["dudas"]


def _desde_plan(plan):
    grupos, envios = [], []
    for i, ln in enumerate(plan["lineas"], 1):
        conds = [{"campo": c["campos"][0], "valor": (c.get("valores") or [None])[0], "min": c.get("min"),
                  "max": c.get("max"), "niega": c.get("niega", False), "dicho": c["dicho"]} for c in ln["condiciones"]]
        g = _grupo(i, ln["rubro"], ln["cantidad"], nombrado=ln["nombrado"], condiciones=conds)
        if ln["orden"]:
            g["orden"] = {"campo": "precio", "sentido": ln["orden"].split(":")[1]}
        grupos.append(g)
        envios += [_regla(lg, "del_grupo", i, n) for lg, n in ln["destinos"].items()]
    for f in plan["fuera"]:
        grupos.append(_grupo(len(grupos) + 1, "fuera", 1, nombrado=f))
    lec = _lectura(grupos, envios, total=plan["contradiccion"],
                   tienda=[{"tema": t, "puntual": G.TEMAS[t][0]} for t in plan["temas"]])
    lec["tope"] = plan["tope"]
    lec["pago"] = plan["pago"]
    return lec


def test_la_lectura_perfecta_de_los_casos_generados_da_todo_bien():
    casos = json.load(open(os.path.join(RAIZ, "banco_pruebas", "formulario", "casos", "G1.json"), encoding="utf-8"))
    malos = []
    for c in casos:
        v, cas = V.calificar(c["oro"], L.resolver(_desde_plan(c["plan"])))
        if v != "bien":
            malos.append((c["clave"], [x[0] for x in cas if not x[1]]))
    assert not malos, malos[:5]
    assert len(casos) == 300


def _con_uso(dicho):
    return _lectura([_grupo(1, "cualquiera", 1, condiciones=[{"campo": "uso", "valor": "Gaming", "dicho": dicho},
                                                            {"campo": "precio", "max": 60000, "dicho": "hasta 60000"}])],
                    [])


def test_lo_que_el_cliente_dijo_antes_sigue_valiendo():
    """12-dic, con el ok de Martin: "para que arranque con los jueguitos" y despues "tengo hasta 60000": el uso viene
    de la memoria y tiene respaldo en el mensaje anterior del cliente."""
    msg = "busco algo para mi hijo que arranca con los jueguitos\nAHORA ESCRIBE: tengo hasta $60.000, que me alcanza?"
    form = L.resolver(_con_uso("jueguitos"), msg)
    campos = {c["campo"] for li in form["lineas"] for c in li.get("condiciones") or []}
    assert "uso" in campos


def test_lo_que_nadie_dijo_sigue_sin_respaldo():
    """El mensaje anterior respalda solo lo que el cliente escribio: un uso que el modelo agrega sin palabras del cliente
    se descarta igual."""
    msg = "busco algo para mi hijo de 12\nAHORA ESCRIBE: tengo hasta $60.000, que me alcanza?"
    form = L.resolver(_con_uso("para jugar"), msg)
    campos = {c["campo"] for li in form["lineas"] for c in li.get("condiciones") or []}
    assert "uso" not in campos


def test_lo_menos_posible_de_china_ordena_y_no_saca():
    """12-dic: "lo menos posible de China" es una preferencia: si todas las memorias tienen algo de China, se cotiza
    igual y se dice que dice la ficha de origen; como filtro contestaba "no tengo"."""
    import respuesta as R
    lec = _lectura([_grupo(1, "memoria ram", 1, condiciones=[{"campo": "origen", "valor": "China", "niega": True,
                                                             "dicho": "lo menos posible de china"}])], [])
    form = L.resolver(lec, "cotizame una memoria ram, que tenga lo menos posible de china")
    r = R.resolver_linea(form["lineas"][0])
    assert r["elegidos"] and not r["no_hay"]
    assert [c for c, _ in r["no_cumple"]] == ["origen"]

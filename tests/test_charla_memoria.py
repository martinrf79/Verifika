"""Las siete clases de falla de la revision a mano de M1, `banco_pruebas/formulario/REVISION_M1.md`, 7-dic. Cada test
juega los turnos grabados de M1 con el codigo de hoy, sin modelo y sin red. Donde la falla venia de la lectura, el test
le pone al formulario grabado la casilla nueva, como la anotaria la lectura: lo que se prueba es lo que el codigo hace
con ella. Si la lectura la anota de verdad lo dice la corrida con el modelo, no este test."""
import json
import re
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "banco_pruebas", "formulario"))

import lectura as L  # noqa: E402
import respuesta as R  # noqa: E402

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _tarifas_de_la_tienda(monkeypatch):
    """El envio sale de la tabla de la tienda, como en produccion: `fixtures/config_prod.json`. Antes del 13-dic la
    ficha leia solo config.py, 6.000 a Rosario; la tienda cobra 7.000, y el resultado dependia del orden de los tests."""
    from app.storage import firestore_client as fc
    sys.path.insert(0, RAIZ)
    from banco_pruebas import sim_firestore
    monkeypatch.setattr(fc, "get_config", lambda key, default=None, tienda_id=None: sim_firestore._CONFIG.get(key, default))


M1 = [json.loads(x) for x in open(os.path.join(RAIZ, "banco_pruebas", "formulario", "grabado", "M1.jsonl"),
                                  encoding="utf-8")]


def _jugar(charla, hasta, cambios=None):
    """Los turnos de una charla de M1 hasta el turno dado, con la memoria de turno a turno. cambios: {turno: casillas}."""
    estado, res = R.estado_vacio(), None
    for d in M1:
        if d["charla"] != charla or d["turno"] > hasta:
            continue
        form = {**(d["formulario"] or {"lineas": []}), **((cambios or {}).get(d["turno"]) or {})}
        res = R.armar(form, estado)
        estado = res["estado"]
    return res


def _linea(accion, rubro, cantidad=1, orden=("", ""), de_lo_ofrecido=False):
    return {"que": "", "accion": accion, "rubro": rubro, "nombrado": None, "condiciones": [], "cantidad": cantidad,
            "orden": {"campo": orden[0], "sentido": orden[1]}, "consulta": [], "destino": None,
            "de_lo_ofrecido": de_lo_ofrecido}


def test_clase1_el_catalogo_sin_rubro_lista_los_rubros_con_sus_modelos():
    res = _jugar("P133|7", 5, {5: {"lineas": [_linea("listar", "cualquiera", 6)]}})
    rubros = {k[0] for k in R.B.CLAVES}
    nombrados = [r for r in rubros if f"{r} " in res["texto"]]
    assert len(nombrados) == 6, res["texto"]
    assert "Notebook: HP" not in res["texto"]


def test_clase1_el_catalogo_de_un_rubro_dice_cuantos_hay_y_cuales():
    res = _jugar("P136|6", 6, {6: {"lineas": [_linea("listar", "memoria ram")]}})
    total = len(R.B.filtrar("memoria ram", {}))
    assert f"De memoria ram tengo {total} modelos" in res["texto"]
    assert len(res["estado"]["ultimos"]) == 4


def test_clase1_toda_la_tienda_sin_filtro_es_catalogo_aunque_la_lectura_no_lo_anote():
    res = _jugar("P123|5", 1)  # "que dispositivo para juegos tenes": consultar, cualquiera, uso Gaming
    assert res["texto"].startswith("Tenemos") and "para juegos" in res["texto"]
    assert res["estado"]["pedido"] == []


def test_clase2_el_resumen_muestra_el_pedido_entero_con_su_cuenta():
    res = _jugar("P131|9", 8, {8: {"lineas": [], "resumen": True}})
    pedido = res["estado"]["pedido"]
    assert len(pedido) == 3  # la memoria del turno 7 la eligio el codigo: se propuso, no entro sola
    total = sum(R.B.FUENTE[R._clave(p["id"])]["precio"] * p["cantidad"] for p in pedido)
    assert R._pesos(total) in res["texto"] and "Tu pedido hasta acá" in res["texto"]


def test_clase3_ninguna_respuesta_sale_vacia():
    charla, estado, vacias = None, None, []
    for d in M1:
        if d["charla"] != charla:
            charla, estado = d["charla"], R.estado_vacio()
        res = R.armar(d["formulario"] or {"lineas": []}, estado)
        estado = res["estado"]
        if not res["texto"].strip():
            vacias.append(f"{d['charla']} {d['turno']}")
    assert vacias == [], f"vacias en {len(vacias)} de {len(M1)} turnos"


def test_clase4_de_las_que_mencionaste_la_mas_economica_sale_de_lo_mostrado():
    res = _jugar("P123|5", 4)  # la lectura grabada anoto cualquiera, precio asc, sin decir de lo ofrecido
    ids = [p["id"] for p in res["estado"]["pedido"]]
    assert ids == ["placa de video | MSI | Gaming X RX 7600"], ids


def test_clase4_uno_intermedio_es_el_del_medio_del_rubro_mostrado():
    res = _jugar("P133|7", 7, {7: {"lineas": [_linea("consultar", "cualquiera", 1, ("precio", "medio"), True)]}})
    ks = sorted(R.B.filtrar("procesador", {}), key=lambda k: (R.B.FUENTE[k]["precio"], k))
    medio = ks[len(ks) // 2]
    assert f"{medio[1]} {medio[2]}" in res["texto"].split("También")[0], res["texto"]


def test_clase5_el_mismo_producto_no_se_suma_dos_veces():
    res = _jugar("P131|9", 4)  # turno 3 anoto el K380 y el 4 dice "el k380 negro sumalo"
    ids = [p["id"] for p in res["estado"]["pedido"]]
    assert ids.count("teclado | Logitech | K380") == 1, ids


def test_clase6_nombre_y_localidad_quedan_anotados_y_la_localidad_es_el_destino():
    cli = {"nombre": "Juan gonzalez", "direccion": "calle avellaneda 300", "localidad": "cordoba capital"}
    res = _jugar("P123|5", 5, {5: {"cliente": cli}})
    assert res["estado"]["cliente"]["nombre"] == "Juan gonzalez"
    assert all(p["destino"] == "cordoba capital" for p in res["estado"]["pedido"])
    assert "Juan gonzalez" in res["texto"] and "cordoba capital" in res["texto"]
    assert "Datos del cliente: nombre Juan gonzalez" in R.estado_para_lectura(res["estado"])


def test_clase7_el_valor_se_busca_por_la_palabra_que_tiene_la_tienda():
    # 8-dic, requisito cambiado: el material estaba puesto por rubro en la fuente, todos los teclados de aluminio, y se
    # vacio con el ok de Martin. La clase se sigue probando con color, y P133 t8 dice que la ficha no lo dice
    assert R._valor_de_la_tienda("color", "partes negras") == "negro"
    res = _jugar("P133|7", 8)
    assert "No tengo" not in res["texto"] and "la ficha no lo dice" in res["texto"] and "Aluminio" not in res["texto"]


def test_clase7_la_capacidad_no_cuenta_como_palabra_del_modelo():
    res = _jugar("P131|9", 10)
    ids = [p["id"] for p in res["estado"]["pedido"]]
    assert "ssd | Samsung | 980 2TB" in ids and "ssd | Samsung | 980 1TB" not in ids
    assert res["pregunta"] is None


def test_lo_que_elige_el_codigo_se_propone_y_entra_cuando_el_cliente_dice_que_si():
    res = _jugar("P131|9", 7)  # "y una memoria ram de 16 negro, 2 unidades": el cliente no eligio cual
    assert "¿Te sumo al pedido 2 Kingston Fury Beast DDR4 3200 16GB?" in res["texto"]
    assert all("memoria" not in p["rubro"] for p in res["estado"]["pedido"])
    si = {"lineas": [_linea("pedir", "memoria ram", 1, de_lo_ofrecido=True)]}
    res2 = R.armar(si, res["estado"])
    mem = [p for p in res2["estado"]["pedido"] if p["rubro"] == "memoria ram"]
    assert [(p["id"], p["cantidad"]) for p in mem] == [("memoria ram | Kingston | Fury Beast DDR4 3200 16GB", 2)]


def test_lo_que_el_codigo_elige_por_un_criterio_se_propone_con_su_cuenta():
    """V1 y M3, 7-dic: "cual es el mas caro y el mas barato" entraba al pedido. Lo que elige el codigo, aunque sea con el
    criterio del cliente, se propone; la cuenta igual sale, con el envio exacto de la provincia."""
    form = {"lineas": [{**_linea("pedir", "mouse", 2, ("precio", "asc")), "destino": "Rosario"}]}
    res = R.armar(form)
    assert res["estado"]["pedido"] == [] and res["estado"]["propuesta"][0]["id"] == "mouse | Genius | DX-110"
    assert "Rosario: productos $17.000, envío $7.000" in res["texto"] and "Total con envío: $24.000" in res["texto"]


def test_primero_quien_es_despues_si_cumple():
    form = {"lineas": [{**_linea("consultar", "procesador"), "nombrado": "Ryzen 5 7600",
                        "condiciones": [{"campo": "material", "valor": "aluminio", "min": None, "max": None,
                                         "niega": False, "dicho": "partes de aluminio"}]}]}
    res = R.armar(form)
    assert "no lo tengo" not in res["texto"] and "Ryzen 5 7600" in res["texto"]
    assert "la ficha no lo dice" in res["texto"]  # 8-dic: el material ya no esta en la fuente


def test_con_orden_es_busqueda_aunque_la_lectura_diga_listar():
    form = {"lineas": [_linea("listar", "procesador", 1, ("precio", "desc")),
                       _linea("listar", "procesador", 1, ("precio", "asc"))]}
    res = R.armar(form)
    caro = max(R.B.filtrar("procesador", {}), key=lambda k: R.B.FUENTE[k]["precio"])
    barato = min(R.B.filtrar("procesador", {}), key=lambda k: R.B.FUENTE[k]["precio"])
    assert caro[2] in res["texto"] and barato[2] in res["texto"] and "tengo 19 modelos" not in res["texto"]


def test_un_uso_que_la_tienda_no_tiene_no_dice_que_no_hay_nada():
    res = R.armar({"lineas": [{**_linea("listar", "cualquiera"), "condiciones": [
        {"campo": "uso", "valor": "juegos", "min": None, "max": None, "niega": False, "dicho": "para juegos"}]}]})
    assert "No tengo" not in res["texto"] and res["texto"].startswith("Tenemos")


def test_el_valor_cerrado_solo_puede_ser_uno_de_la_tienda():
    """La traduccion la hace el modelo y el esquema la ata: en uso solo entran los valores que la tienda tiene."""
    rama = next(b for b in L.COND["anyOf"] if b["properties"]["campo"]["enum"] == ["uso"])
    assert "Gaming" in rama["properties"]["valor"]["enum"] and "juegos" not in rama["properties"]["valor"]["enum"]


def _v1(charla, hasta):
    """Una charla de V1, las 58, J y K del 7-dic, jugada con el codigo de hoy sobre lo que leyo el modelo."""
    filas = [json.loads(x) for x in open(os.path.join(RAIZ, "banco_pruebas", "formulario", "grabado", "V1.jsonl"),
                                         encoding="utf-8")]
    estado, res = R.estado_vacio(), None
    for d in filas:
        if d["charla"] == charla and d["turno"] <= hasta:
            res = R.armar(d["formulario"] or {"lineas": []}, estado)
            estado = res["estado"]
    return res


def test_v1_c28_primero_quien_es_aunque_no_cumpla_el_color():
    res = _v1("C28", 1)  # "si no hay G502 Hero en negro, pasame el G305": antes salia el G502 X
    assert "G502 Hero" in res["texto"] and "G502 X" not in res["texto"]


def test_v1_una_marca_nombrada_es_un_filtro_no_una_identidad():
    for charla in ("C33", "C52"):
        assert "tengo más de uno" not in _v1(charla, 1)["texto"], charla


def test_v1_c31_sacar_saca_lo_nombrado_no_el_rubro():
    ids = [p["id"] for p in _v1("C31", 1)["estado"]["pedido"]]
    assert ids == ["mouse | Logitech | G305 Lightspeed"]


def test_v1_c47_la_localidad_dicha_antes_cotiza_el_envio_exacto():
    t = _v1("C47", 2)["texto"]
    assert "envío $10.000" in t and "Total con envío: $47.500" in t


def test_v1_c55_el_otro_es_el_otro_de_lo_mostrado():
    assert [p["id"] for p in _v1("C55", 3)["estado"]["pedido"]] == ["mouse | Logitech | G203 Lightsync"]


def test_v1_k01_los_mas_caros_de_la_tienda_no_salen_de_lo_recien_mostrado():
    t = _v1("K01", 1)["texto"]
    caro = max(R.B.CLAVES, key=lambda k: R.B.FUENTE[k]["precio"])
    assert caro[2] in t


def test_v1_k07_el_pago_dicho_despues_reparte_lo_cotizado():
    t = _v1("K07", 2)["texto"]
    assert "Pago: transferencia" in t and "Total con envío" in t


def test_el_destino_dicho_sin_productos_va_al_pedido():
    lec = {"grupos": [], "total_anunciado": None, "envios": [{"pedazo": "el envio va a Rosario", "destino": "Rosario",
                                                              "como": "todo", "g": None, "cuantos": None, "lugares": []}],
           "tienda": [], "tope": None, "pago": [], "dudas": [], "resumen": True, "cliente": {}}
    form = L.resolver(lec, "el envio va a Rosario, cuanto me queda?")
    assert form["destino"] == "Rosario" and form["dudas"] == []
    estado = R.estado_vacio()
    estado["pedido"] = [{"id": "mouse | Logitech | M170", "rubro": "mouse", "cantidad": 1, "destino": "",
                         "reservado": False}]
    res = R.armar(form, estado)
    assert res["estado"]["pedido"][0]["destino"] == "Rosario" and "envío $7.000" in res["texto"]


def test_el_esquema_de_la_lectura_es_estricto():
    """La salida estricta pide que cada objeto declare como requeridas todas sus propiedades."""
    def ver(s, donde="raiz"):
        if s.get("type") == "object" or "properties" in s:
            assert set(s["required"]) == set(s["properties"]), donde
            for k, v in s["properties"].items():
                ver(v, f"{donde}.{k}")
        if "items" in s:
            ver(s["items"], donde + "[]")
        for i, b in enumerate(s.get("anyOf") or []):
            ver(b, f"{donde}|{i}")
    ver(L.ESQUEMA)


# LO QUE NO RETROCEDE, FICHA 128 seccion 2.4. Los turnos que la inspeccion a mano del 7-dic marco bien,
# `banco_pruebas/formulario/INSPECCION_7DIC.md`, rearmados con el codigo de ese dia sobre lo grabado de V1 y M3. De cada
# uno se congela la huella: el pedido, lo propuesto, los montos de las cuentas y los modelos que nombra. La redaccion no
# se congela, para poder sacar lo que sobra. La huella se regenera solo con el ok de Martin: es la vara, no el codigo.

def _jugar_corrida(corrida, charla, hasta):
    filas = [json.loads(x) for x in open(os.path.join(RAIZ, "banco_pruebas", "formulario", "grabado", corrida + ".jsonl"),
                                         encoding="utf-8")]
    estado, res = R.estado_vacio(), None
    for d in filas:
        if d["charla"] == charla and d["turno"] <= hasta:
            res = R.armar(d["formulario"] or {"lineas": [], "dudas": ["las lecturas no coinciden"]}, estado)
            estado = res["estado"]
    return res


def huella(corrida, charla, turno):
    res = _jugar_corrida(corrida, charla, turno)
    texto, e = res["texto"], res["estado"]
    cuentas = [x for x in texto.splitlines() if x.startswith(("Cuentas:", "Total", "Tu pedido"))]
    return {"pedido": sorted(f"{p['id']} x{p['cantidad']} a {p['destino']}" for p in e["pedido"]),
            "propuesta": sorted(f"{p['id']} x{p['cantidad']} a {p.get('destino') or ''}" for p in e["propuesta"] or []),
            "montos": sorted(set(re.findall(r"\$[\d.]+", " ".join(cuentas)))),
            "modelos": sorted({k[2] for k in R.B.CLAVES if k[2] in texto})}


CONGELADOS = json.load(open(os.path.join(RAIZ, "banco_pruebas", "formulario", "congelados.json"), encoding="utf-8"))


def test_los_turnos_aprobados_no_retroceden():
    rotos = []
    for c in CONGELADOS:
        h = huella(c["corrida"], c["charla"], c["turno"])
        for k in ("pedido", "propuesta", "montos", "modelos"):
            if h[k] != c[k]:
                rotos.append(f"{c['corrida']} {c['charla']} t{c['turno']} {k}: era {c[k]}, ahora {h[k]}")
    assert rotos == [], f"{len(rotos)} cambios sobre {len(CONGELADOS)} turnos congelados:\n" + "\n".join(rotos)

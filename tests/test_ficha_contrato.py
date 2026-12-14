"""LA FICHA REHECHA, CONTRA ENTRADAS ROTAS Y CONTRA LA LECTURA PERFECTA, 13-dic-2026. Sin modelo y sin gasto.

FICHA 123 seccion 2: probado con la llamada perfecta no es probado con lo que el modelo puede mandar. Aca van las dos:
lo que Luna puede mandar mal, campo por campo, y las 89 charlas de `vara_58.json` con la lectura escrita a mano,
`banco_pruebas/diagnostico_13dic/lecturas_perfectas.py`, que mide el codigo y no a Luna.
"""
import json
import os
import sys

import pytest

from app.core.formulario import ficha as FI

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "banco_pruebas", "diagnostico_13dic"))
from lecturas_perfectas import F, L, LEC, LECTURAS, OP, R  # noqa: E402


def _resolver(lec, anterior=None, mensaje=""):
    lec = json.loads(json.dumps(lec))
    for l in lec["lineas"]:
        l["mostrados"] = [m for m in l["mostrados"] if isinstance(m, int)]
    return FI.resolver(lec, anterior or {}, mensaje)


def _texto(bloques):
    return "\n".join(b["texto"] for b in bloques)


PEDIDO = {"lineas": [{"que": "G305", "rubro": "mouse", "producto": "mouse | Logitech | G305 Lightspeed",
                      "elegido_por": "cliente", "cantidad": 2, "destino": None, "color": "Negro"}],
          "mostrado": [{"n": 1, "id": "mouse | Logitech | G305 Lightspeed"}]}


# ---------------------------------------------------------------- las operaciones sobre el pedido

def test_un_renglon_que_no_existe_no_cambia_nada_y_se_pregunta():
    ficha, bloques, _ = _resolver(LEC(ops=[OP("quitar", 7, "sacalo")]), PEDIDO, "sacalo")
    assert ficha["lineas"][0]["cantidad"] == 2
    assert "¿me decís cuál es?" in _texto(bloques)


def test_una_operacion_con_una_frase_que_el_cliente_no_dijo_no_se_aplica():
    ficha, bloques, _ = _resolver(LEC(ops=[OP("quitar", 1, "sacame el mouse")]), PEDIDO, "mandalo a Rosario")
    assert ficha["lineas"][0]["cantidad"] == 2
    assert "No me quedó claro" in _texto(bloques)


def test_quitar_una_parte_y_mandar_una_parte_a_otro_destino():
    ficha, _, _ = _resolver(LEC(ops=[OP("destino", 1, "uno a Rosario", cantidad=1, destino="Rosario")]), PEDIDO,
                            "uno a Rosario")
    assert sorted((r["cantidad"], r["destino"] or "") for r in ficha["lineas"]) == [(1, ""), (1, "Rosario")]
    ficha, _, _ = _resolver(LEC(ops=[OP("quitar", 1, "saca uno", cantidad=1)]), PEDIDO, "saca uno")
    assert ficha["lineas"][0]["cantidad"] == 1


def test_cambiar_hacia_una_linea_que_no_existe_se_pregunta():
    ficha, bloques, _ = _resolver(LEC(ops=[OP("cambiar", 1, "cambialo", linea="L9")]), PEDIDO, "cambialo")
    assert ficha["lineas"][0]["producto"] == "mouse | Logitech | G305 Lightspeed"
    assert "No encontré el producto" in _texto(bloques)


def test_nada_se_borra_sin_operacion():
    ficha, _, _ = _resolver(LEC(L("listar", "que teclados tenes", "teclado")), PEDIDO, "que teclados tenes")
    assert ficha["lineas"] == PEDIDO["lineas"]


def test_repetir_lo_mismo_no_lo_anota_dos_veces():
    lec = LEC(L("comprar", "dos G305 negros", "mouse", nombrados=["G305"], filtros=[F("color", "Negro")], reparto=[R(2)]))
    ficha, _, _ = _resolver(lec, PEDIDO, "dos G305 negros")
    assert sum(r["cantidad"] for r in ficha["lineas"]) == 2


def test_cantidad_cero_o_negativa_no_anota():
    lec = LEC(L("comprar", "ninguno", "mouse", nombrados=["G305"], reparto=[R(0), R(-3)]))
    ficha, _, _ = _resolver(lec, {}, "ninguno")
    assert [r["cantidad"] for r in ficha["lineas"]] == [1]  # sin cantidad valida, una unidad, como "quiero el G305"


# ---------------------------------------------------------------- los filtros y los nombres

def test_un_valor_que_la_tienda_no_tiene_es_no_se_puede_confirmar_y_no_no_hay():
    lec = LEC(L("listar", "un mouse con conexion lightning", "mouse", filtros=[F("conecta_por", "lightning")]))
    _, bloques, _ = _resolver(lec, {}, "x")
    t = _texto(bloques)
    assert "no lo puedo confirmar" in t and "No tengo" not in t


def test_una_columna_que_el_rubro_no_trae_es_no_se_puede_confirmar():
    lec = LEC(L("listar", "un mouse de 27 pulgadas", "mouse", filtros=[F("pulgadas", mn=27)]))
    _, bloques, _ = _resolver(lec, {}, "x")
    assert "no lo puedo confirmar" in _texto(bloques)


# Lo que Luna mando el 13-dic en la corrida l1, `luna_l1.jsonl`: valores con sus palabras, como "etiqueta inalambrico" o
# "uso facu". Desde entonces recibe la lista cerrada de cada rubro, `ficha_base.valores`, probada con
# `lista_cerrada.py`, y el codigo controla contra la misma fuente.

def test_luna_recibe_cada_rubro_con_sus_valores_exactos():
    t = FI.vocabulario_texto()
    mouse = t[t.index("[mouse]"):t.index("[", t.index("[mouse]") + 1)]
    assert "conexion:" in mouse and "inalambrico" in mouse
    teclado = t[t.index("[teclado]"):t.index("[", t.index("[teclado]") + 1)]
    assert "switch_teclado:" in teclado and "mecanico" in teclado


def test_un_valor_que_la_tienda_no_tiene_en_esa_columna_es_no_se_puede_confirmar():
    for valor in ("colectivo", "oficina"):
        lec = LEC(L("listar", f"auriculares para {valor}", "auriculares", filtros=[F("uso", valor)]))
        _, bloques, _ = _resolver(lec, {}, "x")
        t = _texto(bloques)
        assert "No tengo" not in t and "no lo puedo confirmar" in t and "JBL" in t


def test_una_marca_que_no_esta_es_no_hay():
    lec = LEC(L("listar", "mouse marca Zorglub", "mouse", filtros=[F("marca", "Zorglub")]))
    _, bloques, _ = _resolver(lec, {}, "x")
    assert "No tengo mouse" in _texto(bloques)


def test_comprar_con_una_pregunta_para_aclarar_no_anota():
    lec = LEC(L("comprar", "me llevo uno", "mouse", mostrados=[1], reparto=[R(1)], aclarar="¿Cuál de los dos te llevás?"))
    ficha, bloques, _ = _resolver(lec, {"mostrado": PEDIDO["mostrado"]}, "me llevo uno")
    assert ficha["lineas"] == [] and "¿Cuál de los dos te llevás?" in _texto(bloques)


def test_el_equipo_del_cliente_lista_solo_con_un_filtro_de_la_tienda():
    lec = LEC(L("compatibilidad", "la placa mas potente que aguante mi fuente de 550", "placa de video",
                filtros=[F("fuente_recomendada_w", mx=550)], equipo_del_cliente="fuente de 550 watts"))
    _, bloques, _ = _resolver(lec, {}, "x")
    t = _texto(bloques)
    assert "no puedo confirmar" in t and "Dual RTX 4060" in t
    lec = LEC(L("compatibilidad", "que memoria le sirve a mi notebook", "memoria ram", equipo_del_cliente="notebook"))
    _, bloques, _ = _resolver(lec, {}, "x")
    assert "DDR4" not in _texto(bloques)


def test_toda_la_tienda_sin_criterio_da_los_rubros():
    lec = LEC(L("listar", "que tipo de productos venden", "toda la tienda"))
    _, bloques, _ = _resolver(lec, {}, "x")
    assert _texto(bloques).startswith("La tienda vende:")


def test_un_modelo_que_no_existe_se_dice_y_no_se_anota():
    lec = LEC(L("comprar", "el ZX9999", "mouse", nombrados=["ZX9999"], reparto=[R(1)]))
    ficha, bloques, _ = _resolver(lec, {}, "x")
    assert ficha["lineas"] == [] and "No encontré «ZX9999»" in _texto(bloques)


def test_un_mostrado_que_no_existe_se_ignora():
    lec = LEC(L("consultar", "el 40", "mouse", mostrados=[40], datos=["precio"]))
    ficha, _, _ = _resolver(lec, PEDIDO, "x")
    assert ficha["lineas"] == PEDIDO["lineas"]


def test_el_nombre_con_su_codigo_elige_el_modelo_y_no_el_parecido():
    lec = LEC(L("consultar", "la Kingston Fury Beast DDR4 16GB", "memoria ram",
                nombrados=["Kingston Fury Beast DDR4 16GB"], datos=["precio"]))
    _, bloques, _ = _resolver(lec, {}, "x")
    assert "Fury Beast DDR4 3200 16GB" in _texto(bloques) and "DDR5" not in _texto(bloques)


def test_una_dependencia_en_circulo_no_cuelga_el_turno():
    a = L("listar", "a", "mouse", depende_de="L2")
    b = L("listar", "b", "teclado", depende_de="L1")
    _, bloques, _ = _resolver(LEC(a, b), {}, "x")
    assert len(bloques) == 2


def test_una_lectura_vacia_no_deja_al_cliente_sin_respuesta():
    texto, _ = FI.redactar("hola", [], [], lambda *a: {"texto": ""})
    assert texto


# ---------------------------------------------------------------- la plata

def test_setenta_transferencia_y_el_resto_sin_medio_lleva_el_descuento():
    t = FI.bloque_cuentas(PEDIDO["lineas"], [{"medio": "transferencia", "porcentaje": 70},
                                            {"medio": None, "porcentaje": 30}])
    assert "de descuento" in t and "medio a definir" in t


def test_el_total_que_dijo_el_cliente_se_compara_con_el_pedido_entero():
    lec = LEC(L("comprar", "el teclado va a concordia", "teclado", reparto=[R(1, "Concordia")]), total=7)
    seis = {"lineas": [dict(PEDIDO["lineas"][0], cantidad=6)]}
    _, bloques, _ = _resolver(lec, seis, "En realidad son 7 articulos el teclado va a concordia")
    assert "Me dijiste" not in _texto(bloques)
    _, bloques, _ = _resolver(lec, PEDIDO, "En realidad son 7 articulos el teclado va a concordia")
    assert "Me dijiste 7 artículos y anoté 3" in _texto(bloques)


# ---------------------------------------------------------------- la redaccion

def test_la_redaccion_con_numeros_fuera_de_los_bloques_vuelve_y_si_no_sale_el_armado():
    bloques = [{"tipo": "linea", "texto": "Logitech G305 Lightspeed: $80.500."}]
    vistas = []

    def llamar(entrada, *a):
        vistas.append(entrada)
        return {"texto": "Te lo dejo en 80 mil.\n\n{{B1}}"}
    texto, det = FI.redactar("cuanto sale", [], bloques, llamar)
    assert det["redaccion"] == "armado" and texto == bloques[0]["texto"] and len(vistas) == FI.VUELTAS + 1
    assert "numeros" in vistas[1]


def test_la_redaccion_que_pierde_un_bloque_no_pasa():
    bloques = [{"tipo": "linea", "texto": "uno"}, {"tipo": "linea", "texto": "dos"}]
    texto, det = FI.redactar("x", [], bloques, lambda *a: {"texto": "Listo.\n\n{{B1}}"})
    assert det["redaccion"] == "armado" and "dos" in texto


def test_la_redaccion_buena_pone_los_bloques_tal_cual():
    bloques = [{"tipo": "linea", "texto": "Logitech G305 Lightspeed: $80.500."}]
    texto, det = FI.redactar("x", [], bloques, lambda *a: {"texto": "Mirá, te cuento.\n\n{{B1}}"})
    assert det["redaccion"] == "luna" and texto == "Mirá, te cuento.\n\nLogitech G305 Lightspeed: $80.500."


# ---------------------------------------------------------------- las 89 charlas con la lectura perfecta

def _correr(cid):
    """La charla entera por FI.turno, con la lectura perfecta y los M y R pasados a numero como los veria Luna."""
    import re
    vara = {c["id"]: c for c in json.load(open(os.path.join(AQUI, "..", "banco_pruebas", "vara_58.json"),
                                              encoding="utf-8"))["charlas"]}
    estado, salidas = {}, []
    for i, t in enumerate(vara[cid]["turnos"]):
        def llamar(entrada, sistema=None, esquema=None, nombre="ficha", i=i):
            if nombre != "ficha":
                ids = re.findall(r"^B(\d+):", entrada.split("<bloques>", 1)[-1], re.M)
                return {"texto": "Te cuento.\n\n" + "\n\n".join("{{B%s}}" % x for x in ids)}
            lec = json.loads(json.dumps(LECTURAS[cid][i]))
            mos = re.findall(r"^M(\d+): (.+)$", entrada.split("<mostrado>")[1].split("</mostrado>")[0], re.M)
            ren = re.findall(r"^R(\d+): (.+)$", entrada.split("<pedido_anotado>")[1].split("</pedido_anotado>")[0], re.M)

            def num(pat, filas):
                p, _, k = str(pat).partition("#")
                hall = [int(a) for a, b in filas if p.lower() in b.lower()]
                return hall[int(k or 1) - 1] if len(hall) >= int(k or 1) else None
            for l in lec["lineas"]:
                l["mostrados"] = [x for x in (num(m, mos[::-1]) for m in l["mostrados"]) if x is not None]
            for o in lec["operaciones"]:
                o["renglon"] = num(o["renglon"], ren) if o["renglon"] is not None else None
            return lec
        res = FI.turno(t["texto"], estado, llamar)
        estado = res["estado"]
        salidas.append(res)
    return salidas


@pytest.mark.parametrize("cid", sorted(LECTURAS))
def test_cada_charla_corre_entera_sin_error_y_con_respuesta(cid):
    for res in _correr(cid):
        assert res["texto"].strip()
        assert not any(v.get("error") for v in res["detalle"]["resultados"].values())


def _unidades(res):
    return sorted((r["rubro"], r["cantidad"], r["destino"]) for r in res["ficha"]["lineas"])


def test_k16_el_carrito_que_cambia_turno_a_turno():
    s = _correr("K16")
    assert [sum(r["cantidad"] for r in x["ficha"]["lineas"]) for x in s] == [3, 2, 3]
    assert {r["destino"] for r in s[2]["ficha"]["lineas"]} == {"Rosario"}


def test_k21_siete_articulos_en_tres_destinos_hasta_el_cierre():
    s = _correr("K21")
    final = s[-1]["ficha"]["lineas"]
    cuenta = {}
    for r in final:
        cuenta[r["rubro"]] = cuenta.get(r["rubro"], 0) + r["cantidad"]
    assert cuenta == {"auriculares": 2, "mouse": 2, "memoria ram": 2, "teclado": 1}
    assert all(r["destino"] for r in final)
    # FICHA 134 defecto 5: con el 30 por ciento sin medio no se cierra, se pregunta el medio
    assert "Pedido confirmado" not in s[-1]["texto"] and "¿con qué medio pagás el 30%?" in s[-1]["texto"]


def test_las_consultas_no_anotan_nada():
    for cid in ("C01", "C02", "C03", "C04", "C09", "C17", "C49", "C52"):
        assert all(not x["ficha"]["lineas"] for x in _correr(cid)), cid



# ---------------------------------------------------------------- lo visto con Luna de a diez, 13-dic, cerrada_e a g

def test_sumar_el_mismo_producto_va_al_mismo_renglon():
    lec = LEC(L("comprar", "sumame 3 de esos", "mouse", mostrados=[1], filtros=[F("color", "Negro")], reparto=[R(3)]))
    ficha, _, _ = _resolver(lec, PEDIDO, "sumame 3 de esos")
    assert [r["cantidad"] for r in ficha["lineas"]] == [5]


def test_listar_sin_orden_pone_primero_lo_que_no_vio():
    vistos = [{"n": i + 1, "id": f"mouse | Logitech | {m}"} for i, m in enumerate(["M170", "M220 Silent"])]
    lec = LEC(L("listar", "pasame otras opciones", "mouse"))
    _, bloques, _ = _resolver(lec, {"mostrado": vistos}, "pasame otras opciones")
    assert "M170" not in _texto(bloques)
    lec = LEC(L("listar", "el mas barato", "mouse", o={"orden": {"campo": "precio", "sentido": "asc"}, "cuantos": 1}))
    _, bloques, _ = _resolver(lec, {"mostrado": vistos}, "el mas barato")
    assert "Genius DX-110" in _texto(bloques)


def test_el_equipo_del_cliente_dicho_con_un_valor_de_la_tienda_se_verifica():
    lec = LEC(L("compatibilidad", "le sirve a mi placa DDR5", "memoria ram", nombrados=["Kingston Fury Beast DDR4 16GB"],
                filtros=[F("conecta_por", "ranura_ddr5")], equipo_del_cliente="placa DDR5"),
              dict(L("listar", "que otra hay", "memoria ram", filtros=[F("conecta_por", "ranura_ddr5")]),
                   condicion={"tipo": "si_no_cumple", "linea": "L1", "monto": None}, depende_de="L1"))
    _, bloques, _ = _resolver(lec, {}, "x")
    t = _texto(bloques)
    assert "«conexión ranura ddr5»: no" in t and "DDR5 5600" in t


def test_si_no_cumple_sin_poder_confirmar_lista_pero_no_compra():
    base = L("compatibilidad", "si no le sirve a mi pc", "memoria ram", nombrados=["Kingston Fury Beast DDR4 16GB"],
             equipo_del_cliente="pc")
    cond = {"tipo": "si_no_cumple", "linea": "L1", "monto": None}
    _, bloques, _ = _resolver(LEC(base, dict(L("listar", "que otra hay", "memoria ram"), condicion=cond)), {}, "x")
    assert "Memoria ram: tengo" in _texto(bloques)
    ficha, _, _ = _resolver(LEC(base, dict(L("comprar", "comprame otra", "memoria ram", reparto=[R(1)]), condicion=cond)),
                            {}, "x")
    assert ficha["lineas"] == []


def test_dos_lineas_con_el_mismo_id_no_se_pisan():
    lec = LEC(L("listar", "parlantes", "parlante"), L("listar", "webcams", "webcam"))
    for l in lec["lineas"]:
        l["id"] = "L1"
    _, bloques, _ = _resolver(lec, {}, "x")
    assert "Parlante:" in _texto(bloques) and "Webcam:" in _texto(bloques)


def test_compatibilidad_sobre_varios_mostrados_evalua_todos():
    vistos = [{"n": 1, "id": "auriculares | Redragon | Zeus X"}, {"n": 2, "id": "auriculares | Logitech | G435"}]
    lec = LEC(L("compatibilidad", "alguno sirve para la play 5", "auriculares", mostrados=[1, 2],
                filtros=[F("plataformas", "ps5")]))
    _, bloques, _ = _resolver(lec, {"mostrado": vistos}, "x")
    t = _texto(bloques)
    assert "Zeus X" in t and "G435" in t


# ---------------------------------------------------------------- el envio, con la tabla de la tienda

def test_el_envio_de_la_ficha_usa_la_tabla_de_la_tienda_como_el_cotizador(monkeypatch):
    """La tabla de la tienda en Firestore pisa a config, como en `calculadora.cotizar_envio`. Hasta el 13-dic la ficha
    leia solo config y cobraba 6.000 a Cordoba, Rosario y Concordia; la tienda cobra 7.500, 7.000 y 6.500."""
    from app.core.formulario.otras import envio as _envio
    from app.storage import firestore_client as fc
    from banco_pruebas import sim_firestore
    # solo en esta prueba, la config de la tienda grabada de produccion, `fixtures/config_prod.json`
    monkeypatch.setattr(fc, "get_config", lambda key, default=None, tienda_id=None: sim_firestore._CONFIG.get(key, default))
    assert [_envio(d, 1000) for d in ("Córdoba capital", "Rosario", "Concordia", "Posadas")] == [7500, 7000, 6500, 10000]

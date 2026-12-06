"""LAS AFIRMACIONES DE LUNA, CADA CLASE CON SU PRUEBA POR CODIGO — FICHA 125, 5-dic-2026.

Sin modelo y sin red: el turno del banco, `agente.turno_d`, con un modelo de mentira, y los verificadores por clase sobre
respuestas grabadas. Los vectores se reemplazan por ceros: las busquedas de estas pruebas encuentran por el nombre del
modelo, no por significado.
"""
import json
import os
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(RAIZ, "banco_pruebas", "flujo", "herramientas")
sys.path.insert(0, H)


@pytest.fixture(scope="module")
def A():
    import buscador as B
    import agente
    dim = len(B.V.indice(B.TIENDA)[1]) // len(B.V.indice(B.TIENDA)[0])
    antes = B.precargar, B._vector, B.cache_del_arnes, dict(B._CACHE)
    B.precargar = lambda textos: None
    B._vector = lambda t: [0.0] * dim
    B.cache_del_arnes = lambda: None
    yield agente
    B.precargar, B._vector, B.cache_del_arnes = antes[:3]
    B._CACHE.clear()
    B._CACHE.update(antes[3])


def _final(archivo, clave):
    for r in map(json.loads, open(os.path.join(H, archivo), encoding="utf-8")):
        if r["clave"] == clave:
            return r["final"]
    raise KeyError(clave)


def test_el_turno_con_el_modelo_roto_termina_siempre_sin_inventar(A, capsys):
    """Los diecinueve casos de `agente.py --rota`; desde el 6-dic, tres de C1 y del orden sin columna. Entre ellos los de la FICHA 125: la linea faltante repetida sale por la
    forzada y no vacia, la negacion falsa repetida se retira por codigo, y el producto cambiado por otro vuelve a Luna."""
    A.rota()
    salida = capsys.readouterr().out
    malos = [l for l in salida.splitlines() if l.startswith("MAL")]
    assert "19 de 19" in salida, malos


def test_e1_caza_el_nombrado_cambiado_por_otro(A):
    """R5 D004: el cliente nombro la IdeaPad 3 Ryzen 7, la tienda la tiene, y Luna ofrecio la LOQ 15."""
    rech = A.validar_nombrados(_final("calibrar_R5.jsonl", "D004|0"))
    assert [d for d, _ in rech] == ["E1"] and "IdeaPad 3 Ryzen 7" in rech[0][1]


@pytest.mark.parametrize("archivo,clave", [
    ("calibrar_R6.jsonl", "D004|0"),   # ofrece la IdeaPad 3 Ryzen 7 que nombro
    ("calibrar_R5.jsonl", "P116|0"),   # nombro dos, el G305 y el G203, y Luna eligio uno
    ("luna_54_L1.jsonl", "D024|0"),    # "Bluetooth" es un dato de la ficha, no un modelo
])
def test_e1_no_marca_lo_que_esta_bien(A, archivo, clave):
    assert A.validar_nombrados(_final(archivo, clave)) == []


def _filtro(campo, valor=None, mn=None, mx=None, niega=False):
    return {"campo": campo, "valor": valor, "min": mn, "max": mx, "niega": niega}


def test_e2_caza_las_negaciones_falsas_grabadas(A):
    """R1 D001, "modulos de 16 GB, no kits de 2x8", y R1 P120, "no puedo confirmarte un articulo que no sea fabricado
    alli": la tienda tiene modulos de 8 GB y articulos fabricados fuera de China."""
    kits = {"dice": "las opciones listadas son módulos individuales de 16 GB, no kits de 2x8", "modelo": "", "texto": "",
            "rubro": "memoria ram", "filtros": [_filtro("capacidad_gb", mn=8, mx=8)]}
    origen = {"dice": "No puedo confirmarte por ahora un artículo que no sea fabricado allí.", "modelo": "", "texto": "",
              "rubro": "", "filtros": [_filtro("origen", "China", niega=True)]}
    for ng in (kits, origen):
        rev, rech = A.juzgar_negacion(ng, "Te ofrezco la Kingston Fury Beast DDR4 3200 16GB. " + ng["dice"])
        assert rev["juicio"] == "falsa" and rech[0] == "D6", rev


def test_e2_no_marca_lo_que_presenta_la_respuesta(A):
    """Las falsas alarmas de V1: repetir la exclusion del cliente, R6 P107, y una frase que presenta productos de la misma
    busqueda, R3 D037. Lo que la respuesta presenta, en el texto o en los ids de sus lineas, no refuta."""
    jbl = {"dice": "con cable y que no sean JBL", "modelo": "", "texto": "", "rubro": "auriculares",
           "filtros": [_filtro("conexion", "con cable"), _filtro("marca", "JBL", niega=True)]}
    texto = "Dale: con cable y que no sean JBL. Te paso el Redragon Zeus X y el HyperX Cloud Stinger 2."
    assert A.juzgar_negacion(jbl, texto)[1] is None
    qhd = {"dice": "hay dos modelos de 32 pulgadas con resolución QHD (no 4K).", "modelo": "", "texto": "",
           "rubro": "monitor", "filtros": [_filtro("pulgadas", mn=32, mx=32), _filtro("resolucion", "QHD 2560x1440")]}
    ofrecidos = {"monitor | LG | 32GN600", "monitor | Samsung | Odyssey G5 32"}
    assert A.juzgar_negacion(qhd, "Como opciones más cercanas, " + qhd["dice"], ofrecidos)[1] is None


def test_e1_sin_falsas_alarmas_en_lo_grabado(A):
    """Sobre todas las respuestas grabadas del banco, E1 marca solo R5 D004. Alcance: lo grabado al 5-dic."""
    import glob
    marcadas, n = [], 0
    for f in sorted(glob.glob(os.path.join(H, "*.jsonl"))):
        for r in map(json.loads, open(f, encoding="utf-8")):
            if isinstance(r.get("final"), dict):
                n += 1
                if A.validar_nombrados(r["final"]):
                    marcadas.append((os.path.basename(f), r["clave"]))
    assert n >= 800, n
    assert ("calibrar_R5.jsonl", "D004|0") in marcadas
    assert len(marcadas) <= 2, marcadas


def _turno(archivo, clave):
    for r in map(json.loads, open(os.path.join(H, archivo), encoding="utf-8")):
        if r["clave"] == clave:
            return r
    raise KeyError(clave)


@pytest.mark.parametrize("archivo,caza", [("calibrar_T1.jsonl", True), ("calibrar_T2.jsonl", True),
                                          ("calibrar_T3.jsonl", False)])
def test_n1_la_cuenta_lleva_las_cantidades_de_las_lineas(A, archivo, caza):
    """K07: dos de cada uno a tres destinos. T1 cuenta tres teclados y T2 tres mouse; T3 cuenta dos de cada uno."""
    r = _turno(archivo, "K07|0")
    assert bool(A.validar_cantidades(r["final"], r["traza"])) == caza


def test_n1_no_juzga_una_linea_con_varios_productos_en_la_cuenta(A):
    """T2 P110: "los dos mas baratos" es una linea con dos ids y uno de cada uno en la cuenta."""
    r = _turno("calibrar_T2.jsonl", "P110|0")
    assert A.validar_cantidades(r["final"], r["traza"]) == []


def test_p2_lo_ofrecido_se_ve_con_su_precio(A):
    """T1 P133|5: las lineas ofrecian el mas barato y el mas caro y el texto no los nombraba: el codigo los escribe con su
    precio. Lo que el texto ya nombra, como en T3, no se repite."""
    t1 = A.mostrar_ofrecidos(_turno("calibrar_T1.jsonl", "P133|5")["final"])
    assert "Intel Core i3-12100F: $" in t1 and "Intel Core i9-14900K: $" in t1
    f3 = _turno("calibrar_T3.jsonl", "P133|5")["final"]
    assert A.mostrar_ofrecidos(f3) == f3["texto"].strip()


def test_p2_lo_ofrecido_sale_con_precio_aunque_el_texto_lo_nombre(A):
    """W1 P129|2, "tenes memoria de 16gb, cuanto sale": el texto nombra la Kingston sin monto, porque D5 le cierra los
    montos a Luna. El codigo escribe su precio. Si un renglon ya la nombra con monto, como en el presupuesto de W3 K20,
    no se repite."""
    t = A.mostrar_ofrecidos(_turno("calibrar_W1.jsonl", "P129|2")["final"])
    assert "Kingston Fury Beast DDR4 3200 16GB: $41.000" in t
    f = _turno("calibrar_W3.jsonl", "K20|0")["final"]
    assert A.mostrar_ofrecidos(f) == f["texto"].strip()


@pytest.mark.parametrize("archivo,clave,que", [
    ("calibrar_W2.jsonl", "K20|0", "Fury Beast DDR4 3200 8GB"),  # el id mal escrito: le sugiere el visto
    ("calibrar_W2.jsonl", "P131|9", "busca el producto"),        # ids de turnos anteriores, que no vio
    ("calibrar_T2.jsonl", "D009|0", "suman 10"),                  # el pago de un solo medio al 10 por ciento
    ("calibrar_T1.jsonl", "K07|0", "sin cantidad"),               # cantidad cero, que las cuentas tomaban como uno
])
def test_c1_frena_la_cuenta_mal_pedida_antes_de_correrla(A, archivo, clave, que):
    """C1, 6-dic: sobre las 84 cuentas grabadas, marca estas cuatro del turno con herramientas y ninguna correcta. Antes
    corrian igual con errores y el cliente se quedaba sin presupuesto o con otra cantidad."""
    r = next(x for x in map(json.loads, open(os.path.join(H, archivo))) if x["clave"] == clave)
    vistos, marcas = set(), []
    for t in r["traza"]:
        if t["herramienta"] == "hacer_cuentas":
            marcas += [m for _, m in A.validar_cuentas(t["args"], vistos)]
        vistos |= {f["id"] for f in A.filas_de(t["resultado"] if isinstance(t["resultado"], dict) else {})}
    assert any(que in m for m in marcas), marcas


def test_d1_frena_el_orden_por_una_columna_que_el_rubro_no_trae(A):
    """W1 y W2 D017: las tablets ordenadas por pulgadas, que la fuente no trae, daban cero filas sin aviso."""
    rech, _ = A.validar_busqueda({"rubro": "tablet", "filtros": [], "orden": {"campo": "pulgadas", "sentido": "desc"}})
    assert rech and "no_se_puede_confirmar" in rech[0][1]
    assert A.B.buscar("", "tablet", {}, {"campo": "pulgadas", "sentido": "desc"})["filas"]

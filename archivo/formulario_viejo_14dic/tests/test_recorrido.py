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
        # requisito cambiado el 9-dic con el ok de Martin: si la condicion de la linea dependiente no se cumple, se dice
        # que no hace falta, no "no tengo memoria compatible"; las tres TUF vienen con 16 y la memoria era para la de 8
        assert "no hace falta" in res["texto"] and "No tengo memoria ram compatible" not in res["texto"]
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


G1 = {c: {json.loads(x)["clave"]: json.loads(x)["formulario"] for x in
          open(os.path.join(RAIZ, "banco_pruebas", "formulario", "grabado", c + ".jsonl"), encoding="utf-8")}
      for c in ("G1L1", "G1L2", "G1L3")}


def _tres_g(clave):
    return [R.armar(G1[c][clave]) for c in ("G1L1", "G1L2", "G1L3")]


def test_g066_el_plural_y_el_genero_no_dejan_sin_producto():
    for res in _tres_g("G066"):  # "mouse inalambricos", "memorias negras"
        assert "No tengo mouse" not in res["texto"] and "No tengo memoria ram" not in res["texto"]
        assert "Patriot" in res["texto"]


def test_g093_la_marca_de_dos_palabras_se_respeta():
    for res in _tres_g("G093"):  # "2 SSD Western Digital"
        assert "Ssd: Western Digital" in res["texto"]


def test_g065_el_mismo_producto_a_dos_destinos_se_propone_una_vez():
    for res in _tres_g("G065"):
        assert res["texto"].count("Genius DX-110 y 1 Genius DX-110") == 0
        assert "2 Genius DX-110, 1 a Jujuy, 1 a Trelew" in res["texto"]


def test_las_reglas_sobre_los_300_no_marcan_nada():
    sys.path.insert(0, os.path.join(RAIZ, "banco_pruebas", "formulario"))
    import reglas as RG
    filas = RG.correr()
    mal = {(m, l) for m, l, h, _ in filas if any(p == "mal" for _, p, _ in h)}
    assert len(filas) == 300
    assert not mal, sorted(mal)  # 8-dic: con el material vaciado, los 300 limpios para las reglas


def test_juegos_es_gaming_y_aparte_de_saca_esos_rubros():
    """Martin, 8-dic: "juegos" es gaming para la tienda; "aparte de monitores y placas" los saca de la lista."""
    linea = {"n": 1, "accion": "listar", "cantidad": 1, "rubro": "cualquiera", "nombrado": None, "orden": None,
             "condiciones": [{"campo": "uso", "valor": "juegos", "min": None, "max": None, "niega": False, "dicho": "para juegos"}]}
    assert "Tenemos 8 rubros" in R.armar({"lineas": [linea]})["texto"]
    linea2 = {**linea, "condiciones": [{"campo": "otra", "valor": "Aparte de monitores y placas de videos", "min": None,
                                         "max": None, "niega": False, "dicho": None}]}
    t = R.armar({"lineas": [linea2]})["texto"]
    assert "monitor" not in t and "placa de video" not in t and "notebook" in t


def test_g011_lo_que_la_tienda_tiene_no_se_dice_que_no_se_vende():
    for res in _tres_g("G011"):  # "las 2 fuentes Asus ROG Strix 850W Gold", leida como fuera de la tienda en G1L1 y G1L2
        assert "Strix 850W Gold: no lo vendemos" not in res["texto"] and "Fuente: Asus ROG Strix 850W Gold" in res["texto"]
        assert "Consola: no lo vendemos" in res["texto"]  # "una consola": sin el articulo; con mayuscula desde el 9-dic


def test_g013_y_g025_la_garantia_por_linea_o_por_tema_da_la_misma_respuesta():
    for clave in ("G013", "G025"):
        assert len({res["texto"] for res in _tres_g(clave)}) == 1
    assert "Garantía oficial del fabricante: Genius KB-110X, 24 meses." in _tres_g("G013")[0]["texto"]


def test_g110_negra_y_azul_es_el_valor_entero():
    assert R._valor_de_la_tienda("color", "negra y azul") == "negro y azul"
    for res in _tres_g("G110"):
        assert "No tengo silla gamer" not in res["texto"]


def test_las_reglas_sobre_todo_lo_grabado_no_marcan_nada():
    import reglas as RG
    filas = RG.correr_todo()
    assert len(filas) == 2298
    assert not [(m, l) for m, l, h, _ in filas if any(p == "mal" for _, p, _ in h)]


def test_d004_el_numero_dicho_es_parte_del_modelo_y_lo_que_la_ficha_muestra_no_se_niega():
    for res in _tres("D004|0"):
        assert "Lenovo IdeaPad 3 Ryzen 7 16GB 512GB SSD: $827.000" in res["texto"]
        assert "Slim 5" not in res["texto"]
        assert "windows\": la ficha no lo dice" not in res["texto"].lower()
        assert "ryzen 7\": la ficha no lo dice" not in res["texto"].lower()


def test_p120_no_fabricado_en_china_es_por_pais_aunque_luna_deje_el_valor_vacio():
    for res in _tres("P120|0"):
        t = res["texto"]
        assert "almacenamiento externo" in t
        assert "memoria ram" not in t and "ssd" not in t.lower().split("almacenamiento")[0]
        assert "22 rubros" not in t


def test_el_dato_dos_no_baja_sobre_los_300_generados():
    """El articulo que elige el codigo, contra la tienda, sobre las tres lecturas: 9-dic, con el control de la lectura,
    562, 561 y 563 de 571; y donde Luna leyo bien, el techo del codigo: 542 de 543, 547 de 547 y 546 de 547."""
    import articulo
    for corrida, piso in (("G1L1", 562), ("G1L2", 561), ("G1L3", 563)):
        tot, ok, _, _ = articulo.medir(corrida)
        assert tot == 571 and ok >= piso, (corrida, ok)
    for corrida, piso in (("G1L1", 542), ("G1L2", 547), ("G1L3", 546)):
        tot, ok, _, _ = articulo.medir(corrida, techo=True)
        assert ok >= piso, (corrida, ok)


def test_el_articulo_nombrado_entre_versiones_parecidas():
    """La capacidad dicha elige la version, la palabra del modelo manda y gana el nombre mas completo."""
    casos = [("Crucial Pro ranura_ddr5 Crucial 8", "memoria ram", "Crucial Pro", ["8gb"], "Pro DDR5 5600 8GB"),
             ("Toshiba Canvio Advance Toshiba", "almacenamiento externo", "Toshiba Canvio Advance", ["1000gb", "1tb"],
              "Canvio Advance 1TB"),
             ("Rode NT-USB Mini Rode", "microfono", "Rode NT-USB Mini", [], "NT-USB Mini")]
    for texto, rubro, nombrado, caps, modelo in casos:
        ver, ks = R.identidad(texto, rubro, {}, nombrado, caps)
        assert ver == "exists" and ks[0][2] == modelo, (texto, ver, ks)


def test_el_control_de_la_lectura_saca_el_tope_ajeno_y_recupera_la_capacidad():
    import lectura
    g = [{"g": 1, "pedazo": "una notebook", "que": "notebook", "rubro": "notebook",
          "condiciones": [{"campo": "precio", "max": 114000, "dicho": "que no pase de 114000 pesos"}]},
         {"g": 2, "pedazo": "una webcam que no pase de 114000 pesos", "que": "webcam", "rubro": "webcam",
          "condiciones": [{"campo": "precio", "max": 114000, "dicho": "que no pase de 114000 pesos"}]},
         {"g": 3, "pedazo": "2 SanDisk Ultra Dual Drive de 1 TB", "que": "discos", "rubro": "almacenamiento externo",
          "nombrado": "SanDisk Ultra Dual Drive", "condiciones": []},
         {"g": 4, "pedazo": "auriculares con cancelacion para el avion", "que": "auriculares", "rubro": "auriculares",
          "condiciones": [{"campo": "otra", "dicho": "adaptador para el avion de dos pines"}]},
         {"g": 5, "pedazo": "un adaptador para el avion de dos pines", "que": "adaptador", "rubro": "fuera",
          "condiciones": []}]
    preguntas = lectura.control_de_lectura(g)
    assert len(preguntas) == 1 and "webcam" in preguntas[0] and "notebook" in preguntas[0]
    assert g[0]["condiciones"] == [] and len(g[1]["condiciones"]) == 1
    assert g[2]["capacidades"] == ["1000gb", "1tb"]
    assert len(g[3]["condiciones"]) == 1  # lo que no es tope no se mueve: puede estar dicho con otras palabras


def test_d009_el_modelo_elegido_tiene_las_unidades_pedidas_y_usb_es_cualquier_usb():
    """20 auriculares USB con microfono y 20 webcams: el Zeus X tiene 18 y la FaceCam 16. Se elige uno que tenga las 20,
    se dice cuantas tiene el mas barato, y "USB" escrito asi no deja sin auriculares a la lectura RA2."""
    import buscador as B
    for res in _tres("D009|0"):
        props = res["estado"]["propuesta"]
        assert {p["rubro"] for p in props} == {"auriculares", "webcam"}
        for p in props:
            assert B.FUENTE[tuple(p["id"].split(" | "))]["stock"] >= p["cantidad"] == 20
        assert "hay 18 unidades" in res["texto"] and "hay 16 unidades" in res["texto"]
        assert "No tengo auriculares" not in res["texto"]


def test_k20_lo_que_queda_sin_destino_entra_en_la_cuenta_y_se_pregunta():
    """Dos auriculares y uno solo tiene destino: el otro no puede salir de la cuenta sin aviso. 2 auriculares, 2 mouse y
    2 memorias, mas el teclado si la lectura lo suma: los productos nunca dan menos que lo pedido."""
    for c, res in zip(("RA1", "RA2", "RA3"), _tres("K20|0")):
        cuenta = next(b for b in res["bloques"] if b.get("tipo") == "cuentas")["cuentas"]
        pedido = 2 * 57500 + 2 * 8500 + 2 * 34500
        assert cuenta["total_productos"] >= pedido, c
        assert "sin destino todavía" in res["texto"], c


def _todo_lo_grabado():
    """Cada formulario grabado de todas las corridas, con su respuesta: la clase se mide en todo, no en el caso."""
    import glob
    for f in sorted(glob.glob(os.path.join(RAIZ, "banco_pruebas", "formulario", "grabado", "*.jsonl"))):
        for x in open(f, encoding="utf-8"):
            d = json.loads(x)
            if d.get("formulario") and d["formulario"].get("lineas"):
                yield os.path.basename(f), d.get("clave"), d["formulario"], R.armar(d["formulario"])


def test_clase_nada_se_cotiza_por_encima_del_stock_sin_decirlo():
    """En todas las lecturas grabadas, 2229 formularios: lo propuesto o anotado nunca pasa el stock de la fuente sin que la
    respuesta diga cuantas unidades hay. El 9-dic, antes del arreglo, eran 85."""
    import buscador as B
    malos, n = [], 0
    for corrida, clave, form, res in _todo_lo_grabado():
        n += 1
        por = {}
        for p in res["estado"]["propuesta"] + res["estado"]["pedido"]:
            por[p["id"]] = por.get(p["id"], 0) + p["cantidad"]
        for i, c in por.items():
            k = tuple(i.split(" | "))
            if k in B.FUENTE and B.FUENTE[k]["stock"] < c and "unidad" not in res["texto"]:
                malos.append((corrida, clave, i, c))
    assert n > 2000 and not malos, (n, malos[:5])


def test_clase_la_cuenta_por_destinos_no_da_menos_que_lo_pedido_sin_avisar():
    """En todas las lecturas con destinos: la cuenta no puede dar menos que una unidad del producto mas barato elegido por
    cada unidad pedida, salvo que la respuesta diga que algo no esta, pregunte cual o pregunte a donde va. El 9-dic,
    antes del arreglo, K20 en R1 y RC dejaba afuera lo consultado cuando habia algo pedido."""
    import buscador as B
    malos, n = [], 0
    avisos = ("sin destino", "¿A dónde", "¿Cuál querés?", "No tengo", "no lo tengo")
    for corrida, clave, form, res in _todo_lo_grabado():
        if not any(l.get("destino") for l in form["lineas"]):
            continue
        cuenta = next((b["cuentas"] for b in res["bloques"] if b.get("tipo") == "cuentas"), None)
        precios = [B.fila(tuple(i.split(" | ")))["precio"] for b in res["bloques"]
                   if b.get("tipo") == "producto" for i in b.get("elegidos") or []]
        if not cuenta or not precios:
            continue
        n += 1
        pide = sum(l.get("cantidad") or 1 for l in form["lineas"] if l.get("rubro") not in ("fuera", "cualquiera", None)
                   and l.get("accion") not in ("quitar", "listar"))
        if cuenta["total_productos"] < min(precios) * pide and not any(a in res["texto"] for a in avisos):
            malos.append((corrida, clave))
    assert n > 500 and not malos, (n, malos[:5])


def test_el_guardian_del_redactor_sobre_todo_lo_grabado():
    """Las clases de escritura del guardian, `banco_pruebas/formulario/guardian.py`, sobre cada formulario grabado de
    todas las corridas, 2277 respuestas el 9-dic. En cero: huecos sin llenar o nombres internos, montos que no salen de
    la fuente ni de la cuenta, frases repetidas, concordancia, forma y contradicciones. "La ficha no lo dice" tiene
    techo: 140 respuestas el 9-dic, eran 189 antes de no decirlo de lo que la ficha si tiene; solo baja."""
    import guardian as G
    por, n = G.correr()
    assert n > 2200
    for c in ("hueco", "monto", "repetido", "concordancia", "forma", "contradiccion"):
        assert not por[c], (c, por[c][:3])
    assert len({(x[0], x[1]) for x in por["no_lo_dice"]}) <= 140


def test_d006_la_condicion_con_un_modelo_no_decide_que_algo_no_hace_falta():
    """D006, "si para la 3060 hace falta comprar fuente": el 3060 es un modelo de placa, no un valor de la fuente. El
    9-dic una primera version del condicional dijo "la fuente no hace falta" con la placa que pide 550W y el cliente con
    una de 500W. En todo lo grabado, la condicion no cumplida solo se decide con un numero que el cliente dijo para esa
    misma columna."""
    import guardian as G
    for corrida, clave, form in G.casos():
        if clave.startswith("D006"):
            assert "no hace falta" not in R.armar(form)["texto"], corrida

"""La condicion libre contra las fichas, `banco_pruebas/formulario/libre.py`, sin modelo: sobre las decisiones grabadas
en `grabado/libre.json` y las lecturas reales RK1 a RK3.

1. Toda cita grabada esta, literal, en la ficha del producto que respalda: sin cita no se afirma nada.
2. En cada lectura real donde la condicion libre filtro, el producto elegido es uno de los citados. Con el codigo
   anterior, que no filtraba, falla: D004 "que no haga ruido al hacer click" elegia el Logitech M170.
"""
import json
import os
import sys

AQUI = os.path.join(os.path.dirname(__file__), "..", "banco_pruebas", "formulario")
sys.path.insert(0, AQUI)
os.environ.pop("LIBRE_CON_MODELO", None)  # nunca llama al modelo

import libre as L  # noqa: E402
import buscador as B  # noqa: E402


def _grabado():
    return json.load(open(os.path.join(AQUI, "grabado", "libre.json"), encoding="utf-8"))


def test_cada_cita_grabada_esta_en_su_ficha():
    citas = 0
    for clave, d in _grabado().items():
        for c in d["ok"]:
            k = tuple(x.strip() for x in c["id"].split("|"))
            assert k in B.FUENTE, (clave, c["id"])
            assert L.n(c["cita"]) in L.n(L.ficha_de(k)), (clave, c)
            citas += 1
    print(f"\n{citas} citas, todas en su ficha, de {len(_grabado())} decisiones")
    assert citas >= 5


def test_lo_filtrado_por_la_condicion_libre_es_lo_que_se_elige():
    import formulario as F
    import lectura as LE
    import respuesta as R
    ms = F.mensajes()
    vistos = 0
    for c in ("RK1", "RK2", "RK3"):
        for linea in open(os.path.join(AQUI, "grabado", c + ".jsonl"), encoding="utf-8"):
            rec = json.loads(linea)
            form = LE.resolver(json.loads(json.dumps(rec["lectura"])), ms[rec["clave"]])
            for x in form.get("lineas") or []:
                if not x.get("sin_cubrir") or x.get("nombrado") or x.get("rubro") in ("cualquiera", "fuera"):
                    continue
                r = R.resolver_linea(x)
                for pedido, d, citas in r.get("libre") or []:
                    if d["como"] == "filtrar" and r["elegidos"]:
                        assert set(r["elegidos"]) <= set(citas), (c, rec["clave"], pedido, r["elegidos"])
                        vistos += 1
    print(f"\n{vistos} lineas reales filtradas por la condicion libre, todas eligen un producto citado")
    assert vistos >= 2

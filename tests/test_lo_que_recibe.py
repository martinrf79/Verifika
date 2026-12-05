"""LO QUE RECIBE EL MODELO ESTA COMPLETO — 5-dic-2026, a pedido de Martin.

Antes de medir un modelo, la informacion que le llega tiene que ser completa: cada columna con su significado y su unidad,
cada herramienta con una descripcion y un ejemplo, la FAQ por temas de la tienda, el bloque de memoria y el orden de
Anthropic. Los controles viven en `banco_pruebas/flujo/herramientas/lo_que_recibe.py`, cada uno con su regla de
`arquitectura/REFERENCIAS_ANTHROPIC.md`. Sin modelo y sin gasto.
"""
import os
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "banco_pruebas", "flujo", "herramientas"))


@pytest.mark.xfail(strict=True, reason="PLAN: el paso 3 del 5-dic, el indice con significados, las herramientas "
                                       "descriptas, la FAQ por temas y el bloque de memoria")
def test_lo_que_recibe_el_modelo_esta_completo():
    import lo_que_recibe as R
    mal = R.controles()
    columnas = len(R.mostradas())
    assert columnas >= 30, f"solo {columnas} columnas revisadas"
    assert mal == [], f"{len(mal)} problemas sobre {columnas} columnas y las herramientas: {mal[:10]}"

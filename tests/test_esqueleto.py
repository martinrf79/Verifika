"""EL ESQUELETO NO SE QUEDA ATRAS — 4-dic-2026, a pedido de Martin.

`arquitectura/ESQUELETO.md` es la vista del sistema entero que lee cada sesion antes de proponer. Estas pruebas hacen que
no quede descolgado del codigo:

  herramientas  cada herramienta que recibe la Luna del banco esta nombrada en el esqueleto.
  memoria       cada campo de `memoria_agente` esta nombrado en el esqueleto.
  archivos      cada ruta entre comillas invertidas que nombra existe; `<tienda>` se lee como la tienda del banco.
"""
import os
import re

from app.core.flujo.agente import MEMORIA

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESQ = open(os.path.join(RAIZ, "arquitectura", "ESQUELETO.md"), encoding="utf-8").read()
AGENTE = open(os.path.join(RAIZ, "banco_pruebas", "flujo", "herramientas", "agente.py"), encoding="utf-8").read()
TIENDA = "verifika_prod"


def test_cada_herramienta_de_luna_esta_en_el_esqueleto():
    nombres = set(re.findall(r'"name": "([a-z_]+)"', AGENTE)) - {"x"}
    assert len(nombres) >= 5, nombres
    faltan = sorted(h for h in nombres if h not in ESQ)
    assert faltan == [], f"sumalas a la seccion 4 del esqueleto: {faltan}"


def test_cada_campo_de_la_memoria_esta_en_el_esqueleto():
    faltan = sorted(c for c in MEMORIA if not re.search(rf"\b{c}\b", ESQ))
    assert faltan == [], f"sumalos a la seccion 3 del esqueleto: {faltan}"


def test_cada_archivo_nombrado_existe():
    rutas = [r.replace("<tienda>", TIENDA) for r in re.findall(r"`([^`\s]+)`", ESQ)]
    datos = os.path.join(RAIZ, "data", "clientes", TIENDA)
    revisadas, faltan = 0, []
    for r in rutas:
        if "/" in r:
            p = os.path.join(RAIZ, r)
        elif re.search(r"\.(csv|json)$", r):
            p = os.path.join(datos, r)
        else:
            continue
        revisadas += 1
        if not os.path.exists(p):
            faltan.append(r)
    assert revisadas >= 10, f"solo {revisadas} rutas revisadas"
    assert faltan == [], f"el esqueleto nombra archivos que no existen: {faltan}"

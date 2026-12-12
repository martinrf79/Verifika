"""EL BANCO USA EL FORMULARIO DE APP, 12-dic-2026.

El formulario, la lectura, el consenso, la respuesta, lo libre, la redaccion, el buscador, otras y la fuente viven en
`app/core/formulario`. En sus lugares viejos del banco queda un archivo de cuatro lineas que llama a `modulo`: el banco
los sigue importando por su nombre corto, `import respuesta`, y recibe el mismo modulo de app, el mismo objeto, asi
que cambiar una funcion desde el banco la cambia para todos, como antes.

Lo que es solo del banco, la linea de comandos, los informes, el archivo de vectores y las decisiones grabadas, esta en
el archivo `NOMBRE_banco.py` al lado de cada uno y se agrega al modulo de app al cargarlo. En produccion no se carga.
"""
import importlib
import os
import sys

BANCO = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BANCO)
CARPETA = {"buscador": "flujo/herramientas", "fuente": "flujo/conceptos", "otras": "flujo/herramientas",
           "formulario": "formulario", "lectura": "formulario", "consenso": "formulario", "respuesta": "formulario",
           "libre": "formulario", "redaccion": "formulario"}
for _p in (os.path.join(BANCO, "flujo", "conceptos"), os.path.join(BANCO, "flujo", "herramientas"),
           os.path.join(BANCO, "formulario"), REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _cargar(nombre):
    m = importlib.import_module("app.core.formulario." + nombre)
    if getattr(m, "AQUI_BANCO", None):
        return m
    m.AQUI_BANCO = os.path.join(BANCO, CARPETA[nombre])
    if nombre == "buscador":
        m.CACHE = os.path.join(m.AQUI_BANCO, "consultas.json.gz")
    if nombre == "libre":
        m.GRABADO = os.path.join(m.AQUI_BANCO, "grabado", "libre.json")
    extra = os.path.join(m.AQUI_BANCO, nombre + "_banco.py")
    if os.path.exists(extra):
        with open(extra, encoding="utf-8") as f:
            exec(compile(f.read(), extra, "exec"), m.__dict__)
    sys.modules.setdefault(nombre, m)
    return m


def modulo(nombre):
    """El modulo de app con lo del banco agregado. Carga los nueve juntos, el buscador primero con su archivo de
    vectores, para que ninguno vea al otro a medio armar."""
    for n in CARPETA:
        _cargar(n)
    return sys.modules["app.core.formulario." + nombre]

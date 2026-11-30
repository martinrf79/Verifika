"""EL ARNES ANTES QUE EL MODELO: LA HERRAMIENTA DE CATALOGO CON LAS BUSQUEDAS CORRECTAS (30-nov-2026). FICHA 115.

Diez mensajes dificiles de la clasificacion, que cubren las dependencias: una parte que se refiere a otra, una restriccion
compartida, una condicional, algo del cliente. Por cada linea de su oro con productos que sirven, la busqueda que haria un
agente correcto, escrita a mano antes de correr con Luna. Si el producto que sirve no vuelve entre las filas, la falla
es de la herramienta y se arregla antes de probar el modelo: asi un error de la configuracion no se cuenta como error del
metodo. Las lineas que el oro da como no hay no se miden aca: ahi lo correcto lo decide el modelo mirando las filas.

    python3 banco_pruebas/flujo/herramientas/probar_catalogo.py
"""
import importlib.util, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import buscador as CA  # noqa: E402

_spec = importlib.util.spec_from_file_location("ficha_medir", os.path.join(AQUI, "..", "ficha", "medir.py"))
M = importlib.util.module_from_spec(_spec)
_argv, sys.argv = sys.argv, ["x"]
_spec.loader.exec_module(M)
sys.argv = _argv
import oro  # noqa: E402

ORO = {**oro.ORO, **oro.ORO_VAL}
SIN_CABLE = ["bluetooth", "receptor_usb"]
BARATO = {"campo": "precio", "sentido": "asc"}
MESSAGES = ["D002|0", "D011|0", "D015|0", "D017|0", "D020|0", "D028|0", "D033|0", "D035|0", "K07|0", "D019|0"]

# (mensaje, linea del oro, busqueda)
BUSQUEDAS = [
    ("D002|0", 0, dict(texto="logitech m170", rubro="mouse", filtros={"color": "Negro"})),
    ("D002|0", 2, dict(rubro="teclado", filtros={"conecta_por_no": SIN_CABLE}, orden=BARATO)),
    # depende de la linea 0: la marca del mouse que salio, Logitech
    ("D002|0", 3, dict(texto="teclado inalambrico", rubro="teclado",
                       filtros={"marca": "Logitech", "conecta_por": SIN_CABLE})),
    ("D011|0", 0, dict(texto="rtx 4070 super", rubro="placa de video")),
    ("D011|0", 1, dict(texto="rx 7800 xt", rubro="placa de video")),
    ("D015|0", 0, dict(texto="asus tuf gaming f15 rtx 4050", rubro="notebook")),
    ("D017|0", 0, dict(rubro="tablet", orden=BARATO)),
    # depende del cliente: va a una tablet, asi que con cable es de 3.5 mm
    ("D017|0", 2, dict(rubro="auriculares", filtros={"conecta_por": "jack_35"}, orden=BARATO)),
    ("D020|0", 0, dict(texto="router wifi 6", rubro="router")),
    ("D020|0", 1, dict(texto="router wifi 6 basico", rubro="router")),
    ("D020|0", 2, dict(texto="router mesh para casa de dos pisos", rubro="router")),
    ("D028|0", 0, dict(texto="mouse gamer", rubro="mouse", filtros={"precio": {"max": 80000}})),
    ("D028|0", 2, dict(texto="headset gamer", rubro="auriculares", filtros={"precio": {"max": 80000}})),
    ("D033|0", 2, dict(texto="monitor para oficina", rubro="monitor")),
    ("D033|0", 3, dict(texto="teclado para oficina", rubro="teclado")),
    ("D033|0", 4, dict(texto="mouse para oficina", rubro="mouse")),
    ("D033|0", 5, dict(texto="impresora laser monocromatica en red", rubro="impresora")),
    ("D035|0", 0, dict(texto="sony wh1000xm5", rubro="auriculares")),
    ("K07|0", 0, dict(rubro="mouse", orden=BARATO)),
    ("K07|0", 1, dict(rubro="teclado", orden=BARATO)),
    ("K07|0", 3, dict(rubro="auriculares", orden=BARATO)),
]


def sirve(a, rv, ks):
    if a == "cualquiera":
        return bool(ks)
    return bool(set(ks) & M.sirven(a, rv))


if __name__ == "__main__":
    bien, mal = 0, []
    for c, i, b in BUSQUEDAS:
        x = ORO[c]["lineas"][i]
        rv = M._rubro(x["r"])
        r = CA.buscar(**b)
        ks = [tuple(f["id"].split(" | ")) for f in r["filas"]]
        opciones = x["a"] if isinstance(x["a"], list) else [x["a"]]
        ok = any(sirve(a, rv, ks) for a in opciones if a not in ("duda", "no_hay"))
        bien += ok
        if not ok:
            mal.append((c, i, b, [k[2] for k in ks[:5]], x["a"]))
    print(f"la herramienta trae lo que sirve entre las 10 primeras filas: {bien} de {len(BUSQUEDAS)} busquedas")
    for c, i, b, top, a in mal:
        print(f"  {c} linea {i}: {b} -> {top}, sirven {a}")

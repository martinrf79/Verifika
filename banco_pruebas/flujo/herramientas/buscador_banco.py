"""Lo del banco de buscador: se agrega al modulo de app al importarlo desde el banco. Ver banco_pruebas/enlace_app.py."""
import sys

AQUI = AQUI_BANCO  # la carpeta del banco, la pone banco_pruebas/enlace_app.py

def cache_del_arnes():
    """Los arneses de `probar_catalogo` piden miles de vectores, cada modelo escrito de cuatro formas y cada palabra clave
    de la FAQ: van a su propio archivo, fuera de git, y no engordan el de las corridas de Luna. Se regeneran solos."""
    global CACHE
    if CACHE.endswith("consultas_arnes.json.gz"):
        return
    precargar([])  # lo de las corridas, que el arnes tambien puede usar, queda en memoria
    CACHE = os.path.join(AQUI, "consultas_arnes.json.gz")
    if os.path.exists(CACHE):
        _CACHE.update(json.load(gzip.open(CACHE, "rt", encoding="utf-8")))


def compatibles(id_, rubro, cuantos=10):
    """Lo del rubro que va con un producto ya elegido: la fuente para esa placa, la memoria para esa notebook. Usa la
    compatibilidad del bot vivo, `app/core/compatibilidad.evaluar_par`, que cruza lo que uno requiere contra lo que el
    otro provee, por familia de conector, y el no compatible explicito. Tres grupos: compatibles, incompatibles con el
    motivo, y sin dato, cuando ninguno de los dos declara la familia que hace falta: eso no es un si ni un no."""
    from app.core import compatibilidad as C
    k = tuple(str(id_).split(" | "))
    if k not in FUENTE:
        return {"error": f"no existe el producto {id_}"}
    out = {"compatibles": [], "incompatibles": [], "sin_dato": 0}
    for j in _ordenar([j for j in CLAVES if n(j[0]) == n(rubro) and j != k], "", None):
        v, motivo = C.evaluar_par(_prod(k), _prod(j), TIENDA)
        if v == "compatible":
            out["compatibles"].append(fila(j))
        elif v == "incompatible":
            out["incompatibles"].append({"id": ident(j), "motivo": motivo})
        else:
            out["sin_dato"] += 1
    out["total_compatibles"] = len(out["compatibles"])
    out["compatibles"] = out["compatibles"][:cuantos]
    out["incompatibles"] = out["incompatibles"][:3]
    return out


def _cli():
    a = sys.argv[1:]
    def opt(x, d=None):
        return a[a.index(x) + 1] if x in a else d
    r = buscar(a[0] if a else "", opt("--rubro", ""), json.loads(opt("--filtros", "{}")),
               json.loads(opt("--orden", "null")), int(opt("--cuantos", 10)))
    print(f"total {r['total']}, no vende {r['no_vende']}")
    for f in r["filas"]:
        print(f"  {f['id']}  ${f['precio']}")

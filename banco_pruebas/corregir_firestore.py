"""LOS PRODUCTOS DE FIRESTORE QUE NO COINCIDEN CON EL REPO, REESCRITOS DESDE EL REPO, 12-dic-2026, pedido de Martin.

El 12-dic `comparar_firestore.py` encontro 23 monitores con tags, descripcion_rica, origen, contenido_caja y
garantia_detalle corridos de columna en Firestore: el origen de MON0001 decia "75 hz". Precio, stock y todo lo demas
coinciden. Esto reescribe solo los productos que difieren, con la misma carga que usa `/admin/upload-catalog`,
`normalizar_producto` y `upsert_products_batch`.

Sin --escribir solo dice cuales reescribiria. Con --escribir los reescribe y vuelve a comparar.

    python3 banco_pruebas/corregir_firestore.py              # cuales
    python3 banco_pruebas/corregir_firestore.py --escribir   # los reescribe
"""
import csv
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


def distintos(tienda):
    from app.core.fuente_producto import normalizar_producto
    from app.storage.firestore_client import get_all_products
    import comparar_firestore as C
    ruta = os.path.join(REPO, "data", "clientes", tienda, "productos.csv")
    filas = {r["id"].strip(): r for r in csv.DictReader(open(ruta, encoding="utf-8")) if (r.get("id") or "").strip()}
    fs = {p["id"]: p for p in get_all_products(force_refresh=True, tienda_id=tienda)}
    out = []
    for i, r in filas.items():
        n = normalizar_producto(dict(r), tienda)
        if i not in fs or any(not C._igual(n.get(c), fs[i].get(c)) for c in r if c and not c.startswith("_")):
            n["id"] = i
            out.append(n)
    return out


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    tienda = os.environ.get("TIENDA_ID") or "verifika_prod"
    prods = distintos(tienda)
    print(f"tienda {tienda}: {len(prods)} productos distintos del repo: {' '.join(p['id'] for p in prods)}")
    if "--escribir" not in sys.argv or not prods:
        return
    from app.storage.firestore_client import upsert_products_batch
    print("reescritos:", upsert_products_batch(prods, tienda_id=tienda))
    print("quedan distintos:", len(distintos(tienda)))


if __name__ == "__main__":
    main()

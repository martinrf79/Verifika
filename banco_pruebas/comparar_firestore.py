"""LA TIENDA DEL REPO CONTRA LA DE FIRESTORE, 12-dic-2026, pedido de Martin. Solo lee.

El formulario del banco lee `data/clientes/<tienda>/`; produccion lee productos y FAQ de Firestore, cargados con
`/admin/upload-catalog` y `/admin/upload-faq`, que pasan cada fila por `normalizar_producto` o por la validacion de la
FAQ. Esto dice si la copia del repo es la misma tienda: los mismos ids y temas, y campo por campo lo que difiere, contra
la fila cruda y contra la fila normalizada como la guarda la carga.

Corre en GitHub con la cuenta de servicio de la sonda: `/sonda COMPARAR_FIRESTORE` en el issue de las sondas.
"""
import collections
import csv
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


def _igual(a, b):
    if isinstance(a, (int, float)) or isinstance(b, (int, float)):
        try:
            return float(str(a).replace(",", ".")) == float(str(b).replace(",", "."))
        except ValueError:
            return False
    return (a if a is not None else "") == (b if b is not None else "")


def comparar(tienda="verifika_prod", muestras=5):
    from app.core.fuente_producto import normalizar_producto
    from app.storage.firestore_client import get_all_faq, get_all_products
    d = os.path.join(REPO, "data", "clientes", tienda)
    filas = {r["id"].strip(): r for r in csv.DictReader(open(os.path.join(d, "productos.csv"), encoding="utf-8"))
             if (r.get("id") or "").strip()}
    fs = {p["id"]: p for p in get_all_products(force_refresh=True, tienda_id=tienda)}
    print(f"PRODUCTOS tienda {tienda}: repo {len(filas)}, Firestore {len(fs)}")
    solo_repo, solo_fs = sorted(set(filas) - set(fs)), sorted(set(fs) - set(filas))
    print(f"  solo en el repo {len(solo_repo)}: {solo_repo[:muestras]}")
    print(f"  solo en Firestore {len(solo_fs)}: {solo_fs[:muestras]}")
    crudo, norm, ej = collections.Counter(), collections.Counter(), collections.defaultdict(list)
    ids_norm = collections.defaultdict(list)
    faltan_campo = collections.Counter()
    for i in sorted(set(filas) & set(fs)):
        r, f = filas[i], fs[i]
        n = normalizar_producto(dict(r), tienda)
        for c in r:
            if not c or c.startswith("_"):
                continue
            if c not in f:
                faltan_campo[c] += 1
                continue
            if not _igual(str(r[c]).strip(), f[c]) and not _igual(r[c], f[c]):
                crudo[c] += 1
            if not _igual(n.get(c), f[c]):
                norm[c] += 1
                if len(ej[c]) < 2:
                    ej[c].append((i, str(r[c])[-80:], str(f[c])[-80:]))
                ids_norm[c].append(i)
    print(f"  columnas del csv que Firestore no tiene: {dict(faltan_campo)}")
    print(f"  campos distintos contra la fila cruda: {dict(crudo)}")
    print(f"  campos distintos contra la fila normalizada: {dict(norm)}")
    for c, xs in ids_norm.items():
        print(f"    {c}: {' '.join(xs)}")
    for c, xs in ej.items():
        for i, a, b in xs:
            print(f"    {c} {i}: repo {a!r} Firestore {b!r}")
    faq_repo = {x["tema"].strip().lower(): x for x in json.load(open(os.path.join(d, "faq.json"), encoding="utf-8"))}
    faq_fs = get_all_faq(force_refresh=True, tienda_id=tienda)
    print(f"FAQ: repo {len(faq_repo)}, Firestore {len(faq_fs)}")
    print(f"  solo en el repo: {sorted(set(faq_repo) - set(faq_fs))}")
    print(f"  solo en Firestore: {sorted(set(faq_fs) - set(faq_repo))}")
    for t in sorted(set(faq_repo) & set(faq_fs)):
        a, b = faq_repo[t], faq_fs[t]
        for c in ("respuesta", "keywords"):
            va, vb = a.get(c), b.get(c)
            if c == "keywords":
                va, vb = sorted(k.strip().lower() for k in va or []), sorted(vb or [])
            if va != vb:
                print(f"  {t} {c} distinto: repo {str(va)[:100]!r} Firestore {str(vb)[:100]!r}")
        otros = sorted(set(b) - {"respuesta", "keywords"})
        if otros:
            print(f"  {t} Firestore trae ademas: {otros}")


if __name__ == "__main__":
    comparar(*(sys.argv[1:2] or []))

#!/usr/bin/env python3
"""EL LOOP DE MEJORA, 11-dic-2026, por orden de Martin: rejuega todo lo grabado con el codigo de hoy, sin gastar.

Toma las lecturas que el modelo ya hizo y las pasa por el arnes de hoy, `banco_pruebas/formulario/`: el resolver de la
lectura, el consenso, el armado contra la tienda y la memoria turno a turno. Graba una foto con lo que leeria el cliente
en cada turno. Comparar dos fotos muestra solo los turnos que un cambio de codigo movio, para revisarlos a mano con los
cuatro casilleros de CLAUDE.md.

Las fuentes, y el grupo de cada caso, el de arreglar o el guardado, salen de `guardado.json`. Lo guardado no se mira
para disenar un cambio: solo dice si el cambio sirvio.

    python3 banco_pruebas/loop/rejugar.py --foto base           # graba fotos/base.json
    python3 banco_pruebas/loop/rejugar.py --comparar base v1     # los turnos que cambiaron, grupo arreglar
    python3 banco_pruebas/loop/rejugar.py --comparar base v1 --guardado   # los del grupo guardado
    python3 banco_pruebas/loop/rejugar.py --ver base X03         # los turnos de un caso
"""
import contextlib
import glob
import io
import json
import os
import sys

if os.environ.get("PYTHONHASHSEED") != "0":  # el orden de los conjuntos fijo, asi dos fotos del mismo codigo son iguales
    os.environ["PYTHONHASHSEED"] = "0"
    os.execv(sys.executable, [sys.executable] + sys.argv)

AQUI = os.path.dirname(os.path.abspath(__file__))
FORM = os.path.join(AQUI, "..", "formulario")
SALIDAS = os.path.join(AQUI, "..", "salidas")
sys.path.insert(0, FORM)

with contextlib.redirect_stdout(io.StringIO()):
    import consenso  # noqa: E402
    import formulario as F  # noqa: E402
    import lectura  # noqa: E402
    import respuesta as R  # noqa: E402

    import libre  # noqa: E402

# las decisiones de la condicion libre que tomaron las corridas del issue 31: el rejuego las usa sin llamar a nadie
libre._CACHE = json.load(open(libre.GRABADO, encoding="utf-8")) if os.path.exists(libre.GRABADO) else {}
for _r in sorted(glob.glob(os.path.join(SALIDAS, "arnes_*.json"))):
    libre._CACHE.update(json.load(open(_r, encoding="utf-8")).get("libre_nuevo") or {})

G = json.load(open(os.path.join(AQUI, "guardado.json"), encoding="utf-8"))
GUARDADOS = set(G["originales_guardados"]) | set(G["casos"])


def grupo(caso):
    return "guardado" if caso.split("#")[0] in GUARDADOS else "arreglar"


def _leer_grabado(lecturas):
    def leer(mensaje, memoria=""):
        forms = [lectura.resolver(json.loads(json.dumps(x)), mensaje) if x else None for x in lecturas]
        unido, acuerdo = consenso.unir_casilla(forms)
        return unido, {"lecturas": lecturas, "formularios": forms, "acuerdo": acuerdo}, 0, 0
    return leer


def _fila(fuente, caso, turno, cliente, res, estado):
    return {"fuente": fuente, "caso": caso, "turno": turno, "grupo": grupo(caso), "cliente": cliente,
            "texto": res.get("texto", ""), "pregunta": res.get("pregunta"),
            "pedido": [p.get("id", "?") + " x" + str(p.get("cantidad")) + (" a " + str(p.get("destino"))
                                                                          if p.get("destino") else "")
                       for p in estado.get("pedido") or []],
            "pendiente": estado.get("pendiente"),
            "bloques": [{"tipo": b.get("tipo", ""), "texto": b.get("texto", "")} for b in res.get("bloques") or []],
            "pedido_legible": R.pedido_legible(estado)}


def _seguro(fn, *a):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*a), None
    except Exception as e:  # noqa: BLE001
        return None, type(e).__name__ + ": " + str(e)[:300]


def foto():
    filas = []
    reales = F.mensajes()
    # 1. los 30 reales, tres corridas de Luna con sus tres lecturas crudas: resolver, consenso y armado
    for corrida in ("RA1", "RA2", "RA3"):
        for x in open(os.path.join(FORM, "grabado", corrida + ".jsonl"), encoding="utf-8"):
            d = json.loads(x)
            lecs = (d.get("detalle") or {}).get("lecturas")
            texto = reales.get(d["clave"], "")
            if not lecs:
                continue
            res, err = _seguro(lambda: R.turno(texto, R.estado_vacio(), leer=_leer_grabado(lecs)))
            res = res or {"texto": "ERROR " + err, "estado": {}}
            filas.append(_fila(corrida, d["clave"], 1, texto.split("AHORA ESCRIBE:")[-1].strip(), res, res["estado"]))
    # 2. las charlas de varios turnos, con el formulario unido que grabaron: armado y memoria
    for corrida in ("M1", "M2", "M3", "V1"):
        caso, estado = None, None
        for x in open(os.path.join(FORM, "grabado", corrida + ".jsonl"), encoding="utf-8"):
            d = json.loads(x)
            if d["charla"] != caso:
                caso, estado = d["charla"], R.estado_vacio()
            form = d["formulario"] or {"lineas": [], "dudas": ["las lecturas no coinciden"]}
            res, err = _seguro(R.armar, form, estado)
            if res is None:
                filas.append(_fila(corrida, d["charla"], d["turno"], d["cliente"], {"texto": "ERROR " + err}, {}))
                continue
            estado = res["estado"]
            filas.append(_fila(corrida, d["charla"], d["turno"], d["cliente"], res, estado))
    # 3. las corridas del arnes por el issue 31, con sus lecturas crudas y la memoria turno a turno
    for ruta in sorted(glob.glob(os.path.join(SALIDAS, "arnes_*.json"))):
        d = json.load(open(ruta, encoding="utf-8"))
        if "turnos" not in d:  # las corridas de solo redaccion no traen lecturas
            continue
        etiqueta = ("gem" if d.get("proveedor") == "gemini" else "luna") + "_" + os.path.basename(ruta)[6:-5]
        caso, estado = None, None
        for t in d["turnos"]:
            if t["caso"] != caso:
                caso, estado = t["caso"], R.estado_vacio()
            if not t.get("lecturas"):
                continue
            res, err = _seguro(lambda: R.turno(t["cliente"], estado, leer=_leer_grabado(t["lecturas"])))
            if res is None:
                filas.append(_fila(etiqueta, t["caso"], t["turno"], t["cliente"], {"texto": "ERROR " + err}, {}))
                continue
            estado = res["estado"]
            filas.append(_fila(etiqueta, t["caso"], t["turno"], t["cliente"], res, estado))
    return filas


def _clave(f):
    return (f["fuente"], f["caso"], f["turno"])


def comparar(a, b, guardado=False, todo=False):
    fa = {_clave(f): f for f in json.load(open(os.path.join(AQUI, "fotos", a + ".json"), encoding="utf-8"))}
    fb = {_clave(f): f for f in json.load(open(os.path.join(AQUI, "fotos", b + ".json"), encoding="utf-8"))}
    cambio = 0
    for k, f in fb.items():
        g = fa.get(k)
        if (f["grupo"] == "guardado") != guardado:
            continue
        if g and g["texto"] == f["texto"] and g["pedido"] == f["pedido"] and not todo:
            continue
        cambio += 1
        print("\n" + "=" * 70 + f"\n{k[0]} {k[1]} turno {k[2]}\nCLIENTE: {f['cliente'][:600]}")
        if g:
            print(f"--- ANTES, pedido {g['pedido']}\n{g['texto']}")
        print(f"+++ AHORA, pedido {f['pedido']}\n{f['texto']}")
    print(f"\n{cambio} turnos cambiaron de {sum(1 for f in fb.values() if (f['grupo'] == 'guardado') == guardado)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--foto"]:
        filas = foto()
        os.makedirs(os.path.join(AQUI, "fotos"), exist_ok=True)
        json.dump(filas, open(os.path.join(AQUI, "fotos", a[1] + ".json"), "w", encoding="utf-8"), ensure_ascii=False,
                  indent=0)
        err = sum(1 for f in filas if f["texto"].startswith("ERROR"))
        print(f"{len(filas)} turnos, {err} con error, en fotos/{a[1]}.json")
    elif a[:1] == ["--comparar"]:
        comparar(a[1], a[2], "--guardado" in a, "--todo" in a)
    elif a[:1] == ["--ver"]:
        for f in json.load(open(os.path.join(AQUI, "fotos", a[1] + ".json"), encoding="utf-8")):
            if f["caso"].split("#")[0] == a[2] or f["caso"] == a[2]:
                print(f"\n{f['fuente']} {f['caso']} t{f['turno']}\nCLIENTE: {f['cliente'][:600]}\nBOT: {f['texto']}\n"
                      f"PEDIDO: {f['pedido']}")
    else:
        print(__doc__)

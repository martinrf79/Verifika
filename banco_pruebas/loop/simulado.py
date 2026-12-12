#!/usr/bin/env python3
"""EL CODIGO CON EL MODELO SIMULADO, 12-dic-2026, por pedido de Martin: los 57 casos del grupo guardado pasados por el
codigo de hoy con la lectura que daria un modelo que lee bien. Sin gastar.

La lectura de cada turno es la que Luna grabo en el issue 31; donde Luna leyo mal, la reemplaza la lectura correcta
escrita a mano en `lectura_correcta.json`, con la clave caso|turno. Lo libre usa sus decisiones grabadas, y donde el
modelo de lo libre se equivoco, `lectura_correcta.json` trae la decision correcta con la clave libre|rubro|pedido.
Sin redaccion: el cliente lee lo que arma el codigo. Si con la lectura correcta el turno sale mal, la falla es del
codigo.

    python3 banco_pruebas/loop/simulado.py --foto sim0          # graba fotos/sim0.json y muestra todo
    python3 banco_pruebas/loop/simulado.py --foto sim1 --caso Y06
"""
import json
import os
import sys

if os.environ.get("PYTHONHASHSEED") != "0":
    os.environ["PYTHONHASHSEED"] = "0"
    os.execv(sys.executable, [sys.executable] + sys.argv)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rejugar as J  # noqa: E402

AQUI = J.AQUI
CORRIDAS = ["48880586428", "48899102747", "48922281748"]  # X01 a X17; Y01 a Y30 y los 10 originales; Z01 a Z36
RUTA_OK = os.path.join(AQUI, "lectura_correcta.json")


def correr(solo=None):
    ok = json.load(open(RUTA_OK, encoding="utf-8")) if os.path.exists(RUTA_OK) else {}
    for k, v in ok.items():
        if k.startswith("libre|"):
            J.libre._CACHE[k[len("libre|"):]] = v
    filas = []
    for id_ in CORRIDAS:
        d = json.load(open(os.path.join(J.SALIDAS, f"arnes_{id_}.json"), encoding="utf-8"))
        for k, v in (d.get("libre_nuevo") or {}).items():
            J.libre._CACHE.setdefault(k, v)
        caso, estado = None, None
        for t in d["turnos"]:
            if solo and t["caso"] != solo:
                continue
            if t["caso"] != caso:
                caso, estado = t["caso"], J.R.estado_vacio()
            clave = f"{t['caso']}|{t['turno']}"
            lecs = [ok[clave]] * 3 if clave in ok else t.get("lecturas")
            if not lecs:
                continue
            res, err = J._seguro(lambda: J.R.turno(t["cliente"], estado, leer=J._leer_grabado(lecs)))
            if res is None:
                filas.append(J._fila("sim", t["caso"], t["turno"], t["cliente"], {"texto": "ERROR " + err}, {}))
                continue
            estado = res["estado"]
            f = J._fila("sim", t["caso"], t["turno"], t["cliente"], res, estado)
            f["corregida"] = clave in ok
            filas.append(f)
    return filas


if __name__ == "__main__":
    a = sys.argv[1:]
    nombre = a[a.index("--foto") + 1] if "--foto" in a else "sim"
    solo = a[a.index("--caso") + 1] if "--caso" in a else None
    filas = correr(solo)
    if not solo:
        json.dump(filas, open(os.path.join(AQUI, "fotos", nombre + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    for f in filas:
        print(f"## {f['caso']} t{f['turno']}{' lectura corregida' if f.get('corregida') else ''}  CLIENTE: {f['cliente']}")
        print(f["texto"])
        print("   pedido:", f["pedido_legible"])

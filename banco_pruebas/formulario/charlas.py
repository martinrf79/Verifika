"""LAS CHARLAS DE VARIOS TURNOS, la memoria medida con el modelo, 7-dic-2026.

Toma los mensajes reales que traen charla anterior y los vuelve a jugar turno por turno con `respuesta.turno`: cada
mensaje del cliente pasa por las tres lecturas con la memoria como estado, el codigo arma la respuesta y guarda el estado
nuevo para el turno siguiente. Se graba cada turno entero, para revisar a mano si la memoria sostuvo el pedido.

    python3 banco_pruebas/formulario/charlas.py --correr M1     # con la clave de Luna, unos 20 centavos
    python3 banco_pruebas/formulario/charlas.py --ver M1        # las charlas, turno por turno
    python3 banco_pruebas/formulario/charlas.py --rearmar M1    # lo que leyo el modelo, con el codigo de hoy, gratis
    python3 banco_pruebas/formulario/charlas.py --correr V1 --de 58   # las 58 clases, las J y las K de vara_58.json

Las 58 son todos los tipos de pregunta que el repo tiene clasificados, de la FICHA 58: nombrar, buscar, exigir, rechazar,
ordenar, mandar, la casa, saber general, comprar, repartir, condiciones, correcciones, referencias, memoria; las J son la
jerga y las K las charlas complejas y reales. Correrlas por el arnes es ver el panorama entero, no solo los casos de hoy.
"""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import formulario as F  # noqa: E402
import respuesta as R  # noqa: E402


def charlas():
    """Por cada mensaje real con charla anterior: la lista de mensajes del cliente, en orden, el ultimo el de ahora."""
    out = {}
    for clave, m in F.mensajes().items():
        if "AHORA ESCRIBE:" not in m:
            continue
        antes, ahora = m.split("AHORA ESCRIBE:", 1)
        turnos = [x[2:].strip() for x in antes.splitlines() if x.startswith("- ")]
        out[clave] = turnos + [ahora.strip()]
    return out


def charlas_58():
    """Las charlas de `banco_pruebas/vara_58.json`: las 58 clases, las J y las K, cada una con sus turnos."""
    d = json.load(open(os.path.join(AQUI, "..", "vara_58.json"), encoding="utf-8"))
    return {c["id"]: [t["texto"] for t in c["turnos"]] for c in d["charlas"]}


def correr(nombre, de=None):
    ruta = os.path.join(AQUI, "grabado", nombre + ".jsonl")
    hechas = set()
    if os.path.exists(ruta):  # si se corta, sigue donde quedo: una charla se graba entera o se vuelve a correr
        filas = [json.loads(x) for x in open(ruta, encoding="utf-8")]
        hechas = {f["charla"] for f in filas}
    fuente = charlas_58() if de == "58" else charlas()
    with open(ruta, "a", encoding="utf-8") as out:
        for clave, turnos in fuente.items():
            if clave in hechas:
                continue
            grabar = []
            estado = R.estado_vacio()
            for i, msg in enumerate(turnos):
                res = R.turno(msg, estado)
                estado = res["estado"]
                grabar.append(json.dumps({"charla": clave, "turno": i + 1, "cliente": msg, "bot": res["texto"],
                                          "formulario": res["formulario"], "estado": estado}, ensure_ascii=False) + "\n")
                print(clave, i + 1, "ok")
            out.writelines(grabar)
            out.flush()
    print("grabado en", ruta)


def ver(nombre):
    for x in open(os.path.join(AQUI, "grabado", nombre + ".jsonl"), encoding="utf-8"):
        d = json.loads(x)
        print(f"\n{d['charla']} turno {d['turno']}\nCliente: {d['cliente']}\nBot: {d['bot']}\n"
              f"Pedido: {[p['id'] + ' x' + str(p['cantidad']) for p in d['estado']['pedido']]}")


def rearmar(nombre):
    """Las respuestas de una corrida grabada armadas de nuevo con el codigo de hoy, sobre lo que el modelo ya leyo, con
    la memoria turno a turno. Sin modelo: sirve para ver que movio un cambio de codigo antes de gastar."""
    charla, estado = None, None
    for x in open(os.path.join(AQUI, "grabado", nombre + ".jsonl"), encoding="utf-8"):
        d = json.loads(x)
        if d["charla"] != charla:
            charla, estado = d["charla"], R.estado_vacio()
        res = R.armar(d["formulario"] or {"lineas": [], "dudas": ["las lecturas no coinciden"]}, estado)
        estado = res["estado"]
        print(f"\n{d['charla']} turno {d['turno']}\nCliente: {d['cliente']}\nBot: {res['texto']}\n"
              f"Pedido: {[p['id'] + ' x' + str(p['cantidad']) for p in estado['pedido']]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--correr"]:
        correr(a[1], a[a.index("--de") + 1] if "--de" in a else None)
    elif a[:1] == ["--ver"]:
        ver(a[1])
    elif a[:1] == ["--rearmar"]:
        rearmar(a[1])
    else:
        print(__doc__)

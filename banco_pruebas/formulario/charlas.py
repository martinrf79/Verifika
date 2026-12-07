"""LAS CHARLAS DE VARIOS TURNOS, la memoria medida con el modelo, 7-dic-2026.

Toma los mensajes reales que traen charla anterior y los vuelve a jugar turno por turno con `respuesta.turno`: cada
mensaje del cliente pasa por las tres lecturas con la memoria como estado, el codigo arma la respuesta y guarda el estado
nuevo para el turno siguiente. Se graba cada turno entero, para revisar a mano si la memoria sostuvo el pedido.

    python3 banco_pruebas/formulario/charlas.py --correr M1     # con la clave de Luna, unos 20 centavos
    python3 banco_pruebas/formulario/charlas.py --ver M1        # las charlas, turno por turno
    python3 banco_pruebas/formulario/charlas.py --rearmar M1    # lo que leyo el modelo, con el codigo de hoy, gratis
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


def correr(nombre):
    ruta = os.path.join(AQUI, "grabado", nombre + ".jsonl")
    with open(ruta, "a", encoding="utf-8") as out:
        for clave, turnos in charlas().items():
            estado = R.estado_vacio()
            for i, msg in enumerate(turnos):
                res = R.turno(msg, estado)
                estado = res["estado"]
                out.write(json.dumps({"charla": clave, "turno": i + 1, "cliente": msg, "bot": res["texto"],
                                      "formulario": res["formulario"], "estado": estado}, ensure_ascii=False) + "\n")
                print(clave, i + 1, "ok")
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
        correr(a[1])
    elif a[:1] == ["--ver"]:
        ver(a[1])
    elif a[:1] == ["--rearmar"]:
        rearmar(a[1])
    else:
        print(__doc__)

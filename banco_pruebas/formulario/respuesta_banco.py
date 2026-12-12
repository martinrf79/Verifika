"""Lo del banco de respuesta: se agrega al modulo de app al importarlo desde el banco. Ver banco_pruebas/enlace_app.py."""
import sys

AQUI = AQUI_BANCO  # la carpeta del banco, la pone banco_pruebas/enlace_app.py

def informe(corrida):
    import vara as V
    import formulario as F
    ms = F.mensajes()
    filas = V.cargar(corrida)
    salida = [f"# RESPUESTAS DE {corrida}, armadas por el código sobre lo que leyó el modelo\n",
              "Para revisar a mano: cada caso trae el mensaje del cliente y la respuesta entera. Ningún dato lo escribió el "
              "modelo.\n"]
    for k, m in ms.items():
        if k not in filas or not filas[k]:
            continue
        res = armar(filas[k])
        salida.append(f"## {k}\n\nCliente: {m.split('AHORA ESCRIBE:')[-1].strip()}\n\nBot:\n\n{res['texto']}\n")
    ruta = os.path.join(AQUI, f"RESPUESTAS_{corrida}.md")
    open(ruta, "w", encoding="utf-8").write("\n".join(salida))
    print("escrito", os.path.relpath(ruta, REPO))


def _cli():
    informe(sys.argv[1] if len(sys.argv) > 1 else "RA1")

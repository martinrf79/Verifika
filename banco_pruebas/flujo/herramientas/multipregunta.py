"""UN MULTIPREGUNTA NUEVO POR EL FLUJO DE LA FICHA 119 TAL COMO ESTA EN EL BANCO (1-dic-2026). Orden de Martin: recorrer
un mensaje con varias preguntas paso por paso para ver si el diseno de la 119 es el mejor. Lo analizado: FICHA 120.

El mensaje junta lo que D002 y P617 no traen: condicional, referencia entre filas, compatibilidad, tope total, algo que
la tienda no vende, cuotas y destino. Traduccion con el esquema B de hoy, el sistema de `navegante.sistema` y la venta de
`navegante.turno`, con Luna. Cada corrida queda grabada en `multipregunta_X<n>.json` con todos los pasos intermedios.

    python3 banco_pruebas/flujo/herramientas/multipregunta.py 1
"""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import navegante74  # noqa: E402,F401  reintento ante 429 de los embeddings gratis
import navegante as N  # noqa: E402

M = N.M
MENSAJE = ("hola, necesito un mouse inalambrico logitech, si no hay que sea el mas barato inalambrico de otra marca, "
           "un teclado de la misma marca que el mouse, y unos auriculares con microfono que anden con la ps5, todo por "
           "menos de 200 mil. tambien venden celulares? se puede pagar en 3 cuotas sin interes? envio a mendoza")


def correr(n):
    sal, uso = M.pedir(M.ESQUEMA_B, M.SISTEMA_E, M.usuario("E", [{"mensaje": MENSAJE, "respuesta": ""}], 0, None))
    h = {"clave": "X|0", "mensaje": MENSAJE, **sal, **uso, "revision": M.validar(MENSAJE, M.normal(sal, "E"))}
    N._trad = lambda c, k: h
    r = N.turno(N.AG._cliente(), "X|0", "1", "sistema")
    r["revision"] = h["revision"]
    json.dump(r, open(os.path.join(AQUI, f"multipregunta_X{n}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("corrida", n, r["seg"], "s", f"{r['dolares'] * 100:.3f} centavos")


if __name__ == "__main__":
    correr(sys.argv[1] if len(sys.argv) > 1 else "1")

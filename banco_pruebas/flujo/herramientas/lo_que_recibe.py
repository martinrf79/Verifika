"""LO QUE RECIBE EL MODELO, ENTERO, Y SUS CONTROLES (5-dic-2026). Pedido de Martin: antes de medir un modelo, comprobar
que la informacion que le llega es completa y correcta. Sin modelo y sin gasto.

Imprime, para un mensaje, exactamente lo que se le manda al modelo en la primera llamada del turno: el sistema, las
herramientas con sus esquemas y la entrada con la memoria y el mensaje. Y corre los controles, cada uno con la regla de
`arquitectura/REFERENCIAS_ANTHROPIC.md` de la que sale:

  columnas      cada columna que el indice muestra tiene significado en `columnas.json` de la tienda, y cada numero su
                unidad, A2 y A5.
  glosario      el sistema lleva el significado de cada columna que muestra, A2.
  herramientas  cada herramienta tiene una descripcion de tres oraciones o mas y un ejemplo, A5.
  faq           los temas de consultar_faq son los de la FAQ de la tienda, ni uno de mas ni de menos, A5.
  memoria       la entrada lleva el bloque de memoria con cada campo, y el sistema explica cada campo, A7 y A8.
  orden         en el sistema, la tienda va antes que las instrucciones; en la entrada, el mensaje va al final, A8.

    python3 banco_pruebas/flujo/herramientas/lo_que_recibe.py                 # los controles
    python3 banco_pruebas/flujo/herramientas/lo_que_recibe.py "D001|0"         # lo que recibe el modelo con ese mensaje
"""
import json, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.abspath(os.path.join(AQUI, "..", "..", ".."))]
_a, sys.argv = sys.argv, ["x"]
import agente as A  # noqa: E402
import buscador as B  # noqa: E402
import otras as O  # noqa: E402
sys.argv = _a

COLUMNAS_JSON = os.path.join(B.REPO, "data", "clientes", B.TIENDA, "columnas.json")


def columnas_fuente():
    return json.load(open(COLUMNAS_JSON, encoding="utf-8"))["columnas"] if os.path.exists(COLUMNAS_JSON) else {}


def mostradas():
    """Las columnas que el modelo ve: las del indice de algun rubro y las de las filas que devuelve buscar."""
    cs = {c for r in A.INDICE.values() for c in r["c"]}
    for k in B.CLAVES:
        cs |= {c for c in B.fila(k) if c not in ("id", "rubro", "modelo", "colores_agotados")}
    return sorted(cs)


def oraciones(t):
    return len([x for x in re.split(r"(?<=[.:;])\s+", t or "") if len(x.split()) >= 3])


def controles():
    """Los problemas de lo que recibe el modelo: [(control, detalle)]. Vacio es que todo llega."""
    mal = []
    cols, sistema = columnas_fuente(), A.SISTEMA_D
    for c in mostradas():
        x = cols.get(c) or {}
        if not x.get("significado"):
            mal.append(("columnas", f"{c} no tiene significado en columnas.json"))
        elif x["significado"] not in sistema:
            mal.append(("glosario", f"el sistema no lleva el significado de {c}"))
        if c in B.NUMEROS and not x.get("unidad"):
            mal.append(("columnas", f"{c} es un numero sin unidad"))
    for h in A.herramientas_d():
        f = h["function"]
        if oraciones(f.get("description")) < 3:
            mal.append(("herramientas", f"{f['name']}: la descripcion tiene menos de tres oraciones"))
        if "Ejemplo" not in (f.get("description") or ""):
            mal.append(("herramientas", f"{f['name']}: sin ejemplo"))
        if f["name"] == "consultar_faq":
            enum = (f["parameters"]["properties"].get("temas") or {}).get("items", {}).get("enum")
            if sorted(enum or []) != sorted(O._POR_TEMA):
                mal.append(("faq", "los temas de consultar_faq no son los de la FAQ de la tienda"))
    memoria = getattr(A, "MEMORIA_LUNA", None)
    if not memoria:
        mal.append(("memoria", "no hay bloque de memoria para el modelo"))
    else:
        entrada = A.armar_entrada("hola", None)[0]["content"]
        for c in memoria:
            if f'"{c}"' not in entrada:
                mal.append(("memoria", f"la entrada no lleva el campo {c}"))
            if f"- {c}:" not in sistema:
                mal.append(("memoria", f"el sistema no explica el campo {c}"))
        if not entrada.rstrip().endswith("</mensaje_del_cliente>"):
            mal.append(("orden", "el mensaje del cliente no va al final de la entrada"))
    if not (0 <= sistema.find("<tienda>") < sistema.find("<como_trabajar>")):
        mal.append(("orden", "la tienda no va antes que las instrucciones en el sistema"))
    return mal


def mostrar(clave):
    import luna_lotes as L
    ms = {**L.mensajes("54"), **L.mensajes("nuevas")}
    texto = ms.get(clave, clave)
    print("=" * 30, "SISTEMA", "=" * 30)
    print(A.SISTEMA_D)
    print("=" * 30, "HERRAMIENTAS", "=" * 30)
    print(json.dumps([h["function"] for h in A.herramientas_d()], ensure_ascii=False, indent=1))
    print("=" * 30, "ENTRADA", "=" * 30)
    entrada = A.armar_entrada(texto, None) if hasattr(A, "armar_entrada") else [{"content": texto}]
    print(entrada[0]["content"])


if __name__ == "__main__":
    if len(sys.argv) > 1:
        mostrar(sys.argv[1])
    mal = controles()
    for c, d in mal:
        print(f"MAL {c}: {d}")
    print(f"controles de lo que recibe el modelo: {len(mal)} problemas")

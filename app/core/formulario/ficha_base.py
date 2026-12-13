"""LO COMUN DE LA FICHA, 13-dic-2026: lo que la tienda tiene, sacado de la fuente, y como se nombra un producto.
Lo usan `ficha.py`, la lectura y la redaccion, y `ficha_lineas.py`, lo que resuelve el codigo."""
import re
import unicodedata

from app.core.formulario import buscador as B

MOSTRADO_MAX = 40


def n(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", t)).strip()


def _pesos(x):
    return "$" + f"{int(round(x)):,}".replace(",", ".")


def _k(pid):
    return tuple(str(pid or "").split(" | "))


def existe(pid):
    k = _k(pid)
    return k in B.F.VISTA and (B.FUENTE.get(k) or {}).get("stock", 0) > 0


def _nombre(pid):
    k = _k(pid)
    return f"{k[1]} {k[2]}"


def _precio(pid):
    return B.F.VISTA[_k(pid)]["precio"]


# ---------------------------------------------------------------- lo que la tienda tiene, sacado de la fuente

RUBROS = sorted({k[0] for k in B.TODAS})
TODA = "toda la tienda"
NINGUNO = "ninguno"
FUERA = "no lo vende la tienda"
CAMPOS = list(dict.fromkeys(B.LISTAS + B.SI_NO + B.TEXTOS + B.NUMEROS + ["etiqueta"]))
DATOS = list(dict.fromkeys(["precio", "stock", "color", "total_del_pedido"] + CAMPOS + ["otro"]))
TIPOS = ["comprar", "consultar", "listar", "comparar", "compatibilidad", "tienda"]
OPS = ["quitar", "cantidad", "destino", "cambiar", "confirmar"]
CONDICIONES = ["si_no_hay", "si_cumple", "si_no_cumple", "si_total_no_supera"]


def _temas():
    from app.core.formulario import otras as O
    return [f["tema"] for f in O._FAQ]


TEMAS = _temas()
_LEGIBLE = {"conecta_por": "conexión", "plataformas": "plataformas", "requiere": "requiere", "provee": "provee",
            "no_compatible": "no compatible con", "garantia_meses": "garantía en meses", "precio": "precio",
            "peso": "peso en gramos", "uso": "uso", "extra": "extra", "origen": "origen", "etiqueta": "tipo"}


def _legible(c):
    return _LEGIBLE.get(c, c.replace("_", " "))


def vocabulario_texto():
    voc = B.vocabulario()["valores"]
    out = ["rubros: " + ", ".join(RUBROS)]
    out.append("columnas de lista, con sus valores exactos:")
    for c in B.LISTAS:
        out.append(f"  {c}: " + ", ".join(voc.get(c) or []))
    out.append("columnas de si o no: " + ", ".join(B.SI_NO))
    out.append("columnas numericas: " + ", ".join(B.NUMEROS))
    out.append("columnas de texto, el filtro vale si el texto contiene el valor: " + ", ".join(B.TEXTOS))
    out.append("etiqueta: palabras que la tienda le puso a cada producto, como gamer, mecanico, inalambrico, rgb")
    out.append("marcas: " + ", ".join(sorted({k[1] for k in B.TODAS})))
    out.append("temas de la FAQ: " + ", ".join(TEMAS))
    return "\n".join(out)

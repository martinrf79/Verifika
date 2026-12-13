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


# Columnas de texto largo: no se filtran por valor. El origen se filtra por pais, que el texto contiene.
_LARGAS = {"nota", "contenido_caja", "garantia_detalle", "dimensiones", "extra", "puertos", "bateria", "origen"}
_CERRADA_MAX = 12  # una columna con mas valores que esto va como texto libre: el filtro vale si el texto lo contiene


def valores(rubro):
    """Lo que el rubro tiene, sacado de la fuente: las columnas con su lista cerrada de valores exactos, las de texto
    libre, las de si o no y las numericas. Es la lista que recibe Luna y la que controla el codigo, 13-dic."""
    ks = [k for k in B.TODAS if n(k[0]) == n(rubro)]
    cerradas, libres = {"marca": sorted({k[1] for k in ks})}, []
    for c in B.LISTAS + B.TEXTOS:
        if c in _LARGAS or c == "marca":
            continue
        vs = sorted({str(y) for k in ks for y in ((B.FUENTE[k].get(c) or []) if c in B.LISTAS
                                                   else ([B.FUENTE[k][c]] if B.FUENTE[k].get(c) else []))})
        if vs and len(vs) <= _CERRADA_MAX:
            cerradas[c] = vs
        elif vs:
            libres.append(c)
    si_no = [c for c in B.SI_NO if any(B.tiene_dato(B.FUENTE[k], c) for k in ks)]
    numeros = [c for c in B.NUMEROS if any(B.tiene_dato(B.FUENTE[k], c) for k in ks)]
    return {"cerradas": cerradas, "libres": libres, "si_no": si_no, "numeros": numeros}


def vocabulario_texto():
    out = ["rubros: " + ", ".join(RUBROS), "", "por rubro, cada columna con sus valores exactos:"]
    for r in RUBROS:
        v = valores(r)
        out.append(f"[{r}]")
        out += [f"  {c}: " + " | ".join(vs) for c, vs in v["cerradas"].items()]
        if v["libres"]:
            out.append("  texto, el filtro vale si el texto contiene la palabra: " + ", ".join(v["libres"]))
        out.append("  si o no: " + (", ".join(v["si_no"]) or "ninguna"))
        out.append("  numeros: " + ", ".join(v["numeros"]))
        out.append("  origen: el nombre de un pais, como China")
    out.append("temas de la FAQ: " + ", ".join(TEMAS))
    return "\n".join(out)

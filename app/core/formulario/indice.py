"""EL INDICE DE LA TIENDA QUE VE EL MODELO: cada rubro con sus columnas y valores, y el glosario de columnas (pase del
formulario a produccion, 12-dic-2026). Vivia en `banco_pruebas/flujo/herramientas/agente.py`, la Luna con herramientas del
banco, que lo sigue usando desde aca; el formulario lo pone en el sistema de la lectura."""
import collections
import json
import os
import re

from . import buscador as B
from . import otras as O

VOC = B.vocabulario()
RUBROS = VOC["rubros"]
TEMAS_FAQ = sorted(O._POR_TEMA)


def _indice():
    """Por rubro, cuantos productos y que columnas trae, con los valores que existen: lo que Luna ve de la tienda."""
    idx = {}
    for k in B.CLAVES:
        r = idx.setdefault(k[0], {"n": 0, "c": {}})
        r["n"] += 1
        v = B.FUENTE[k]
        for c in B.LISTAS + B.TEXTOS:
            # Un dato por color entra con el valor de cada color con stock, no solo con uno.
            for y in (list(v[c + "_por_color"].values()) if v.get(c + "_por_color") else
                      v.get(c) if isinstance(v.get(c), list) else [v.get(c)]):
                if y not in (None, ""):
                    r["c"].setdefault(c, set()).add(str(y))
        for c in B.SI_NO:
            if v.get(c) not in (None, ""):
                r["c"].setdefault(c, set()).add("si" if B.n(v[c]).startswith("si") else "no")
        for c in B.NUMEROS:
            for y in (list(v[c + "_por_color"].values()) if v.get(c + "_por_color") else [v.get(c)]):
                if y is not None:
                    r["c"].setdefault(c, set()).add(float(y))
    return idx


INDICE = _indice()
# Una busqueda en toda la tienda valida contra lo que tiene cualquier rubro: la union de los valores, no los del ultimo
# rubro que trae la columna. Sin la union, "origen estados unidos" se rechazaba porque el ultimo rubro no lo tenia.
TODA = {}
for _r in INDICE.values():
    for _c, _s in _r["c"].items():
        TODA.setdefault(_c, set()).update(_s)
COLUMNAS = B.LISTAS + B.SI_NO + B.TEXTOS + B.NUMEROS
# Un texto se lista con sus valores si son pocos y cortos; si no, el indice dice que se filtra por palabras que contiene.
LISTAR_HASTA, LARGO_HASTA = 15, 40


def _listable(s, total=None):
    """Un texto se lista si sus valores son pocos, cortos y agrupan productos: las dimensiones, una por modelo, no."""
    return len(s) <= LISTAR_HASTA and all(len(y) <= LARGO_HASTA for y in s) \
        and (total is None or len(s) <= max(2, total // 2))


def _num(x):
    return f"{x:.0f}" if x == int(x) else f"{x:g}"


def indice_texto():
    out = []
    for rb, r in sorted(INDICE.items()):
        ps, libres = [], []
        for c, s in r["c"].items():
            if c in B._COMUN[rb]:
                continue
            if c in B.NUMEROS:
                ps.append(f"{c} {_num(min(s))}" if min(s) == max(s) else f"{c} de {_num(min(s))} a {_num(max(s))}")
            elif c in B.SI_NO:
                ps.append(f"{c} {' o '.join(sorted(s))}")
            elif c in B.LISTAS or _listable(s, r["n"]):
                ps.append(f"{c}: {' | '.join(sorted(s))}")
            else:
                libres.append(c)
        if libres:
            ps.append(f"texto, se filtra por palabras que contiene: {', '.join(libres)}")
        comun = "; ".join(f"{c}: {x}" for c, x in B._COMUN[rb].items())
        out.append(f"- {rb}, {r['n']} productos. " + "; ".join(ps)
                   + (f". Igual en todos los productos del rubro, aunque no venga en cada fila: {comun}" if comun else ""))
    return "\n".join(out)


# ---------------------------------------------------------------- lo que recibe Luna, 5-dic, REFERENCIAS_ANTHROPIC
#
# Pedido de Martin, 5-dic: que la informacion que le llega al modelo sea completa y se vea desde el principio. Cada columna
# con su significado y su unidad, de `columnas.json` de la tienda, A2 y A5; las secciones con etiquetas, la tienda arriba
# y el mensaje al final, A8; la memoria de la charla en un bloque JSON con su explicacion, A7. Lo controla
# `lo_que_recibe.py` y su candado, `tests/test_lo_que_recibe.py`.
COLS = json.load(open(os.path.join(B.REPO, "data", "clientes", B.TIENDA, "columnas.json"), encoding="utf-8"))["columnas"]


def _frases(c):
    """Las frases que existen en una columna de texto largo, agrupadas por como empiezan: "Fabricado en China | Fabricado
    en Malasia o Vietnam segun linea". Un grupo se muestra si tiene de dos a diez frases cortas y cubre buena parte de la
    columna. Sale de la fuente, sin nada escrito por tienda."""
    segs = collections.Counter()
    for k in B.CLAVES:
        v = B.FUENTE[k].get(c)
        for s in {x.strip() for x in re.split(r"\.\s+|\.$", str(v or "")) if x.strip()}:
            segs[s] += 1
    grupos = collections.defaultdict(list)
    for s in segs:
        grupos[" ".join(s.split()[:2])].append(s)
    total = sum(segs.values()) or 1
    return [" | ".join(sorted(ss)) for ss in grupos.values()
            if 2 <= len(ss) <= 10 and all(len(s) <= 60 for s in ss) and sum(segs[s] for s in ss) >= 0.2 * total]


def glosario():
    """Cada columna que el modelo puede ver, con su significado, su unidad y, en los textos largos, las frases que existen."""
    vistas = {c for r in INDICE.values() for c in r["c"]} | {"precio", "peso", "dimensiones"}
    out = []
    for c in COLUMNAS:
        if c not in vistas:
            continue
        x = COLS.get(c) or {}
        linea = f"- {c}: {x.get('significado', 'sin significado en la fuente')}."
        if x.get("unidad"):
            linea += f" Unidad: {x['unidad']}."
        fr = _frases(c) if c in B.TEXTOS else []
        if fr:
            linea += " Frases que existen: " + "; ".join(fr) + "."
        out.append(linea)
    return "\n".join(out)

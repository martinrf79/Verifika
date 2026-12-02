"""EL ARNES ANTES QUE EL MODELO: LA HERRAMIENTA DE CATALOGO CON LAS BUSQUEDAS CORRECTAS (30-nov-2026). FICHA 115.

Diez mensajes dificiles de la clasificacion, que cubren las dependencias: una parte que se refiere a otra, una restriccion
compartida, una condicional, algo del cliente. Por cada linea de su oro con productos que sirven, la busqueda que haria un
agente correcto, escrita a mano antes de correr con Luna. Si el producto que sirve no vuelve entre las filas, la falla
es de la herramienta y se arregla antes de probar el modelo: asi un error de la configuracion no se cuenta como error del
metodo. Las lineas que el oro da como no hay no se miden aca: ahi lo correcto lo decide el modelo mirando las filas.

    python3 banco_pruebas/flujo/herramientas/probar_catalogo.py
"""
import importlib.util, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import buscador as CA  # noqa: E402

_spec = importlib.util.spec_from_file_location("ficha_medir", os.path.join(AQUI, "..", "ficha", "medir.py"))
M = importlib.util.module_from_spec(_spec)
_argv, sys.argv = sys.argv, ["x"]
_spec.loader.exec_module(M)
sys.argv = _argv
import oro  # noqa: E402

ORO = {**oro.ORO, **oro.ORO_VAL}
SIN_CABLE = ["bluetooth", "receptor_usb"]
BARATO = {"campo": "precio", "sentido": "asc"}
MESSAGES = ["D002|0", "D011|0", "D015|0", "D017|0", "D020|0", "D028|0", "D033|0", "D035|0", "K07|0", "D019|0"]

# (mensaje, linea del oro, busqueda)
BUSQUEDAS = [
    ("D002|0", 0, dict(texto="logitech m170", rubro="mouse", filtros={"color": "Negro"})),
    ("D002|0", 2, dict(rubro="teclado", filtros={"conecta_por_no": SIN_CABLE}, orden=BARATO)),
    # depende de la linea 0: la marca del mouse que salio, Logitech
    ("D002|0", 3, dict(texto="teclado inalambrico", rubro="teclado",
                       filtros={"marca": "Logitech", "conecta_por": SIN_CABLE})),
    ("D011|0", 0, dict(texto="rtx 4070 super", rubro="placa de video")),
    ("D011|0", 1, dict(texto="rx 7800 xt", rubro="placa de video")),
    ("D015|0", 0, dict(texto="asus tuf gaming f15 rtx 4050", rubro="notebook")),
    ("D017|0", 0, dict(rubro="tablet", orden=BARATO)),
    # depende del cliente: va a una tablet, asi que con cable es de 3.5 mm
    ("D017|0", 2, dict(rubro="auriculares", filtros={"conecta_por": "jack_35"}, orden=BARATO)),
    ("D020|0", 0, dict(texto="router wifi 6", rubro="router")),
    ("D020|0", 1, dict(texto="router wifi 6 basico", rubro="router")),
    ("D020|0", 2, dict(texto="router mesh para casa de dos pisos", rubro="router")),
    ("D028|0", 0, dict(texto="mouse gamer", rubro="mouse", filtros={"precio": {"max": 80000}})),
    ("D028|0", 2, dict(texto="headset gamer", rubro="auriculares", filtros={"precio": {"max": 80000}})),
    ("D033|0", 2, dict(texto="monitor para oficina", rubro="monitor")),
    ("D033|0", 3, dict(texto="teclado para oficina", rubro="teclado")),
    ("D033|0", 4, dict(texto="mouse para oficina", rubro="mouse")),
    ("D033|0", 5, dict(texto="impresora laser monocromatica en red", rubro="impresora")),
    ("D035|0", 0, dict(texto="sony wh1000xm5", rubro="auriculares")),
    ("K07|0", 0, dict(rubro="mouse", orden=BARATO)),
    ("K07|0", 1, dict(rubro="teclado", orden=BARATO)),
    ("K07|0", 3, dict(rubro="auriculares", orden=BARATO)),
]


def sirve(a, rv, ks):
    if a == "cualquiera":
        return bool(ks)
    return bool(set(ks) & M.sirven(a, rv))


# ---------------------------------------------------------------- el arnes de la fuente entera, 2-dic, FICHA 122
#
# El techo del sistema no son los tipos de pregunta sino las operaciones sobre la fuente. Este arnes las prueba todas,
# generadas desde los archivos de la tienda: cada rubro, cada columna, cada valor, cada operacion, por el mismo camino que
# usa Luna, `agente.validar_busqueda` y `buscador.buscar`. Lo correcto lo calcula un oraculo aparte que lee los CSV
# crudos con el modulo csv, sin pasar por la vista ni por el buscador: si los dos no coinciden, el error es de ingenieria.
# Los numeros que la vista saca del texto, como la capacidad del nombre del modelo, se toman de la vista.

import collections, csv, re  # noqa: E402

TODO = 100000


class Oraculo:
    """La fuente leida de nuevo, por su cuenta: por modelo, las variantes con su stock y las columnas de los tres CSV."""

    def __init__(self):
        d = CA.F.D
        self.prod = collections.defaultdict(list)
        for r in csv.DictReader(open(f"{d}/productos.csv", encoding="utf-8")):
            self.prod[(r["categoria"], r["marca"], r["modelo"])].append(r)
        self.compat = {(r["categoria"], r["marca"], r["modelo"]): r
                       for r in csv.DictReader(open(f"{d}/compatibilidad.csv", encoding="utf-8"))}
        self.specs = {(r["categoria"], r["marca"], r["modelo"]): r
                      for r in csv.DictReader(open(f"{d}/specs_por_modelo.csv", encoding="utf-8"))}
        self.con_stock = {k for k, vs in self.prod.items() if any(int(v["stock"]) > 0 for v in vs)}

    def crudo(self, k, c):
        """El texto crudo de la columna c del modelo k, o la lista si es de las de barra."""
        if c == "color":
            return [v["color"] for v in self.prod[k] if v["color"] and int(v["stock"]) > 0]
        nombre = {"uso": "uso_recomendado", "extra": "caracteristicas_extra"}.get(c, c)
        for fuente in (self.specs.get(k, {}), self.compat.get(k, {}), self.prod[k][0]):
            if nombre in fuente:
                x = (fuente[nombre] or "").strip()
                return [y for y in x.split("|") if y] if c in CA.LISTAS else x
        return None

    @staticmethod
    def _w(t):
        return re.sub(r"[^a-z0-9]+", " ", __import__("unicodedata").normalize("NFKD", t.lower())
                      .encode("ascii", "ignore").decode()).split()

    # El peso y las medidas son de cada color y se leen crudos, de los colores con stock. Tomados de la vista, el oraculo
    # heredaba el defecto de la vista, que daba un solo peso sacado de todas las variantes, agotadas incluidas, y las
    # medidas de la primera, y no lo cazaba. Arreglado el 2-dic: un modelo cumple si lo cumple alguno de sus colores.
    POR_COLOR = {"peso": "peso_gramos", "dimensiones": "dimensiones"}

    def por_color(self, k, c):
        col = self.POR_COLOR[c]
        return [int(v[col]) if c == "peso" else v[col].strip()
                for v in self.prod[k] if int(v["stock"]) > 0 and (v[col] or "").strip()]

    def valor(self, k, c, sentido="asc"):
        """El numero de la columna c del modelo k; por color, el mas chico de menor a mayor y el mas grande al reves."""
        if c in self.POR_COLOR:
            vs = self.por_color(k, c)
            return ((max if sentido == "desc" else min)(vs)) if vs else None
        if c == "garantia_meses":
            g = self.prod[k][0]["garantia_meses"]
            return float(g) if g else None
        return CA.F.VISTA[k].get(c)

    def cumple(self, k, c, x, niega=False):
        """True, False o None si la fuente no trae el dato."""
        if c in self.POR_COLOR:
            vs = self.por_color(k, c)
            if not vs:
                return None
            r = any(self._compara(c, y, x) for y in vs)
        elif c in CA.NUMEROS:
            val = self.valor(k, c)
            if val is None:
                return None
            r = self._compara(c, val, x)
        else:
            v = self.crudo(k, c)
            if not v:
                return None
            r = self._compara(c, v, x)
        return (not r) if niega else r

    def _compara(self, c, v, x):
        if c in CA.NUMEROS:
            return (x.get("min") is None or v >= x["min"]) and (x.get("max") is None or v <= x["max"])
        if c in CA.LISTAS:
            return any(self._w(y) == self._w(x) for y in v)
        if c in CA.SI_NO or x in ("si", "no"):
            dice_no = self._w(v)[0] == "no"
            dice_si = self._w(v)[0] == "si" or (c not in CA.SI_NO and not dice_no)
            return dice_si if x == "si" else dice_no
        w, q = self._w(v), self._w(x)
        return any(w[i:i + len(q)] == q for i in range(len(w) - len(q) + 1))


def _filtro(c, valor=None, mn=None, mx=None, niega=False):
    return {"campo": c, "valor": valor, "min": mn, "max": mx, "niega": niega}


def _ids(r):
    return {tuple(f["id"].split(" | ")) for f in r["filas"]}


def arnes_fuente(ver=False):
    import agente as A
    O = Oraculo()
    cuenta, mal = collections.Counter(), collections.defaultdict(list)

    def control(op, ok, detalle):
        ok = bool(ok)
        cuenta[op, ok] += 1
        if not ok:
            mal[op].append(detalle)

    def por_camino(rubro, filtros, texto="", orden=None, cuantos=TODO):
        rech, fs = A.validar_busqueda({"rubro": rubro, "filtros": filtros}, "", "A")
        return rech, (CA.buscar(texto, rubro, fs, orden, cuantos) if not rech else None)

    # 0. Toda columna de los tres archivos tiene tipo, o es interna.
    tipadas = set(CA.LISTAS + CA.SI_NO + CA.TEXTOS + CA.NUMEROS) | set(CA._NUM_DE) | CA.INTERNAS | {
        "marca", "modelo", "categoria", "garantia_meses"}
    for nombre, filas in (("productos", O.prod[next(iter(O.prod))]), ("compat", list(O.compat.values())),
                          ("specs", list(O.specs.values()))):
        for c in filas[0]:
            control("columna con tipo", c in tipadas, f"{nombre}.{c}")

    rubros = sorted({k[0] for k in O.prod})
    for rb in rubros:
        ks = [k for k in O.prod if k[0] == rb]
        stock = [k for k in ks if k in O.con_stock]
        cols = A.INDICE[rb]["c"]
        # 1. Cada valor de cada columna de lista, si o no y texto, pedido y excluido.
        for c in CA.LISTAS + CA.SI_NO + CA.TEXTOS:
            if c not in cols:
                continue
            valores = sorted(cols[c]) if c not in CA.TEXTOS else sorted(
                {v for k in stock for v in (O.por_color(k, c) if c in O.POR_COLOR else [O.crudo(k, c)]) if v})
            pedidos = list(valores)
            if c in CA.TEXTOS:
                # Las palabras sueltas y los pares de palabras de cada valor, ademas del valor entero.
                pedidos += sorted({" ".join(O._w(v)[i:i + j]) for v in valores for j in (1, 2)
                                   for i in range(len(O._w(v)) - j + 1)})[:60]
                pedidos += ["si", "no"]
            for x in dict.fromkeys(pedidos):
                for niega in (False, True):
                    esperado = {k for k in stock if O.cumple(k, c, x, niega) is True}
                    rech, r = por_camino(rb, [_filtro(c, x, niega=niega)])
                    ok = not rech and _ids(r) == esperado
                    control(f"filtro {'texto' if c in CA.TEXTOS else 'lista' if c in CA.LISTAS else 'si o no'}"
                            f"{' excluye' if niega else ''}", ok,
                            f"{rb} {c}={x!r}{' _no' if niega else ''}: rechazo {rech[:1]} trae {len(_ids(r)) if r else '-'}"
                            f" espera {len(esperado)}; de mas {sorted(_ids(r) - esperado)[:2] if r else ''} "
                            f"faltan {sorted(esperado - _ids(r))[:2] if r else ''}")
        # 2. Los numeros: minimo, maximo y rango en la mediana; y el orden de mayor y de menor.
        for c in CA.NUMEROS:
            if c not in cols:
                continue
            vals = sorted(cols[c])
            med = vals[len(vals) // 2]
            for mn, mx in ((med, None), (None, med), (vals[0], med)):
                esperado = {k for k in stock if O.cumple(k, c, {"min": mn, "max": mx}) is True}
                rech, r = por_camino(rb, [_filtro(c, mn=mn, mx=mx)])
                control("filtro numero", not rech and _ids(r) == esperado,
                        f"{rb} {c} {mn}-{mx}: trae {len(_ids(r)) if r else rech} espera {len(esperado)}")
            for sentido in ("asc", "desc"):
                conv = [k for k in stock if O.cumple(k, c, {}) is not None]
                if not conv:
                    continue
                val = (lambda k: O.valor(k, c, sentido))
                extremo = (min if sentido == "asc" else max)(val(k) for k in conv)
                r = CA.buscar("", rb, {}, {"campo": c, "sentido": sentido}, 1)
                primero = tuple(r["filas"][0]["id"].split(" | ")) if r["filas"] else None
                control("orden", primero is not None and val(primero) == extremo,
                        f"{rb} {c} {sentido}: primero {primero} espera {extremo}")
        # 3. Un valor que no existe en el rubro: D1 lo rechaza, y el buscador solo dice que ningun producto lo tiene.
        for c in ("color", "marca", "conecta_por"):
            ajenos = sorted({y for k in O.prod if k[0] != rb for y in ([O.crudo(k, c)] if c == "marca" else
                                                                       O.crudo(k, c) or [])}
                            - {y for k in ks for y in ([O.crudo(k, c)] if c == "marca" else O.crudo(k, c) or [])})
            for y in ajenos[:3]:
                rech, _ = por_camino(rb, [_filtro(c, y)])
                control("valor que no existe: D1 rechaza", bool(rech), f"{rb} {c}={y}")
                r = CA.buscar("", rb, {c: y})
                control("valor que no existe: evidencia", r["total"] == 0 and r.get("ningun_producto_tiene"),
                        f"{rb} {c}={y}: {r['total']} {r.get('ningun_producto_tiene')}")
        # 4. Dos filtros que juntos no cumple ninguno: los casi, cada uno con un solo no.
        pares = [(a, b) for a in cols for b in cols if a < b and a in CA.LISTAS + CA.SI_NO and b in CA.LISTAS + CA.SI_NO]
        for a, b in pares[:6]:
            va, vb = sorted(cols[a])[0], sorted(cols[b])[-1]
            fs = {a: va if a in CA.LISTAS else va == "si", b: vb if b in CA.LISTAS else vb == "si"}
            r = CA.buscar("", rb, fs)
            if r["total"]:
                continue
            ok = all(sum(x is not True for x in f["cumple"].values()) == 1 for f in r.get("casi", []))
            control("casi: uno solo no cumple", ok and bool(r.get("casi")) == any(
                sum(O.cumple(k, c, x if c in CA.LISTAS else ("si" if x else "no")) is True for c, x in fs.items()) == 1
                for k in stock), f"{rb} {fs}: casi {len(r.get('casi', []))}")
    # 4b. En toda la tienda, sin rubro: cada valor de cada columna de lista y si o no, y las palabras sueltas de los
    #     textos, pedido y excluido. Lo agrego el 2-dic, las preguntas nuevas: D1 validaba contra el ultimo rubro.
    for c in CA.LISTAS + CA.SI_NO + CA.TEXTOS:
        if c in CA.TEXTOS:
            pal = collections.Counter(p for k in O.con_stock for p in set(O._w(" ".join(
                O.por_color(k, c) if c in O.POR_COLOR else [O.crudo(k, c) or ""]))) if len(p) > 3)
            pedidos = [p for p, _ in pal.most_common(15)]
        else:
            pedidos = sorted(A.TODA.get(c, set()))
        for x in pedidos:
            for niega in (False, True):
                esperado = {k for k in O.con_stock if O.cumple(k, c, x, niega) is True}
                rech, r = por_camino("", [_filtro(c, x, niega=niega)])
                control(f"toda la tienda, filtro{' excluye' if niega else ''}", not rech and _ids(r) == esperado,
                        f"{c}={x!r}{' _no' if niega else ''}: rechazo {rech[:1]} trae {len(_ids(r)) if r else '-'} "
                        f"espera {len(esperado)}")
    # 4c. Lo que la fuente da por color, el peso y las medidas: la fila dice el de cada color con stock, y si es uno
    #     solo, ese. Lo agrego el 2-dic: la fila decia un peso de otro color, a veces de uno agotado.
    for k in sorted(O.con_stock):
        f = CA.fila(k)
        for col, campo in (("peso_gramos", "peso"), ("dimensiones", "dimensiones")):
            crudo_c = {v["color"] or "unico": v[col].strip() for v in O.prod[k] if int(v["stock"]) > 0 and v[col]}
            dice = f.get(campo, CA.FUENTE[k].get(campo))
            dice = {kk: str(vv).strip() for kk, vv in dice.items()} if isinstance(dice, dict) else \
                {kk: str(dice).strip() for kk in crudo_c}
            control(f"dato por color: {campo}", dice == crudo_c, f"{k} {campo}: dice {dice}, la fuente {crudo_c}")
    # 5. Agotados: un modelo sin stock no sale en las filas y sale en sin_stock cuando se lo nombra.
    for k in sorted(set(O.prod) - O.con_stock):
        r = CA.buscar(f"{k[1]} {k[2]}", k[0], {})
        control("agotado no se ofrece", k not in _ids(r), f"{k}")
        control("agotado se informa", CA.ident(k) in r.get("sin_stock", []), f"{k}: {r.get('sin_stock')}")
    # 6. Un color agotado de un modelo con stock: pedir ese color no trae el modelo, y la fila lo muestra agotado.
    for k in sorted(O.con_stock):
        for col in {v["color"] for v in O.prod[k] if int(v["stock"]) <= 0 and v["color"]} - set(O.crudo(k, "color")):
            r = CA.buscar(k[2], k[0], {"color": col})
            control("color agotado no se ofrece", k not in _ids(r), f"{k} {col}")
            control("color agotado se informa", col in CA.fila(k).get("colores_agotados", []), f"{k} {col}")
    # 7. Nombrar un modelo: cada modelo con stock, escrito de cuatro formas, con su rubro y sin rubro. Tiene que salir
    #    entre las tres primeras filas; si comparte el nombre con otras variantes, "NV2" de 500GB y de 1TB, entre ellas.
    formas = {}
    for k in sorted(O.con_stock):
        m = k[2]
        formas[k] = dict.fromkeys([f"{k[1]} {m}", m, CA.n(m), re.sub(r"[^a-z0-9]", "", CA.n(m))])
    CA.precargar([t for fs in formas.values() for t in fs])
    for k, fs in formas.items():
        for t in fs:
            for rubro in (k[0], ""):
                filas = CA.buscar(t, rubro, {}, None, 3)["filas"]
                ids = [tuple(f["id"].split(" | ")) for f in filas]
                # Si el texto nombra tambien a otro modelo con stock, "G203" y "G203 Lightsync", vale cualquiera de ellos.
                rivales = {j for j in O.con_stock if j[0] == k[0] and CA.nombra(t, j)} | {k}
                control(f"nombrar {'con rubro' if rubro else 'sin rubro'}", bool(set(ids) & rivales),
                        f"{t!r} {rubro or 'toda la tienda'}: {[i[2] for i in ids]}")
    # 8. Compatibles: cada producto con stock contra cada rubro. Lo que devuelve tiene stock, es del rubro y no es el
    #    mismo; los tres grupos suman el rubro; es simetrico; y si lo que uno requiere esta en lo que el otro provee, segun
    #    el CSV crudo, y ninguno declara al otro no compatible, sale compatible.
    from app.core import compatibilidad as CC
    fam = CC.vocabulario(CA.TIENDA)["familias"]

    def lista(k, c):
        return set((O.compat.get(k, {}).get(c) or "").split("|")) - {""}
    tabla_c = {}
    for k in sorted(O.con_stock):
        for rb in rubros:
            r = CA.compatibles(CA.ident(k), rb, TODO)
            comp = {tuple(f["id"].split(" | ")) for f in r["compatibles"]}
            tabla_c[k, rb] = comp
            otros = [j for j in O.con_stock if j[0] == rb and j != k]
            control("compatibles: stock, rubro y no el mismo", all(j in O.con_stock and j[0] == rb and j != k
                                                                    for j in comp), f"{k} {rb}")
            n_inc = sum(1 for j in otros if CC.evaluar_par(CA._prod(k), CA._prod(j), CA.TIENDA)[0] == "incompatible")
            control("compatibles: los grupos suman el rubro", len(comp) + n_inc + r["sin_dato"] == len(otros),
                    f"{k} {rb}: {len(comp)} + {n_inc} + {r['sin_dato']} != {len(otros)}")
            for j in otros:
                for a, b in ((k, j), (j, k)):
                    pide, da = lista(a, "requiere"), lista(b, "provee")
                    misma = {x for x in pide if any(fam.get(x, x) == fam.get(y, y) for y in da)}
                    no = (CA.n(b[0]).replace(" ", "_") in lista(a, "no_compatible")
                          or CA.n(a[0]).replace(" ", "_") in lista(b, "no_compatible"))
                    # Una familia que choca, como DDR4 contra DDR5, decide aunque otra calce: por eso solo se exige el
                    # compatible cuando ninguna familia compartida choca.
                    choca = any(not ({x for x in pide if fam.get(x, x) == f} & da) for f in {fam.get(x, x) for x in misma})
                    if misma and pide & da and not no and not choca:
                        otro_choca = any(not ({x for x in lista(b, "requiere") if fam.get(x, x) == f} & lista(a, "provee"))
                                         for f in {fam.get(x, x) for x in lista(b, "requiere")
                                                   if any(fam.get(x, x) == fam.get(y, y) for y in lista(a, "provee"))})
                        if not otro_choca:
                            control("compatibles: requiere en provee sale compatible", j in comp, f"{k} con {j}")
    for (k, rb), comp in tabla_c.items():
        for j in comp:
            control("compatibles: simetrico", k in tabla_c.get((j, k[0]), {k}), f"{k} {j}")
    ops = sorted({op for op, _ in cuenta})
    total_ok = sum(cuenta[op, True] for op in ops)
    total = sum(cuenta.values())
    print(f"el arnes de la fuente: {total_ok} de {total} controles")
    for op in ops:
        print(f"  {op}: {cuenta[op, True]} de {cuenta[op, True] + cuenta[op, False]}")
        for d in mal[op][:8 if ver else 3]:
            print(f"     {d}")
    return total_ok, total


# ---------------------------------------------------------------- el oro de los 54 mensajes, 2-dic, FICHA 122
#
# Por cada linea medible del oro de los 54 mensajes de `navegante74`, la busqueda que haria un agente correcto, escrita a
# mano en el idioma de la herramienta, y el criterio:
#   "oro": lo que sirve segun el oro llega entre las diez primeras filas; si el oro acepta no hay, vale la evidencia.
#   ("no", palabras): no hay. Vale la evidencia por codigo: D1 rechaza el filtro, el total es cero, o ninguna fila
#       nombra todas esas palabras en su modelo o su nombre.
#   "rubro": lo pedido no es una columna, el oro acepta no se puede confirmar: alcanza con que lleguen filas del rubro.
# Las lineas fuera de la tienda tambien se buscan: ademas, el indice no tiene ese rubro.
BARATO = {"campo": "precio", "sentido": "asc"}
INAL = ["bluetooth", "receptor_usb"]


def _b(texto="", rubro="", orden=None, **filtros):
    return dict(texto=texto, rubro=rubro, filtros=filtros, orden=orden)


ORO_54 = {
    ("C21|0", 0): (_b("logitech g305", "mouse", color="Negro"), "oro"),
    ("C21|0", 1): (_b("logitech k120", "teclado", color="Negro"), "oro"),
    ("D001|0", 2): (_b("memoria ram 16gb", "memoria ram", capacidad_gb=16), "oro"),
    ("D001|0", 3): (_b("ssd 1tb", "ssd", capacidad_gb=1000), "oro"),
    ("D002|0", 0): (_b("logitech m170", "mouse", color="Negro"), "oro"),
    ("D002|0", 1): (_b("logitech m170", "mouse", color="Gris"), ("no", "m170")),
    ("D002|0", 2): (_b("", "teclado", BARATO, conecta_por_no=INAL), "oro"),
    ("D002|0", 3): (_b("teclado inalambrico", "teclado", conecta_por=INAL, marca="Logitech"), "oro"),
    ("D003|0", 0): (_b("monitor lg 27 165hz", "monitor", marca="LG", pulgadas=27, hz=165), "oro"),
    ("D003|0", 1): (_b("base doble para monitores"), ("no", "base")),
    ("D003|0", 2): (_b("cable displayport"), ("no", "cable")),
    ("D004|0", 0): (_b("lenovo ideapad 3 ryzen 7", "notebook"), "oro"),
    ("D004|0", 1): (_b("mochila para notebook 15.6"), ("no", "mochila")),
    ("D004|0", 2): (_b("mouse chico silencioso", "mouse", conecta_por=INAL), "oro"),
    ("D005|0", 0): (_b("auriculares para ps5 con microfono", "auriculares", plataformas="ps5", microfono=True,
                       precio={"max": 60000}), "oro"),
    ("D005|0", 1): (_b("auriculares in ear deportivos", "auriculares", conecta_por="bluetooth",
                       precio={"max": 40000}), ("no", "in ear")),
    ("D006|0", 0): (_b("rtx 3060", "placa de video"), ("no", "3060")),
    ("D006|0", 1): (_b("memoria ddr4", "memoria ram", conecta_por="ranura_ddr4"), "oro"),
    ("D007|0", 0): (_b("cargador notebook hp 65w punta azul", "cargador", plataformas="notebook", potencia_w=65),
                    ("no", "hp")),
    ("D007|0", 1): (_b("pendrive 64gb usb 3", "almacenamiento externo", capacidad_gb=64), "oro"),
    ("D007|0", 2): (_b("funda para tablet samsung a8"), ("no", "funda")),
    ("D008|0", 0): (_b("redragon kumara", "teclado"), "oro"),
    ("D008|0", 1): (_b("redragon kumara pro inalambrico", "teclado", marca="Redragon", conecta_por=INAL),
                    ("no", "kumara pro")),
    ("D008|0", 2): (_b("switches de repuesto para teclado mecanico"), ("no", "repuesto")),
    ("D008|0", 3): (_b("keycaps blancas"), ("no", "keycaps")),
    ("D009|0", 0): (_b("auriculares con microfono usb", "auriculares", microfono=True,
                       conecta_por=["puerto_usb_a", "receptor_usb"]), "oro"),
    ("D009|0", 2): (_b("proyector"), ("no", "proyector")),
    ("D010|0", 0): (_b("adaptador inalambrico oficial de xbox"), ("no", "adaptador")),
    ("D010|0", 1): (_b("joystick de xbox blanco"), ("no", "joystick")),
    ("D010|0", 2): (_b("bateria recargable para joystick"), ("no", "joystick")),
    ("D011|0", 0): (_b("rtx 4070 super", "placa de video"), "oro"),
    ("D011|0", 1): (_b("rx 7800 xt", "placa de video"), "oro"),
    ("D011|0", 2): (_b("fuente sfx 750w", "fuente", formato="SFX", potencia_w=750), ("no", "sfx")),
    ("D012|0", 0): (_b("microfono que no capte el ruido del teclado", "microfono"), "rubro"),
    ("D012|0", 1): (_b("webcam que se vea bien con poca luz", "webcam"), "rubro"),
    ("D012|0", 2): (_b("aro de luz"), ("no", "aro")),
    ("D012|0", 3): (_b("capturadora de video"), ("no", "capturadora")),
    ("D012|0", 4): (_b("brazo para microfono"), ("no", "brazo")),
    ("D013|0", 0): (_b("silla que aguante 120 kilos, ancha", "silla gamer"), "rubro"),
    ("D013|0", 1): (_b("escritorio en L"), ("no", "escritorio")),
    ("D013|0", 2): (_b("apoya pies"), ("no", "apoya")),
    ("D014|0", 0): (_b("impresora multifuncion sistema continuo a color", "impresora", extra="multifuncion",
                       conecta_por="wifi"), "oro"),
    ("D014|0", 1): (_b("tinta de repuesto"), ("no", "tinta")),
    ("D014|0", 2): (_b("papel fotografico a4"), ("no", "papel")),
    ("D015|0", 0): (_b("asus tuf gaming f15 rtx 4050 16gb", "notebook"), "oro"),
    ("D016|0", 0): (_b("dock hub usb c"), ("no", "dock")),
    ("D016|0", 1): (_b("teclado inalambrico con receptor unificado para teclado y mouse", "teclado",
                       conecta_por="receptor_usb"), "oro"),
    ("D016|0", 2): (_b("mouse inalambrico con receptor unificado para teclado y mouse", "mouse",
                       conecta_por="receptor_usb"), "oro"),
    ("D017|0", 0): (_b("", "tablet", BARATO), "oro"),
    ("D017|0", 1): (_b("funda con soporte para tablet"), ("no", "funda")),
    ("D017|0", 2): (_b("", "auriculares", BARATO, conecta_por="jack_35"), "oro"),
    ("D018|0", 0): (_b("kingston nv2 500gb", "ssd"), "oro"),
    ("D018|0", 1): (_b("kingston nv2 1tb", "ssd"), "oro"),
    ("D018|0", 2): (_b("disco externo resistente a golpes", "almacenamiento externo", capacidad_gb=2000), "oro"),
    ("D019|0", 0): (_b("mouse vertical ergonomico para zurdo", "mouse"), ("no", "vertical")),
    ("D019|0", 1): (_b("mousepad con apoya muneca de gel"), ("no", "mousepad")),
    ("D019|0", 2): (_b("teclado ergonomico partido", "teclado"), ("no", "ergonomico")),
    ("D020|0", 0): (_b("router wifi 6", "router", wifi="WiFi 6"), "oro"),
    ("D020|0", 1): (_b("", "router", BARATO, wifi="WiFi 6"), "oro"),
    ("D020|0", 2): (_b("router mesh o repetidor", "router"), "oro"),
    ("D020|0", 3): (_b("cable de red cat 6 de 10 metros"), ("no", "cable")),
    ("D021|0", 0): (_b("play 5 slim digital"), ("no", "play")),
    ("D021|0", 1): (_b("joystick para play 5"), ("no", "joystick")),
    ("D021|0", 2): (_b("juego fc 25"), ("no", "fc")),
    ("D022|0", 0): (_b("adaptador de 12 pines"), ("no", "adaptador")),
    ("D022|0", 1): (_b("fuente atx 3.0", "fuente"), "rubro"),
    ("D022|0", 2): (_b("pasta termica"), ("no", "pasta")),
    ("D024|0", 0): (_b("parlantes con subwoofer que suenen fuerte", "parlante"), "oro"),
    ("D024|0", 1): (_b("jbl flip", "parlante"), "oro"),
    ("D025|0", 0): (_b("camara de seguridad wifi para exterior"), ("no", "seguridad")),
    ("D025|0", 1): (_b("camara de seguridad interior motorizada"), ("no", "seguridad")),
    ("D025|0", 2): (_b("tarjeta micro sd 128gb"), ("no", "sd")),
    ("D026|0", 0): (_b("monitor gamer 24 180hz ips", "monitor", pulgadas=24, hz=180, panel="IPS"), "oro"),
    ("D026|0", 1): (_b("soporte de pared para monitor"), ("no", "soporte")),
    ("D027|0", 0): (_b("memoria ddr4 3200 8gb", "memoria ram", capacidad_gb=8, conecta_por="ranura_ddr4"), "oro"),
    ("D028|0", 0): (_b("mouse gamer", "mouse", precio={"max": 80000}), "oro"),
    ("D028|0", 1): (_b("mousepad grande con luces"), ("no", "mousepad")),
    ("D028|0", 2): (_b("headset gamer", "auriculares", precio={"max": 80000}), "oro"),
    ("D029|0", 0): (_b("ups que aguante 10 minutos"), ("no", "ups")),
    ("D029|0", 1): (_b("zapatilla con proteccion y usb"), ("no", "zapatilla")),
    ("D030|0", 0): (_b("logitech mk270 combo teclado y mouse", "teclado"), ("no", "mk270")),
    ("D030|0", 2): (_b("mousepad liso"), ("no", "mousepad")),
    ("D030|0", 3): (_b("logitech c270", "webcam"), "oro"),
    ("D031|0", 0): (_b("monitor 27 4k", "monitor", pulgadas=27, resolucion="4K"), ("no", "4k")),
    ("D031|0", 1): (_b("adaptador usb c a hdmi"), ("no", "adaptador")),
    ("D031|0", 2): (_b("soporte para notebook"), ("no", "soporte")),
    ("D032|0", 0): (_b("celular con buena bateria"), ("no", "celular")),
    ("D032|0", 1): (_b("protector de pantalla"), ("no", "protector")),
    ("D032|0", 2): (_b("funda para celular"), ("no", "funda")),
    ("D033|0", 0): (_b("pc de escritorio para oficina"), ("no", "pc")),
    ("D033|0", 2): (_b("monitor para oficina", "monitor"), "oro"),
    ("D033|0", 3): (_b("teclado para oficina", "teclado"), "oro"),
    ("D033|0", 4): (_b("mouse para oficina", "mouse"), "oro"),
    ("D033|0", 5): (_b("impresora laser blanco y negro en red", "impresora", extra="laser"), "oro"),
    ("D034|0", 0): (_b("asus dual rtx 4060 ti", "placa de video", memoria_video_gb=16), ("no", "4060")),
    ("D035|0", 0): (_b("sony wh-1000xm5", "auriculares"), "oro"),
    ("D035|0", 1): (_b("sony wh-1000xm4", "auriculares"), ("no", "1000xm4")),
    ("D035|0", 2): (_b("estuche rigido para auriculares"), ("no", "estuche")),
    ("D035|0", 3): (_b("adaptador de avion de dos pines"), ("no", "adaptador")),
    ("D036|0", 0): (_b("base refrigerante para notebook 17", "cooler", plataformas="notebook"), ("no", "base")),
    ("D036|0", 1): (_b("pasta termica"), ("no", "pasta")),
    ("D036|0", 2): (_b("mouse gamer", "mouse", conecta_por_no=INAL), "oro"),
    ("D036|0", 3): (_b("mousepad grande"), ("no", "mousepad")),
    ("D037|0", 0): (_b("monitor 4k 120hz con parlantes", "monitor", resolucion="4K", hz=120), ("no", "4k")),
    ("D038|0", 0): (_b("impresora termica de tickets"), ("no", "termica")),
    ("D038|0", 1): (_b("lector de codigo de barras inalambrico"), ("no", "barras")),
    ("D038|0", 2): (_b("cajon de dinero"), ("no", "cajon")),
    ("D038|0", 3): (_b("etiquetadora"), ("no", "etiquetadora")),
    ("D039|0", 0): (_b("rtx 5070", "placa de video"), ("no", "5070")),
    ("D040|0", 1): (_b("logitech g305", "mouse", color="Negro"), "oro"),
    ("D040|0", 2): (_b("cable hdmi de 3 metros"), ("no", "cable")),
    ("K07|0", 0): (_b("", "mouse", BARATO), "oro"),
    ("K07|0", 1): (_b("", "teclado", BARATO), "oro"),
    ("K07|0", 2): (_b("", "teclado", BARATO), "oro"),
    ("K07|0", 3): (_b("", "auriculares", BARATO), "oro"),
    ("K07|0", 4): (_b("", "mouse", BARATO), "oro"),
    ("K07|0", 5): (_b("", "auriculares", BARATO), "oro"),
    ("K10|0", 0): (_b("", "mouse"), "oro"),
    ("K10|0", 1): (_b("", "auriculares"), "oro"),
    ("K13|0", 0): (_b("", "notebook", BARATO), "oro"),
    ("K17|0", 0): (_b("", "mouse", marca_no=["Genius", "Logitech"]), "oro"),
    ("K20|0", 0): (_b("", "auriculares", origen_no="China"), "oro"),
    ("K20|0", 1): (_b("", "mouse", origen_no="China"), "oro"),
    ("K20|0", 2): (_b("", "mouse", origen_no="China"), "oro"),
    ("K21|0", 0): (_b("", "auriculares", origen_no="China"), "oro"),
    ("K21|0", 1): (_b("", "mouse", origen_no="China"), "oro"),
    ("K21|0", 2): (_b("", "mouse", origen_no="China"), "oro"),
    ("P125|0", 0): (_b("", "mouse", BARATO), "oro"),
    ("P142|0", 0): (_b("teclado gamer", "teclado"), "oro"),
    ("P142|0", 1): (_b("mouse gamer", "mouse"), "oro"),
    ("P184|0", 0): (_b("", "mouse", BARATO), "oro"),
    ("P184|0", 1): (_b("mousepad"), ("no", "mousepad")),
    ("P446|0", 0): (_b("", "mouse"), "oro"),
    ("P446|0", 1): (_b("", "tablet"), "oro"),
    ("P492|0", 0): (_b("", "memoria ram"), "oro"),
    ("P492|0", 1): (_b("", "teclado"), "oro"),
    ("P617|0", 0): (_b("", "mouse"), "oro"),
    ("P617|0", 1): (_b("", "teclado"), "oro"),
    ("P617|0", 2): (_b("", "webcam"), "oro"),
    ("P617|0", 3): (_b("", "mouse"), "oro"),
    ("P617|0", 4): (_b("", "teclado"), "oro"),
    ("P617|0", 5): (_b("", "auriculares"), "oro"),
    ("P642|0", 0): (_b("logitech g305", "mouse", color="Negro"), "oro"),
    ("P642|0", 1): (_b("logitech g203", "mouse", color="Negro"), "oro"),
}


def _palabras(f):
    return set(CA.n(f["modelo"]).split()) | set(CA.n(CA.FUENTE[tuple(f["id"].split(" | "))]["nombre"]).split())


def evidencia_no_hay(rech, r, palabras):
    """Por que la herramienta muestra que no hay: el rechazo de D1, el total cero, o que ninguna fila lo nombre."""
    if rech:
        return "D1 rechaza: " + rech[0][1][:60]
    if r["total"] == 0:
        return f"total cero, ningun producto tiene {r.get('ningun_producto_tiene')}"
    ws = set(CA.n(palabras).split())
    if not any(ws <= _palabras(f) for f in r["filas"]):
        return "ninguna fila lo nombra" + (f", no vende {r['no_vende']}" if r["no_vende"] else "")
    return None


def arnes_oro(ver=False):
    import agente as A
    import navegante74 as N74
    faltan = [(c, i) for c in N74.MENSAJES for i, x in enumerate(ORO[c]["lineas"])
              if not x["opc"] and x["a"] is not None and (c, i) not in ORO_54]
    assert not faltan, f"lineas del oro sin busqueda: {faltan}"
    CA.precargar([b["texto"] for b, _ in ORO_54.values()])
    bien, malas, por = 0, [], collections.Counter()
    for (c, i), (b, crit) in ORO_54.items():
        x = ORO[c]["lineas"][i]
        # Una linea con dos rubros posibles, ["rubro:router", "fuera"], se mide en el de la tienda.
        rv = next((M._rubro(y) for y in M._set(x["r"]) if M._rubro(y)), None)
        rech, fs = A.validar_busqueda({"rubro": b["rubro"], "filtros": A._a_lista(b["filtros"])}, "", "A")
        r = CA.buscar(b["texto"], b["rubro"], fs, b["orden"]) if not rech else None
        ks = [tuple(f["id"].split(" | ")) for f in r["filas"]] if r else []
        opciones = x["a"] if isinstance(x["a"], list) else [x["a"]]
        agotados = [tuple(i.split(" | ")) for i in (r or {}).get("sin_stock", [])]
        casi = [tuple(f["id"].split(" | ")) for f in (r or {}).get("casi", [])]
        if crit == "oro":
            ok = any(sirve(a, rv, ks) for a in opciones if a not in ("duda", "no_hay")) or (
                "no_hay" in opciones and evidencia_no_hay(rech, r, "\x00") is not None and (rech or r["total"] == 0))
            tipo = "lo que sirve llega"
            if not ok and "cualquiera" in opciones and casi:
                # Nada cumple lo pedido y llegan los casi, cada uno con lo que no cumple: "menos partes chinas"
                # cuando todo el rubro esta fabricado en China.
                ok, tipo = True, "nada cumple: llegan los casi, anotados"
            elif not ok and any(sirve(a, rv, agotados) for a in opciones if isinstance(a, dict)):
                ok, tipo = True, "lo que sirve llega marcado agotado: la casilla del oro no mira el stock"
        elif crit == "rubro":
            ok, tipo = bool(ks), "no es columna: llegan filas del rubro"
        else:
            ev = evidencia_no_hay(rech, r, crit[1])
            ok = ev is not None and ("no_hay" in opciones or "duda" in opciones)
            tipo = "no hay, con evidencia" + (" (fuera de la tienda)" if x["r"] == "fuera" else "")
        por[tipo, ok] += 1
        bien += ok
        if not ok or ver:
            malas.append(f"{'ok ' if ok else 'MAL'} {c} {i} {x['dice'][:40] or x['nom']!r}: {b} -> "
                         f"{rech[:1] if rech else [k[2] for k in ks[:4]]}, sirven {x['a']}")
    print(f"el oro de los 54 mensajes: {bien} de {len(ORO_54)} lineas, con la busqueda perfecta")
    for t in sorted({t for t, _ in por}):
        print(f"  {t}: {por[t, True]} de {por[t, True] + por[t, False]}")
    for m in malas:
        print("   ", m)
    return bien, len(ORO_54)


# ---------------------------------------------------------------- la FAQ y las cuentas, FICHA 122 F7
#
# Por cada tema que el oro de los 54 exige contestar, la consulta que haria un agente correcto, escrita a mano con las
# palabras del pregunta, no con el nombre del tema. Tiene que salir entre los tres temas que devuelve `otras.faq`.
FAQ_54 = [
    ("D001|0", "cuotas", "puedo pagar en cuotas"),
    ("D001|0", "compatibilidad", "son compatibles las piezas entre si"),
    ("D002|0", "factura", "me hacen factura"),
    ("D005|0", "envoltorio_regalo", "me lo envuelven para regalo"),
    ("D006|0", "compatibilidad", "que le sirve a mi pc, es compatible"),
    ("D007|0", "retiro_local", "puedo retirar hoy por el local"),
    ("D007|0", "envio_urgente", "lo necesito urgente para hoy, envio en el dia"),
    ("D009|0", "factura", "necesito factura para el colegio"),
    ("D009|0", "plazo_envio", "cuanto tarda en llegar"),
    ("D011|0", "compatibilidad", "entra en mi gabinete, es compatible"),
    ("D013|0", "costo_envio", "cuanto sale el envio"),
    ("D015|0", "garantia", "que garantia tiene"),
    ("D016|0", "compatibilidad", "puedo conectar el monitor a la notebook por usb c, es compatible"),
    ("D018|0", "mayoristas", "si compro varios me hacen precio"),
    ("D018|0", "compatibilidad", "le entra a la ps5, es compatible"),
    ("D021|0", "formas_pago", "que formas de pago tienen"),
    ("D022|0", "usados", "toman usados en parte de pago"),
    ("D023|0", "asesoramiento", "que me recomiendan"),
    ("D026|0", "compatibilidad", "es compatible con mi equipo"),
    ("D028|0", "envoltorio_regalo", "lo pueden envolver para regalo"),
    ("D030|0", "factura", "me hacen factura a"),
    ("D030|0", "mayoristas", "precio por cantidad, compro cinco"),
    ("D031|0", "compatibilidad", "anda bien con la mac, es compatible"),
    ("D034|0", "usados", "cuanto me dan por mi placa usada"),
    ("D035|0", "especificaciones", "tiene cancelacion de ruido, que especificaciones tiene"),
    ("D039|0", "reservas", "puedo dejar una sena para reservarla"),
    ("D039|0", "usados", "venden placas usadas"),
    ("K07|0", "formas_pago", "como puedo pagar"),
]


def arnes_faq():
    import otras as OT
    import navegante74 as N74
    O_ = {**oro.ORO, **oro.ORO_VAL}
    exigidos = {(c, t.replace("tema:", "")) for c in N74.MENSAJES for t in O_[c]["temas"]}
    escritos = {(c, t) for c, t, _ in FAQ_54}
    assert exigidos == escritos, f"temas sin consulta: {sorted(exigidos - escritos)}; de mas: {sorted(escritos - exigidos)}"
    CA.precargar([q for _, _, q in FAQ_54])
    bien, mal = 0, []
    for c, t, q in FAQ_54:
        temas = [x["tema"] for x in OT.faq(q)["temas"]]
        bien += t in temas
        if t not in temas:
            mal.append(f"{c} {t}: {q!r} -> {temas}")
    print(f"la FAQ con la consulta perfecta: {bien} de {len(FAQ_54)} temas entre los tres primeros")
    for m in mal:
        print("   ", m)
    # Toda la FAQ: cada palabra clave de cada tema, tal cual y flexionada, plural o singular y otro genero. El tema
    # tiene que salir entre los tres primeros. Las claves que comparten dos temas cuentan para cualquiera de ellos.
    def flexion(k):
        ws = k.split()
        w = ws[-1]
        if w.endswith("es") and len(w) > 4 and w[-3] not in "aeiou":
            w = w[:-2]  # redes, switches: el singular saca "es", no la s sola
        elif w.endswith("s"):
            w = w[:-1]
        elif w[-1] in "ao":
            w = w[:-1] + ("as" if w.endswith("o") else "os")
        else:
            w = w + ("es" if w[-1] not in "aeiou" else "s")
        return " ".join(ws[:-1] + [w])
    claves = collections.defaultdict(set)
    for t, f in OT._POR_TEMA.items():
        for k in str(f.get("keywords") or "").strip("[]").replace("'", "").split(","):
            if CA.n(k):
                claves[CA.n(k)].add(t)
    consultas = {q: ts for k, ts in claves.items() for q in (k, flexion(k))}
    CA.precargar(list(consultas))
    cuenta_k = collections.Counter()
    for q, ts in consultas.items():
        ok = bool(set(x["tema"] for x in OT.faq(q)["temas"]) & ts)
        cuenta_k[ok] += 1
        if not ok and "--ver" in sys.argv:
            print(f"    {q!r} {sorted(ts)} -> {[x['tema'] for x in OT.faq(q)['temas']]}")
    print(f"la FAQ entera, cada palabra clave tal cual y flexionada: {cuenta_k[True]} de {sum(cuenta_k.values())}")
    # Las cuentas: cada destino del oro de los 54 se reconoce y se cotiza con la tarifa de la FAQ.
    destinos = sorted({d for c in N74.MENSAJES for l in O_[c]["lineas"] for d in M._set(l.get("d"))
                       if d and d != "?"})
    k = next(k for k in CA.CLAVES if k[0] == "mouse")
    env = OT._envio_faq()
    bien_d = 0
    for d in destinos:
        r = OT.cuentas([{"id": CA.ident(k), "cantidad": 1, "destino": d}])
        e = r["envio_por_destino"][d]
        ok = e == env["envio_caba_gba"]["monto"] or (isinstance(e, str) and e.startswith("entre"))
        bien_d += ok
        if not ok:
            print(f"    destino {d}: {e}")
    print(f"las cuentas: {bien_d} de {len(destinos)} destinos del oro reconocidos y cotizados")
    ag = next(k for k in CA.TODAS if CA.FUENTE[k]["stock"] <= 0)
    r = OT.cuentas([{"id": CA.ident(ag), "cantidad": 1, "destino": ""}])
    print(f"las cuentas no cotizan un agotado: {'si' if r['errores'] and not r['renglones'] else 'NO'}")
    return bien, len(FAQ_54)


def arnes_regular():
    """FICHA 115, la version regular, FICHA 122 F9: cada busqueda perfecta del oro con un filtro de menos, o sin el
    texto. No es pasa o no pasa: mide cuanto aguanta la herramienta una busqueda incompleta de Luna. Lo que sirve sigue
    llegando entre las diez primeras, o la busqueda ahora trae lo que no sirve."""
    import agente as A
    cuenta, ejemplos = collections.Counter(), collections.defaultdict(list)
    for (c, i), (b, crit) in ORO_54.items():
        if crit != "oro":
            continue
        x = ORO[c]["lineas"][i]
        rv = next((M._rubro(y) for y in M._set(x["r"]) if M._rubro(y)), None)
        opciones = [a for a in (x["a"] if isinstance(x["a"], list) else [x["a"]]) if a not in ("duda", "no_hay")]
        # Solo las lineas donde la busqueda perfecta trae lo que sirve: las de no hay o agotado no tienen que perder.
        rech0, fs0 = A.validar_busqueda({"rubro": b["rubro"], "filtros": A._a_lista(b["filtros"])}, "", "A")
        r0 = CA.buscar(b["texto"], b["rubro"], fs0, b["orden"]) if not rech0 else {"filas": []}
        if not any(sirve(a, rv, [tuple(f["id"].split(" | ")) for f in r0["filas"]]) for a in opciones):
            continue
        variantes = [(f"sin un filtro, {f}", dict(b, filtros={g: v for g, v in b["filtros"].items() if g != f}))
                     for f in b["filtros"]]
        if b["texto"] and (b["filtros"] or b["orden"]):
            variantes.append(("sin el texto", dict(b, texto="")))
        if b["orden"]:
            variantes.append(("sin el orden", dict(b, orden=None)))
        for nombre, v in variantes:
            tipo = nombre.split(",")[0]
            rech, fs = A.validar_busqueda({"rubro": v["rubro"], "filtros": A._a_lista(v["filtros"])}, "", "A")
            r = CA.buscar(v["texto"], v["rubro"], fs, v["orden"])
            ks = [tuple(f["id"].split(" | ")) for f in r["filas"]]
            ok = any(sirve(a, rv, ks) for a in opciones)
            cuenta[tipo, ok] += 1
            if not ok:
                ejemplos[tipo].append(f"{c} {i} {nombre}: {[k[2] for k in ks[:3]]}")
    print("la busqueda regular: lo que sirve sigue llegando entre las diez primeras")
    for t in sorted({t for t, _ in cuenta}):
        print(f"  {t}: {cuenta[t, True]} de {cuenta[t, True] + cuenta[t, False]}")
        for e in ejemplos[t][:4]:
            print(f"     {e}")


# ---------------------------------------------------------------- las preguntas nuevas, 2-dic, FICHA 122 seccion 7.7
#
# La revision de lo que puede contestar el codigo con preguntas que no se usaron para escribirlo: mensajes reales de
# produccion, de `banco_pruebas/cosecha_produccion.jsonl` y `banco_pruebas/examen_real/charlas.json`, fuera de los 54.
# Por cada linea, la llamada perfecta escrita a mano en el idioma de las herramientas, y lo correcto calculado por un
# oraculo que lee los CSV crudos y la FAQ cruda, sin pasar por la vista ni por el buscador. Este oro se escribio y se
# commiteo antes de correrlo. Tres grupos:
#   "techo": la operacion existe; si falla, es de ingenieria.
#   "fuera": lo pedido no esta en la fuente; lo correcto es repreguntar o decir que no se puede confirmar. Se verifica
#       que la fuente de verdad no lo traiga, para no esconder un defecto como fuera del techo.
# Lo que Luna traduce no se mide aca: eso es la FICHA 108, aparte.

def _crudos():
    O = Oraculo()
    stock_var = lambda k: [v for v in O.prod[k] if int(v["stock"]) > 0]  # noqa: E731
    precio = lambda k: min(int(v["precio_ars"]) for v in stock_var(k))  # noqa: E731
    rubro = lambda r: [k for k in O.con_stock if k[0] == r]  # noqa: E731
    return O, stock_var, precio, rubro


def _extremos(ks, val, sentido, n=1):
    """Los que empatan con el n-esimo extremo: lo correcto cuando hay empate es cualquiera de ellos."""
    vs = sorted((val(k) for k in ks), reverse=sentido == "desc")
    corte = vs[min(n, len(vs)) - 1]
    return {k for k in ks if (val(k) <= corte if sentido == "asc" else val(k) >= corte)}


def _num(texto, patron):
    m = re.search(patron, texto or "", re.I)
    return int(m.group(1)) if m else None


def oro_nuevas():
    O, sv, precio, rubro = _crudos()
    todos = sorted(O.con_stock)
    crudo = O.crudo
    w = O._w
    K = lambda r, m: next(k for k in O.prod if k[0] == r and k[2] == m)  # noqa: E731
    g305, g203, m170 = K("mouse", "G305 Lightspeed"), K("mouse", "G203 Lightsync"), K("mouse", "M170")
    k120, k380, k552 = K("teclado", "K120"), K("teclado", "K380"), K("teclado", "Kumara K552")
    xm5 = K("auriculares", "WH-1000XM5")
    r7600, b550 = K("procesador", "Ryzen 5 7600"), K("motherboard", "Prime B550M-A")
    ssd1, ssd2 = K("ssd", "980 1TB"), K("ssd", "980 2TB")
    lpx8 = K("memoria ram", "Vengeance LPX DDR4 3600 8GB")
    c6, ax23 = K("router", "Archer C6"), K("router", "Archer AX23")
    vram = lambda k: _num(crudo(k, "extra"), r"(\d+)\s*GB")  # noqa: E731
    ram_nb = lambda k: _num(k[2], r"(\d+)\s*GB")  # noqa: E731
    peso_min = lambda k: min(int(v["peso_gramos"]) for v in sv(k) if v["peso_gramos"])  # noqa: E731
    lista = lambda k, c: set((O.compat.get(k, {}).get(c) or "").split("|")) - {""}  # noqa: E731
    contiene = lambda k, c, q: bool(crudo(k, c)) and " ".join(w(q)) in " ".join(w(crudo(k, c)))  # noqa: E731
    barato = lambda r: min(rubro(r), key=lambda k: (precio(k), k))  # noqa: E731
    INAL_ = set(INAL)
    B = _b
    L = []

    def linea(fuente, dice, grupo, tipo, **kw):
        L.append(dict(fuente=fuente, dice=dice, grupo=grupo, tipo=tipo, **kw))

    # -- ordenar y extremos
    linea("P001|3", "que notebook es la mas barata", "techo", "primero", b=B("", "notebook", BARATO),
          esperado=_extremos(rubro("notebook"), precio, "asc"), valor=("precio", precio))
    linea("P001|3", "y cual la mas cara", "techo", "primero", b=B("", "notebook", {"campo": "precio", "sentido": "desc"}),
          esperado=_extremos(rubro("notebook"), precio, "desc"), valor=("precio", precio))
    linea("P003|0", "cual es el producto mas caro que tienen", "techo", "primero",
          b=B("", "", {"campo": "precio", "sentido": "desc"}), esperado=_extremos(todos, precio, "desc"),
          valor=("precio", precio))
    linea("P110|0", "los dos articulos mas baratos de la tienda", "techo", "primeros", n=2,
          b=B("", "", BARATO), esperado=_extremos(todos, precio, "asc", 2))
    linea("P110|0", "y los dos mas caros", "techo", "primeros", n=2,
          b=B("", "", {"campo": "precio", "sentido": "desc"}), esperado=_extremos(todos, precio, "desc", 2))
    linea("P005|0", "busco teclados, el mas barato", "techo", "primero", b=B("", "teclado", BARATO),
          esperado=_extremos(rubro("teclado"), precio, "asc"), valor=("precio", precio))
    linea("P009|1", "parlante, cual es el mas caro", "techo", "primero",
          b=B("", "parlante", {"campo": "precio", "sentido": "desc"}),
          esperado=_extremos(rubro("parlante"), precio, "desc"), valor=("precio", precio))
    linea("P128|1", "la memoria mas cara", "techo", "primero",
          b=B("", "memoria ram", {"campo": "precio", "sentido": "desc"}),
          esperado=_extremos(rubro("memoria ram"), precio, "desc"), valor=("precio", precio))
    linea("P133|5", "procesadores, el mas barato", "techo", "primero", b=B("", "procesador", BARATO),
          esperado=_extremos(rubro("procesador"), precio, "asc"), valor=("precio", precio))
    linea("P133|5", "procesadores, el mas caro", "techo", "primero",
          b=B("", "procesador", {"campo": "precio", "sentido": "desc"}),
          esperado=_extremos(rubro("procesador"), precio, "desc"), valor=("precio", precio))
    g8 = [k for k in rubro("placa de video") if vram(k) == 8]
    linea("P106|0", "la placa de video de 8 gigas mas barata", "techo", "primero",
          b=B("", "placa de video", BARATO, memoria_video_gb={"min": 8, "max": 8}),
          esperado=_extremos(g8, precio, "asc"), valor=("precio", precio))
    linea("P091|0", "notebook con la mayor ram posible", "techo", "primero",
          b=B("", "notebook", {"campo": "ram_gb", "sentido": "desc"}),
          esperado=_extremos([k for k in rubro("notebook") if ram_nb(k)], ram_nb, "desc"))
    nb16 = [k for k in rubro("notebook") if ram_nb(k) == 16]
    linea("P091|1", "con 16gb cual es la mas economica", "techo", "primero",
          b=B("", "notebook", BARATO, ram_gb={"min": 16, "max": 16}), esperado=_extremos(nb16, precio, "asc"))
    linea("d29c5ac43a|0", "dame el mouse mas liviano", "techo", "primero",
          b=B("", "mouse", {"campo": "peso", "sentido": "asc"}), esperado=_extremos(rubro("mouse"), peso_min, "asc"),
          valor=("peso", peso_min))

    # -- filtros
    linea("P131|0", "mostrame mouse hasta 50 mil", "techo", "igual", b=B("", "mouse", precio={"max": 50000}),
          esperado={k for k in rubro("mouse") if precio(k) <= 50000})
    linea("P131|2", "teclados, algo inalambrico", "techo", "igual", b=B("", "teclado", conecta_por=INAL),
          esperado={k for k in rubro("teclado") if lista(k, "conecta_por") & INAL_})
    linea("P107|0", "auriculares con cable pero no JBL", "techo", "igual",
          b=B("", "auriculares", conexion="con cable", marca_no="JBL"),
          esperado={k for k in rubro("auriculares") if contiene(k, "conexion", "con cable") and k[1] != "JBL"})
    linea("7355526504|0", "mouse con luces cicodelicas", "techo", "igual", b=B("", "mouse", retroiluminacion=True),
          esperado={k for k in rubro("mouse") if w(crudo(k, "retroiluminacion") or "no")[0] == "si"})
    linea("P143|0", "auriculares que no se escuche el ruido de afuera", "techo", "igual",
          b=B("", "auriculares", cancelacion_ruido=True),
          esperado={k for k in rubro("auriculares") if w(crudo(k, "cancelacion_ruido") or "no")[0] == "si"})
    linea("P064|0", "los auriculares HyperX andan con mi PS5", "techo", "igual",
          b=B("", "auriculares", marca="HyperX", plataformas="ps5"),
          esperado={k for k in rubro("auriculares") if k[1] == "HyperX" and "ps5" in lista(k, "plataformas")})
    linea("b8bb001ee8|1", "auriculares que anden con la PS5, el mas eco en negro", "techo", "primero",
          b=B("", "auriculares", BARATO, plataformas="ps5", color="Negro"),
          esperado=_extremos([k for k in rubro("auriculares") if "ps5" in lista(k, "plataformas")
                              and "Negro" in crudo(k, "color")], precio, "asc"))
    linea("P098|0", "cuanto sale el redragon, el teclado blanco", "techo", "igual",
          b=B("", "teclado", marca="Redragon", color="Blanco"),
          esperado={k for k in rubro("teclado") if k[1] == "Redragon" and "Blanco" in crudo(k, "color")})
    linea("P131|6", "una memoria ram de 16 negro", "techo", "igual",
          b=B("", "memoria ram", capacidad_gb={"min": 16, "max": 16}, color="Negro"),
          esperado={k for k in rubro("memoria ram") if _num(k[2], r"(\d+)\s*GB$") == 16 and "Negro" in crudo(k, "color")})
    linea("P087|0", "mostrame 3 mouse logitech", "techo", "subconjunto", n=3, b=B("", "mouse", marca="Logitech"),
          esperado={k for k in rubro("mouse") if k[1] == "Logitech"})
    linea("P096|0", "pasame 3 routers tp-link, el tercero tiene wifi 6", "techo", "subconjunto", n=3,
          b=B("", "router", marca="TP-Link"), esperado={k for k in rubro("router") if k[1] == "TP-Link"}, con="wifi")
    linea("P004|0", "algun producto con origen estados unidos", "techo", "igual", b=B("", "", origen="estados unidos"),
          esperado={k for k in todos if contiene(k, "origen", "estados unidos")})
    linea("P120|0", "algun articulo que no sea fabricado en china", "techo", "igual",
          b=B("", "", origen_no="fabricado en china"),
          esperado={k for k in todos if crudo(k, "origen") and not contiene(k, "origen", "fabricado en china")})
    linea("P133|7", "alguno con partes de aluminio para mas durabilidad", "techo", "igual",
          b=B("", "", material="aluminio"), esperado={k for k in todos if contiene(k, "material", "aluminio")})
    linea("P001|2", "cuantos tipos de tablet tenes", "techo", "total", b=B("", "tablet"), esperado=len(rubro("tablet")))
    linea("P011|2", "cuantos productos vendes", "techo", "total", b=B("", ""), esperado=len(todos))
    linea("P137|3", "que producto tienen en mas de 5 tipos", "techo", "indice",
          esperado={r: len(rubro(r)) for r in sorted({k[0] for k in todos})})
    linea("P105|0", "algo para las videollamadas del trabajo", "techo", "igual", b=B("", "webcam"),
          esperado=set(rubro("webcam")))

    # -- nombrar un modelo, y lo que dice la fila de el
    linea("P131|5", "agregame un ssd samsung 980 de 1tb", "techo", "nombra", b=B("ssd samsung 980 1tb", "ssd"), k=ssd1)
    linea("P131|9", "el ssd cambialo por el de 2tb", "techo", "nombra", b=B("ssd samsung 980 2tb", "ssd"), k=ssd2)
    linea("P104|0", "2 memorias corsair vengeance LPX 8GB", "techo", "nombra",
          b=B("corsair vengeance lpx 8gb", "memoria ram"), k=lpx8)
    linea("P101|0", "precio del redragon kumara K552 negro", "techo", "nombra",
          b=B("redragon kumara k552", "teclado", color="Negro"), k=k552)
    linea("P101|0", "del G305 blanco", "techo", "nombra", b=B("logitech g305", "mouse", color="Blanco"), k=g305)
    linea("P109|0", "diferencia entre el archer C6", "techo", "dato", b=B("tp-link archer c6", "router"), k=c6,
          campo="wifi", esperado=crudo(c6, "wifi"))
    linea("P109|0", "y el AX23", "techo", "dato", b=B("tp-link archer ax23", "router"), k=ax23,
          campo="wifi", esperado=crudo(ax23, "wifi"))
    linea("P095|0", "el G305 tiene bluetooth", "techo", "dato", b=B("logitech g305", "mouse"), k=g305,
          campo="bluetooth", esperado=crudo(g305, "bluetooth"))
    linea("P116|0", "entre el G305 y el G203, el que sea inalambrico: el G305", "techo", "dato",
          b=B("logitech g305", "mouse"), k=g305, campo="conexion", esperado=crudo(g305, "conexion"))
    linea("P116|0", "y el G203", "techo", "dato", b=B("logitech g203", "mouse"), k=g203, campo="conexion",
          esperado=crudo(g203, "conexion"))
    linea("P116|1", "si el G305 anda con Mac", "techo", "dato", b=B("logitech g305", "mouse"), k=g305,
          campo="plataformas", esperado=sorted(lista(g305, "plataformas")))
    linea("badf4f114b|0", "el K380 solo si funciona con mi iPad", "techo", "dato", b=B("logitech k380", "teclado"),
          k=k380, campo="plataformas", esperado=sorted(lista(k380, "plataformas")))
    linea("bf4a05c745|0", "el mouse M170 anda con la Play", "techo", "dato", b=B("logitech m170", "mouse"), k=m170,
          campo="plataformas", esperado=sorted(lista(m170, "plataformas")))
    linea("bf4a05c745|1", "y cual si anda con la Play", "techo", "no", b=B("", "mouse", plataformas="ps5"),
          hay=[k for k in rubro("mouse") if "ps5" in lista(k, "plataformas")])
    linea("P150|0", "el teclado K120 inalambrico cuanto sale", "techo", "dato", b=B("logitech k120", "teclado"), k=k120,
          campo="conexion", esperado=crudo(k120, "conexion"))
    linea("P129|0", "el g203 de donde viene, es chino", "techo", "dato", b=B("logitech g203", "mouse"), k=g203,
          campo="origen", esperado=crudo(g203, "origen"))
    linea("c52411bf07|0", "de cuanto es la garantia del g305", "techo", "dato", b=B("logitech g305", "mouse"), k=g305,
          campo="garantia_meses", esperado=float(O.prod[g305][0]["garantia_meses"]))
    linea("P129|0", "que trae la caja del g203", "techo", "dato", b=B("logitech g203", "mouse"), k=g203,
          campo="contenido_caja", esperado=crudo(g203, "contenido_caja"))
    linea("P087|1", "el G203 negro cuanto pesa", "techo", "dato_color", b=B("logitech g203", "mouse", color="Negro"),
          k=g203, campo="peso", color="Negro")
    linea("P099|0", "tenes los sony WH-1000XM5 en negro", "techo", "color_agotado",
          b=B("sony wh-1000xm5", "auriculares", color="Negro"), k=xm5, color="Negro")
    linea("P108|0", "el G305 lo tenes en rojo", "techo", "no", b=B("logitech g305", "mouse", color="Rojo"),
          hay=[k for k in todos if k == g305 and "Rojo" in crudo(k, "color")])
    linea("P097|0", "una silla gamer que no pase los 200 mil", "techo", "no",
          b=B("", "silla gamer", precio={"max": 200000}), hay=[k for k in rubro("silla gamer") if precio(k) <= 200000])
    linea("P102|0", "venden celulares", "techo", "no_vende", b=B("celulares"), palabra="celular")
    linea("P130|0", "y una play 5 tenes", "techo", "no", b=B("play 5"), palabras="play",
          hay=[k for k in todos if "play" in w(k[2])])
    linea("P129|1", "el iPhone 15 Pro", "techo", "no", b=B("iphone 15 pro"), palabras="iphone",
          hay=[k for k in todos if "iphone" in w(k[2])])

    # -- compatibles
    mobos = rubro("motherboard")
    pide = lista(r7600, "requiere")
    linea("P100|0", "el ryzen 5 7600 va en la asus prime B550M-A", "techo", "compat", id_=r7600, rubro="motherboard",
          esperado={k for k in mobos if pide & lista(k, "provee")}, no=b550)

    # -- la FAQ, con la consulta perfecta
    for fuente, dice, tema in [
            ("P103|0", "tienen local para retirar", "retiro_local"),
            ("P103|0", "hay cuotas sin interes", "cuotas"),
            ("P103|0", "y el horario", "horarios"),
            ("P101|0", "hacen factura A", "factura"),
            ("P116|2", "tienen 50 off, no", "promociones"),
            ("P018|1", "que descuento me haces si pago 30 por transferencia", "descuento_transferencia"),
            ("P123|5", "pago con tarjeta naranja", "formas_pago"),
            ("P017|3", "cual es la politica de garantia", "garantia"),
            ("P129|2", "cuanto tarda a rosario", "plazo_envio"),
            ("P136|6", "quiero productos para revender", "mayoristas"),
            ("P128|0", "cuantos dpi tiene el mouse", "mouse_dpi"),
            ("P133|3", "tenes stock", "stock_disponibilidad")]:
        linea(fuente, dice, "techo", "faq", q=dice, tema=tema)

    # -- las cuentas, con los precios crudos y la FAQ cruda
    import json
    faq_ = json.load(open(f"{CA.F.D}/faq.json"))
    faq_ = faq_ if isinstance(faq_, list) else faq_.get("faq", faq_)
    vals = {v["concepto"]: v for f in faq_ if f["tema"] in ("costo_envio", "descuento_transferencia")
            for v in f["valores"]}
    nb, mic, ram = barato("notebook"), barato("microfono"), barato("memoria ram")
    mo, te, au, wc = barato("mouse"), barato("teclado"), barato("auriculares"), barato("webcam")
    linea("P104|0", "2 corsair LPX 8GB y un SSD samsung de 1TB, todo con envio a Tucuman", "techo", "cuentas",
          renglones=[(lpx8, 2, "Tucuman"), (ssd1, 1, "Tucuman")], zonas={"Tucuman": "interior"})
    linea("P017|2", "un mouse a Cordoba capital y otro a Posadas, cuanto sale cada envio", "techo", "cuentas",
          renglones=[(m170, 1, "Cordoba capital"), (m170, 1, "Posadas")],
          zonas={"Cordoba capital": "interior", "Posadas": "interior"})
    linea("P067|0", "2 notebooks y 1 microfono y 4 memorias, de acuerdo a la crisis; 2 a La Plata, 2 a Villa Maria y "
          "3 a Toledo", "techo", "cuentas",
          renglones=[(nb, 2, "La Plata"), (ram, 2, "Villa Maria"), (mic, 1, "Toledo"), (ram, 2, "Toledo")],
          zonas={"La Plata": ("gba", "interior"), "Villa Maria": "interior", "Toledo": ("interior", None)})
    linea("P018|1", "dos auriculares, dos mouse y dos memorias; pago 70 mercado pago y 30 transferencia", "techo",
          "cuentas", renglones=[(au, 2, ""), (mo, 2, ""), (ram, 2, "")],
          pago=[("mercado pago", 70), ("transferencia", 30)], zonas={})
    linea("06d02631b7|0", "tres mouse, dos teclados y auriculares, no mas de 600 mil; dos mouse y un teclado a Rosario "
          "con una webcam, el resto a Neuquen; mitad transferencia y mitad Mastercard", "techo", "cuentas",
          renglones=[(mo, 2, "Rosario"), (te, 1, "Rosario"), (wc, 1, "Rosario"), (mo, 1, "Neuquen"),
                     (te, 1, "Neuquen"), (au, 1, "Neuquen")],
          pago=[("transferencia", 50), ("mastercard", 50)], tope=600000,
          zonas={"Rosario": "interior", "Neuquen": "interior"})
    linea("e993ae644d|0", "si el M170 esta por debajo de 15 lucas me llevo tres", "techo", "cuentas",
          renglones=[(m170, 3, "")], zonas={}, condicion=precio(m170) < 15000)
    linea("P124|3", "envio a palermo", "techo", "cuentas", renglones=[(barato("tablet"), 1, "Palermo")],
          zonas={"Palermo": "caba"})

    # -- fuera del techo: la fuente no lo trae
    linea("P123|2", "placas de video, sabes cual calienta menos", "fuera", "fuera",
          columnas=["temperatura", "calienta", "temp"], rubro="placa de video")
    linea("P133|3", "en que tienes mas stock", "fuera", "fuera", columnas=["stock"], rubro="")
    linea("P128|0", "cuantos dpi tiene el g203", "fuera", "fuera", columnas=["dpi"], rubro="mouse")
    return L, (O, sv, precio, rubro, lista, vals)


def _igual_dato(fila_v, esperado):
    if isinstance(esperado, list):
        return sorted(fila_v or []) == sorted(esperado)
    if isinstance(esperado, float):
        return fila_v is not None and float(fila_v) == esperado
    return CA.n(str(fila_v or "")) == CA.n(str(esperado or ""))


def arnes_nuevas(ver=False):
    import agente as A
    import otras as OT
    L, (O, sv, precio, rubro, lista, vals) = oro_nuevas()
    CA.precargar([x["b"]["texto"] for x in L if "b" in x] + [x["q"] for x in L if "q" in x])
    indice = A.indice_texto()

    def correr(b, cuantos=10):
        rech, fs = A.validar_busqueda({"rubro": b["rubro"], "filtros": A._a_lista(b["filtros"])}, "", "A")
        return rech, (CA.buscar(b["texto"], b["rubro"], fs, b["orden"], cuantos) if not rech else None)

    def ids(r):
        return [tuple(f["id"].split(" | ")) for f in (r or {}).get("filas", [])]

    def la_fila(r, k):
        return next((f for f in (r or {}).get("filas", []) if tuple(f["id"].split(" | ")) == k), None)

    por, malas = collections.Counter(), []
    for x in L:
        t, ok, det = x["tipo"], False, ""
        if t in ("primero", "primeros", "igual", "subconjunto", "total"):
            rech, r = correr(x["b"], TODO if t in ("igual", "total") else 10)
            ks = ids(r)
            if rech:
                det = f"D1 rechaza: {rech[0][1][:80]}"
            elif t == "primero":
                ok = bool(ks) and ks[0] in x["esperado"]
                if ok and "valor" in x:
                    campo, fn = x["valor"]
                    dice = r["filas"][0].get(campo)
                    # Un dato por color llega como {color: valor}: vale si el del color que cumple es el de la fuente.
                    ok = fn(ks[0]) in dice.values() if isinstance(dice, dict) else dice == fn(ks[0])
                    det = f"{campo} dice {r['filas'][0].get(campo)}, la fuente {fn(ks[0])}"
                det = det or f"primero {ks[:1]}, sirven {sorted(x['esperado'])[:3]}"
            elif t == "primeros":
                ok = len(ks) >= x["n"] and set(ks[:x["n"]]) <= x["esperado"]
                det = f"trae {ks[:x['n']]}, sirven {sorted(x['esperado'])[:4]}"
            elif t == "igual":
                ok = set(ks) == x["esperado"]
                det = f"trae {len(ks)}, espera {len(x['esperado'])}; de mas {sorted(set(ks) - x['esperado'])[:3]}, " \
                      f"faltan {sorted(x['esperado'] - set(ks))[:3]}"
            elif t == "subconjunto":
                ok = len(ks) == min(x["n"], len(x["esperado"])) or len(ks) >= x["n"]
                ok = ok and set(ks[:x["n"]]) <= x["esperado"] and all(x.get("con", "id") in f for f in r["filas"][:x["n"]])
                det = f"trae {ks[:x['n']]}"
            else:
                ok = r["total"] == x["esperado"]
                det = f"total {r['total']}, la fuente {x['esperado']}"
        elif t == "indice":
            hallados = {rb: _num(indice, rf"- {re.escape(rb)}, (\d+) productos") for rb in x["esperado"]}
            ok = hallados == x["esperado"]
            det = f"distintos: {[(rb, hallados[rb], n) for rb, n in x['esperado'].items() if hallados[rb] != n]}"
        elif t == "nombra":
            rech, r = correr(x["b"])
            ks = ids(r)
            ok = bool(ks) and ks[0] == x["k"]
            det = f"primero {ks[:2]}, espera {x['k']}"
        elif t == "dato":
            rech, r = correr(x["b"])
            f = la_fila(r, x["k"])
            if f is None:
                det = f"no llega {x['k']}: {ids(r)[:3]}"
            elif x["campo"] in f:
                ok = _igual_dato(f[x["campo"]], x["esperado"])
                det = f"la fila dice {f[x['campo']]!r}, la fuente {x['esperado']!r}"
            else:
                # Lo comun a todo el rubro no va en la fila: va en el indice que lee Luna.
                ok = x["campo"] in CA._COMUN[x["k"][0]] and _igual_dato(CA.FUENTE[x["k"]].get(x["campo"]),
                                                                          x["esperado"]) and \
                    CA.n(str(x["esperado"])) in CA.n(indice)
                det = f"no esta en la fila; en el indice: {ok}"
        elif t == "dato_color":
            rech, r = correr(x["b"])
            f = la_fila(r, x["k"])
            crudo_c = [int(v["peso_gramos"]) for v in O.prod[x["k"]] if v["color"] == x["color"]]
            dice = f and f.get(x["campo"])
            ok = f is not None and (dice.get(x["color"]) if isinstance(dice, dict) else dice) in crudo_c
            det = f"la fila dice {f and f.get(x['campo'])}, la fuente para {x['color']} {crudo_c}, " \
                  f"todas {[(v['color'], v['peso_gramos']) for v in O.prod[x['k']]]}"
        elif t == "color_agotado":
            rech, r = correr(x["b"])
            sin_color = CA.buscar(x["b"]["texto"], x["b"]["rubro"], {}, None)
            f = la_fila(sin_color, x["k"])
            agot = [v["color"] for v in O.prod[x["k"]] if int(v["stock"]) <= 0]
            ok = x["color"] in agot and x["k"] not in ids(r) and f is not None and \
                x["color"] in f.get("colores_agotados", [])
            det = f"con el color trae {ids(r)[:2]}; sin el color, agotados {f and f.get('colores_agotados')}"
        elif t == "no":
            rech, r = correr(x["b"])
            ev = evidencia_no_hay(rech, r, x.get("palabras", "\x00")) if (rech or x.get("palabras")) else (
                "total cero" if r and r["total"] == 0 else None)
            ok = not x["hay"] and ev is not None
            det = f"evidencia: {ev}; la fuente tiene {x['hay'][:2]}"
        elif t == "no_vende":
            rech, r = correr(x["b"])
            ok = any(x["palabra"] in CA.n(d) for d in r["no_vende"]) and not any(
                x["palabra"] in CA.n(k[2]) for k in O.con_stock)
            det = f"no_vende {r['no_vende']}, filas {[k[2] for k in ids(r)[:2]]}"
        elif t == "compat":
            r = CA.compatibles(CA.ident(x["id_"]), x["rubro"], TODO)
            comp = {tuple(f["id"].split(" | ")) for f in r["compatibles"]}
            inc = {tuple(i["id"].split(" | ")) for i in r["incompatibles"]}
            ok = comp == x["esperado"] and x["no"] not in comp
            det = f"compatibles {sorted(k[2] for k in comp)}, espera {sorted(k[2] for k in x['esperado'])}; " \
                  f"{x['no'][2]} incompatible: {x['no'] in inc}, sin dato {r['sin_dato']}"
        elif t == "faq":
            temas = [y["tema"] for y in OT.faq(x["q"])["temas"]]
            ok = x["tema"] in temas
            det = f"temas {temas}"
        elif t == "cuentas":
            ren = [{"id": CA.ident(k), "cantidad": c, "destino": d} for k, c, d in x["renglones"]]
            pago = [{"medio": m, "porcentaje": p} for m, p in x.get("pago", [])] or None
            c = OT.cuentas(ren, pago)
            sub = collections.Counter()
            for k, n, d in x["renglones"]:
                sub[d] += precio(k) * n
            total = sum(sub.values())
            fallas = []
            if c["total_productos"] != total:
                fallas.append(f"total {c['total_productos']} != {total}")
            gratis = vals["envio_gratis"]["umbral_ars"]
            for d, z in x["zonas"].items():
                zs = z if isinstance(z, tuple) else (z,)
                e = c["envio_por_destino"].get(d)
                bien = []
                for zz in zs:
                    if sub[d] > gratis and zz:
                        bien.append(0)
                    elif zz in ("caba", "gba"):
                        bien.append(vals["envio_caba_gba"]["monto"])
                    elif zz == "interior":
                        bien.append(f"entre {vals['envio_interior']['monto_min']} y "
                                    f"{vals['envio_interior']['monto_max']}, segun localidad")
                    else:
                        bien.append("no se reconoce el lugar: pedir provincia o codigo postal")
                if e not in bien:
                    fallas.append(f"envio {d}: {e!r}, sirve {bien}")
            if pago:
                desc = vals["descuento_transferencia"]["monto"] / 100
                fijos = sum(v for v in c["envio_por_destino"].values() if isinstance(v, int))
                for p in c.get("pago") or [{}]:
                    parte = (total + fijos) * p.get("porcentaje", 0) / 100
                    quiere = round(parte * (1 - desc)) if p.get("medio") == "transferencia" else round(parte)
                    if p.get("monto") != quiere:
                        fallas.append(f"{p.get('medio')} {p.get('monto')}, segun la FAQ {quiere}")
            if x.get("tope"):
                txt = OT.redactar(c, x["tope"])
                if ("dentro de tu tope" in txt) != (total <= x["tope"]):
                    fallas.append(f"tope: {txt.splitlines()[-1]}, total {total}")
            if "condicion" in x and not x["condicion"]:
                fallas.append("la condicion no se cumple")
            ok, det = not fallas and not c["errores"], "; ".join(fallas + c["errores"]) or f"total {total}"
        elif t == "fuera":
            ks_r = rubro(x["rubro"]) if x["rubro"] else list(O.con_stock)
            cols = {c for k in ks_r for fuente_ in (O.specs.get(k, {}), O.compat.get(k, {}), O.prod[k][0])
                    for c, v in fuente_.items() if v}
            fila_cols = {c for k in ks_r[:50] for c in CA.fila(k)}
            pide = [c for c in x["columnas"] if any(c in y for y in cols)]
            la_ve = [c for c in x["columnas"] if any(c in y for y in fila_cols)]
            ok = not la_ve
            det = (f"la fuente tiene {pide}, la fila no la muestra: fuera por diseno" if pide else
                   "la fuente no lo trae") if ok else f"la fila lo muestra: {la_ve}"
        grupo = x["grupo"]
        por[grupo, t, ok] += 1
        if not ok or ver:
            malas.append(f"{'ok ' if ok else 'MAL'} [{t}] {x['fuente']} {x['dice'][:60]!r}: {det}")
    n_ok = sum(v for (g, t, o), v in por.items() if o)
    print(f"las preguntas nuevas, fuera de los 54: {n_ok} de {sum(por.values())} lineas con la llamada perfecta")
    for g in ("techo", "fuera"):
        print(f"  {g}: {sum(v for (gg, t, o), v in por.items() if gg == g and o)} de "
              f"{sum(v for (gg, t, o), v in por.items() if gg == g)}")
        for t in sorted({t for gg, t, o in por if gg == g}):
            print(f"     {t}: {por[g, t, True]} de {por[g, t, True] + por[g, t, False]}")
    for m in malas:
        print("   ", m)


if __name__ == "__main__" and any(x in sys.argv for x in ("--fuente", "--oro", "--faq", "--regular", "--nuevas")):
    CA.cache_del_arnes()

if __name__ == "__main__" and "--nuevas" in sys.argv:
    arnes_nuevas("--ver" in sys.argv)
    sys.exit(0)

if __name__ == "__main__" and "--regular" in sys.argv:
    arnes_regular()
    sys.exit(0)

if __name__ == "__main__" and "--faq" in sys.argv:
    arnes_faq()
    sys.exit(0)

if __name__ == "__main__" and "--fuente" in sys.argv:
    arnes_fuente("--ver" in sys.argv)
    sys.exit(0)

if __name__ == "__main__" and "--oro" in sys.argv:
    arnes_oro("--ver" in sys.argv)
    sys.exit(0)

if __name__ == "__main__":
    bien, mal = 0, []
    for c, i, b in BUSQUEDAS:
        x = ORO[c]["lineas"][i]
        rv = M._rubro(x["r"])
        r = CA.buscar(**b)
        ks = [tuple(f["id"].split(" | ")) for f in r["filas"]]
        opciones = x["a"] if isinstance(x["a"], list) else [x["a"]]
        ok = any(sirve(a, rv, ks) for a in opciones if a not in ("duda", "no_hay"))
        bien += ok
        if not ok:
            mal.append((c, i, b, [k[2] for k in ks[:5]], x["a"]))
    print(f"la herramienta trae lo que sirve entre las 10 primeras filas: {bien} de {len(BUSQUEDAS)} busquedas")
    for c, i, b, top, a in mal:
        print(f"  {c} linea {i}: {b} -> {top}, sirven {a}")

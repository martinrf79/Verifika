"""LAS LINEAS DE LA FICHA, RESUELTAS POR EL CODIGO, 13-dic-2026. Parte de `ficha.py`, FICHA 123 y FICHA 133 seccion 4 bis.

Recibe la lectura de Luna, una linea por cada cosa que pide el cliente, y la resuelve en orden de dependencia: el
producto lo elige `buscador`, nunca Luna; solo comprar suma al pedido; los cambios al pedido entran como operaciones con
la frase literal del cliente; la FAQ entra por temas. Escribe un bloque por linea, y el pedido y las cuentas.
"""
import re

from app.core.formulario import buscador as B
from app.core.formulario.ficha_base import (CAMPOS, FUERA, MOSTRADO_MAX, NINGUNO, RUBROS, TODA, _k, _legible, _nombre,
                                            _pesos, _precio, n, valores)


# ---------------------------------------------------------------- la busqueda, por codigo

def _filtros_validos(rubro, filtros):
    """Los filtros que se pueden aplicar y los que no, FICHA 123 D1. Luna recibe la lista cerrada de cada rubro,
    `ficha_base.valores`, y el codigo controla contra la misma fuente: un valor que la tienda no tiene en esa columna,
    o una columna que el rubro no trae, no es no hay: es no se puede confirmar. Un valor que la tienda si tiene en esa
    columna, aunque no en este rubro, es no hay. La marca es identidad: una marca que no esta, no se vende."""
    voc = B.vocabulario()["valores"]
    ks = [k for k in B.TODAS if not rubro or n(k[0]) == n(rubro)]
    cerradas = valores(rubro)["cerradas"] if rubro in RUBROS else {}
    buenos, sin_dato = [], []
    for f in filtros or []:
        c, v = f.get("campo"), f.get("valor")
        if c not in CAMPOS or (v in (None, "") and f.get("min") is None and f.get("max") is None):
            continue
        if c in B.LISTAS and n(v) not in {n(x) for x in voc.get(c) or []}:
            sin_dato.append(f)
            continue
        if c in B.TEXTOS and c != "marca" and isinstance(v, str) and n(v) not in ("si", "no"):
            if c in cerradas:
                tiene = n(v) in {n(x) for x in voc.get(c) or []}
            else:
                tiene = any(n(x) == n(v) or B._contiene(x, v) for x in voc.get(c) or [])
            if not tiene:
                sin_dato.append(f)
                continue
        if c != "etiqueta" and not any(B.tiene_dato(B.FUENTE[k], c) for k in ks):
            sin_dato.append(f)
            continue
        buenos.append(f)
    return buenos, sin_dato


def _a_dict(filtros):
    """Los filtros de la lectura al formato de `buscador`: el mismo campo dos veces junta sus valores."""
    d = {}
    for f in filtros:
        c = f["campo"] + ("_no" if f.get("niega") else "")
        if f["campo"] in B.NUMEROS:
            x = d.setdefault(c, {})
            if f.get("min") is not None:
                x["min"] = f["min"]
            if f.get("max") is not None:
                x["max"] = f["max"]
            if f.get("valor") not in (None, "") and not x:
                try:
                    d[c] = float(str(f["valor"]).replace(",", "."))
                except ValueError:
                    d.pop(c, None)
            continue
        v = f.get("valor")
        if f["campo"] in B.SI_NO:
            v = n(v) not in ("no", "false")
            d[c] = v
            continue
        if c in d:
            d[c] = (d[c] if isinstance(d[c], list) else [d[c]]) + [v]
        else:
            d[c] = [v] if f["campo"] == "etiqueta" else v
    return d


def _evaluar(k, f):
    """Si un producto cumple un filtro: True, False o None si la fuente no lo dice."""
    d = _a_dict([f])
    if not d:
        return None
    (c, x), = d.items()
    try:
        return B.cumple(B.FUENTE[k], c, x)
    except ValueError:
        return None


def _resolver_nombre(texto, rubro):
    """Los modelos que el texto nombra. Primero por codigo exacto; si no, gana el que tiene mas palabras de su marca y
    modelo en el texto, con al menos un codigo con cifras: "Kingston Fury Beast DDR4 16GB" es la DDR4 3200 16GB y no
    la DDR5 5600 16GB. Empatados, son todos: se pregunta."""
    ks = [k for k in B.TODAS if (not rubro or rubro in (TODA, NINGUNO, FUERA) or n(k[0]) == n(rubro))]
    exactos = [k for k in ks if B.nombra(texto, k)]
    # "G502 Hero" nombra el G502 Hero y el G502 X por el codigo: gana el que tiene todas sus palabras en el texto
    pegado = n(texto).replace(" ", "")
    enteros = [k for k in exactos if all(w in pegado for w in n(k[2]).split())]
    if enteros:
        return enteros
    if exactos:
        return exactos
    palabras = set(n(texto).split())
    puntos = {}
    for k in ks:
        ws = set(n(f"{k[1]} {k[2]}").split())
        if any(any(c.isdigit() for c in w) for w in ws & palabras):
            puntos[k] = len(ws & palabras) - 0.01 * len(ws - palabras)
    if not puntos:
        return []
    mejor = max(puntos.values())
    return [k for k, x in puntos.items() if x == mejor][:3]


def _filtrar(ks, filtros):
    return [k for k in ks if all(_evaluar(k, f) is True for f in filtros)]


def _ordenar(ks, orden):
    return B._ordenar(ks, "", orden) if orden else sorted(ks, key=lambda k: (B.FUENTE[k]["precio"], k))


# ---------------------------------------------------------------- los bloques, escritos por el codigo

def _colores(k):
    v = B.FUENTE[k]
    t = ""
    if v["color"]:
        t = "en " + ", ".join(v["color"])
    if v["sin_stock_color"]:
        t += ("; " if t else "") + "sin stock en " + ", ".join(v["sin_stock_color"])
    return t


def _valor_texto(k, c):
    v = B.FUENTE[k]
    if c == "stock":
        return ("hay stock" + (f", {_colores(k)}" if _colores(k) else "")) if v["stock"] > 0 else "sin stock"
    if c == "color":
        return _colores(k) or "la tienda no informa colores"
    if c == "precio":
        return _pesos(v["precio"])
    if c == "etiqueta":
        return ", ".join(B.ETIQUETAS[k][:8]) or "sin dato"
    x = v.get(c)
    if x in (None, "", []):
        return "la tienda no informa ese dato"
    if isinstance(x, list):
        return ", ".join(str(y).replace("_", " ") for y in x)
    if isinstance(x, dict):
        return "; ".join(f"{a} {b}" for a, b in x.items())
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    return str(x)


def _fila_texto(k, campos=()):
    v = B.FUENTE[k]
    t = f"{k[1]} {k[2]}, {_pesos(v['precio'])}"
    if v["stock"] <= 0:
        t += ", sin stock"
    elif v["color"]:
        t += f", {_colores(k)}"
    for c in campos:
        if c in ("precio", "stock", "color", "total_del_pedido", "otro"):
            continue
        t += f", {_legible(c)}: {_valor_texto(k, c)}"
    return t


def _nombre_filtro(f):
    v = f.get("valor")
    if f.get("min") is not None or f.get("max") is not None:
        def num(x):
            return _pesos(x) if f["campo"] == "precio" else f"{x:g}"
        partes = []
        if f.get("min") is not None:
            partes.append("desde " + num(f["min"]))
        if f.get("max") is not None:
            partes.append("hasta " + num(f["max"]))
        v = " ".join(partes)
    t = f"{_legible(f['campo'])} {str(v).replace('_', ' ')}"
    return ("que no sea " if f.get("niega") else "") + t


def _evaluacion_texto(k, f):
    """Si el producto cumple lo que pidio o dio por cierto el cliente, y el dato real de la tienda."""
    r = _evaluar(k, f)
    real = _valor_texto(k, f["campo"]) if f["campo"] != "etiqueta" else ""
    pedido = _nombre_filtro(f)
    if r is None:
        return f"«{pedido}»: la tienda no lo informa"
    return f"«{pedido}»: {'sí' if r else 'no'}" + (f" ({_legible(f['campo'])}: {real})" if real else "")


class Turno:
    """Lo que el codigo resuelve en un turno: las lineas en orden, el pedido por operaciones y los bloques."""

    def __init__(self, lectura, anterior, mensaje):
        self.lec = lectura
        self.mensaje = mensaje
        self.ant = anterior or {}
        self.pedido = [dict(r) for r in self.ant.get("lineas") or []]
        self.mostrado = [dict(m) for m in self.ant.get("mostrado") or []]
        self.res = {}       # id de linea -> {"ks": [...], "ok": True/False/None}
        self.bloques = []   # {"tipo", "texto", "linea"}
        self.preguntas = []
        self.cambio_pedido = False
        self.pide_total = False
        self.lineas = {}
        for l in lectura.get("lineas") or []:
            # dos lineas con el mismo id no se pisan: la segunda se renombra y no hereda dependencias de nadie
            i = l.get("id") or f"L{len(self.lineas) + 1}"
            while i in self.lineas:
                i += "b"
            self.lineas[i] = dict(l, id=i)
        self.para_cambiar = {o.get("linea") for o in lectura.get("operaciones") or [] if o.get("op") == "cambiar"}

    # ---- lo mostrado, numerado
    def _mostrar(self, ks):
        ya = {m["id"]: m["n"] for m in self.mostrado}
        for k in ks:
            i = B.ident(k)
            if i not in ya:
                sig = max([m["n"] for m in self.mostrado], default=0) + 1
                self.mostrado.append({"n": sig, "id": i})
                ya[i] = sig
        self.mostrado = self.mostrado[-MOSTRADO_MAX:]

    def _de_mostrado(self, nums):
        por_n = {m["n"]: m["id"] for m in self.mostrado}
        return [_k(por_n[x]) for x in nums if x in por_n and _k(por_n[x]) in B.FUENTE]

    # ---- el orden de las lineas
    def orden(self):
        hechas, out = set(), []
        pend = list(self.lineas.values())
        for _ in range(len(pend) + 1):
            for l in list(pend):
                deps = {l.get("depende_de"), (l.get("condicion") or {}).get("linea")} - {None, ""}
                if deps <= hechas or not deps & set(self.lineas):
                    out.append(l)
                    hechas.add(l["id"])
                    pend.remove(l)
        return out + pend

    # ---- los candidatos de una linea
    def candidatos(self, l):
        rubro = l.get("rubro") if l.get("rubro") in RUBROS else ""
        ks, dudas = [], []
        ks += self._de_mostrado(l.get("mostrados") or [])
        for nm in l.get("nombrados") or []:
            r = _resolver_nombre(nm, rubro)
            if len(r) > 1:
                vistos = [k for k in r if B.ident(k) in {m["id"] for m in self.mostrado}]
                r = vistos[:1] if len(vistos) == 1 else r
            if len(r) > 1:
                dudas.append((nm, r))
            ks += r[:1] if len(r) == 1 else []
            if not r:
                dudas.append((nm, []))
        dep = l.get("depende_de")
        # "si no le sirve la DDR4, que otra hay": depende de esa linea por la condicion, no toma sus productos
        if dep and dep == (l.get("condicion") or {}).get("linea"):
            dep = None
        if dep in self.res and l["tipo"] != "compatibilidad" and not ks:
            ks += [k for k in self.res[dep]["ks"] if not rubro or n(k[0]) == n(rubro)]
        return list(dict.fromkeys(ks)), dudas

    # ---- una linea
    def resolver(self, l):
        tipo = l["tipo"]
        cond = l.get("condicion")
        if cond and not self._condicion(l, cond):
            self.res[l["id"]] = {"ks": [], "ok": None, "salteada": True}
            return
        nombra = l.get("nombrados") or l.get("mostrados")
        unidades = any(int(r.get("cantidad") or 0) > 0 for r in l.get("reparto") or [])
        if l.get("aclarar") and tipo != "tienda" and (
                not nombra if tipo != "comprar" else (nombra or not unidades or l.get("rubro") not in RUBROS)):
            # lo que no se puede saber sin preguntar: no se anota ni se busca, se pregunta. Una compra de un rubro con
            # sus unidades dichas si se anota, propuesta, y la pregunta va igual: la duda es de otra cosa, FICHA 134
            # defecto 1. Sin unidades, "¿lo sumo?", o con un producto nombrado, "¿cuál de los dos?", no se anota
            self.res[l["id"]] = {"ks": [], "ok": None}
            return
        if (tipo in ("listar", "consultar") and l.get("rubro") == TODA and not l.get("orden") and not l.get("filtros")
                and not l.get("nombrados") and not l.get("mostrados") and not set(l.get("datos") or []) - {"precio"}):
            # toda la tienda sin un criterio para elegir: lo que se puede decir son los rubros
            return self._tienda(dict(l, temas=[], datos=[]))
        if tipo == "tienda":
            return self._tienda(l)
        if l.get("rubro") == FUERA:
            self.res[l["id"]] = {"ks": [], "ok": False}
            self._bloque(l, f"Lo que pedís en «{l['frase']}» no está entre los rubros que vende la tienda.")
            return
        if tipo == "compatibilidad":
            return self._compatibilidad(l)
        if "total_del_pedido" in (l.get("datos") or []):
            self.pide_total = True
        ks, dudas = self.candidatos(l)
        rubro = l.get("rubro") if l.get("rubro") in RUBROS else ""
        buenos, sin_dato = _filtros_validos(rubro, l.get("filtros"))
        nota_sin = [f"«{_nombre_filtro(f)}»" for f in sin_dato]
        if dudas and not ks:
            for nm, r in dudas:
                if r:
                    self._mostrar(r)
                    self._bloque(l, f"Con «{nm}» tengo más de un modelo: "
                                    + "; ".join(_fila_texto(k) for k in r) + ".", "pregunta")
                else:
                    self._bloque(l, f"No encontré «{nm}» en la tienda.")
            self.res[l["id"]] = {"ks": [], "ok": False}
            return
        if tipo in ("consultar", "comparar") and ks:
            return self._sobre_productos(l, ks, buenos, nota_sin)
        if tipo == "consultar" and not ks and (l.get("datos") or []) == ["total_del_pedido"]:
            self.res[l["id"]] = {"ks": [], "ok": True}
            return
        # listar, comprar, o consultar sin producto: se busca. Comprar lo que nombro o eligio de lo mostrado lleva todos
        # esos productos, no el primero, FICHA 134 defecto 2
        if tipo == "comprar" and not l.get("cuantos") and ks and (l.get("nombrados") or l.get("mostrados")):
            l = dict(l, cuantos=len(ks))
        elegidos, texto = self._buscar(l, rubro, ks, buenos, nota_sin)
        self.res[l["id"]] = {"ks": elegidos, "ok": bool(elegidos)}
        if tipo == "comprar":
            if l["id"] in self.para_cambiar:
                return
            self._comprar(l, elegidos, texto, bool(ks))
        else:
            if texto:
                self._bloque(l, texto)

    def _condicion(self, l, cond):
        ref = self.res.get(cond.get("linea") or "")
        t = cond.get("tipo")
        if t == "si_no_hay":
            return not (ref and ref.get("ok"))
        if t == "si_cumple":
            if ref and ref.get("ok") is None and not ref.get("salteada"):
                self._bloque(l, f"Para «{l['frase']}» no puedo confirmar la condición: la tienda no tiene ese dato.")
            return bool(ref and ref.get("ok") is True)
        if t == "si_no_cumple":
            # "si no le sirve, que otra hay": si la tienda no puede confirmar, la lista se muestra igual, porque
            # mostrar no compra nada. Una compra solo se hace cuando se sabe que no cumple.
            if l["tipo"] != "comprar" and ref and ref.get("ok") is None and not ref.get("salteada"):
                return True
            return bool(ref and ref.get("ok") is False)
        if t == "si_total_no_supera" and cond.get("monto"):
            rubro = l.get("rubro") if l.get("rubro") in RUBROS else ""
            ks, _ = self.candidatos(l)
            elegidos, _ = self._buscar(l, rubro, ks, _filtros_validos(rubro, l.get("filtros"))[0], [])
            if not elegidos:
                return True
            suma = sum(_precio(r["producto"]) * int(r["cantidad"] or 0) for r in self.pedido if r.get("producto"))
            suma += _precio(B.ident(elegidos[0])) * sum(max(1, int(x.get("cantidad") or 1)) for x in l.get("reparto") or [{}])
            if suma > cond["monto"]:
                self._bloque(l, f"Con «{l['frase']}» el total pasaría {_pesos(cond['monto'])}: "
                                f"no lo sumo, como pediste.")
                return False
            return True
        return True

    def _buscar(self, l, rubro, ks, buenos, nota_sin):
        """Elige por codigo. Devuelve las claves elegidas y el bloque."""
        tipo = l["tipo"]
        orden = l.get("orden")
        cuantos = l.get("cuantos") or (1 if tipo == "comprar" else 5)
        exig = [f for f in buenos if not f.get("preferente")]
        pref = [f for f in buenos if f.get("preferente")]
        if tipo == "comprar" and not orden:
            orden = None  # sin orden, el mas barato que cumple: _ordenar ordena por precio
        if ks:
            base = _filtrar(ks, exig)
        else:
            base = B.filtrar(rubro, _a_dict(exig)) if (rubro or exig) else list(B.CLAVES)
        notas = []
        con_pref = _filtrar(base, pref) if pref else base
        if pref and not con_pref and base:
            notas.append("No encontré con " + " y ".join(f"«{_nombre_filtro(f)}»" for f in pref)
                         + ": te paso lo más cercano.")
        elif pref:
            base = con_pref
        lista = _ordenar(base, orden)
        ya_vistos = ""
        if tipo == "listar" and not orden and not l.get("cuantos") and not ks:
            # sin orden ni cantidad pedida, primero lo que el cliente todavia no vio: "pasame otras opciones" no
            # repite lo ya mostrado. Con orden no: "el mas barato" es el mas barato aunque ya lo haya visto.
            vistos = {m["id"] for m in self.mostrado}
            lista = [k for k in lista if B.ident(k) not in vistos] + [k for k in lista if B.ident(k) in vistos]
            # con un criterio nuevo, "alguno sirve para la play?", se contesta primero por lo que ya vio de ese rubro,
            # y despues van los que no vio: sirve para "alguno de esos" y para "otras opciones", FICHA 134 defecto 4
            vistos_rubro = [_k(m["id"]) for m in self.mostrado if _k(m["id"]) in B.FUENTE
                            and (not rubro or n(_k(m["id"])[0]) == n(rubro))]
            if buenos and vistos_rubro:
                cumplen = [k for k in vistos_rubro if k in set(base)]
                ya_vistos = ("De los que ya te mostré, cumplen: " + ", ".join(f"{k[1]} {k[2]}" for k in cumplen) + "."
                             if cumplen else "De los que ya te mostré, ninguno cumple con eso.")
        if nota_sin:
            notas.append("Sobre " + ", ".join(nota_sin) + ": la tienda no tiene ese dato, no lo puedo confirmar.")
        if not lista and ks:
            pedidos = " y ".join(f"«{_nombre_filtro(f)}»" for f in exig + pref)
            return [], " ".join([f"{k[1]} {k[2]}: no lo tengo con {pedidos}. Lo que hay: {_fila_texto(k)}."
                                 for k in ks[:3]] + notas)
        if not lista:
            r = B.buscar("", rubro, _a_dict(exig), orden, 3) if rubro else {"filas": []}
            nada = f"No tengo {rubro or 'productos'}" + (" con " + " y ".join(f"«{_nombre_filtro(f)}»" for f in exig)
                                                       if exig else "") + "."
            casi = [_k(f["id"]) for f in r.get("casi") or []][:3]
            if casi:
                self._mostrar(casi)
                nada += " Lo más cercano: " + "; ".join(
                    _fila_texto(k) + " (" + ", ".join(_evaluacion_texto(k, f) for f in exig) + ")" for k in casi) + "."
            agot = [_k(x) for x in r.get("sin_stock") or []]
            if agot:
                nada += " Sin stock: " + ", ".join(f"{k[1]} {k[2]}" for k in agot) + "."
            return [], " ".join([nada] + notas)
        elegidos = lista[:cuantos]
        if tipo == "comprar":
            return elegidos, " ".join(notas)
        self._mostrar(elegidos)
        campos = list(dict.fromkeys([f["campo"] for f in buenos if f["campo"] not in ("precio", "etiqueta")]
                                    + ([orden["campo"]] if orden and orden["campo"] != "precio" else [])
                                    + [c for c in l.get("datos") or [] if c in CAMPOS]))
        cab = (rubro.capitalize() if rubro else "De toda la tienda")
        if orden:
            cab += f", por {_legible(orden['campo'])} de {'mayor a menor' if orden['sentido'] == 'desc' else 'menor a mayor'}"
        cab += f": tengo {len(lista)}" + (f", te paso {len(elegidos)}" if len(lista) > len(elegidos) else "") + "."
        filas = "\n".join(f"- {_fila_texto(k, campos)}" for k in elegidos)
        extra = self._dato_otro(l)
        return elegidos, "\n".join(x for x in [ya_vistos, cab, filas, " ".join(notas), extra] if x)

    def _dato_otro(self, l):
        if "otro" in (l.get("datos") or []):
            return f"Sobre «{l.get('dato_dicho') or l['frase']}»: la tienda no tiene ese dato."
        return ""

    def _sobre_productos(self, l, ks, buenos, nota_sin):
        self._mostrar(ks)
        datos = [c for c in l.get("datos") or [] if c != "total_del_pedido"]
        partes, oks = [], []
        orden = l.get("orden")
        if l["tipo"] == "comparar" and orden:
            ks = _ordenar(ks, orden)
        for k in ks:
            t = f"{k[1]} {k[2]}: {_pesos(B.FUENTE[k]['precio'])}"
            for c in datos:
                if c in ("precio", "otro"):
                    continue
                t += f"; {_legible(c)}: {_valor_texto(k, c)}"
            for f in buenos:
                r = _evaluar(k, f)
                oks.append(r)
                t += f"; {_evaluacion_texto(k, f)}"
            partes.append(t + ".")
        if l["tipo"] == "comparar" and orden and len(ks) > 1:
            partes.append(f"El de {'más' if orden['sentido'] == 'desc' else 'menos'} {_legible(orden['campo'])}: "
                          f"{ks[0][1]} {ks[0][2]}.")
        if nota_sin:
            partes.append("Sobre " + ", ".join(nota_sin) + ": la tienda no tiene ese dato, no lo puedo confirmar.")
        extra = self._dato_otro(l)
        if extra:
            partes.append(extra)
        ok = None if not oks or any(o is None for o in oks) else all(oks)
        if not buenos:
            ok = True
        self.res[l["id"]] = {"ks": ks, "ok": ok}
        self._bloque(l, "\n".join(partes))

    def _compatibilidad(self, l):
        if l.get("equipo_del_cliente"):
            # el equipo del cliente no esta en la fuente: no se afirma nada, FICHA 123 seccion 4. Si pregunta por un
            # producto de la tienda, van sus datos de compatibilidad para que el cliente los compare con su equipo.
            ks, _ = self.candidatos(dict(l, tipo="consultar"))
            rubro = l.get("rubro") if l.get("rubro") in RUBROS else ""
            buenos, sin_dato = _filtros_validos(rubro, l.get("filtros")) if rubro else ([], [])
            exig = [f for f in buenos if not f.get("preferente")]
            if ks and exig:
                # lo que el cliente dijo de su equipo con un valor de la tienda, como "placa DDR5", se verifica contra el
                # producto: eso si lo sabe la tienda
                evs = [_evaluar(ks[0], f) for f in exig]
                if all(e is not None for e in evs):
                    self.res[l["id"]] = {"ks": ks[:1], "ok": all(evs)}
                    self._bloque(l, f"Con lo que me dijiste de tu {l['equipo_del_cliente']}, el {ks[0][1]} {ks[0][2]}: "
                                    + "; ".join(_evaluacion_texto(ks[0], f) for f in exig) + ".")
                    return
            t = (f"Con lo que sé de tu {l['equipo_del_cliente']} no puedo confirmar si te sirve: la tienda no tiene sus "
                 f"datos. Si me decís el modelo exacto o qué ranuras y conexiones tiene, lo busco.")
            for k in ks[:2]:
                datos = [f"{_legible(c)}: {_valor_texto(k, c)}" for c in ("conecta_por", "plataformas", "requiere",
                                                                         "no_compatible") if B.tiene_dato(B.FUENTE[k], c)]
                if datos:
                    t += f"\nLo que dice la tienda del {k[1]} {k[2]}: " + "; ".join(datos) + "."
            if not ks and exig:
                # sin un producto de la tienda nombrado, y con un filtro que la tienda si puede aplicar, como la fuente
                # recomendada de 550 W, se lista lo que lo cumple: el aviso de arriba queda. Sin filtro no se lista:
                # memorias de escritorio para "mi notebook" serian una respuesta falsa.
                ks, lista = self._buscar(dict(l, tipo="listar"), rubro, [], buenos,
                                         [f"«{_nombre_filtro(f)}»" for f in sin_dato])
                t += "\n" + lista if lista else ""
            self.res[l["id"]] = {"ks": ks, "ok": None}
            self._bloque(l, t)
            return
        ks, _ = self.candidatos(dict(l, tipo="consultar"))
        if not ks and l.get("depende_de") in self.res:
            ks = self.res[l["depende_de"]]["ks"][:1]
        rubro = l.get("rubro") if l.get("rubro") in RUBROS else ""
        if not ks:
            self.res[l["id"]] = {"ks": [], "ok": None}
            self._bloque(l, f"Para «{l['frase']}» necesito saber con qué producto: ¿me decís el modelo?", "pregunta")
            return
        ref = ks[0]
        if not rubro or n(rubro) == n(ref[0]):
            buenos, _ = _filtros_validos(ref[0], l.get("filtros"))
            # "alguno sirve para la play 5?" sobre los mostrados: se evaluan todos, no el primero
            return self._sobre_productos(dict(l, tipo="consultar"), [k for k in ks if n(k[0]) == n(ref[0])], buenos, [])
        from app.core import compatibilidad as C
        comp, incomp, sin = [], [], 0
        for j in _ordenar([j for j in B.CLAVES if n(j[0]) == n(rubro)], l.get("orden")):
            v, motivo = C.evaluar_par(B._prod(ref), B._prod(j), B.TIENDA)
            if v == "compatible":
                comp.append(j)
            elif v == "incompatible":
                incomp.append(j)
            else:
                sin += 1
        buenos, _ = _filtros_validos(rubro, l.get("filtros"))
        comp = _filtrar(comp, [f for f in buenos if not f.get("preferente")])
        cuantos = l.get("cuantos") or 5
        if comp:
            self._mostrar(comp[:cuantos])
            t = (f"{rubro.capitalize()} compatible con el {ref[1]} {ref[2]}: tengo {len(comp)}.\n"
                 + "\n".join(f"- {_fila_texto(k)}" for k in comp[:cuantos]))
        else:
            t = f"No tengo {rubro} confirmado como compatible con el {ref[1]} {ref[2]}."
        if sin:
            t += f"\nDe otros {rubro} la tienda no tiene el dato para confirmarlo."
        self.res[l["id"]] = {"ks": comp[:cuantos], "ok": bool(comp)}
        self._bloque(l, t)

    def _tienda(self, l):
        from app.core.formulario import otras as O
        from app.core.formulario.respuesta import faq_texto, _envio
        temas = [t for t in l.get("temas") or [] if t in O._POR_TEMA]
        destinos = [r.get("destino") for r in l.get("reparto") or [] if r.get("destino")]
        partes = []
        if destinos and ("costo_envio" in temas or "envios" in temas or not temas):
            sub = sum(_precio(r["producto"]) * int(r["cantidad"] or 0) for r in self.pedido if r.get("producto"))
            umbral = O._envio_faq()["envio_gratis"]["umbral_ars"]
            for d in destinos:
                e = _envio(d, sub)
                t = f"Envío a {d}: " + ("gratis" if e == 0 else _pesos(e) if isinstance(e, int) else e)
                partes.append(t + (f", con tu pedido de {_pesos(sub)}" if sub else "")
                              + f". Es gratis en compras de más de {_pesos(umbral)}.")
            temas = [t for t in temas if t not in ("costo_envio",)]
        for t in temas:
            partes.append(faq_texto(O._POR_TEMA[t]).strip())
        if "otro" in (l.get("datos") or []) and not partes:
            partes.append(f"Sobre «{l.get('dato_dicho') or l['frase']}»: la tienda no tiene ese dato.")
        if not partes and l.get("rubro") == TODA:
            partes.append("La tienda vende: " + ", ".join(RUBROS) + ".")
        if not partes:
            partes.append(f"Sobre «{l['frase']}»: eso no lo puedo contestar desde la tienda.")
        self.res[l["id"]] = {"ks": [], "ok": True}
        self._bloque(l, "\n".join(partes), "faq")

    # ---- el pedido
    def _comprar(self, l, elegidos, nota, nombrado):
        if not elegidos:
            self._bloque(l, nota or f"Para «{l['frase']}» no encontré un producto.")
            return
        # cada producto elegido lleva el reparto entero: "los dos mas baratos" son dos renglones, FICHA 134 defecto 2
        reparto = [r for r in l.get("reparto") or [] if int(r.get("cantidad") or 0) > 0] or [{"cantidad": 1, "destino": None}]
        elegido = "cliente" if nombrado else "propuesto"
        nuevos = []
        for k in elegidos:
            color = next((f["valor"] for f in l.get("filtros") or [] if f["campo"] == "color" and not f.get("niega")
                          and f.get("valor") and n(f["valor"]) in {n(c) for c in B.FUENTE[k]["color"]}), None)
            nuevos += [{"que": l["reescrita"] or l["frase"], "rubro": k[0], "producto": B.ident(k), "elegido_por": elegido,
                        "cantidad": int(r["cantidad"]), "destino": r.get("destino"), "color": color} for r in reparto]
        pedidos = int(l.get("cuantos") or 1)
        if len(elegidos) < pedidos:
            nota = " ".join(x for x in [nota, f"Pediste {pedidos} y encontré {len(elegidos)} que cumplen."] if x)
        # lo mismo que ya esta anotado, con el mismo producto, cantidad y destino, es repetirlo: no se suma dos veces
        ya = {(r.get("producto"), n(r.get("destino")), int(r.get("cantidad") or 0)) for r in self.pedido}
        if all((x["producto"], n(x["destino"]), x["cantidad"]) in ya for x in nuevos):
            return
        # "sumame 3 de esos": el mismo producto, color y destino ya anotado se junta en su renglon al final del turno,
        # en `unificar_destinos`, asi "mejor 2" despues cambia uno solo
        self.pedido += nuevos
        self.cambio_pedido = True
        if not nombrado:
            self._mostrar(elegidos)
            crit = []
            if l.get("orden"):
                crit.append(f"por {_legible(l['orden']['campo'])}")
            elif not [f for f in l.get("filtros") or [] if f["campo"] != "color"]:
                crit.append("el más barato")
            fs = [f for f in l.get("filtros") or [] if f["campo"] != "color"
                  and all(_evaluar(k, f) is True for k in elegidos)]
            if fs:
                crit.append("con " + " y ".join(f"«{_nombre_filtro(f)}»" for f in fs))
            t = f"Para «{l['frase']}» te propongo " + " y ".join(
                f"el {k[1]} {k[2]}, {_pesos(B.FUENTE[k]['precio'])}" for k in elegidos)
            t += (f", {' '.join(crit)}" if crit else "") + "."
            self._bloque(l, " ".join(x for x in [t, nota] if x), "propuesta")
        elif nota:
            self._bloque(l, nota)

    def operaciones(self):
        msg = set(n(self.mensaje).split())
        for o in self.lec.get("operaciones") or []:
            palabras = set(n(o.get("frase")).split())
            i = (o.get("renglon") or 0) - 1
            if o.get("op") == "confirmar" and o.get("renglon") is None:
                for r in self.pedido:
                    r["elegido_por"] = "cliente"
                self.cambio_pedido = True
                continue
            if not palabras or not palabras <= msg:
                self.preguntas.append("No me quedó claro qué querés cambiar del pedido: ¿me lo decís de nuevo?")
                continue
            if not 0 <= i < len(self.pedido):
                self.preguntas.append("No encontré en el pedido lo que querés cambiar: ¿me decís cuál es?")
                continue
            r = self.pedido[i]
            op = o.get("op")
            if op == "quitar":
                c = o.get("cantidad")
                if c and 0 < c < int(r["cantidad"]):
                    r["cantidad"] = int(r["cantidad"]) - c
                else:
                    r["cantidad"] = 0
            elif op == "cantidad" and o.get("cantidad") is not None:
                r["cantidad"] = max(0, int(o["cantidad"]))
            elif op == "destino" and o.get("destino"):
                c = o.get("cantidad")
                if c and 0 < c < int(r["cantidad"]):
                    r["cantidad"] = int(r["cantidad"]) - c
                    self.pedido.append(dict(r, cantidad=c, destino=o["destino"]))
                else:
                    r["destino"] = o["destino"]
            elif op == "cambiar":
                l = self.lineas.get(o.get("linea") or "")
                ks = (self.res.get(l["id"]) or {}).get("ks") if l else None
                if not ks:
                    self.preguntas.append("No encontré el producto por el que querés cambiar: ¿me decís cuál?")
                    continue
                k = ks[0]
                nombrado = bool(l.get("nombrados") or l.get("mostrados"))
                r.update({"producto": B.ident(k), "rubro": k[0], "que": l.get("reescrita") or l["frase"],
                          "elegido_por": "cliente" if nombrado else "propuesto",
                          "color": next((f["valor"] for f in l.get("filtros") or [] if f["campo"] == "color"
                                         and not f.get("niega") and f.get("valor")), None)})
                if not nombrado:
                    self._mostrar([k])
            elif op == "confirmar":
                r["elegido_por"] = "cliente"
            self.cambio_pedido = True
        self.pedido = [r for r in self.pedido if int(r.get("cantidad") or 0) > 0]

    def _bloque(self, l, texto, tipo="linea"):
        if texto:
            self.bloques.append({"tipo": tipo, "texto": texto.strip(), "linea": l["id"] if l else None})

    # ---- todo el turno
    def correr(self):
        orden = self.orden()
        # primero las lineas que no son comprar, para que las operaciones de cambiar tengan su producto
        for l in orden:
            try:
                self.resolver(l)
            except Exception as e:  # noqa: BLE001 — una linea rota no tira el turno: se pregunta
                self.res[l["id"]] = {"ks": [], "ok": None, "error": f"{type(e).__name__}: {e}"[:200]}
                self._bloque(l, f"Sobre «{l['frase']}» no pude buscarlo: ¿me lo decís de otra forma?", "pregunta")
            if l.get("aclarar") and _pregunta_valida(l["aclarar"]):
                self.preguntas.append(l["aclarar"].strip())
        # las operaciones van sobre los renglones como estaban: se aplican antes de los nuevos de comprar
        nuevos = self.pedido[len(self.ant.get("lineas") or []):]
        self.pedido = self.pedido[:len(self.ant.get("lineas") or [])]
        self.operaciones()
        self.pedido = unificar_destinos(self.pedido + nuevos)


_NO_VOSEO = re.compile(r"\b(usted|ustedes|desea|indique|confirme|elija|digame|dígame|prefiere|tú|tienes|quieres|"
                       r"puedes|dime)\b", re.I)


def _pregunta_valida(t):
    from app.core.formulario import redaccion as RD
    return bool(t) and not re.search(r"\d|\$", t) and not _NO_VOSEO.search(t) and not any(
        f" {m} " in f" {n(t)} " for m in RD.MARCAS if len(m) > 2)


# ---------------------------------------------------------------- el pedido y las cuentas, de la ficha anterior

def unificar_destinos(pedido):
    """Un destino escrito de dos formas, Concordia y concordia, o Córdoba y Cordoba, es uno: queda la primera forma que
    se anoto, y los renglones del mismo producto, color y destino se juntan en uno, asi el envio se cobra una vez.
    FICHA 134 defecto 3. Corre al final de cada turno, sobre todo el pedido: lo cubre entre por donde entre el destino."""
    forma, out = {}, []
    for r in pedido:
        r = dict(r)
        if r.get("destino"):
            r["destino"] = forma.setdefault(n(r["destino"]), r["destino"].strip())
        igual = next((x for x in out if x.get("producto") and x.get("producto") == r.get("producto")
                      and n(x.get("destino")) == n(r.get("destino")) and n(x.get("color")) == n(r.get("color"))), None)
        if igual:
            igual["cantidad"] = int(igual["cantidad"] or 0) + int(r["cantidad"] or 0)
            if r.get("elegido_por") == "cliente":
                igual["elegido_por"] = "cliente"
        else:
            out.append(r)
    return out


def bloque_pedido(lineas):
    if not lineas:
        return ""
    por_destino = {}
    for l in lineas:
        por_destino.setdefault(l.get("destino") or "", []).append(l)
    out = []
    for d, ls in por_destino.items():
        out.append(f"Envío a {d}:" if d else "Sin destino todavía:")
        for l in ls:
            if l.get("producto"):
                marca = "" if l.get("elegido_por") == "cliente" else " (propuesto)"
                c, pu = int(l["cantidad"] or 0), _precio(l["producto"])
                col = f" {l['color']}" if l.get("color") else ""
                out.append(f"- {c} {_nombre(l['producto'])}{col}, {_pesos(pu)} c/u"
                           + (f", {_pesos(c * pu)} los {c}" if c > 1 else "") + marca)
            else:
                out.append(f"- {l['cantidad']} {l['que']}: falta elegir el modelo")
    return "\n".join(out)


def bloque_cuentas(lineas, pago, tope=None):
    from app.core.formulario.respuesta import _envio
    con = [l for l in lineas if l.get("producto")]
    if not con:
        return ""
    sub = {}
    for l in con:
        sub[l.get("destino") or ""] = sub.get(l.get("destino") or "", 0) + _precio(l["producto"]) * l["cantidad"]
    out, total = [f"Total de productos: {_pesos(sum(sub.values()))}."], 0
    for d, s in sub.items():
        if not d:
            out.append(f"Sin destino: productos {_pesos(s)}, el envío cuando me digas a dónde va.")
            total += s
            continue
        e = _envio(d, s)
        if isinstance(e, int):
            out.append(f"{d}: productos {_pesos(s)}, envío {'gratis' if e == 0 else _pesos(e)}, total {_pesos(s + e)}.")
            total += s + e
        else:
            out.append(f"{d}: productos {_pesos(s)}, envío {e}.")
            total += s
    out.append(f"Total del pedido con envíos: {_pesos(total)}.")
    if tope:
        out.append(f"Entra en tu tope de {_pesos(tope)}." if total <= tope else
                   f"Se pasa de tu tope de {_pesos(tope)} por {_pesos(total - tope)}.")
    partes = [p for p in pago or [] if p.get("porcentaje")]
    if partes and any(p.get("medio") for p in partes):
        # la parte sin medio dicho va como "medio a definir": no lleva el descuento de la transferencia, y la parte
        # que si es transferencia lo lleva, como en "70 por ciento transferencia" y el resto sin decir
        partes = [dict(p, medio=p.get("medio") or "medio a definir") for p in partes]
        from app.core.pago_split import calcular_split
        from app.core.formulario.otras import _valores
        vd = _valores("descuento_transferencia")
        dv = next((v for v in vd.values() if (v.get("unidad") or "").lower() == "porcentaje"), {})
        s = calcular_split(total, partes, int(dv.get("monto") or 0), str(dv.get("condicion") or ""))
        if s.get("ok"):
            txt = [f"{p['porcentaje']:g}% {p['medio']}: {_pesos(p['monto_final_ars'])}"
                   + (f", con {_pesos(p['descuento_ars'])} de descuento" if p.get("descuento_ars") else "")
                   for p in s["partes"]]
            out.append("Pago: " + "; ".join(txt) + f". Total a pagar: {_pesos(s['total_final_ars'])}.")
            return "\n".join(out)
    if partes:
        txt = [f"{p['porcentaje']:g}% {p.get('medio') or 'medio a definir'}: {_pesos(total * p['porcentaje'] / 100)}"
               for p in partes]
        out.append("Pago: " + "; ".join(txt) + ".")
    return "\n".join(out)

"""LA RESPUESTA Y LA MEMORIA, pasos 4 a 7 de `arquitectura/ARNES.md`, 7-dic-2026.

Del formulario que sale de la lectura a la respuesta al cliente, todo por codigo y contra la fuente:
- cada linea se busca en la tienda: lo nombrado con la identidad, exists, ambiguous o not_found; lo demas con sus
  condiciones y su orden; lo que no hay, con lo mas cercano y la condicion que ningun producto cumple;
- lo que no es columna se contesta con "la ficha no lo dice";
- lo que la tienda no vende, con su alternativa de `no_vendidas.json`;
- las preguntas a la tienda, con la respuesta literal de la FAQ;
- las cuentas, el envio por destino, el tope y el pago, con `otras.cuentas`, la misma del banco;
- todas las dudas juntas en una sola pregunta, al final.

La memoria es el estado de la charla: el pedido, lo ofrecido con su numero, la pregunta pendiente, el tope y el pago.
Cambiar, quitar y reservar se aplican sobre ese estado. El estado se le pasa a la lectura del turno siguiente.

    python3 banco_pruebas/formulario/respuesta.py RA1        # las respuestas de una corrida, a RESPUESTAS_RA1.md
"""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, "..", ".."))
HERR = os.path.join(REPO, "banco_pruebas", "flujo", "herramientas")
for p in (REPO, HERR, AQUI):
    if p not in sys.path:
        sys.path.insert(0, p)

import buscador as B  # noqa: E402
import otras as O  # noqa: E402

NO_VENDIDAS = json.load(open(os.path.join(REPO, "data", "clientes", B.TIENDA, "no_vendidas.json"),
                             encoding="utf-8"))["no_vendidas"]
COLUMNAS = set(B.LISTAS + B.SI_NO + B.TEXTOS + B.NUMEROS)
OPCIONES = 3  # productos que se muestran cuando el cliente no eligio uno
# lo que el modelo anoto como otra pero tiene columna en la ficha: se contesta con el dato
_PALABRA_COLUMNA = {"chin": "origen", "fabricad": "origen", "origen": "origen", "alumin": "material",
                    "material": "material", "garant": "garantia_meses", "peso": "peso", "pesa": "peso"}


def _pesos(x):
    return "$" + f"{int(round(x)):,}".replace(",", ".")


def estado_vacio():
    return {"pedido": [], "ofrecidos": [], "pendiente": None, "tope": None, "pago": []}


# ---------------------------------------------------------------- de la condicion anotada al filtro de la tienda

_TEXTO_LIBRE = {"extra", "nota", "dimensiones", "contenido_caja", "garantia_detalle", "puertos", "uso"}


def _columnas_del_rubro(rubro):
    if rubro in ("cualquiera", None):
        return COLUMNAS
    vs = [B.FUENTE[k] for k in B.TODAS if B.n(k[0]) == B.n(rubro)]
    return {c for c in COLUMNAS if any(B.tiene_dato(v, c) for v in vs)} | {"marca", "precio"}


def filtros_de(conds, rubro=None):
    """Las condiciones de columnas, como las pide `buscador.buscar`; las demas vuelven aparte, para decir que la ficha no
    lo dice. Una columna que ningun producto del rubro tiene, o de texto libre, no filtra: va aparte."""
    filtros, aparte = {}, []
    del_rubro = _columnas_del_rubro(rubro)
    for c in conds or []:
        campo = c.get("campo")
        if campo not in COLUMNAS or campo in _TEXTO_LIBRE or campo not in del_rubro:
            if campo != "uso":  # uso es una etiqueta de la tienda, no una exigencia
                aparte.append(c.get("dicho") or c.get("valor") or "")
            continue
        niega = bool(c.get("niega"))
        if campo in B.NUMEROS:
            x = {"min": c.get("min"), "max": c.get("max")}
            if campo != "precio" and x["min"] is not None and x["min"] == x["max"]:
                x["max"] = None  # "4k a 120hz" pide 120 o mas, no exactamente 120
            if x["min"] is None and x["max"] is None:
                try:
                    v = float(str(c.get("valor") or "").lower().replace("tb", "000").replace("gb", "").strip())
                    x = {"min": v, "max": None}
                except ValueError:
                    aparte.append(c.get("dicho") or "")
                    continue
            filtros[campo] = x
        elif campo in B.SI_NO:
            # "no bluetooth = no" y "bluetooth = no" quieren lo mismo: sin bluetooth
            filtros[campo] = B.n(c.get("valor") or "si").startswith("si") and not niega
        else:
            clave = campo + ("_no" if niega else "")
            valor = c.get("valor")
            if not valor:
                continue
            if campo in B.LISTAS and any(s in B.n(valor) for s in (" y ", ",", "/", "|")):
                import re as _re
                valor = [v.strip() for v in _re.split(r"\s+y\s+|,|/|\|", valor) if v.strip()]
            previo = filtros.get(clave)
            filtros[clave] = ([*previo, valor] if isinstance(previo, list) else [previo, valor]) if previo else valor
    vistos, unicos = set(), []
    for a in aparte:
        k = B.n(a).replace("lleven ", "").replace("que ", "")[:12]
        if a and k not in vistos:
            vistos.add(k)
            unicos.append(a)
    return filtros, unicos


# ---------------------------------------------------------------- una linea contra la tienda

def _orden(linea):
    o = linea.get("orden") or {}
    return {"campo": o["campo"], "sentido": o.get("sentido") or "asc"} if o.get("campo") else None


def identidad(nombrado, rubro, filtros):
    """exists, ambiguous o not_found, por codigo: los modelos del rubro con stock que el texto nombra."""
    ks = B.filtrar(rubro if rubro not in ("cualquiera",) else "", filtros)
    nombran = [k for k in ks if B.nombra(nombrado, k)]
    import re as _re
    compactos = [_re.sub(r"[^a-z0-9]", "", B.n(k[2])) for k in ks]
    dichos = [w for w in B.n(nombrado).split() if any(ch.isdigit() for ch in w) and len(w) > 1]
    # los codigos que algun modelo tiene: "f15" si, "4050" no, porque la placa no va en el nombre de la notebook
    codigos = [w for w in dichos if any(w in c for c in compactos)]
    if dichos and not codigos and not nombran and len(B.n(nombrado).split()) <= 2:
        return "not_found", []  # "xm4": se nombro un modelo por su codigo y la tienda no lo tiene
    if codigos:
        con_todos = [k for k in ks if all(c in _re.sub(r"[^a-z0-9]", "", B.n(k[2])) for c in codigos)]
        if con_todos:
            nombran = [k for k in nombran if k in con_todos]
            if not nombran:  # "Acer Nitro 5 Core i5": entre los que tienen i5, el que mas palabras comparte
                punt = B.por_palabras(nombrado, con_todos)
                tope = max(punt.values(), default=0)
                nombran = [k for k, s in sorted(punt.items(), key=lambda x: -x[1]) if s >= 0.8 * tope] if tope else []

    if not nombran:
        punt = B.por_palabras(nombrado, ks)
        if punt:
            tope = max(punt.values())
            nombran = [k for k, s in sorted(punt.items(), key=lambda x: -x[1]) if s >= 0.8 * tope][:OPCIONES]
            if tope < 3:  # una palabra comun no alcanza para decir que es ese modelo
                nombran = []
    modelos = list(dict.fromkeys(nombran))
    dichas = set(B.n(nombrado).split())
    exactos = [k for k in modelos if set(B.n(k[2]).split()) <= dichas | {w for w in dichas for _ in [0]}]
    if len(modelos) > 1 and len(exactos) == 1:  # "Samsung 980" es el 980, no el 980 PRO
        modelos = exactos
    if len(modelos) == 1:
        return "exists", modelos
    if modelos:
        return "ambiguous", modelos[:OPCIONES]
    return "not_found", []


def resolver_linea(linea):
    rubro = linea.get("rubro")
    filtros, aparte = filtros_de(linea.get("condiciones"), rubro)
    out = {"linea": linea, "filtros": filtros, "aparte": aparte, "elegidos": [], "opciones": [], "veredicto": None,
           "no_hay": [], "casi": []}
    cuantos_distintos = linea.get("cantidad") if rubro == "cualquiera" and _orden(linea) else 1
    if linea.get("nombrado"):
        # lo nombrado mas los valores que dijo: "el Samsung 980 de 2tb" es el 980 2TB
        texto = " ".join([linea["nombrado"]] + [str(c.get("valor") or "") for c in linea.get("condiciones") or []])
        ver, ks = identidad(texto, rubro, filtros)
        out["veredicto"] = ver
        if ver == "exists":
            out["elegidos"] = [B.ident(ks[0])]
            return out
        if ver == "ambiguous":
            out["opciones"] = [B.ident(k) for k in ks]
            return out
        # not_found: lo que hay del rubro va como alternativa, nunca como si fuera lo nombrado
        r = B.buscar("", "" if rubro == "cualquiera" else rubro, filtros, _orden(linea), cuantos=OPCIONES)
        out["opciones"] = [f["id"] for f in r["filas"][:OPCIONES]]
        return out
    r = B.buscar("", "" if rubro == "cualquiera" else rubro, filtros, _orden(linea), cuantos=OPCIONES + 2)
    filas = r["filas"]
    if not _orden(linea) and filas:
        filas = sorted(filas, key=lambda f: f["precio"])  # sin orden pedido, la opcion mas barata que cumple
    if filas:
        n_el = max(1, cuantos_distintos or 1)
        out["elegidos"] = [f["id"] for f in filas[:n_el]]
        out["opciones"] = [f["id"] for f in filas[n_el:n_el + OPCIONES - 1]]
    else:
        out["no_hay"] = r.get("ningun_producto_tiene") or []
        out["casi"] = [f["id"] for f in (r.get("casi") or [])[:2]]
    return out


def _fila(id_):
    return B.fila(tuple(id_.split(" | ")))


def _dato(id_, campo):
    f = _fila(id_)
    v = f.get(campo)
    if v in (None, "", []):
        v = B.FUENTE[tuple(id_.split(" | "))].get(campo)
    return v


def _alternativa(texto):
    t = B.n(texto)
    for palabra, alt in sorted(NO_VENDIDAS.items(), key=lambda x: -len(x[0])):
        if B.n(palabra) in t:
            return palabra, alt
    return None, None


# ---------------------------------------------------------------- la respuesta entera

def armar(form, estado=None):
    """Del formulario a los bloques, la pregunta, el texto y el estado nuevo. Ningun dato sale del modelo."""
    estado = json.loads(json.dumps(estado or estado_vacio()))
    bloques, renglones, preguntas = [], [], []
    vistas = {}
    mostrados = set()

    def _a_cuentas(r, linea):
        """Lo que se pide entra a la cuenta, por destino; lo que solo se consulta, no."""
        if linea.get("accion") not in ("pedir", "cambiar", "reservar", None) and not linea.get("destino"):
            return  # una consulta sin destino no se cotiza; "precio de dos mouse a Rosario" si
        cant = linea.get("cantidad") or 1
        for i in (r["elegidos"][:1] if linea.get("rubro") != "cualquiera" else r["elegidos"]):
            renglones.append({"id": i, "cantidad": cant if linea.get("rubro") != "cualquiera" else 1,
                              "destino": linea.get("destino") or ""})
            if linea.get("accion") == "cambiar":
                estado["pedido"] = [p for p in estado["pedido"] if p["rubro"] != linea.get("rubro")]
            estado["pedido"].append({"id": i, "rubro": linea.get("rubro"), "cantidad": cant,
                                     "destino": linea.get("destino") or "",
                                     "reservado": linea.get("accion") == "reservar"})
    nombradas = {(x.get("rubro"), x.get("destino")) for x in form.get("lineas") or [] if x.get("nombrado")}
    for linea in form.get("lineas") or []:
        rubro = linea.get("rubro")
        que = linea.get("nombrado") or linea.get("que") or rubro
        if not linea.get("nombrado") and (rubro, linea.get("destino")) in nombradas and rubro != "fuera":
            continue  # "la placa de video" y "una 3060" son la misma placa
        if rubro == "fuera":
            palabra, alt = _alternativa(f"{linea.get('nombrado') or ''} {linea.get('que') or ''}")
            t = f"{que}: no lo vendemos."
            if alt:
                t += f" Si te sirve, tenemos {alt}."
            bloques.append({"tipo": "no_vendemos", "texto": t})
            continue
        if linea.get("accion") == "quitar":
            antes = len(estado["pedido"])
            estado["pedido"] = [p for p in estado["pedido"] if p["rubro"] != rubro]
            bloques.append({"tipo": "quitado", "texto": f"Saqué {rubro} del pedido." if len(estado["pedido"]) < antes
                            else f"No tenías {rubro} en el pedido."})
            continue
        clave = json.dumps([rubro, linea.get("nombrado"), linea.get("condiciones"), linea.get("orden"),
                            linea.get("accion"), linea.get("consulta")], sort_keys=True, ensure_ascii=False)
        if clave in vistas:  # la misma cosa a otro destino: un solo bloque, la cuenta va por destino
            r = vistas[clave]
            vistas[clave + "#cant"] += linea.get("cantidad") or 1
            _a_cuentas(r, linea)
            continue
        r = resolver_linea(linea)
        vistas[clave] = r
        vistas[clave + "#cant"] = linea.get("cantidad") or 1
        partes = []
        if r["veredicto"] == "ambiguous":
            ops = "; ".join(f"{_fila(i)['marca']} {_fila(i)['modelo']} a {_pesos(_fila(i)['precio'])}" for i in r["opciones"])
            preguntas.append(f"de {que} tengo más de uno: {ops}. ¿Cuál querés?")
        elif r["veredicto"] == "not_found" and not r["elegidos"]:
            t = f"{que}: ese modelo no lo tengo."
            if r["opciones"]:
                t += " De lo que hay: " + "; ".join(f"{_fila(i)['marca']} {_fila(i)['modelo']} a "
                                                    f"{_pesos(_fila(i)['precio'])}" for i in r["opciones"]) + "."
            partes.append(t)
        for i in r["elegidos"]:
            f = _fila(i)
            etiqueta = f"{f['rubro']} " if rubro == "cualquiera" else ""
            partes.append(f"{etiqueta}{f['marca']} {f['modelo']}: {_pesos(f['precio'])} c/u.")
            for campo in linea.get("consulta") or []:
                if campo in ("precio", "otra"):
                    continue
                v = _dato(i, campo)
                partes.append(f"{campo.replace('_', ' ')}: {v if v not in (None, '', []) else 'la ficha no lo dice'}.")
        if r["no_hay"] or (not r["elegidos"] and r["veredicto"] != "ambiguous" and not partes):
            condicion = ", ".join(r["no_hay"]) or "lo que pediste"
            t = f"{rubro}: no tengo con {condicion}."
            if r["casi"]:
                t += " Lo más cercano: " + "; ".join(f"{_fila(i)['marca']} {_fila(i)['modelo']} a "
                                                     f"{_pesos(_fila(i)['precio'])}" for i in r["casi"]) + "."
            partes.append(t)
        if r["opciones"] and r["veredicto"] != "ambiguous" and not linea.get("nombrado"):
            partes.append("También: " + "; ".join(f"{_fila(i)['marca']} {_fila(i)['modelo']} a "
                                                  f"{_pesos(_fila(i)['precio'])}" for i in r["opciones"]) + ".")
        for a in r["aparte"]:
            campo = next((c for w, c in _PALABRA_COLUMNA.items() if w in B.n(a)), None)
            if campo and r["elegidos"]:
                datos = "; ".join(f"{_fila(i)['marca']} {_fila(i)['modelo']}, {_dato(i, campo) or 'la ficha no lo dice'}"
                                  for i in r["elegidos"] + r["opciones"])
                partes.append(f"Sobre \"{a}\", lo que dice la ficha de {campo}: {datos}.")
            else:
                partes.append(f"Sobre \"{a}\": la ficha no lo dice.")
        if r["elegidos"] and set(r["elegidos"]) <= mostrados and not linea.get("consulta"):
            partes = []  # ya se mostro: "cuanto sale la Nitro" y despues "la Nitro, reservala"
        mostrados.update(r["elegidos"])
        if partes:
            titulo = "Para vos" if rubro == "cualquiera" else rubro.capitalize()
            bloques.append({"tipo": "producto", "rubro": rubro, "texto": f"{titulo}: " + " ".join(partes),
                            "elegidos": r["elegidos"]})
        estado["ofrecidos"] += [i for i in r["elegidos"] + r["opciones"] if i not in estado["ofrecidos"]]
        _a_cuentas(r, linea)
    if form.get("tope"):
        estado["tope"] = form["tope"]
    pagos = [p for p in form.get("pago") or [] if any(m in B.n(p.get("medio")) for m in _MEDIOS)]
    if pagos:
        estado["pago"] = pagos
        texto_pagos = B.n(faq_texto(O._POR_TEMA["formas_pago"]))
        genericas = {"tarjeta", "credito", "debito", "pago", "pagos", "con", "por"}
        no_acepta = [p["medio"] for p in pagos
                     if not all(m in texto_pagos for m in B.n(p["medio"]).split() if len(m) > 3 and m not in genericas)]
        t = "Pago anotado: " + ", ".join(f"{p['medio']}{' ' + str(p['porcentaje']) + ' por ciento' if p.get('porcentaje') else ''}"
                                         for p in pagos) + "."
        if no_acepta:
            t += f" {', '.join(no_acepta)} no figura entre nuestros medios de pago."
            form = {**form, "tienda": [*(form.get("tienda") or []), {"tema": "formas_pago", "puntual": ""}]}
        bloques.append({"tipo": "pago", "texto": t})
    # las cuentas, con la misma funcion del banco
    hay_pedido = any(x.get("destino") for x in renglones) or estado.get("tope") or estado.get("pago") \
        or any((x.get("cantidad") or 1) > 1 for x in renglones)
    if renglones and hay_pedido:
        pago = [{"medio": p["medio"], "porcentaje": p["porcentaje"]} for p in estado["pago"] if p.get("porcentaje")]
        c = O.cuentas(renglones, pago or None)
        lineas_c = [f"{d or 'sin destino'}: productos {_pesos(s)}, envío "
                    f"{_pesos(c['envio_por_destino'][d]) if isinstance(c['envio_por_destino'][d], int) else c['envio_por_destino'][d]}"
                    for d, s in c["subtotal_por_destino"].items()]
        t = "Cuentas: " + "; ".join(lineas_c) + f". Total de productos: {_pesos(c['total_productos'])}."
        if estado.get("tope"):
            t += (" Entra en tu tope." if c["total_productos"] <= estado["tope"]
                  else f" Se pasa de tu tope de {_pesos(estado['tope'])}.")
        if c.get("pago"):
            t += " Pago: " + "; ".join(f"{p.get('medio')} {_pesos(p.get('monto') or 0)}" for p in c["pago"]
                                       if isinstance(p, dict)) + "."
        bloques.append({"tipo": "cuentas", "texto": t, "cuentas": c})
    for t in form.get("tienda") or []:
        f = O._POR_TEMA.get(t.get("tema"))
        if f and t["tema"] not in {b.get("tema") for b in bloques}:
            bloques.append({"tipo": "faq", "tema": t["tema"], "texto": faq_texto(f)})
    preguntas += [_pregunta(d, form) for d in form.get("dudas") or []]
    preguntas = [p for p in dict.fromkeys(preguntas) if p]
    pregunta = " ".join(preguntas[:2]) if preguntas else None
    estado["pendiente"] = pregunta
    texto = "\n\n".join(b["texto"] for b in bloques) + (f"\n\n{pregunta}" if pregunta else "")
    return {"bloques": bloques, "pregunta": pregunta, "texto": texto.strip(), "estado": estado}


def faq_texto(f):
    """La respuesta curada con sus valores puestos, como la usa el bot vivo; si no se puede, la respuesta seca."""
    from app.core.curadas import estampar_valores
    cur = f.get("respuesta_curada")
    if cur and "{{" in cur:
        cur = estampar_valores(cur, f)
    return cur or f["respuesta"]


_MEDIOS = ("transfer", "mercado", "visa", "master", "american", "amex", "naranja", "cabal", "efectivo", "debito",
           "credito", "tarjeta")


def _pregunta(duda, form):
    """Las dudas del codigo, dichas para el cliente; las del modelo ya vienen como pregunta."""
    d = duda.strip()
    if d == "hay cosas sin destino":
        sin = sorted({x["rubro"] for x in form.get("lineas") or [] if x.get("rubro") != "fuera" and not x.get("destino")})
        return f"¿A dónde mando {', '.join(sin)}?" if sin else None
    if d.startswith("dijo "):
        return f"Me dijiste {d.split()[1]} artículos y conté {d.split()[-1]}: ¿me confirmás cuáles son?"
    if d.startswith("no hay acuerdo en cantidad o destino de "):
        return f"¿Me confirmás cuántos {d.rsplit(' ', 1)[-1]} y a dónde van?"
    if d.startswith("no hay acuerdo en el tope"):
        return "¿Cuál es el máximo que querés gastar?"
    if d.startswith("no hay acuerdo en el pago"):
        return "¿Con qué medios y en qué proporción pagás?"
    if d.startswith(("no alcanzan", "no queda nada", "no cierra uno para cada")):
        return "¿Me confirmás qué va a cada destino?"
    if d == "las lecturas no coinciden":
        return "¿Me confirmás el pedido?"
    return d if d.endswith("?") else None


def estado_para_lectura(estado):
    """Lo que la lectura del turno siguiente recibe de la memoria: el estado, no el texto de la charla."""
    if not estado or not (estado["pedido"] or estado["ofrecidos"] or estado["pendiente"]):
        return ""
    ped = "; ".join(f"{p['cantidad']} {p['id']}{' a ' + p['destino'] if p['destino'] else ''}" for p in estado["pedido"])
    ofr = "; ".join(f"{i + 1}) {x}" for i, x in enumerate(estado["ofrecidos"][-8:]))
    return (f"<estado_de_la_charla>\nPedido anotado: {ped or 'nada'}\nOfrecido, con numero: {ofr or 'nada'}\n"
            f"Pregunta que le hicimos y espera respuesta: {estado['pendiente'] or 'ninguna'}\n"
            f"Tope: {estado['tope'] or 'no dijo'}\n</estado_de_la_charla>\n")


def turno(mensaje, estado=None, leer=None):
    """Un turno entero del arnes: la memoria como estado entra a la lectura, el codigo arma la respuesta y devuelve el
    estado nuevo. leer: la lectura, por defecto `formulario.leer_completo`, tres lecturas con mayoria."""
    if leer is None:
        import formulario as F
        leer = F.leer_completo
    estado = estado or estado_vacio()
    form, detalle, *_ = leer(mensaje, estado_para_lectura(estado))
    res = armar(form or {"lineas": [], "dudas": ["las lecturas no coinciden"]}, estado)
    res["formulario"], res["detalle"] = form, detalle
    return res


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


if __name__ == "__main__":
    informe(sys.argv[1] if len(sys.argv) > 1 else "RA1")

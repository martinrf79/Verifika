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
from . import linea as _L
from . import otras as O

# Los nombres de `linea.py` quedan tambien aca: armar los busca en este modulo, asi el banco puede cambiar uno, por
# ejemplo resolver_linea, y armar usa el cambiado.
globals().update({k: v for k, v in vars(_L).items() if not k.startswith("__")})


def armar(form, estado=None):
    """Del formulario a los bloques, la pregunta, el texto y el estado nuevo. Ningun dato sale del modelo."""
    estado = _completar(json.loads(json.dumps(estado or estado_vacio())))
    # la garantia pedida por linea o por tema es la misma pregunta: se contesta una vez, con los meses de cada producto
    if any(c.startswith("garantia") for x in form.get("lineas") or [] for c in x.get("consulta") or []):
        form = {**form, "lineas": [{**x, "consulta": [c for c in x.get("consulta") or [] if not c.startswith("garantia")]}
                                   for x in form.get("lineas") or []]}
        if not any(t.get("tema") == "garantia" for t in form.get("tienda") or []):
            form["tienda"] = [*(form.get("tienda") or []), {"tema": "garantia", "puntual": ""}]
    bloques, renglones, preguntas = [], [], []
    vistas = {}
    por_n = {}  # lo resuelto de cada linea, por su numero: la que depende de otra mira lo de esa
    mostrados = set()
    elegidos_turno = {}  # lo elegido en este mensaje por rubro: otra linea del mismo rubro es otro producto
    vistos_turno = []  # lo que se le muestra en este turno: sera "lo ofrecido" del siguiente
    toco_pedido = False
    _huella = lambda p: (p["id"], p["cantidad"], p.get("destino") or "", bool(p.get("reservado")))
    pedido_antes = {_huella(p) for p in estado["pedido"]}
    propuestas = []
    consultado_por_destino = []  # lo que se consulto en un mensaje que reparte por destinos: va a la cuenta igual
    previos = list(estado.get("ultimos") or [])  # lo mostrado el turno anterior: "de esos" se refiere a eso
    ofrecidos_antes = list(estado.get("ofrecidos") or [])
    propuesta_antes = list(estado.get("propuesta") or [])
    # el mismo lugar escrito distinto, "concordia" y "Concordia", es un destino: una cuenta y un envio
    canon = {}

    def _canon(d):
        if d and (B.n(d) not in canon or canon[B.n(d)].islower()):
            canon[B.n(d)] = d
        return canon[B.n(d)] if d else d
    for x in estado["pedido"] + propuesta_antes:
        _canon(x.get("destino"))
    # el destino suelto, "el envio va a Rosario", y si no, la localidad que dio el cliente
    localidad = form.get("destino") or (estado.get("cliente") or {}).get("localidad") or ""
    if form.get("destino"):
        for p in estado["pedido"]:
            if not p.get("destino"):
                p["destino"] = form["destino"]
                toco_pedido = True

    def _a_cuentas(r, linea):
        """Lo que se pide entra a la cuenta, por destino; lo que solo se consulta, no. Un producto que ya esta en el
        pedido no se suma dos veces: se actualiza su cantidad."""
        nonlocal toco_pedido
        if linea.get("en_duda"):
            return  # las lecturas no coincidieron en cuantos o a donde: se muestra, se pregunta y no se cotiza
        if linea.get("accion") not in ("pedir", "cambiar", "reservar", None) and not linea.get("destino") \
                and not por_destinos:
            # una consulta sin destino no se cotiza; "precio de dos mouse a Rosario" si. Si el mensaje reparte por
            # destinos, lo que quedo sin destino entra igual, sin destino: sacarlo de la cuenta dejaba el total corto
            return
        pide = linea.get("accion") in ("pedir", "cambiar", "reservar", None)
        # lo eligio el cliente si lo nombro, si lo eligio de lo que le mostramos o si pidio cambiar; si lo eligio el
        # codigo, aunque sea con su criterio, "el mas barato", o no cumple algo que pidio, se le propone y se pregunta:
        # "cual es el mas caro" es una pregunta, no una compra
        # si en el mismo mensaje hay algo que elige el codigo, "ryzen 5 7600, una b650 y 32gb", lo nombrado tambien se
        # propone: una sola pregunta por todo, y nada queda anotado sin decirlo al lado de lo que se pregunta
        eligio = bool((linea.get("nombrado") and not elige_el_codigo) or r.get("de_ofrecido")
                      or linea.get("accion") == "cambiar")
        varios = linea.get("rubro") == "cualquiera" or r.get("de_ofrecido")
        for i in (r["elegidos"] if varios else r["elegidos"][:1]):
            cant = (r.get("cantidades") or {}).get(i) or (1 if linea.get("rubro") == "cualquiera" else None) \
                or linea.get("cantidad") or 1
            rub = _clave(i)[0]
            if linea.get("accion") == "cambiar" and not r.get("cantidades") and (linea.get("cantidad") or 1) == 1 \
                    and not _DICE_CANTIDAD.search(B.n(linea.get("que") or "")):
                # "el de recien que sea negro" con dos en el pedido: cambia el modelo, no la cantidad. La lectura
                # anota 1 cuando no se dijo cuantos; si no se dijo, quedan los que habia
                antes = sum(p["cantidad"] for p in estado["pedido"]
                            if B.n(p["rubro"]) in (B.n(rub), B.n(linea.get("rubro"))))
                if antes > 1:
                    cant = antes
            destino = _canon(linea.get("destino") or localidad)
            tramos = [(cant, destino)]
            # "dale" a lo que le propusimos repartido por destinos: se anota como se propuso, cada parte a su destino;
            # solo si la cantidad que acepta es la propuesta, si no, manda lo que dice ahora
            prev = [p for p in propuesta_antes if p["id"] == i and p.get("destino")]
            if pide and linea.get("de_lo_ofrecido") and not linea.get("destino") and prev \
                    and cant == sum(p["cantidad"] for p in prev if p["id"] == i):
                tramos = [(p["cantidad"], _canon(p["destino"])) for p in prev]
            if pide and (not eligio or r.get("no_cumple")):
                propuestas.extend([{"id": i, "rubro": rub, "cantidad": c, "destino": d} for c, d in tramos])
                continue
            renglones.extend([{"id": i, "cantidad": c, "destino": d} for c, d in tramos])
            if not pide:
                consultado_por_destino.extend([{"id": i, "rubro": rub, "cantidad": c, "destino": d, "cotizado": True}
                                               for c, d in tramos])
                continue
            toco_pedido = True
            if linea.get("accion") == "cambiar":
                estado["pedido"] = [p for p in estado["pedido"] if B.n(p["rubro"]) != B.n(rub)
                                    and B.n(p["rubro"]) != B.n(linea.get("rubro"))]
            for cant, destino in tramos:
                ya = next((p for p in estado["pedido"] if p["id"] == i and (p.get("destino") or "") in ("", destino)),
                          None)
                if ya:
                    ya["cantidad"] = cant
                    ya["destino"] = destino or ya.get("destino") or ""
                    ya["reservado"] = ya.get("reservado") or linea.get("accion") == "reservar"
                    continue
                estado["pedido"].append({"id": i, "rubro": rub, "cantidad": cant, "destino": destino,
                                         "reservado": linea.get("accion") == "reservar"})

    nombradas = {(x.get("rubro"), x.get("destino")) for x in form.get("lineas") or [] if x.get("nombrado")}
    elige_el_codigo = any(x.get("accion") in ("pedir", None) and not x.get("nombrado") and not x.get("de_lo_ofrecido")
                          and x.get("rubro") not in ("fuera", "cualquiera", None) for x in form.get("lineas") or [])
    por_destinos = any(x.get("destino") for x in form.get("lineas") or [] if x.get("rubro") != "fuera")
    if por_destinos and any(not x.get("destino") for x in form.get("lineas") or []
                            if x.get("rubro") not in ("fuera", None) and x.get("accion") not in ("quitar", "listar")
                            and not x.get("en_duda")):
        form = {**form, "dudas": [*(form.get("dudas") or []), "hay cosas sin destino"]}
    unidades = {}  # lo mismo pedido a varios destinos: el stock tiene que alcanzar para todos juntos
    for x in form.get("lineas") or []:
        k = json.dumps([x.get("rubro"), x.get("nombrado"), x.get("condiciones"), x.get("orden"), x.get("accion"),
                        x.get("consulta")], sort_keys=True, ensure_ascii=False)
        unidades[k] = unidades.get(k, 0) + (x.get("cantidad") or 1)
    for linea in form.get("lineas") or []:
        rubro = linea.get("rubro")
        if rubro == "fuera" and linea.get("nombrado"):
            # "Asus ROG Strix 850W Gold" marcado como fuera de la tienda: antes de decir que no lo vendemos se mira la
            # identidad; si la tienda lo tiene, es una linea mas de su rubro
            k = lo_tiene(linea["nombrado"])
            if k:
                rubro = k[0]
                linea = {**linea, "rubro": rubro, "condiciones": [c for c in linea.get("condiciones") or []
                                                                  if c.get("campo") in ("precio",)]}
        que = linea.get("nombrado") or linea.get("que") or rubro
        que = re.sub(r"^(un|una|unos|unas|el|la|los|las)\s+", "", que or "", flags=re.I)  # "una consola" es consola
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
            # se saca lo nombrado, "saca el MX", y si no nombro, el rubro entero; si no estaba, no se dice nada
            nom = nombrado_real(linea).get("nombrado")
            sacar = [p for p in estado["pedido"] if (B.nombra(nom, _clave(p["id"])) if nom
                                                     else B.n(p["rubro"]) == B.n(rubro))]
            if sacar:
                estado["pedido"] = [p for p in estado["pedido"] if p not in sacar]
                toco_pedido = True
                bloques.append({"tipo": "quitado", "texto": "Saqué del pedido: " + ", ".join(
                    f"{_fila(p['id'])['marca']} {_fila(p['id'])['modelo']}" for p in sacar) + "."})
            elif not any(b.get("tipo") in ("quitado", "no_estaba") for b in bloques) and not any(
                    (B.nombra(nom, _clave(i)) if nom else B.n(_clave(i)[0]) == B.n(rubro))
                    for i in ofrecidos_antes + [p["id"] for p in propuesta_antes] if _clave(i) in B.FUENTE):
                # "sacame el router" y el router no esta en el pedido ni se le mostro: se dice eso, con lo que si hay, y no
                # se toca nada. Si se le mostro, "el teclado sacalo", descarta una opcion y no hace falta decir nada; si
                # otra linea del mismo mensaje ya saco algo, era la misma cosa dicha dos veces y no se repite
                hay = [f"{p.get('cantidad') or 1} {_fila(p['id'])['marca']} {_fila(p['id'])['modelo']}"
                       for p in estado["pedido"]]
                bloques.append({"tipo": "no_estaba", "texto": f"{que[:1].upper() + que[1:]}: no está en tu pedido. "
                                + ("En el pedido tenés: " + ", ".join(hay) + "." if hay else "Tu pedido está vacío.")})
            continue
        filtros0, aparte0 = filtros_de(linea.get("condiciones"), rubro)
        con_uso = any(c.get("campo") == "uso" for c in linea.get("condiciones") or [])
        if (rubro == "cualquiera" and (aparte0 or linea.get("sin_cubrir")) and not filtros0 and not linea.get("nombrado") and not _orden(linea)
                and linea.get("accion") != "listar" and not (con_uso and not aparte0)):
            # con un uso y nada mas que la ficha no tenga, "algo para mi hijo que arranca con los jueguitos", es una
            # pregunta por el catalogo de ese uso: se le muestran los rubros, no "eso no figura"
            # "tenes alguno con partes de aluminio", sin rubro y con un dato que la ficha no tiene: se dice eso, no la
            # lista de rubros ni un producto al azar
            bloques.append({"tipo": "aparte", "texto": (f"Sobre {', '.join(chr(34) + a + chr(34) for a in aparte0)}: "
                                                         "la ficha no lo dice." if aparte0 else
                                                         "Eso no figura en la ficha.")
                            + " ¿De qué producto me preguntás?"})
            continue
        if _es_listar(linea, filtros0):
            b, preg = catalogo(linea, filtros0)
            if b["texto"] in {x.get("texto") for x in bloques}:
                continue  # dos lecturas del mismo pedido de catalogo: se muestra una vez
            bloques.append(b)
            vistos_turno += b["ids"]
            estado["ofrecidos"] += [i for i in b["ids"] if i not in estado["ofrecidos"]]
            if preg:
                preguntas.append(preg)
            continue
        r = None
        referencia = linea.get("de_lo_ofrecido") or (
            rubro == "cualquiera" and not linea.get("nombrado") and _orden(linea) and not filtros0)
        if referencia and (previos or ofrecidos_antes):
            # solo lo de turnos anteriores: "los dos mas caros" en el mismo mensaje que "los dos mas baratos" es de la
            # tienda, no de lo que se acaba de mostrar
            linea, r = de_lo_ofrecido(linea, {**estado, "ultimos": previos, "ofrecidos": ofrecidos_antes}, filtros0)
            rubro = linea.get("rubro")
        clave = json.dumps([rubro, linea.get("nombrado"), linea.get("condiciones"), linea.get("orden"),
                            linea.get("accion"), linea.get("consulta")], sort_keys=True, ensure_ascii=False)
        if clave in vistas:  # la misma cosa a otro destino: un solo bloque, la cuenta va por destino
            r = vistas[clave]
            vistas[clave + "#cant"] += linea.get("cantidad") or 1
            _a_cuentas(r, linea)
            continue
        base = por_n.get(linea.get("depende_de")) if linea.get("depende_de") else None
        para = (base["elegidos"] or base["opciones"]) if base else None
        falla = _no_se_cumple(linea.get("si_cumple"), base)
        if falla:
            # "si es la de 8, otra memoria igual" y las tres son de 16: la condicion no se cumple y la linea no va
            campo, v = falla
            bloques.append({"tipo": "condicion", "texto": f"Como {'todas vienen' if len(para) > 1 else 'viene'} con "
                            f"{_con_unidad(campo, v)} de "
                            f"{_rotulo(campo)}, {'la' if B.n(rubro) in FEMENINOS else 'el'} "
                            f"{rubro} que pedías para el caso «{linea['si_cumple'].strip()}» no hace falta."})
            continue
        r = r or resolver_linea(linea, para, unidades.get(clave, 1))
        linea = r.get("linea") or linea  # lo nombrado que era solo una marca ya es una condicion
        otro_de = None
        antes_rubro = [i for i in elegidos_turno.get(rubro, []) if i in r["elegidos"]]
        if (antes_rubro and linea.get("accion") == "pedir" and not linea.get("nombrado")
                and not linea.get("de_lo_ofrecido") and not linea.get("depende_de")):
            # dos lineas del mismo rubro en un mensaje son dos productos: "uno JBL y el otro el mas barato" no son dos
            # JBL Go 3 aunque el Go 3 sea el mas barato. Se elige el siguiente que cumple y se dice de cual es distinto
            libres = [i for i in r["opciones"] if i not in elegidos_turno.get(rubro, [])]
            if libres:
                otro_de = antes_rubro
                r = {**r, "elegidos": libres[:len(r["elegidos"])],
                     "opciones": [i for i in r["opciones"] if i not in libres[:len(r["elegidos"])]
                                  and i not in elegidos_turno.get(rubro, [])]}
        if linea.get("n") is not None:
            por_n[linea["n"]] = r
        vistas[clave] = r
        vistas[clave + "#cant"] = linea.get("cantidad") or 1
        partes = []
        contestados = set()
        if r["veredicto"] == "ambiguous":
            ops = "; ".join(f"{_fila(i)['marca']} {_fila(i)['modelo']} a {_pesos(_fila(i)['precio'])}" for i in r["opciones"])
            de = linea.get("nombrado") if linea.get("nombrado") else _clave(r["opciones"][0])[0]
            preguntas.append(f"De {de} tengo más de uno: {ops}. ¿Cuál querés?")
            # lo que pregunto y es igual en todas las opciones se contesta igual: "la de 16 o la de 8", y las tres son de 16
            campos = [c for c in (linea.get("consulta") or []) + [x.get("campo") for x in linea.get("condiciones") or []]
                      if c in COLUMNAS and c not in ("precio", "marca", "modelo")]
            for campo in dict.fromkeys(campos):
                vals = {json.dumps(_dato(i, campo), ensure_ascii=False, default=str) for i in r["opciones"]}
                if len(vals) == 1 and _dato(r["opciones"][0], campo) not in (None, "", []):
                    # lo que pidio de esa columna ya quedo contestado: no va despues "la ficha no lo dice"
                    contestados |= {x.get("dicho") for x in linea.get("condiciones") or [] if x.get("campo") == campo}
                    partes.append(_frase_todas(campo, _dato(r["opciones"][0], campo)))
                elif (any(_dato(i, campo) not in (None, "", []) for i in r["opciones"])
                      and not all(_en_nombre(i, campo) for i in r["opciones"])):
                    # distinto en cada opcion: el dato de cada una, asi elige sabiendo lo que pregunto
                    partes.append(_mayuscula(_rotulo(campo) or "según la ficha") + ": " + "; ".join(
                        f"{_fila(i)['marca']} {_fila(i)['modelo']}, {_con_unidad(campo, _dato(i, campo))}"
                        for i in r["opciones"]) + ".")
            varios = sum(1 for x in form.get("lineas") or [] if x.get("nombrado") and x.get("rubro") != "fuera") > 1
            if partes and varios and linea.get("nombrado"):
                # dos grupos de opciones en el mismo mensaje, "la 4060 y la 4060 ti": "todas" tiene que decir de cuales
                partes[0] = f"Sobre {linea['nombrado']}, " + partes[0][:1].lower() + partes[0][1:]
        elif r["veredicto"] == "not_found" and not r["elegidos"]:
            t = f"{que}: ese modelo no lo tengo."
            if r["opciones"]:
                t += " De lo que hay: " + "; ".join(f"{_fila(i)['marca']} {_fila(i)['modelo']} a "
                                                    f"{_pesos(_fila(i)['precio'])}" for i in r["opciones"]) + "."
            partes.append(t)
        consultas = [c for c in linea.get("consulta") or [] if c not in ("precio", "otra")]
        # la garantia se dice en meses: el detalle largo es el mismo texto para todos y solo alarga
        if "garantia_detalle" in consultas:
            consultas = [c if c != "garantia_detalle" else "garantia_meses" for c in consultas]
            consultas = list(dict.fromkeys(consultas))
        for i in r["elegidos"]:
            f = _fila(i)
            etiqueta = f"{f['rubro']} " if rubro == "cualquiera" else ""
            partes.append(f"{etiqueta}{f['marca']} {f['modelo']}: {_pesos(f['precio'])} c/u.")
            hay = int(_dato(i, "stock") or 0)
            if hay < unidades.get(clave, 1) and rubro != "cualquiera":
                # el stock es de la fuente: se dice cuantas hay y se pregunta, no se cotiza lo que no hay
                partes.append(f"De ese modelo hay {hay} unidad{'es' if hay != 1 else ''}.")
                preguntas.append(f"¿Te {'sirve' if hay == 1 else 'sirven'} {hay} {f['marca']} {f['modelo']} o lo completo con otro modelo?")
            # lo que pidio y cumple, sin lo que ya dice el nombre ni lo que se contesta abajo por la consulta
            ok = [(_rotulo(c) or "") + (f" {_con_unidad(c, x)}" if not isinstance(x, bool) else
                                        ("" if x else ": no"))
                  for c, x in r.get("cumple") or [] if c not in _IDENTIDAD and c not in consultas
                  and not isinstance(x, dict)]
            # la etiqueta de la tienda que pidio, "full hd", tambien se confirma: si no se dice, parece que no se sabe
            ok += [", ".join(str(v) for v in (x if isinstance(x, list) else [x])) for c, x in r.get("cumple") or []
                   if c == "etiqueta" and x and not all(set(B.n(str(v)).split()) <= set(B.n(f"{f['rubro']} {f['marca']} {f['modelo']}").split())
                                                       for v in (x if isinstance(x, list) else [x]))]
            ok = [x.strip() for x in ok if x.strip()]
            # la marca va en el nombre que se acaba de mostrar: decir que cumple es repetirla
            if ok:
                partes.append(f"Cumple lo que pediste: {', '.join(ok)}.")
            # un numero dicho justo, "de 27 pulgadas", se busca como "27 o mas"; si el elegido no tiene ese numero, se
            # dice: el cliente pidio 27 y le llega el de 32. Solo donde mas no es mejor: 165 Hz cuando pidio 120 cumple
            for c in linea.get("condiciones") or []:
                cm = c.get("campo")
                if cm in _JUSTOS and c.get("min") is not None and c.get("min") == c.get("max"):
                    v = _dato(i, cm)
                    try:
                        distinto = v is not None and float(v) != float(c["min"])
                    except (TypeError, ValueError):
                        distinto = False
                    if distinto and _rotulo(cm):
                        partes.append(f"Pediste {_con_unidad(cm, c['min'])} de {_rotulo(cm)}: este tiene "
                                      f"{_con_unidad(cm, v)}; con {_con_unidad(cm, c['min'])} no lo tengo.")
            o = _orden(linea)
            if otro_de and i == r["elegidos"][0]:
                partes.append("Distinto del " + ", ".join(f"{_fila(j)['marca']} {_fila(j)['modelo']}" for j in otro_de)
                              + (", que ya es el más barato, es el que sigue." if o and o.get("campo") == "precio"
                                 and o.get("sentido") == "asc" else "."))
            elif r.get("por_orden") and o and o["sentido"] in ("asc", "desc") and i == r["elegidos"][0]:
                # por que es este y no otro: "el mas liviano" se elige por el peso, y se dice
                if o["campo"] == "precio":
                    partes.append(f"Es {'el más barato' if o['sentido'] == 'asc' else 'el más caro'} "
                                  f"{'de los que cumplen' if r.get('con_filtros') else 'que tengo'}.")
                elif _rotulo(o["campo"]):
                    partes.append(f"Es el de {'menor' if o['sentido'] == 'asc' else 'mayor'} {_rotulo(o['campo'])} "
                                  f"{'de los que cumplen' if r.get('con_filtros') else 'que tengo'}: {_con_unidad(o['campo'], _dato(i, o['campo']))}.")
            for campo, v in r.get("no_cumple") or []:
                partes.append(f"Lo que pediste de {_rotulo(campo) or 'eso'}: "
                              f"{'la ficha dice ' + _con_unidad(campo, v) if v not in (None, '', []) else 'la ficha no lo dice'}.")
            if linea.get("nombrado") or not r["opciones"]:
                for campo in consultas:
                    if campo in ("marca", "modelo"):
                        continue  # ya va en el renglon del producto
                    partes.append(_frase_dato(campo, _dato(i, campo)))
        if r["no_hay"] or (not r["elegidos"] and r["veredicto"] != "ambiguous" and not partes):
            condicion = ", ".join(_legible(x) for x in r["no_hay"]) or "lo que pediste"
            t = f"No tengo {rubro if rubro != 'cualquiera' else 'productos'} con {condicion}."
            if all(x.startswith("compatible con ") for x in r["no_hay"] or ["-"]):
                t = f"No tengo {rubro} {condicion}."
            # lo mas cercano solo si lo que falta es un numero, "hasta 10 mil", "de 27 pulgadas": ahi cerca tiene sentido; si
            # falta un valor, "para notebook", lo cercano es justo lo que no lo tiene y no le sirve
            numerico = r["no_hay"] and all(any(B.n(x).startswith(B.n(c).replace("_", " ")) or B.n(x).startswith(B.n(c))
                                               for c in B.NUMEROS) for x in r["no_hay"])
            if r["casi"] and numerico:
                t += " Lo más cercano: " + "; ".join(f"{_fila(i)['marca']} {_fila(i)['modelo']} a "
                                                     f"{_pesos(_fila(i)['precio'])}" for i in r["casi"]) + "."
            elif not numerico and rubro not in ("cualquiera", None):
                # un valor que no hay, "que no sea chino": lo que la ficha dice de esa columna en lo que si hay, para
                # que vea por que no y decida; "no tengo" solo no le deja nada
                del_rubro = [k for k in B.TODAS if B.n(k[0]) == B.n(rubro) and int(B.FUENTE[k].get("stock") or 0) > 0]
                for c in linea.get("condiciones") or []:
                    cm = c.get("campo")
                    if cm in B.NUMEROS or cm not in COLUMNAS or cm in _IDENTIDAD or not del_rubro:
                        continue
                    if not any(B.n(x).startswith(B.n(cm).replace("_", " ")) or B.n(x).startswith(B.n(_rotulo(cm) or cm))
                               for x in r["no_hay"]):
                        continue  # solo la condicion que falto: "4k" no falto por las plataformas
                    vals = list(dict.fromkeys(json.dumps(B.FUENTE[k].get(cm), ensure_ascii=False, default=str)
                                              for k in del_rubro if B.FUENTE[k].get(cm) not in (None, "", [])))
                    pedido_v = B.n(str(c.get("valor") or ""))
                    if pedido_v and len(vals) > 1 and all(pedido_v in B.n(json.loads(v)) for v in vals):
                        # "que no sea chino" y todos dicen China, cada uno con su texto: se dice eso, no los doce textos
                        t += f" En todos los que tengo, la ficha de {_rotulo(cm) or cm} dice {c.get('valor')}."
                    elif len(vals) == 1:
                        t += f" En todos los que tengo, la ficha de {_rotulo(cm) or cm} dice: {_valor_legible(json.loads(vals[0]))}."
                    elif 1 < len(vals) <= 4:
                        t += (f" En lo que tengo, la ficha de {_rotulo(cm) or cm} dice: "
                              + ", ".join(_valor_legible(json.loads(v)) for v in vals) + ".")
            partes.append(t)
        for i in r.get("no_alcanza") or []:
            partes.append(f"De {_fila(i)['marca']} {_fila(i)['modelo']}, a {_pesos(_fila(i)['precio'])}, hay "
                          f"{int(_dato(i, 'stock') or 0)} unidades: no alcanza para las {unidades.get(clave, 1)}.")
        if r["opciones"] and r["veredicto"] != "ambiguous" and not linea.get("nombrado"):
            partes.append("También: " + "; ".join(f"{_fila(i)['marca']} {_fila(i)['modelo']} a "
                                                  f"{_pesos(_fila(i)['precio'])}" for i in r["opciones"]) + ".")
            for campo in consultas:  # "de las memorias, el origen": el dato de cada una de las que se muestran
                partes.append(_mayuscula(_rotulo(campo) or "según la ficha") + ": " + "; ".join(
                    f"{_fila(i)['marca']} {_fila(i)['modelo']}, {_con_unidad(campo, _dato(i, campo))}"
                    for i in r["elegidos"] + r["opciones"]) + ".")
        sin_dato = []
        for a in (r["aparte"] if r["elegidos"] or r["opciones"] else []):
            campo = next((c for w, c in _PALABRA_COLUMNA.items() if w in B.n(a)), None)
            if campo and campo in consultas:
                continue  # el dato ya salio por la consulta: no se dice dos veces
            o = _orden(linea) or {}
            if o.get("campo") == "precio" and any(w in B.n(a) for w in ("econom", "barat", "caro", "precio")):
                continue  # "lo mas economico posible" ya es el orden
            if campo == "pulgadas" and r["elegidos"] and all(_dato(i, "pulgadas") for i in r["elegidos"] + r["opciones"]):
                partes.append("Pantalla: " + "; ".join(f"{_fila(i)['marca']} {_fila(i)['modelo']}, "
                                                       f"{_valor_legible(_dato(i, 'pulgadas'))} pulgadas"
                                                       for i in r["elegidos"] + r["opciones"]) + ".")
                continue
            if campo and r["elegidos"] and any(_dato(i, campo) for i in r["elegidos"] + r["opciones"]):
                datos = "; ".join(f"{_fila(i)['marca']} {_fila(i)['modelo']}, {_dato(i, campo) or 'la ficha no lo dice'}"
                                  for i in r["elegidos"] + r["opciones"])
                partes.append(f"Sobre \"{a}\", lo que dice la ficha de {_rotulo(campo) or campo}: {datos}.")
            elif r["elegidos"] and all(B._contiene(B.n(f"{_fila(i)['marca']} {_fila(i)['modelo']}"), a)
                                       for i in r["elegidos"]):
                if linea.get("consulta"):  # "¿es DDR4?": el si va; pedido como condicion, el nombre ya lo muestra
                    partes.append(f"{a}: sí, figura en el nombre del modelo.")
            elif a in contestados or _ya_dicho(a, partes) or _lo_dice_la_ficha(a, r["elegidos"], " ".join(
                    [str(linea.get("destino") or ""), str(linea.get("nombrado") or ""), json.dumps(r["filtros"])])):
                continue  # "si viene con windows" y el renglon de arriba dice "Viene con Windows": no se contradice
            else:
                sin_dato.append(f"\"{a}\"")
        if sin_dato:
            partes.append(f"Sobre {', '.join(sin_dato)}: la ficha no lo dice.")
        if r.get("libre") and (r["elegidos"] or r["opciones"]):
            partes += _libre_texto(r)
        elif linea.get("sin_cubrir") and (r["elegidos"] or r["opciones"]):
            # sin decision de `libre.py`, sin grabado ni clave: lo que no entra en ninguna columna no filtra
            partes.append("Lo demás que pediste no figura en la ficha.")
        if r["elegidos"] and set(r["elegidos"]) <= mostrados and not linea.get("consulta"):
            partes = []  # ya se mostro: "cuanto sale la Nitro" y despues "la Nitro, reservala"
        mostrados.update(r["elegidos"])
        elegidos_turno.setdefault(rubro, []).extend(i for i in r["elegidos"] if i not in elegidos_turno.get(rubro, []))
        if partes and not any(b.get("texto", "").endswith(" ".join(partes)) for b in bloques):
            titulo = "Para vos" if rubro == "cualquiera" else rubro.capitalize()
            if partes[0].startswith("No tengo"):
                titulo = ""
            bloques.append({"tipo": "producto", "rubro": rubro, "n": linea.get("n"), "texto": (f"{titulo}: " if titulo else "") + " ".join(partes),
                            "elegidos": r["elegidos"]})
        vistos_turno += [i for i in r["elegidos"] + r["opciones"] if i not in vistos_turno]
        estado["ofrecidos"] += [i for i in r["elegidos"] + r["opciones"] if i not in estado["ofrecidos"]]
        _a_cuentas(r, linea)
    if vistos_turno:
        estado["ultimos"] = vistos_turno
    # la propuesta sigue hasta que el cliente la contesta o pide otra cosa: "y con mitad y mitad?" se calcula sobre lo
    # cotizado, y "mi nombre es Julio" o "total actualizado" no la borran
    sigue = not toco_pedido and (bool(form.get("pago") or form.get("tope")) or not form.get("lineas"))
    # lo propuesto y no contestado sigue si el cliente suma cosas al mismo pedido, "el teclado va a Concordia" con
    # destinos, pago o el total que anuncio, o si acepta una parte de un presupuesto: se agrega, no se reemplaza. Lo
    # del mismo rubro, si
    tocados = {B.n(p["rubro"]) for p in propuestas} | {B.n(x.get("rubro") or "") for x in form.get("lineas") or []}
    if (toco_pedido and any(p.get("cotizado") for p in propuesta_antes)) or (propuestas and not toco_pedido and not any(
            x.get("accion") in ("quitar", "cambiar") for x in form.get("lineas") or []) and (por_destinos or form.get(
            "pago") or any(d.startswith("dijo ") for d in form.get("dudas") or []))):
        propuestas = propuestas + [p for p in propuesta_antes if B.n(p["rubro"]) not in tocados]
    # "precio de dos mouse a Rosario" es un presupuesto: queda en la memoria aunque no se pregunte, para el turno siguiente
    estado["propuesta"] = (propuestas + consultado_por_destino) or (propuesta_antes if sigue else [])
    for x in form.get("lineas") or []:  # lo que busco por rubro sigue valiendo: "que no sea Redragon" y "y mecanico?"
        if x.get("rubro") not in ("cualquiera", "fuera", None) and not x.get("nombrado") and x.get("accion") != "quitar":
            estado["vigentes"][x["rubro"]] = [c for c in x.get("condiciones") or [] if c.get("campo") != "otra"]
    if propuestas:
        # el mismo producto a dos destinos se dice una vez: "2 Genius DX-110, uno a Jujuy y otro a Trelew"
        juntos = {}
        for p in propuestas:
            juntos.setdefault(p["id"], []).append(p)
        varios_destinos = len({p.get("destino") or "" for p in propuestas}) > 1

        def _dicho(ps):
            f = _fila(ps[0]["id"])
            total = sum(p["cantidad"] for p in ps)
            if len({p.get("destino") or "" for p in ps}) < 2:
                # con varios destinos, cada cosa dice el suyo: sin el, el si del cliente no dice a donde va
                return f"{total} {f['marca']} {f['modelo']}" + (f" a {ps[0]['destino']}" if varios_destinos
                                                                 and ps[0].get("destino") else "")
            return f"{total} {f['marca']} {f['modelo']}, " + ", ".join(
                f"{p['cantidad']} " + (f"a {p['destino']}" if p['destino'] else "sin destino") for p in ps)
        preguntas.append("¿Te sumo al pedido " + " y ".join(_dicho(ps) for ps in juntos.values()) + "?")
    estado["pregunto"] = "; ".join([t.get("puntual") or t.get("tema") or "" for t in form.get("tienda") or []]
                                   + [f"{x.get('rubro')}: {', '.join(x.get('consulta') or [])}"
                                      for x in form.get("lineas") or [] if x.get("consulta")])
    # los datos del cliente: el nombre y a donde va; la localidad es el destino de lo que no tenia
    nuevo = {k: v for k, v in (form.get("cliente") or {}).items() if v}
    if nuevo:
        estado["cliente"] = {**(estado.get("cliente") or {}), **nuevo}
        cli = estado["cliente"]
        if nuevo.get("localidad"):
            for p in estado["pedido"]:
                if not p.get("destino"):
                    p["destino"] = nuevo["localidad"]
                    toco_pedido = True
        datos = [f"a nombre de {cli['nombre']}" if cli.get("nombre") else "",
                 f"envío a {', '.join(x for x in (cli.get('direccion'), cli.get('localidad')) if x)}"
                 if cli.get("direccion") or cli.get("localidad") else ""]
        bloques.append({"tipo": "cliente", "texto": "Anotado: " + ", ".join(d for d in datos if d) + "."})
    if form.get("tope"):
        estado["tope"] = form["tope"]
    pagos = [p for p in form.get("pago") or [] if any(m in B.n(p.get("medio")) for m in _MEDIOS)]
    if pagos:
        # un medio que la tienda no toma no se anota: se dice que no se toma y van los que si; anotarlo y decir que no
        # figura, en la misma respuesta, se contradice
        # lo que la tienda dice de pagos esta en dos temas: los medios y las cuotas; "tarjeta en 6 cuotas" esta en el
        # segundo
        texto_pagos = B.n(" ".join(faq_texto(O._POR_TEMA[t]) for t in ("formas_pago", "cuotas") if O._POR_TEMA.get(t)))
        genericas = {"tarjeta", "credito", "debito", "pago", "pagos", "con", "por"}
        no_acepta = [p["medio"] for p in pagos
                     if not all(m in texto_pagos for m in B.n(p["medio"]).split() if len(m) > 3 and m not in genericas)]
        rechazados = [p for p in pagos if p["medio"] in no_acepta]
        pagos = [p for p in pagos if p["medio"] not in no_acepta]
        partes_pago = []
        if pagos and rechazados and any(p.get("porcentaje") for p in rechazados):
            # "mitad en efectivo y mitad con tarjeta": si una parte no se puede, el reparto no se anota a medias; se dice
            # que si y que no, y se pregunta con que paga la parte que no va
            partes_pago.append(_mayuscula(", ".join(p["medio"] for p in pagos)) + " sí se puede.")
            preguntas.append("¿Con qué otro medio pagás " + " y ".join(
                f"el {p['porcentaje']} por ciento que ibas a pagar con {p['medio']}" for p in rechazados
                if p.get("porcentaje")) + "?")
        elif pagos:
            # "el 70 por transferencia" despues de "setenta treinta": completa el reparto que ya dijo, no lo reemplaza
            falta, pct = [], [p.get("porcentaje") for p in pagos]
            if all(pct) and sum(pct) < 100:
                resto_viejo = [p for p in estado["pago"] if p.get("porcentaje") and p.get("medio") and p["porcentaje"]
                               not in pct and B.n(p["medio"]) not in {B.n(q["medio"]) for q in pagos}]
                resto_plan = list(estado.get("reparto") or [])
                [resto_plan.remove(x) for x in pct if x in resto_plan]
                if sum(pct) + sum(p["porcentaje"] for p in resto_viejo) == 100:
                    pagos = pagos + resto_viejo
                elif len(resto_plan) < len(estado.get("reparto") or []) and sum(pct) + sum(resto_plan) == 100:
                    falta = resto_plan
            estado["pago"] = pagos
            partes_pago.append("Pago anotado: " + ", ".join(
                f"{p['medio']}{' ' + str(p['porcentaje']) + ' por ciento' if p.get('porcentaje') else ''}" for p in pagos) + "."
                + (" " + _mayuscula(" y ".join(f"el {x} por ciento" for x in falta)) + " queda para cuando me digas con "
                   "qué medio." if falta else ""))
        if no_acepta:
            partes_pago.append(f"{_mayuscula(', '.join(no_acepta))} no figura entre nuestros medios de pago.")
            form = {**form, "tienda": [*(form.get("tienda") or []), {"tema": "formas_pago", "puntual": ""}]}
        bloques.append({"tipo": "pago", "texto": " ".join(partes_pago)})
    else:
        pct = [p.get("porcentaje") for p in form.get("pago") or []]
        if len(pct) > 1 and all(pct) and sum(pct) == 100:
            estado["reparto"] = pct  # "setenta treinta" sin medios: el plan, para completarlo cuando diga con que
    for p in estado["pedido"] + propuestas:
        if p.get("destino"):
            p["destino"] = _canon(p["destino"])
    anotado = estado["pedido"] + estado["propuesta"]

    def _duda_final(d):
        """Las dudas que dependen del pedido entero, no solo de este mensaje: el total que anuncio y lo sin destino."""
        m = re.match(r"dijo (\d+) cosas y nombro (\d+)$", d)
        if m:
            en_pedido = sum(p["cantidad"] for p in anotado)
            if en_pedido > int(m.group(2)):
                return None if en_pedido == int(m.group(1)) else f"dijo {m.group(1)} cosas y nombro {en_pedido}"
        return d
    form = {**form, "dudas": [x for x in (_duda_final(d) for d in form.get("dudas") or []) if x],
            "_con_destino": sorted({B.n(p["rubro"]) for p in anotado if p.get("destino")}
                                   - {B.n(p["rubro"]) for p in anotado if not p.get("destino")})}
    # las cuentas, con la misma funcion del banco: si el pedido cambio, sobre el pedido entero de la memoria
    del_pedido = [{"id": p["id"], "cantidad": p["cantidad"], "destino": p.get("destino") or ""} for p in estado["pedido"]]
    temas = {t.get("tema") for t in form.get("tienda") or []}
    pregunta_envio = bool(temas & {"costo_envio", "envios"})
    consultados = [{"id": i, "cantidad": (b.get("cantidad") or 1), "destino": localidad}
                   for b in bloques if b.get("tipo") == "producto" for i in b.get("elegidos") or []]
    # con cantidades o destinos en duda no hay cuenta: un total sin esa parte, o con la parte adivinada, seria un dato
    # falso; se cotiza cuando el cliente lo confirma
    en_duda = any(x.get("en_duda") for x in form.get("lineas") or [])
    if form.get("resumen"):
        bloques.append(resumen(estado, estado["propuesta"]))
    elif en_duda:
        pass
    elif toco_pedido or renglones or propuestas or pagos or form.get("tope") or (pregunta_envio and localidad):
        # la cuenta va sobre el pedido entero, con lo que se le propone, o si no hay pedido, sobre lo consultado
        cuenta = del_pedido + [{"id": p["id"], "cantidad": p["cantidad"], "destino": p["destino"]} for p in propuestas]
        if cuenta and por_destinos:
            # "precio de dos auriculares a Cordoba" y "un teclado a Concordia, sumalo": la cuenta lleva las dos cosas
            cuenta += consultado_por_destino
        if not cuenta and (pagos or form.get("tope")):  # "como queda mitad y mitad": sobre lo que se le cotizo
            cuenta = [{"id": p["id"], "cantidad": p["cantidad"], "destino": p["destino"]} for p in propuesta_antes]
        if not cuenta:
            cuenta = renglones or (consultados if pregunta_envio and localidad else [])
        hay_pedido = any(x.get("destino") for x in cuenta) or estado.get("tope") or pagos \
            or any((x.get("cantidad") or 1) > 1 for x in cuenta) or len(cuenta) > 1
        if cuenta and hay_pedido:
            bloques.append(_bloque_cuentas(cuenta, estado, con_propuesta=bool(propuestas or not del_pedido)))
        nuevos = [p for p in estado["pedido"] if _huella(p) not in pedido_antes]  # lo que este turno anoto o cambio
        if toco_pedido and nuevos and not any(b.get("tipo") in ("cuentas", "resumen") for b in bloques):
            # se anoto algo y no hay cuenta que lo diga, "la notebook, reservala": se dice que quedo anotado; si no, el
            # cliente no sabe si se hizo. Sin montos: la cuenta va cuando la pide o cuando hay destino
            bloques.append({"tipo": "anotado", "texto": "Quedó anotado en el pedido: " + "; ".join(
                f"{p['cantidad']} {_fila(p['id'])['marca']} {_fila(p['id'])['modelo']}"
                f"{' para ' + p['destino'] if p.get('destino') else ''}{', reservado' if p.get('reservado') else ''}"
                for p in nuevos) + "."})
        if pregunta_envio and localidad:
            if not cuenta:
                e = _envio(localidad, 0)
                bloques.append({"tipo": "envio", "texto": f"Envío a {localidad}: "
                                f"{_pesos(e) if isinstance(e, int) else e}. Superando "
                                f"{_pesos(O._envio_faq()['envio_gratis']['umbral_ars'])} es gratis."})
            form = {**form, "tienda": [t for t in form.get("tienda") or [] if t.get("tema") not in ("costo_envio", "envios")]}
    # la FAQ con el dato a mano: si la charla ya tiene productos, la respuesta no invita a nombrar uno, y lo que la FAQ
    # promete con el producto, el stock o el precio con descuento, se contesta desde la fila
    ids_turno = list(dict.fromkeys(i for b in bloques if b.get("tipo") == "producto" for i in b.get("elegidos") or []))
    ids_ctx = (ids_turno or [p["id"] for p in estado["pedido"]] or [p["id"] for p in estado["propuesta"]]
               or (previos[:1] if len({_clave(i)[0] for i in previos}) == 1 else []))
    cotizado = [b for b in bloques if b.get("tipo") in ("cuentas", "resumen") and b.get("cuentas")]
    envio_hecho = any(c["cuentas"]["envio_por_destino"] and all(d and isinstance(v, int) for d, v in
                                                                c["cuentas"]["envio_por_destino"].items())
                      for c in cotizado)
    for t in form.get("tienda") or []:
        f = O._POR_TEMA.get(t.get("tema"))
        if not f or t["tema"] in {b.get("tema") for b in bloques}:
            continue
        if t["tema"] in ("costo_envio", "envios") and envio_hecho:
            continue  # el envio de cada destino ya esta en la cuenta
        # de que producto: lo que se muestra en este turno, o el pedido; nunca uno adivinado de turnos anteriores
        ids_stock = vistos_turno[:OPCIONES + 1] or [p["id"] for p in estado["pedido"]]
        if t["tema"] == "stock_disponibilidad" and ids_stock:
            bloques.append({"tipo": "faq", "tema": t["tema"], "texto": "Stock: " + "; ".join(
                f"{_fila(i)['marca']} {_fila(i)['modelo']}, "
                + (f"{int(_dato(i, 'stock'))} unidad{'es' if int(_dato(i, 'stock')) > 1 else ''}" if (_dato(i, "stock") or 0) > 0 else "sin stock por ahora")
                for i in ids_stock) + "."})
            continue
        con_productos = [i for b in bloques if b.get("tipo") == "producto" for i in b.get("elegidos") or []]
        # la FAQ que remite a "la ficha de cada producto" se contesta con la ficha de lo que se muestra: lo elegido, o
        # si no hay elegido, las opciones a la vista ("el g502": la Hero y la X). Sin el dato en ninguna, la frase general
        de_ficha = list(dict.fromkeys(con_productos or vistos_turno[:OPCIONES + 1]))
        if con_productos and not any(x.get("nombrado") for x in form.get("lineas") or []) and any(
                x.get("accion") == "consultar" for x in form.get("lineas") or []):
            # "tienen garantia las fuentes?": pregunta por el rubro, no por la primera; va el dato de todas las que se
            # muestran, asi no se generaliza lo de una
            de_ficha = list(dict.fromkeys(con_productos + vistos_turno))[:OPCIONES + 1]
        col = _FAQ_COLUMNA.get(t["tema"])
        if col and de_ficha and any(_dato(i, col[0]) not in (None, "", []) for i in de_ficha):
            campo, titulo, unidad = col
            def _uno(i):
                v = _dato(i, campo)
                return (f"{_fila(i)['marca']} {_fila(i)['modelo']}, "
                        + (f"{_valor_legible(v)}".rstrip(".") + unidad if v not in (None, "", []) else "la ficha no lo dice"))
            vals = {json.dumps(_dato(i, campo), ensure_ascii=False, default=str) for i in de_ficha}
            if len(de_ficha) > 1 and len(vals) == 1:
                # el mismo dato en todas las que se muestran: una vez, diciendo de cuantas, no repetido por producto
                v = _dato(de_ficha[0], campo)
                bloques.append({"tipo": "faq", "tema": t["tema"], "texto": f"{titulo}, en las {len(de_ficha)} que te "
                                f"muestro: " + f"{_valor_legible(v)}".rstrip(".") + unidad + "."})
                continue
            bloques.append({"tipo": "faq", "tema": t["tema"], "texto": f"{titulo}: " + "; ".join(
                _uno(i) for i in de_ficha).rstrip(".") + "."})
            continue
        if t["tema"] == "plazo_envio":
            # el plazo del destino que dijo, no el texto entero: Rosario es interior, 4 a 7 dias
            from app.core.envio import clasificar_zona
            v = O._valores("plazo_envio")
            lugares = list(dict.fromkeys(x.get("destino") for x in form.get("lineas") or [] if x.get("destino")))
            lugares = lugares or ([localidad] if localidad else [])
            zonas = [(lug, clasificar_zona(lug)) for lug in lugares]
            if not zonas and clasificar_zona(t.get("puntual") or ""):
                zonas = [("", clasificar_zona(t["puntual"]))]
            if zonas and all(z for _, z in zonas) and v.get("dias_interior_max"):
                def _dias(z):
                    k = "caba" if z in ("caba", "gba") else "interior"
                    return f"{int(v[f'dias_{k}_min']['monto'])} a {int(v[f'dias_{k}_max']['monto'])} días hábiles"
                bloques.append({"tipo": "faq", "tema": t["tema"], "texto": "Plazo de entrega desde el pago acreditado: "
                                + "; ".join(f"{('a ' + lug) if lug else ('a CABA y GBA' if z in ('caba', 'gba') else 'al interior')}, "
                                            f"{_dias(z)}" for lug, z in zonas) + "."})
                continue
        texto = f["respuesta"] if ids_ctx else faq_texto(f)
        if t["tema"] == "descuento_transferencia" and ids_ctx and not any(c["cuentas"].get("pago") for c in cotizado):
            dv = next((v for v in O._valores("descuento_transferencia").values()
                       if (v.get("unidad") or "").lower() == "porcentaje"), {})
            pct = float(dv.get("monto") or 0)
            if pct and cotizado:  # ya hay una cuenta: el total con el descuento
                tot = cotizado[-1]["cuentas"]["total_productos"]
                texto += f" Por transferencia, los productos te quedan {_pesos(tot * (1 - pct / 100))}."
            elif pct:
                texto += " Por transferencia te queda: " + "; ".join(
                    f"{_fila(i)['marca']} {_fila(i)['modelo']} {_pesos(_fila(i)['precio'] * (1 - pct / 100))}"
                    for i in ids_ctx) + "."
        bloques.append({"tipo": "faq", "tema": t["tema"], "texto": texto})
    dudas = [_pregunta(d, form) for d in form.get("dudas") or []]
    if not pagos and len([p for p in form.get("pago") or [] if p.get("porcentaje")]) > 1:
        dudas.append(_pregunta("no hay acuerdo en el pago", form))  # dijo la proporcion y no los medios
    # la duda sobre algo que un tema ya contesto no se pregunta: "aceptan t" ya va con los medios de pago
    contestado = " ".join(B.n(t.get("puntual") or "") for t in form.get("tienda") or []
                          if t.get("tema") in {b.get("tema") for b in bloques})
    dudas = [d for d in dudas if not (d and re.findall(r"«([^»]+)»", d)
                                      and all(B.n(x) in contestado for x in re.findall(r"«([^»]+)»", d)))]
    if any("¿Cuál querés?" in p for p in preguntas):
        dudas = [d for d in dudas if d and "uál" not in d]  # el codigo ya pregunto cual, con las opciones reales
    preguntas += dudas
    preguntas = [p for p in dict.fromkeys(preguntas) if p]
    pregunta = " ".join(preguntas[:3]) if preguntas else None
    if not bloques and not pregunta:
        # nunca una respuesta vacia: "cual es tu nombre", un saludo, algo que no es pedido
        bloques.append({"tipo": "atencion", "texto": "Soy el asistente de ventas de la tienda. Contame qué producto "
                        "buscás y te paso precio y stock." if not estado["pedido"] else
                        "¿Querés sumar algo más al pedido o lo cerramos?"})
    estado["pendiente"] = pregunta
    return {"bloques": bloques, "pregunta": pregunta, "texto": redactar(bloques, pregunta), "estado": estado}


def redactar(bloques, pregunta=None):
    """El texto que lee el cliente, de los bloques en orden y la pregunta al final. Vale para toda respuesta: cada
    bloque empieza en mayuscula, una frase ya dicha en un bloque anterior no se repite, y ningun nombre interno con
    guion bajo llega al cliente."""
    dichas, partes = set(), []
    for b in bloques:
        frases = re.split(r"(?<=[.?!])\s+", b["texto"].strip())
        nuevas = [f for f in frases if not (len(f) > 25 and f in dichas)]
        dichas |= set(frases)
        if nuevas:
            partes.append(_mayuscula(" ".join(nuevas)))
    if pregunta:  # cada pregunta empieza en mayuscula, aunque venga de una duda escrita en minuscula
        pregunta = " ".join(_mayuscula(f) for f in re.split(r"(?<=[.?!])\s+", pregunta.strip()))
    texto = "\n\n".join(partes) + (f"\n\n{pregunta}" if pregunta else "")
    texto = re.sub(r"(?<!\.)\.\.(?!\.)", ".", texto)  # el dato de la ficha ya traia su punto
    return re.sub(r"\b([a-z]+)_([a-z_]+)\b", lambda m: m.group(0).replace("_", " "), texto).strip()


def _bloque_cuentas(renglones, estado, con_propuesta=False):
    """con_propuesta: la cuenta lleva algo que el cliente todavia no confirmo; el total no se llama del pedido."""
    pago = [{"medio": p["medio"], "porcentaje": p["porcentaje"]} for p in estado["pago"] if p.get("porcentaje")]
    c = O.cuentas(renglones, pago or None)
    lineas_c = []
    envios = {d: _envio(d, s) if d else c["envio_por_destino"][d] for d, s in c["subtotal_por_destino"].items()}
    c["envio_por_destino"] = envios
    fijos = sum(v for v in envios.values() if isinstance(v, int))
    c["total_con_envios_fijos"] = c["total_productos"] + fijos
    if pago and c.get("pago"):
        # el reparto, de nuevo sobre el total con el envio exacto, con la funcion del bot vivo
        from app.core.pago_split import calcular_split
        dv = next((v for v in O._valores("descuento_transferencia").values()
                   if (v.get("unidad") or "").lower() == "porcentaje"), {})
        s = calcular_split(c["total_con_envios_fijos"], pago, int(dv.get("monto") or 0), str(dv.get("condicion") or ""))
        if s["ok"]:
            c["pago"] = [{"medio": p["medio"], "porcentaje": p["porcentaje"], "monto": p["monto_final_ars"],
                          "descuento": p["descuento_ars"]} for p in s["partes"]]
            c["total_a_pagar"] = s["total_final_ars"]
    if list(c["subtotal_por_destino"]) == [""] and not estado.get("tope") and not c.get("pago"):
        return {"tipo": "cuentas", "cuentas": c, "texto": f"Total{' del pedido' if estado['pedido'] and not con_propuesta else ''}: "
                f"{_pesos(c['total_productos'])}. El envío "
                "te lo cotizo cuando me digas la localidad."}
    for d, s in c["subtotal_por_destino"].items():
        e = c["envio_por_destino"][d]
        if not d and len(c["subtotal_por_destino"]) > 1:
            lineas_c.append(f"sin destino todavía: productos {_pesos(s)}, el envío cuando me digas a dónde va")
        elif not d:
            lineas_c.append(f"productos {_pesos(s)}, el envío te lo cotizo cuando me digas la localidad")
        else:
            lineas_c.append(f"{d}: productos {_pesos(s)}, envío "  # el envio, de _envio
                            f"{('gratis' if e == 0 else _pesos(e)) if isinstance(e, int) else e}")
    t = "Cuentas: " + "; ".join(lineas_c) + f". Total de productos: {_pesos(c['total_productos'])}."
    if envios and all(d and isinstance(v, int) for d, v in envios.items()):
        t += f" Total con envío: {_pesos(c['total_con_envios_fijos'])}."
    if estado.get("tope"):
        t += (" Entra en tu tope." if c["total_productos"] <= estado["tope"]
              else f" Se pasa de tu tope de {_pesos(estado['tope'])}.")
    if c.get("pago"):
        t += " Pago: " + "; ".join(f"{p.get('medio')} {_pesos(p.get('monto') or 0)}" for p in c["pago"]
                                   if isinstance(p, dict)) + "."
    return {"tipo": "cuentas", "texto": t, "cuentas": c}


def _envio(destino, subtotal):
    """El envio a un lugar, como lo cobra el bot vivo: gratis sobre el umbral, la tarifa fija de CABA y GBA, y en el
    interior la tarifa exacta de la provincia, con la misma tabla que el cotizador, `fuente._tabla_interior`: la de la
    tienda en Firestore pisa a `ENVIO_INTERIOR_POR_PROVINCIA` de config. Hasta el 13-dic leia solo config, y cobraba
    6.000 a Cordoba donde la tienda cobra 7.500. El rango, solo si no se sabe."""
    from app.core.envio import clasificar_provincia, clasificar_zona
    from app.core.fuente import _tabla_interior
    from app.core.formulario.buscador import TIENDA
    env = O._envio_faq()
    zona = clasificar_zona(destino)
    if zona is None:
        return "no reconozco el lugar: decime la provincia o el código postal"
    if subtotal > env["envio_gratis"]["umbral_ars"]:
        return 0
    if zona in ("caba", "gba"):
        return int(env["envio_caba_gba"]["monto"])
    prov = clasificar_provincia(destino)
    monto = _tabla_interior(TIENDA).get(prov) if prov else None
    if monto:
        return int(monto)
    i = env["envio_interior"]
    return f"entre {_pesos(i['monto_min'])} y {_pesos(i['monto_max'])}, según la localidad"


def resumen(estado, propuesta=None):
    """"Cuanto llevo", "total actualizado", "sumame todo": el pedido de la memoria, renglon por renglon, y lo que se le
    propuso y no confirmo todavia, aparte, con la cuenta de todo. Sin nada, se dice."""
    propuesta = propuesta or []
    if not estado["pedido"] and not propuesta:
        return {"tipo": "resumen", "texto": "Todavía no anotaste nada en el pedido."}

    def renglon(p):
        f = _fila(p["id"])
        return (f"{p['cantidad']} {f['marca']} {f['modelo']}, {_pesos(f['precio'] * p['cantidad'])}"
                f"{' para ' + p['destino'] if p.get('destino') else ''}{', reservado' if p.get('reservado') else ''}")
    partes = []
    if estado["pedido"]:
        partes.append("Tu pedido hasta acá: " + "; ".join(renglon(p) for p in estado["pedido"]) + ".")
    if propuesta:
        partes.append(("Sin anotar todavía" if estado["pedido"] else "Te propongo") + ": "
                      + "; ".join(renglon(p) for p in propuesta) + ".")
    # la cuenta del pedido sola, y si hay algo sin anotar, el total sumandolo; sin pedido, la cuenta de lo propuesto
    base = estado["pedido"] or propuesta
    c = _bloque_cuentas([{"id": p["id"], "cantidad": p["cantidad"], "destino": p.get("destino") or ""} for p in base],
                        estado, con_propuesta=not estado["pedido"])
    texto = " ".join(partes) + "\n\n" + c["texto"]
    if estado["pedido"] and propuesta:
        todo = sum(_fila(p["id"])["precio"] * p["cantidad"] for p in estado["pedido"] + propuesta)
        texto += f" Sumando lo sin anotar, los productos dan {_pesos(todo)}."
    return {"tipo": "resumen", "texto": texto, "cuentas": c["cuentas"]}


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
        sin = sorted({x["rubro"] for x in form.get("lineas") or [] if x.get("rubro") != "fuera" and not x.get("destino")
                      and not x.get("en_duda") and B.n(x["rubro"] or "") not in form.get("_con_destino", [])})
        return f"¿A dónde mando {', '.join(sin)}?" if sin else None
    if d.startswith("dijo "):
        return f"Me dijiste {d.split()[1]} artículos y conté {d.split()[-1]}: ¿me confirmás cuáles son?"
    if d.startswith("no hay acuerdo en cantidad o destino de "):
        return f"Para pasarte el total, ¿me confirmás cuántas unidades de {d.split(' destino de ', 1)[1]} van a cada destino?"
    if d.startswith("no hay acuerdo en el tope"):
        return "¿Cuál es el máximo que querés gastar?"
    if d.startswith("no hay acuerdo en el pago"):
        pct = [p.get("porcentaje") for p in form.get("pago") or [] if p.get("porcentaje")]
        if len(pct) > 1:  # la proporcion ya la dijo: falta el medio de cada parte
            return f"¿Con qué medio pagás el {pct[0]} por ciento y con cuál el {' y el '.join(str(x) for x in pct[1:])}?"
        return "¿Con qué medios y en qué proporción pagás?"
    if d.startswith(("no alcanzan", "no queda nada", "no cierra uno para cada")):
        return "¿Me confirmás qué va a cada destino?"
    if d == "las lecturas no coinciden":
        return "¿Me confirmás el pedido?"
    if d.endswith("?"):
        return d
    # una duda del modelo dicha como observacion se pregunta igual, salvo que hable del esquema y no del pedido
    if any(w in B.n(d) for w in ("esquema", "formulario", "casilla", "campo", "linea")):
        return None
    return d.rstrip(". ") + ". ¿Me lo confirmás?"


def estado_para_lectura(estado):
    """Lo que la lectura del turno siguiente recibe de la memoria: el estado, no el texto de la charla."""
    if not estado or not (estado["pedido"] or estado["ofrecidos"] or estado["pendiente"] or estado.get("pregunto")):
        return ""
    estado = _completar(dict(estado))
    ped = "; ".join(f"{p['cantidad']} {p['id']}{' a ' + p['destino'] if p['destino'] else ''}" for p in estado["pedido"])
    ofr = "; ".join(f"{i + 1}) {x}" for i, x in enumerate(estado["ofrecidos"][-8:]))
    ult = "; ".join(estado["ultimos"]) or "nada"
    cli = ", ".join(f"{k} {v}" for k, v in (estado["cliente"] or {}).items() if v) or "no dio"
    vig = "; ".join(f"{r}: " + ", ".join(f"{c['campo']} {'no ' if c.get('niega') else ''}"
                                         f"{c.get('valor') or c.get('min') or c.get('max') or ''}".strip() for c in cs)
                    for r, cs in (estado.get("vigentes") or {}).items() if cs)
    return (f"<estado_de_la_charla>\nPedido anotado: {ped or 'nada'}\nOfrecido, con numero: {ofr or 'nada'}\n"
            f"Lo ultimo que le mostramos: {ult}\n"
            f"Pregunta que le hicimos y espera respuesta: {estado['pendiente'] or 'ninguna'}\n"
            f"Datos del cliente: {cli}\n"
            f"Lo que pregunto el cliente en el turno anterior: {estado['pregunto'] or 'nada'}\n"
            f"Condiciones vigentes por rubro: {vig or 'ninguna'}\n"
            f"Tope: {estado['tope'] or 'no dijo'}\n</estado_de_la_charla>\n")


def pedido_legible(estado):
    """El pedido anotado, un renglon por producto, para la redaccion."""
    out = []
    for p in (estado or {}).get("pedido") or []:
        try:
            f = _fila(p["id"])
            nombre = f"{f['marca']} {f['modelo']}"
        except Exception:  # noqa: BLE001
            nombre = str(p.get("id"))
        out.append(f"{p.get('cantidad')} {nombre}" + (f" a {p['destino']}" if p.get("destino") else ""))
    return out


def turno(mensaje, estado=None, leer=None, charla=()):
    """Un turno entero del arnes: la memoria como estado entra a la lectura, el codigo arma la respuesta y devuelve el
    estado nuevo. leer: la lectura, por defecto `formulario.leer_completo`, tres lecturas con mayoria. Con
    FORMULARIO_REDACCION=luna, Luna redacta sobre los bloques, FICHA 132, `redaccion.py`; charla: los ultimos turnos,
    pares de quien y texto."""
    if leer is None:
        from . import formulario as F
        leer = F.leer_completo
    estado = estado or estado_vacio()
    memoria = estado_para_lectura(estado)
    # los mensajes anteriores del cliente, solo sus palabras, van como respaldo de lo que la memoria trae: el modelo
    # no los ve, con memoria la lectura toma solo lo que sigue a AHORA ESCRIBE
    dichos = list(estado.get("dichos") or [])
    texto = (" ".join(dichos) + "\nAHORA ESCRIBE: " + mensaje) if dichos and memoria else mensaje
    form, detalle, *_ = leer(texto, memoria)
    res = armar(form or {"lineas": [], "dudas": ["las lecturas no coinciden"]}, estado)
    res["estado"]["dichos"] = (dichos + [mensaje])[-4:]
    res["formulario"], res["detalle"] = form, detalle
    from . import redaccion
    if redaccion.activa():
        res["texto_armado"] = res["texto"]
        res["texto"], res["redaccion"] = redaccion.redactar(mensaje, res["bloques"], res["pregunta"], res["texto"],
                                                            charla, pedido_legible(res["estado"]))
    return res

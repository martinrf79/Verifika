"""Prueba de una vez, fuera del repo: Luna con prompt libre y herramientas como un chat comun.
Cada turno recibe SOLO el mensaje nuevo; la charla anterior, el catalogo y la FAQ los tiene que pedir."""
import json, os, sys, time
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [REPO, REPO + "/banco_pruebas/flujo/herramientas", REPO + "/banco_pruebas/formulario"]
os.chdir(REPO)
import agente as A
import buscador as B
import otras as O
import libre as LB
import charlas as C

SISTEMA = ("Sos el vendedor de una tienda de tecnologia de Argentina y atendes clientes por WhatsApp. "
           "Tenes herramientas para ver el catalogo, las fichas de los productos, la FAQ de la tienda y hacer cuentas. "
           "Usalas como te parezca. Lo que el cliente pide o elige lo anotas con anotar_pedido. Cuando termines, escribi la respuesta al cliente.\n"
           "Los montos no los escribis vos: los pone el sistema con marcas. El precio de un producto se escribe "
           "{{precio:ID}}, con el id exacto que te devolvio una herramienta. Un total, subtotal, envio o pago se escribe "
           "{{cuenta:CODIGO}}, con el codigo de un rotulo de tu ultima llamada a hacer_cuentas, por ejemplo {{cuenta:C4}}. "
           "El sistema pone el rotulo entero con su monto, por ejemplo 'Total con envío: $36.000', asi que no lo "
           "nombres vos antes de la marca. Cuantos modelos hay de un rubro se escribe {{modelos:RUBRO}}; un total de "
           "modelos de varios rubros no lo sumes. hacer_cuentas cuenta el pedido anotado: para cotizar, "
           "anota primero con anotar_pedido. Toda suma va por hacer_cuentas. Un monto de la FAQ lo copias con su signo "
           "de pesos, por ejemplo $250.000. Texto plano, sin asteriscos ni negritas.")

herr = {h["function"]["name"]: h for h in A.herramientas_d()}
POR_ID = {B.ident(k): k for k in B.TODAS}


def f(nombre, desc, props, req):
    return {"type": "function", "function": {"name": nombre, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": req}}}


HERRAMIENTAS = [
    f("listar_rubros", "Los rubros de la tienda: cuantos modelos hay, precio minimo y maximo, marcas, y las columnas "
      "que se pueden filtrar.", {}, []),
    herr["buscar_catalogo"],
    f("ver_fichas", "La ficha completa de uno o mas productos por id: todas las columnas y la descripcion.",
      {"ids": {"type": "array", "items": {"type": "string"}}}, ["ids"]),
    f("leer_fichas_del_rubro", "Todas las fichas completas de un rubro, para leerlas vos.",
      {"rubro": {"type": "string", "enum": A.RUBROS}}, ["rubro"]),
    herr["compatibles"], herr["consultar_faq"],
    f("hacer_cuentas", "Las cuentas del pedido anotado, con los precios de la tienda: subtotal por renglon y por "
      "destino, envio por destino, total de productos, total minimo y maximo con envio, y reparto del pago con "
      "descuentos si pasas el pago.", {"pago": {"type": "array", "items": {"type": "object", "properties": {
              "medio": {"type": "string"}, "porcentaje": {"type": "number"}}}}}, []),
]
HERRAMIENTAS.append(f(
    "anotar_pedido", "Anota, cambia o quita renglones del pedido del cliente. El pedido lo guarda el sistema y lo ves "
    "al principio de cada turno. Cada operacion: nueva con id, cantidad y destino; cambiar con el numero de renglon y lo "
    "que cambia; quitar con el numero de renglon.", {"operaciones": {"type": "array", "items": {"type": "object",
        "properties": {"op": {"type": "string", "enum": ["nueva", "cambiar", "quitar"]}, "renglon": {"type": "integer"},
                       "id": {"type": "string"}, "cantidad": {"type": "integer"}, "destino": {"type": "string"},
                       "duplicado": {"type": "boolean", "description": "true solo si el cliente quiere otro renglon "
                                     "del mismo producto, por ejemplo a otro destino"}},
        "required": ["op"]}}}, ["operaciones"]))
HS = [{"type": "function", **h["function"]} for h in HERRAMIENTAS]
for h in HS:
    h.pop("strict", None)


def rubros():
    out = []
    for r in A.RUBROS:
        ks = [k for k in B.CLAVES if k[0] == r]
        if ks:
            ps = [B.FUENTE[k]["precio"] for k in ks]
            out.append({"rubro": r, "modelos": len(ks), "precio_min": min(ps), "precio_max": max(ps),
                        "marcas": sorted({k[1] for k in ks})})
    return {"rubros": out, "columnas_filtrables": B.LISTAS + B.SI_NO + B.TEXTOS + B.NUMEROS}


def ejecutar(nombre, args, historia):
    if nombre == "ver_charla":
        return {"charla": historia or "no hay mensajes anteriores"}
    if nombre == "listar_rubros":
        return rubros()
    if nombre == "ver_fichas":
        return {"fichas": [{"id": i, "ficha": LB.ficha_de(POR_ID[i]) if i in POR_ID else "no existe ese id"}
                           for i in args.get("ids") or []]}
    if nombre == "leer_fichas_del_rubro":
        return {"fichas": LB.del_rubro(args["rubro"])}
    if nombre == "buscar_catalogo":
        rech, filtros = A.validar_busqueda(args)
        res = B.buscar(args.get("texto") or "", args.get("rubro") or "", filtros, args.get("orden") or None,
                       min(int(args.get("cuantos") or 10), 20))
        if rech:
            res["avisos_de_filtros"] = [m for _, m in rech]
        return res
    return A.ejecutar(nombre, args)


import re
DE_MODELOS = {x for i in POR_ID for x in re.findall(r"\d+", i)}
MARCA = re.compile(r"\{\{(precio|cuenta|modelos):([^}]+)\}\}")


def _pesos(x):
    return "$" + f"{int(x):,}".replace(",", ".")


def _del_cliente(textos):
    out = set()
    for t in textos:
        t = t.lower()
        out |= {x.replace(".", "") for x in re.findall(r"\d[\d.]*", t)}
        out |= {str(int(x) * 1000) for x in re.findall(r"(\d+)\s*(?:mil|lucas|k)\b", t)}
    return out


def llenar(texto, vistos, cuenta, faq_txt, cliente=()):
    """Llena las marcas y devuelve (texto, motivos de rechazo)."""
    motivos = []
    def poner(m):
        tipo, arg = m.group(1), m.group(2).strip()
        if tipo == "modelos":
            ks = [k for k in B.CLAVES if k[0] == arg]
            if not ks:
                motivos.append(f"{m.group(0)}: ese rubro no existe")
                return m.group(0)
            return f"{len(ks)} modelos"
        if tipo == "precio":
            if arg not in vistos:
                motivos.append(f"el id {arg} no lo devolvio ninguna herramienta")
                return m.group(0)
            return _pesos(B.FUENTE[POR_ID[arg]]["precio"])
        if cuenta is None:
            motivos.append(f"{m.group(0)}: no llamaste a hacer_cuentas")
            return m.group(0)
        if arg in cuenta.get("rotulos", {}):
            rot = cuenta["rotulos"][arg]
            antes = LB.n(re.split(r"[.:\n!?]", texto[:m.start()])[-1])[-45:]
            claves = {w for w in LB.n(rot.split(":")[0]).split() if len(w) >= 4 and not w.isdigit()}
            if claves & set(antes.split()):
                motivos.append(f"{m.group(0)}: la frase de antes ya dice '{rot.split(':')[0]}', que el rotulo trae "
                               "escrito; poné la marca sola, sin nombrarla antes")
            return rot
        motivos.append(f"{m.group(0)}: ese codigo no esta entre los rotulos de tu ultima cuenta")
        return m.group(0)
        v = cuenta
        for p in arg.split("."):
            if isinstance(v, list) and p.isdigit() and int(p) < len(v):
                v = v[int(p)]
            elif isinstance(v, dict) and p in v:
                v = v[p]
            else:
                motivos.append(f"{m.group(0)}: esa ruta no esta en la cuenta")
                return m.group(0)
        if isinstance(v, (int, float)):
            return _pesos(v)
        if isinstance(v, str):
            v = re.sub(r",?\s*segun localidad", " según la localidad", v)
            return re.sub(r"\d{4,}", lambda n: _pesos(n.group(0)), v)
        motivos.append(f"{m.group(0)}: esa ruta no es un valor")
        return m.group(0)
    libre = MARCA.sub("", texto)
    faq_n = re.sub(r"[.\s]", "", faq_txt)
    dichos = _del_cliente(cliente)
    for n in re.findall(r"\$\s?\d[\d.]*", libre):
        crudo = re.sub(r"[$.\s]", "", n)
        if crudo and crudo not in faq_n and crudo not in dichos:
            motivos.append(f"escribiste el monto {n.strip()} a mano: va con marca")
    sin_signo = re.sub(r"\$\s?\d[\d.]*", "", libre)
    for n in re.findall(r"(?<![\w-])\d{1,3}(?:\.\d{3})+(?![\w])|(?<![\w-])\d{4,}(?![\w])", sin_signo):
        crudo = n.replace(".", "")
        if crudo not in DE_MODELOS and crudo not in dichos:
            motivos.append(f"escribiste {n} sin marca ni signo de pesos: un monto va con marca, o con su signo si es de la FAQ")
    out = MARCA.sub(poner, texto)
    out = re.sub(r"\bentre\s+entre\b", "entre", out)
    out = re.sub(r"(seg[uú]n la localidad)[,.]?\s*,?\s*seg[uú]n (la )?localidad", r"\1", out)
    return out, motivos


def cuentas_del_pedido(args, pedido):
    if not pedido:
        return {"error": "el pedido esta vacio: anota primero con anotar_pedido"}
    renglones = [{"id": p["id"], "cantidad": p["cantidad"], "destino": p.get("destino") or ""}
                 for _, p in sorted(pedido.items())]
    res = O.cuentas(renglones, args.get("pago") or None)
    lo = hi = res["total_productos"]
    for d, e in res["envio_por_destino"].items():
        if isinstance(e, int):
            lo += e; hi += e
        else:
            m = re.findall(r"\d{4,}", e)
            if len(m) == 2:
                lo += int(m[0]); hi += int(m[1])
    res["total_min_con_envio"], res["total_max_con_envio"] = lo, hi
    return {"rotulos": rotulos(res, renglones), "errores": res["errores"]}


def rotulos(res, renglones):
    """Cada valor de la cuenta con su rotulo escrito por el codigo: Luna elige el codigo, no el nombre."""
    t, varios = [], len(res["subtotal_por_destino"]) > 1
    for r in res["renglones"]:
        k = POR_ID[r["id"]]
        t.append(f"{r['cantidad']} x {k[1]} {k[2]}" + (f" a {r['destino']}" if r["destino"] else "")
                 + f": {_pesos(r['subtotal'])}")
    for d, sub in res["subtotal_por_destino"].items():
        if varios:
            t.append(f"Productos {'a ' + d if d else 'sin destino'}: {_pesos(sub)}")
    for d, e in res["envio_por_destino"].items():
        if not d:
            t.append("Envío: no se cotiza hasta tener el destino")
        elif e == 0:
            t.append(f"Envío a {d}: gratis")
        elif isinstance(e, int):
            t.append(f"Envío a {d}: {_pesos(e)}")
        else:
            m = re.findall(r"\d{4,}", e)
            t.append(f"Envío a {d}: entre {_pesos(m[0])} y {_pesos(m[1])}, según la localidad" if len(m) == 2
                     else f"Envío a {d}: {e}")
    t.append(f"Total de productos: {_pesos(res['total_productos'])}")
    lo, hi = res["total_min_con_envio"], res["total_max_con_envio"]
    if any(d for d in res["envio_por_destino"]):
        t.append(f"Total con envío: {_pesos(lo)}" if lo == hi else
                 f"Total con envío: entre {_pesos(lo)} y {_pesos(hi)}, según la localidad")
    pend = lo != hi or "" in res["envio_por_destino"]
    for p in res.get("pago") or []:
        t.append(f"{p['porcentaje']:g}% por {p['medio']}" + (f", con descuento de {_pesos(p['descuento'])}"
                 if p.get("descuento") else "") + f": {_pesos(p['monto'])}")
    if res.get("total_a_pagar") is not None:
        t.append(f"Total a pagar con ese reparto{', sin los envíos por cotizar' if pend else ''}: "
                 f"{_pesos(res['total_a_pagar'])}")
    return {f"C{i + 1}": x for i, x in enumerate(t)}


def pedido_texto(pedido):
    if not pedido:
        return "PEDIDO ANOTADO, lo lleva el sistema: vacio."
    return "PEDIDO ANOTADO, lo lleva el sistema:\n" + "\n".join(
        f"{n}. {p['cantidad']} x {p['id']}" + (f" a {p['destino']}" if p.get("destino") else "")
        for n, p in sorted(pedido.items()))


def anotar(args, pedido, vistos):
    errores = []
    for o in args.get("operaciones") or []:
        r = o.get("renglon")
        if o.get("op") == "nueva":
            if o.get("id") not in vistos:
                errores.append(f"el id {o.get('id')} no lo devolvio ninguna herramienta")
                continue
            ya = [k for k, p in pedido.items() if p["id"] == o["id"]]
            if ya and not o.get("duplicado"):
                errores.append(f"{o['id']} ya esta anotado en el renglon {ya[0]}: no se anoto de nuevo. Para cambiar la "
                               "cantidad usa cambiar; si el cliente quiere otro renglon igual, repeti con duplicado true")
                continue
            n = max(pedido, default=0) + 1
            pedido[n] = {"id": o["id"], "cantidad": o.get("cantidad") or 1, "destino": o.get("destino") or ""}
        elif r not in pedido:
            errores.append(f"no hay renglon {r}")
        elif o["op"] == "quitar":
            del pedido[r]
        else:
            if o.get("id") and o["id"] not in vistos:
                errores.append(f"el id {o['id']} no lo devolvio ninguna herramienta")
                continue
            pedido[r].update({k: o[k] for k in ("id", "cantidad", "destino") if o.get(k)})
    return {"pedido": pedido_texto(pedido), "errores": errores}


def turno(cli, mensaje, historia, log, vistos, pedido):
    entrada = [{"role": "developer", "content": pedido_texto(pedido)}] + [{"role": "user" if "cliente" in h else "assistant", "content": list(h.values())[0]}
               for h in historia] + [{"role": "user", "content": mensaje}]
    cuenta, faq_txt, rechazos = None, "", 0
    gasto = [0, 0]
    for _ in range(14):
        for intento in range(6):
            try:
                r = cli.responses.create(model=A.MODELO, instructions=SISTEMA, input=entrada, tools=HS,
                                         tool_choice="auto", reasoning={"effort": "low"})
                break
            except Exception as ex:  # noqa: BLE001
                if intento == 5:
                    raise
                print("reintento", str(ex)[:100], flush=True)
                time.sleep(5 * (intento + 1))
        gasto[0] += r.usage.input_tokens; gasto[1] += r.usage.output_tokens
        llamadas = [o for o in r.output if o.type == "function_call"]
        if not llamadas:
            texto, motivos = llenar(r.output_text, vistos, cuenta, faq_txt,
                                    [h["cliente"] for h in historia if "cliente" in h] + [mensaje])
            if not motivos:
                return texto, gasto
            log.append({"rechazo": motivos, "texto_rechazado": r.output_text[:600]})
            rechazos += 1
            if rechazos > 2:
                return "[NO PASO EL CONTROL] " + texto, gasto
            entrada += r.output
            entrada.append({"role": "user", "content": "SISTEMA, no lo ve el cliente: la respuesta no paso el control. "
                            + "; ".join(motivos) + ". Corregila y escribila de nuevo entera."})
            continue
        entrada += r.output
        for c in llamadas:
            args = json.loads(c.arguments or "{}")
            try:
                if c.name == "anotar_pedido":
                    res = anotar(args, pedido, vistos)
                elif c.name == "hacer_cuentas":
                    res = cuentas_del_pedido(args, pedido)
                    if "error" not in res:
                        cuenta = res
                else:
                    res = ejecutar(c.name, args, historia)
                if c.name == "consultar_faq":
                    faq_txt += json.dumps(res, ensure_ascii=False)
                for f_ in A.filas_de(res) if isinstance(res, dict) else []:
                    vistos.add(f_.get("id"))
                for f_ in (res.get("fichas") or []) if isinstance(res, dict) else []:
                    if f_.get("id") in POR_ID:
                        vistos.add(f_["id"])
            except Exception as ex:  # noqa: BLE001
                res = {"error": str(ex)[:200]}
            s = json.dumps(res, ensure_ascii=False, default=str)
            log.append({"herramienta": c.name, "args": args, "resultado": s[:1500]})
            entrada.append({"type": "function_call_output", "call_id": c.call_id, "output": s[:60000]})
    return "[SIN RESPUESTA]", gasto


def main():
    cli = A._cliente()
    lista = C.charlas()
    lista.update({k: v for k, v in C.charlas_58().items() if k in ("K10", "K11", "K21", "C49")})
    salida = open(os.path.dirname(os.path.abspath(__file__)) + f"/final_{sys.argv[1]}.jsonl", "w", encoding="utf-8")
    total = [0, 0]
    for clave, turnos in lista.items():
        historia, vistos, pedido = [], set(), {}
        for i, msg in enumerate(turnos):
            log = []
            t0 = time.time()
            texto, g = turno(cli, msg, list(historia), log, vistos, pedido)
            total[0] += g[0]; total[1] += g[1]
            historia += [{"cliente": msg}, {"vos": texto}]
            salida.write(json.dumps({"charla": clave, "turno": i + 1, "cliente": msg, "herramientas": log,
                                     "bot": texto, "pedido": pedido_texto(pedido), "tokens": g, "seg": round(time.time() - t0, 1)},
                                    ensure_ascii=False) + "\n")
            salida.flush()
            costo = total[0] / 1e6 * A.PRECIO_E + total[1] / 1e6 * A.PRECIO_S
            print(clave, i + 1, [x.get("herramienta", "RECHAZO") for x in log], f"US$ {costo:.3f}", flush=True)
            if costo > 1.0:
                print("tope de un dolar"); return


if __name__ == "__main__":
    main()

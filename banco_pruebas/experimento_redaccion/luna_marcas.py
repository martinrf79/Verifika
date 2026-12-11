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
           "Usalas como te parezca. Cuando termines, escribi la respuesta al cliente.\n"
           "Los montos no los escribis vos: los pone el sistema con marcas. El precio de un producto se escribe "
           "{{precio:ID}}, con el id exacto que te devolvio una herramienta. Un total, subtotal, envio o pago se escribe "
           "{{cuenta:RUTA}}, una ruta del resultado de tu ultima llamada a hacer_cuentas, por ejemplo "
           "{{cuenta:total_productos}}, {{cuenta:subtotal_por_destino.Rosario}}, {{cuenta:envio_por_destino.Rosario}}, "
           "{{cuenta:renglones.0.subtotal}}, {{cuenta:pago.0.monto}}, {{cuenta:total_a_pagar}}. Toda suma va por "
           "hacer_cuentas. Un monto de la FAQ lo podes copiar tal cual. Texto plano, sin asteriscos ni negritas.")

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
    f("hacer_cuentas", "Cuentas con los precios de la tienda: subtotal por renglon, envio por destino, total y reparto "
      "del pago con descuentos.", {"renglones": {"type": "array", "items": {"type": "object", "properties": {
          "id": {"type": "string"}, "cantidad": {"type": "integer"}, "destino": {"type": "string"}},
          "required": ["id", "cantidad"]}}, "pago": {"type": "array", "items": {"type": "object", "properties": {
              "medio": {"type": "string"}, "porcentaje": {"type": "number"}}}}}, ["renglones"]),
]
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
    return A.ejecutar(nombre, args)


import re
MARCA = re.compile(r"\{\{(precio|cuenta):([^}]+)\}\}")


def _pesos(x):
    return "$" + f"{int(x):,}".replace(",", ".")


def llenar(texto, vistos, cuenta, faq_txt):
    """Llena las marcas y devuelve (texto, motivos de rechazo)."""
    motivos = []
    def poner(m):
        tipo, arg = m.group(1), m.group(2).strip()
        if tipo == "precio":
            if arg not in vistos:
                motivos.append(f"el id {arg} no lo devolvio ninguna herramienta")
                return m.group(0)
            return _pesos(B.FUENTE[POR_ID[arg]]["precio"])
        if cuenta is None:
            motivos.append(f"{m.group(0)}: no llamaste a hacer_cuentas")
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
            return re.sub(r"\d{4,}", lambda n: _pesos(n.group(0)), v)
        motivos.append(f"{m.group(0)}: esa ruta no es un valor")
        return m.group(0)
    libre = MARCA.sub("", texto)
    faq_n = re.sub(r"[.\s]", "", faq_txt)
    for n in re.findall(r"\$\s?[\d.]+|\b\d{1,3}(?:\.\d{3})+\b|\b\d{4,}\b", libre):
        crudo = re.sub(r"[$.\s]", "", n)
        if crudo and crudo not in faq_n:
            motivos.append(f"escribiste el monto {n.strip()} a mano: va con marca")
    return MARCA.sub(poner, texto), motivos


def turno(cli, mensaje, historia, log, vistos):
    entrada = [{"role": "user" if "cliente" in h else "assistant", "content": list(h.values())[0]}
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
            texto, motivos = llenar(r.output_text, vistos, cuenta, faq_txt)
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
                res = ejecutar(c.name, args, historia)
                if c.name == "hacer_cuentas":
                    malos = [x["id"] for x in args.get("renglones") or [] if x.get("id") not in vistos]
                    if malos:
                        res = {"error": "ids que no devolvio ninguna herramienta: " + "; ".join(malos)}
                    else:
                        cuenta = res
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
    salida = open(os.path.dirname(os.path.abspath(__file__)) + "/luna_marcas.jsonl", "w", encoding="utf-8")
    total = [0, 0]
    for clave, turnos in lista.items():
        historia, vistos = [], set()
        for i, msg in enumerate(turnos):
            log = []
            t0 = time.time()
            texto, g = turno(cli, msg, list(historia), log, vistos)
            total[0] += g[0]; total[1] += g[1]
            historia += [{"cliente": msg}, {"vos": texto}]
            salida.write(json.dumps({"charla": clave, "turno": i + 1, "cliente": msg, "herramientas": log,
                                     "bot": texto, "tokens": g, "seg": round(time.time() - t0, 1)},
                                    ensure_ascii=False) + "\n")
            salida.flush()
            costo = total[0] / 1e6 * A.PRECIO_E + total[1] / 1e6 * A.PRECIO_S
            print(clave, i + 1, [x.get("herramienta", "RECHAZO") for x in log], f"US$ {costo:.3f}", flush=True)
            if costo > 1.0:
                print("tope de un dolar"); return


if __name__ == "__main__":
    main()

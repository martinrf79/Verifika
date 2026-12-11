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
           "Tenes herramientas para ver la charla anterior, el catalogo, las fichas de los productos, la FAQ de la "
           "tienda y hacer cuentas. Usalas como te parezca. Cuando termines, escribi la respuesta al cliente.")

herr = {h["function"]["name"]: h for h in A.herramientas_d()}
POR_ID = {B.ident(k): k for k in B.TODAS}


def f(nombre, desc, props, req):
    return {"type": "function", "function": {"name": nombre, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": req}}}


HERRAMIENTAS = [
    f("ver_charla", "Los mensajes anteriores de esta charla, del cliente y tuyos, en orden.", {}, []),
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


def turno(cli, mensaje, historia, log):
    entrada = [{"role": "user", "content": mensaje}]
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
            return r.output_text, gasto
        entrada += r.output
        for c in llamadas:
            args = json.loads(c.arguments or "{}")
            try:
                res = ejecutar(c.name, args, historia)
            except Exception as ex:  # noqa: BLE001
                res = {"error": str(ex)[:200]}
            s = json.dumps(res, ensure_ascii=False, default=str)
            log.append({"herramienta": c.name, "args": args, "resultado": s[:400]})
            entrada.append({"type": "function_call_output", "call_id": c.call_id, "output": s[:60000]})
    return "(sin respuesta: se acabaron las vueltas)", gasto


def main():
    cli = A._cliente()
    lista = C.charlas()
    lista.update({k: v for k, v in C.charlas_58().items() if k in ("K10", "K11", "K21", "C49")})
    salida = open(os.path.dirname(os.path.abspath(__file__)) + "/luna_libre.jsonl", "w", encoding="utf-8")
    total = [0, 0]
    for clave, turnos in lista.items():
        historia = []
        for i, msg in enumerate(turnos):
            log = []
            t0 = time.time()
            texto, g = turno(cli, msg, list(historia), log)
            total[0] += g[0]; total[1] += g[1]
            historia += [{"cliente": msg}, {"vos": texto}]
            salida.write(json.dumps({"charla": clave, "turno": i + 1, "cliente": msg, "herramientas": log,
                                     "bot": texto, "tokens": g, "seg": round(time.time() - t0, 1)},
                                    ensure_ascii=False) + "\n")
            salida.flush()
            costo = total[0] / 1e6 * A.PRECIO_E + total[1] / 1e6 * A.PRECIO_S
            print(clave, i + 1, [x["herramienta"] for x in log], f"US$ {costo:.3f}", flush=True)
            if costo > 1.0:
                print("tope de un dolar"); return


if __name__ == "__main__":
    main()

"""LA PRUEBA DEL CONTEXTO IDEAL, 9-dic-2026. Pedido de Martin: saber si con la informacion completa desde el momento
cero Luna contesta bien sola, en una sola llamada, los primeros mensajes complejos.

Lo unico hecho a mano es que rubros toca cada mensaje, una lista corta. Todo lo demas lo arma el codigo desde la
fuente, sin elegir filas: todas las filas de esos rubros con sus datos, la FAQ entera, las tarifas de envio por
provincia, lo que no se vende y, si hace falta, la compatibilidad. Si Luna contesta bien con esto, el modelo alcanza y
el trabajo pasa a ser que el codigo arme este paquete. Si contesta mal, el problema no es de informacion.

    python3 banco_pruebas/formulario/contexto_ideal.py --ver K07          # el paquete y su tamaño, sin gastar
    python3 banco_pruebas/formulario/contexto_ideal.py --correr CI1       # los seis mensajes, una vuelta
    python3 banco_pruebas/formulario/contexto_ideal.py --leer CI1         # las respuestas, para revisar a mano

Clave: OPENAI_API_KEY, la de Luna del banco, o OPENROUTER_API_KEY. Una vuelta cuesta menos de dos centavos.
"""
import csv
import json
import os
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
TIENDA = os.path.join(RAIZ, "data", "clientes", "verifika_prod")
GRABADO = os.path.join(os.path.dirname(__file__), "grabado")
MODELO = os.environ.get("FORMULARIO_MODELO", "gpt-6-luna")
ESFUERZO = os.environ.get("FORMULARIO_ESFUERZO", "low")

# Lo unico a mano: los rubros de cada mensaje. "todo" es el catalogo entero, corto.
CASOS = {
    "K07": ["mouse", "teclado", "auriculares"],
    "K20": ["auriculares", "mouse", "memoria ram", "teclado"],
    "P067": ["notebook", "microfono", "memoria ram"],
    "D012": ["microfono", "webcam"],
    "D006": ["placa de video", "memoria ram", "fuente"],
    "P110": ["todo"],
}
CON_COMPATIBILIDAD = {"D006"}

SISTEMA = """Sos el vendedor de una tienda argentina online de tecnologia. Escribis en español argentino, de vos, para
WhatsApp: parrafos cortos, sin markdown, sin asteriscos.

Abajo tenes TODA la informacion de la tienda que hace falta para este mensaje. Es la unica fuente: no existe ningun
producto, precio, plazo, medio de pago ni dato que no este ahi. Si algo no esta, decilo y ofrece lo mas cercano que si
este.

Una respuesta es correcta cuando contesta todo lo que pidio el cliente y la tienda tiene. Sobre lo que no coincide,
porque no se vende, no hay stock, choca o el cliente se contradice, lo decis, ofreces lo mas cercano o preguntas UNA
sola vez. No repreguntes lo que el cliente ya dijo.

Cuentas: precio por cantidad, subtotal por destino, envio por destino segun las reglas de envio, total. Revisalas.
Productos con stock 0 no se ofrecen."""


def _filas():
    with open(os.path.join(TIENDA, "productos.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _specs():
    with open(os.path.join(TIENDA, "specs_por_modelo.csv"), encoding="utf-8") as f:
        return {(r["marca"], r["modelo"]): {k: v for k, v in r.items() if v and k not in ("marca", "modelo",
                                                                                         "categoria")}
                for r in csv.DictReader(f)}


def _compat():
    with open(os.path.join(TIENDA, "compatibilidad.csv"), encoding="utf-8") as f:
        return {(r["marca"], r["modelo"]): r for r in csv.DictReader(f)}


def _envio():
    from app.config import get_settings
    faq = json.load(open(os.path.join(TIENDA, "faq.json"), encoding="utf-8"))
    costo = next(x for x in faq if x["tema"] == "costo_envio")["respuesta"]
    prov = get_settings().ENVIO_INTERIOR_POR_PROVINCIA
    return (costo + "\nTarifa exacta del interior por provincia: "
            + "; ".join(f"{p} {m} pesos" for p, m in prov.items()) + ".")


def paquete(clave):
    rubros = CASOS[clave]
    filas, specs, comp = _filas(), _specs(), _compat()
    partes = []
    if rubros == ["todo"]:
        partes.append("CATALOGO ENTERO, nombre, rubro, precio en pesos y stock:")
        for r in sorted(filas, key=lambda r: int(r["precio_ars"])):
            partes.append(f"- {r['nombre']} | {r['categoria']} | {r['precio_ars']} | stock {r['stock']}")
    else:
        for rubro in rubros:
            partes.append(f"\nRUBRO {rubro.upper()}, todas las filas:")
            for r in sorted((r for r in filas if r["categoria"] == rubro), key=lambda r: int(r["precio_ars"])):
                datos = {"precio": r["precio_ars"], "stock": r["stock"], "marca": r["marca"], "color": r["color"],
                         "garantia_meses": r["garantia_meses"], "uso": r["uso_recomendado"],
                         "extra": r["caracteristicas_extra"], "origen": r["origen"]}
                datos.update(specs.get((r["marca"], r["modelo"]), {}))
                if clave in CON_COMPATIBILIDAD and (r["marca"], r["modelo"]) in comp:
                    c = comp[(r["marca"], r["modelo"])]
                    datos.update({"requiere": c["requiere"], "no_compatible": c["no_compatible"], "nota": c["nota"]})
                partes.append(f"- {r['nombre']}: " + "; ".join(f"{k} {v}" for k, v in datos.items() if v))
    faq = json.load(open(os.path.join(TIENDA, "faq.json"), encoding="utf-8"))
    partes.append("\nPOLITICAS DE LA TIENDA:")
    partes += [f"- {x['tema']}: {x['respuesta']}" for x in faq if x["tema"] != "costo_envio"]
    partes.append("\nENVIO:\n" + _envio())
    nv = json.load(open(os.path.join(TIENDA, "no_vendidas.json"), encoding="utf-8"))["no_vendidas"]
    partes.append("\nLO QUE LA TIENDA NO VENDE, con la alternativa si hay: "
                  + "; ".join(f"{k} -> {v or 'sin alternativa'}" for k, v in nv.items()))
    rubros_reales = sorted({r["categoria"] for r in filas})
    partes.append("\nRUBROS QUE SI VENDE: " + ", ".join(rubros_reales) + ". Cualquier otra cosa no se vende.")
    return "\n".join(partes)


def _mensaje(clave):
    with open(os.path.join(os.path.dirname(__file__), "recorrido", "procesos.jsonl"), encoding="utf-8") as f:
        for linea in f:
            d = json.loads(linea)
            if d["mensaje"] == f"{clave}|0":
                return d["cliente"]
    raise SystemExit(f"no encuentro {clave}")


def _llamar(sistema, texto):
    from openai import OpenAI
    if os.environ.get("OPENAI_API_KEY"):
        cli = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=300, max_retries=2)
        r = cli.responses.create(model=MODELO, instructions=sistema, input=texto, reasoning={"effort": ESFUERZO})
        return r.output_text, r.usage.input_tokens, r.usage.output_tokens
    if os.environ.get("OPENROUTER_API_KEY"):
        cli = OpenAI(api_key=os.environ["OPENROUTER_API_KEY"], base_url="https://openrouter.ai/api/v1", timeout=300)
        r = cli.chat.completions.create(model="openai/" + MODELO, extra_body={"reasoning": {"effort": ESFUERZO}},
                                        messages=[{"role": "system", "content": sistema},
                                                  {"role": "user", "content": texto}])
        return r.choices[0].message.content, r.usage.prompt_tokens, r.usage.completion_tokens
    raise SystemExit("Falta la clave: OPENAI_API_KEY u OPENROUTER_API_KEY.")


def correr(corrida):
    ruta = os.path.join(GRABADO, f"{corrida}.jsonl")
    if os.path.exists(ruta):
        raise SystemExit(f"{ruta} ya existe: elegi otra etiqueta")
    total = 0.0
    for clave in CASOS:
        sistema = SISTEMA + "\n\n" + paquete(clave)
        t0 = time.time()
        texto, ent, sal = _llamar(sistema, _mensaje(clave))
        costo = ent * 0.10 / 1e6 + sal * 0.50 / 1e6
        total += costo
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(json.dumps({"clave": clave, "modelo": MODELO, "esfuerzo": ESFUERZO, "seg": round(time.time() - t0, 1),
                                "tokens": [ent, sal], "respuesta": texto}, ensure_ascii=False) + "\n")
        print(f"{clave}: {ent} de entrada, {sal} de salida, {round(time.time() - t0, 1)} s")
    print(f"costo de la vuelta: {total:.4f} dolares, grabado en {ruta}")


def leer(corrida):
    with open(os.path.join(GRABADO, f"{corrida}.jsonl"), encoding="utf-8") as f:
        for linea in f:
            d = json.loads(linea)
            print(f"===== {d['clave']}\nCLIENTE: {_mensaje(d['clave'])}\n\nLUNA: {d['respuesta']}\n")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--ver":
        p = paquete(sys.argv[2])
        print(p)
        print(f"\n{len(p)} caracteres, unos {len(p) // 4} tokens")
    elif len(sys.argv) == 3 and sys.argv[1] == "--correr":
        correr(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "--leer":
        leer(sys.argv[2])
    else:
        print(__doc__)

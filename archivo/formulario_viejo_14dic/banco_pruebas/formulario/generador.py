"""EL GENERADOR DE CASOS DESDE LA FUENTE, paso 1 de `arquitectura/ARNES.md`, 6-dic-2026.

El codigo elige un pedido al azar de la tienda: rubros, cantidades, condiciones con valores que existen, destinos, algo
que no se vende, preguntas a la tienda, tope, pago y a veces una contradiccion. El oro es ese pedido: nadie lo escribe a
mano. Despues un modelo lo escribe como un cliente de WhatsApp, desordenado y con jerga, y el codigo controla que no
haya perdido nada de lo que se puede controlar.

    python3 banco_pruebas/formulario/generador.py --armar G1 300          # el pedido y el oro, sin modelo ni gasto
    python3 banco_pruebas/formulario/generador.py --ver G1 5              # como quedo el caso 5
    python3 banco_pruebas/formulario/generador.py --escribir G1           # el modelo escribe cada mensaje, unos 5 centavos
    python3 banco_pruebas/formulario/formulario.py --correr F1 --casos G1 # la lectura sobre esos casos
    python3 banco_pruebas/formulario/vara.py F1 --casos G1

Sin `--escribir`, cada caso tiene un mensaje plano armado por el codigo: sirve para probar el circuito, no para medir.
"""
import json
import os
import random
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "banco_pruebas", "flujo", "herramientas"))

import buscador as B  # noqa: E402
from app.core.envio import _CIUDAD_PROVINCIA  # noqa: E402

CASOS = os.path.join(AQUI, "casos")
NO_VENDE = sorted(json.load(open(os.path.join(REPO, "data", "clientes", B.TIENDA, "no_vendidas.json"),
                                encoding="utf-8"))["no_vendidas"])
LUGARES = sorted({c for c in _CIUDAD_PROVINCIA if len(c) > 4})

# Los temas que el generador pregunta, con como lo diria un cliente y los temas vecinos que tambien valen.
TEMAS = {
    "formas_pago": ("como se puede pagar", ["formas_pago", "cuotas", "descuento_transferencia", "monedas_aceptadas"]),
    "cuotas": ("si hay cuotas sin interes", ["cuotas", "formas_pago", "promociones"]),
    "plazo_envio": ("cuanto tarda en llegar", ["plazo_envio", "envios", "envio_urgente"]),
    "costo_envio": ("cuanto sale el envio", ["costo_envio", "envios"]),
    "garantia": ("que garantia tiene", ["garantia", "garantia_como_usar"]),
    "factura": ("si hacen factura A", ["factura", "datos_fiscales", "precios_iva"]),
    "retiro_local": ("si se puede retirar en persona", ["retiro_local", "ubicacion"]),
    "mayoristas": ("si hay precio por cantidad", ["mayoristas", "promociones", "descuento_transferencia"]),
    "devoluciones": ("si se puede devolver si no le gusta", ["devoluciones", "cambios", "reembolso"]),
    "horarios": ("en que horario atienden", ["horarios", "formas_contacto"]),
}
MEDIOS = ["transferencia", "mercado pago", "visa", "mastercard"]

# Como se pide cada clase de condicion. Solo columnas que el indice muestra con sus valores.
_SI_NO_DICHO = {"bluetooth": "con bluetooth", "retroiluminacion": "con luces", "microfono": "con microfono",
                "cancelacion_ruido": "con cancelacion de ruido", "resistencia_agua": "que aguante el agua",
                "ram_ampliable": "que se le pueda agregar ram", "lector_huella": "con lector de huella",
                "tactil": "con pantalla tactil", "thunderbolt": "con thunderbolt"}
_NUM_DICHO = {"pulgadas": ("de al menos {v} pulgadas", "min"), "hz": ("de {v} hz o mas", "min"),
              "capacidad_gb": ("de {v} gb o mas", "min"), "nucleos": ("de {v} nucleos o mas", "min")}


def _productos(rubro):
    return [B.FUENTE[k] for k in B.CLAVES if k[0] == rubro]


def _condicion(rnd, rubro):
    """Una condicion con un valor que existe en el rubro, o None si el rubro no da para ninguna."""
    ps = _productos(rubro)
    opciones = []
    marcas = sorted({p["marca"] for p in ps if p.get("marca")})
    if len(marcas) > 1:
        opciones.append("marca")
    if any(p.get("conexion") for p in ps) and len({p.get("conexion") for p in ps}) > 1:
        opciones.append("conexion")
    colores = sorted({c for p in ps for c in (p.get("color") or [])})
    if len(colores) > 1:
        opciones.append("color")
    si_no = [c for c in _SI_NO_DICHO if len({str(p.get(c) or "")[:2] for p in ps} - {""}) > 1]
    opciones += ["si_no"] if si_no else []
    nums = [c for c in _NUM_DICHO if len({p.get(c) for p in ps} - {None}) > 1]
    opciones += ["numero"] if nums else []
    opciones.append("precio")
    clase = rnd.choice(opciones)
    if clase == "marca":
        m = rnd.choice(marcas)
        niega = rnd.random() < 0.35
        return {"campos": ["marca"], "valores": [m.lower()], "niega": niega,
                "dicho": f"que no sea {m}" if niega else f"de marca {m}"}
    if clase == "conexion":
        v = rnd.choice(sorted({p["conexion"] for p in ps if p.get("conexion")}))
        inal = "inal" in v
        return {"campos": ["conexion", "bluetooth", "conecta_por"],
                "valores": ["inalambrico", "receptor_usb", "si"] if inal else ["con cable", "jack_35", "no"],
                "dicho": "inalambrico" if inal else "con cable"}
    if clase == "color":
        c = rnd.choice(colores)
        return {"campos": ["color"], "valores": [c.lower()], "dicho": f"color {c.lower()}"}
    if clase == "si_no":
        c = rnd.choice(si_no)
        return {"campos": [c], "valores": ["si"], "dicho": _SI_NO_DICHO[c]}
    if clase == "numero":
        c = rnd.choice(nums)
        vs = sorted({p[c] for p in ps if p.get(c) is not None})
        v = vs[len(vs) // 2]
        v = int(v) if float(v).is_integer() else v
        campos = [c] + (["memoria_video_gb"] if c == "capacidad_gb" and rubro == "placa de video" else [])
        return {"campos": campos, "min": v, "dicho": _NUM_DICHO[c][0].format(v=v)}
    precios = sorted(p["precio"] for p in ps)
    tope = int(round(precios[len(precios) // 2], -3))
    return {"campos": ["precio"], "max": tope, "dicho": f"que no pase de {tope} pesos"}


def armar_uno(rnd, n):
    rubros = rnd.sample(sorted({k[0] for k in B.CLAVES}), rnd.choice([1, 1, 2, 2, 3, 3, 4]))
    lugares = rnd.sample(LUGARES, rnd.choice([0, 0, 1, 1, 2, 3]))
    oro = {"rubros": {}, "preguntar": "no"}
    plan = {"lineas": [], "fuera": [], "temas": [], "tope": None, "pago": [], "contradiccion": None}
    total = 0
    for r in rubros:
        cant = rnd.choice([1, 1, 1, 2, 2, 3])
        total += cant
        g = {"cantidad": cant}
        linea = {"rubro": r, "cantidad": cant, "condiciones": [], "orden": None, "nombrado": None, "destinos": {}}
        tirada = rnd.random()
        if tirada < 0.25:  # un modelo nombrado
            p = rnd.choice(_productos(r))
            linea["nombrado"] = f"{p['marca']} {p['modelo']}"
            g["nombrado"] = [p["modelo"].split()[0].lower()]
        elif tirada < 0.8:
            for _ in range(rnd.choice([1, 1, 2])):
                c = _condicion(rnd, r)
                if c and all(c["campos"] != x["campos"] for x in linea["condiciones"]):
                    linea["condiciones"].append(c)
            g["condiciones"] = [{k: v for k, v in c.items() if k != "dicho"} for c in linea["condiciones"]]
        con_precio = any(c["campos"] == ["precio"] for c in linea["condiciones"])
        if not linea["nombrado"] and not con_precio and rnd.random() < 0.3:  # el mas caro con tope queda ambiguo
            linea["orden"] = rnd.choice(["precio:asc", "precio:desc"])
            g["orden"] = linea["orden"]
        plan["lineas"].append(linea)
        oro["rubros"][r] = g
    # el reparto: cada unidad a un lugar, en el orden en que se nombraron
    if lugares:
        unidades = [(ln["rubro"]) for ln in plan["lineas"] for _ in range(ln["cantidad"])]
        orden_lugares = [rnd.choice(lugares) for _ in unidades]
        for lg in lugares:  # cada lugar elegido recibe al menos una unidad
            if lg not in orden_lugares:
                orden_lugares[rnd.randrange(len(orden_lugares))] = lg
        for r, lg in zip(unidades, orden_lugares):
            ln = next(x for x in plan["lineas"] if x["rubro"] == r)
            ln["destinos"][lg] = ln["destinos"].get(lg, 0) + 1
        for ln in plan["lineas"]:
            oro["rubros"][ln["rubro"]]["destinos"] = dict(ln["destinos"])
        oro["destinos_totales"] = {lg: orden_lugares.count(lg) for lg in lugares}
    if rnd.random() < 0.3:
        f = rnd.choice(NO_VENDE)
        plan["fuera"].append(f)
        oro["fuera"] = [f.split()[0][:7]]
    for t in rnd.sample(sorted(TEMAS), rnd.choice([0, 0, 1, 1, 2])):
        plan["temas"].append(t)
        oro.setdefault("temas", []).append(TEMAS[t][1])
    if rnd.random() < 0.2:
        plan["tope"] = rnd.choice([300000, 500000, 800000, 1200000, 2000000])
        oro["tope"] = plan["tope"]
    if rnd.random() < 0.2:
        a, b = rnd.sample(MEDIOS, 2)
        mitad = rnd.choice([50, 30, 70])
        plan["pago"] = [{"medio": a, "porcentaje": mitad}, {"medio": b, "porcentaje": 100 - mitad}]
        oro["pago"] = [dict(x) for x in plan["pago"]]
    if total > 1 and rnd.random() < 0.12:  # el cliente anuncia una cantidad total que no da
        plan["contradiccion"] = total + rnd.choice([-1, 1])
        oro["preguntar"] = "si"
    return {"clave": f"G{n:03d}", "plan": plan, "oro": oro, "mensaje_plano": plano(plan), "mensaje": None}


def plano(plan):
    """El mensaje armado por el codigo, sin desorden: sirve para probar el circuito."""
    partes = []
    if plan["contradiccion"]:
        partes.append(f"te pido {plan['contradiccion']} cosas")
    for ln in plan["lineas"]:
        t = f"{ln['cantidad']} {ln['rubro']}"
        if ln["nombrado"]:
            t += f" {ln['nombrado']}"
        t += "".join(" " + c["dicho"] for c in ln["condiciones"])
        if ln["orden"]:
            t += " el mas barato" if ln["orden"].endswith("asc") else " el mas caro"
        if ln["destinos"]:
            t += ", " + " y ".join(f"{n} a {lg}" for lg, n in ln["destinos"].items())
        partes.append(t)
    partes += [f"tambien quiero un {f}" for f in plan["fuera"]]
    partes += [TEMAS[t][0] for t in plan["temas"]]
    if plan["tope"]:
        partes.append(f"no quiero gastar mas de {plan['tope']}")
    if plan["pago"]:
        partes.append(" y ".join(f"{p['porcentaje']} por ciento con {p['medio']}" for p in plan["pago"]))
    return ". ".join(partes)


ESCRITOR = """Sos un cliente argentino que escribe por WhatsApp a una tienda de tecnologia. Te paso lo que queres pedir, en
una lista. Escribilo como lo escribiria una persona comun: un solo mensaje, sin listas ni numeros de item, en castellano
rioplatense, con algo de desorden.

Reglas:
- Tiene que estar TODO lo de la lista, sin agregar productos, marcas, lugares, montos ni preguntas que no esten.
- Podes cambiar el orden de las cosas y decirlas con tus palabras: "lucas" por miles, "auris" por auriculares,
  "inalambrico" o "sin cable", errores de tipeo comunes, sin tildes.
- Si hay destinos, decilos a veces por referencia: "los dos primeros a Rosario", "el resto a Neuquen", "uno y uno".
- Los nombres de lugares, marcas y modelos van bien escritos.
- Si la lista dice que anuncias una cantidad total, decila tal cual aunque no coincida con lo que pedis.
Devolve solo el mensaje."""


def _control(caso, msg):
    """Lo que el codigo puede comprobar del mensaje escrito: lugares, marcas, modelos y lo que no se vende."""
    import unicodedata

    def n(t):
        return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    m = n(msg)
    faltan = [lg for ln in caso["plan"]["lineas"] for lg in ln["destinos"] if n(lg) not in m]
    faltan += [ln["nombrado"].split()[1] for ln in caso["plan"]["lineas"]
               if ln["nombrado"] and n(ln["nombrado"].split()[1]) not in m]
    faltan += [c["valores"][0] for ln in caso["plan"]["lineas"] for c in ln["condiciones"]
               if c["campos"] == ["marca"] and n(c["valores"][0]) not in m]
    faltan += [f for f in caso["plan"]["fuera"] if n(f.split()[0][:5]) not in m]
    return faltan


def escribir(nombre):
    """Cada mensaje lo escribe el modelo desde el plano. Si pierde algo que se puede controlar, se pide una vez mas;
    si lo vuelve a perder, el caso queda marcado y no se mide."""
    from openai import OpenAI
    if os.environ.get("OPENAI_API_KEY"):
        cli = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=120, max_retries=2)

        def pedir(t):
            return cli.responses.create(model=os.environ.get("FORMULARIO_MODELO", "gpt-6-luna"), instructions=ESCRITOR,
                                        input=t, reasoning={"effort": "low"}).output_text.strip()
    elif os.environ.get("OPENROUTER_API_KEY"):
        cli = OpenAI(api_key=os.environ["OPENROUTER_API_KEY"], base_url="https://openrouter.ai/api/v1", timeout=120)

        def pedir(t):
            r = cli.chat.completions.create(model="openai/" + os.environ.get("FORMULARIO_MODELO", "gpt-6-luna"),
                                            messages=[{"role": "system", "content": ESCRITOR},
                                                      {"role": "user", "content": t}])
            return r.choices[0].message.content.strip()
    else:
        raise SystemExit("Falta la clave: OPENAI_API_KEY u OPENROUTER_API_KEY.")
    ruta = os.path.join(CASOS, nombre + ".json")
    casos = json.load(open(ruta, encoding="utf-8"))
    for c in casos:
        if c.get("mensaje"):
            continue
        lista = c["mensaje_plano"].replace(". ", "\n- ")
        for intento in range(2):
            msg = pedir("- " + lista)
            faltan = _control(c, msg)
            if not faltan:
                break
        c["mensaje"] = msg
        c["perdio"] = faltan
        print(c["clave"], "ok" if not faltan else f"perdio {faltan}")
        json.dump(casos, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def armar(nombre, cuantos, semilla=7):
    rnd = random.Random(semilla)
    os.makedirs(CASOS, exist_ok=True)
    casos = [armar_uno(rnd, i + 1) for i in range(cuantos)]
    json.dump(casos, open(os.path.join(CASOS, nombre + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{cuantos} casos en casos/{nombre}.json")


def mal_armado(caso):
    """Casos de G1 armados antes del 7-dic con el mas caro y un tope de precio en la misma linea: al escribirlos quedan
    ambiguos, "que el mas caro no pase de X". No se miden; el generador ya no los arma."""
    return any(ln["orden"] and any(c["campos"] == ["precio"] for c in ln["condiciones"]) for ln in caso["plan"]["lineas"])


def cargar(nombre):
    """Los casos que se pueden medir: con mensaje escrito por el modelo y sin perdidas; si no hay, los planos."""
    casos = [c for c in json.load(open(os.path.join(CASOS, nombre + ".json"), encoding="utf-8")) if not mal_armado(c)]
    escritos = [c for c in casos if c.get("mensaje") and not c.get("perdio")]
    if escritos:
        return {c["clave"]: (c["mensaje"], c["oro"]) for c in escritos}
    return {c["clave"]: (c["mensaje_plano"], c["oro"]) for c in casos}


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--armar"]:
        armar(a[1], int(a[2]))
    elif a[:1] == ["--ver"]:
        c = json.load(open(os.path.join(CASOS, a[1] + ".json"), encoding="utf-8"))[int(a[2]) - 1]
        print(json.dumps(c, ensure_ascii=False, indent=1))
    elif a[:1] == ["--escribir"]:
        escribir(a[1])
    else:
        print(__doc__)

"""EL IDIOMA DE LUNA, FICHA 135 seccion 7, 15-dic-2026, pedido de Martin: la misma informacion pasada a Luna de
distintas formas, dentro del flujo del mensaje, sobre diez preguntas complejas. Sin oro ni vara: se lee a mano.

Cada pregunta entra por la puerta de WhatsApp, `app.main._process_and_reply_whatsapp`, con la ficha de
`app/core/formulario/`. Lo unico que cambia es como le llega a Luna lo que arma `ficha.entrada`: el codigo del bot no
se toca y recibe la lectura de Luna igual que siempre.
- Los turnos anteriores a la pregunta, en Z01 y C55, usan la lectura que dio Luna en la corrida del 14-dic,
  `diagnostico_14dic/luna_real.jsonl`, para llegar al mismo pedido sin gasto.
- La redaccion no llama a Luna: el cliente lee los bloques del codigo juntos. Se mide la lectura.

    MARTIN_AUTORIZO_LA_PAGA=15-dic-2026 python3 formas.py ETIQUETA base,json,tabla,orden,ejemplos [K20:0,...]
Graba formas_<etiqueta>.jsonl. Tope en dolares: DOLARES, por defecto 0.15.
"""
import asyncio, json, os, re, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, REPO); sys.path.insert(0, REPO + "/banco_pruebas")
os.chdir(REPO)
import flujo_entero as FE  # noqa: E402

os.environ["FORMULARIO_USUARIOS"] = "*"
import app.main as M  # noqa: E402
import app.core.notificador as N  # noqa: E402
from app.storage import firestore_client as fc  # noqa: E402
from app.core.formulario import ficha as FI  # noqa: E402
from app.core.formulario.ficha_base import RUBROS, TEMAS, valores  # noqa: E402
from banco_pruebas import sim_firestore as _SIM  # noqa: E402
import costo  # noqa: E402

fc.get_config = lambda key, default=None, tienda_id=None: _SIM._CONFIG.get(key, default)

PREGUNTAS = [("K20", 0), ("K06", 0), ("K07", 0), ("K04", 0), ("C31", 0), ("K11", 0), ("K12", 0), ("J08", 0),
             ("Z01", 3), ("C55", 1)]

# ── las partes de la entrada de hoy ───────────────────────────────────────────


def _parte(entrada, tag):
    m = re.search(rf"<{tag}>\n(.*?)\n?</{tag}>", entrada, re.S)
    return m.group(1).strip() if m else ""


def _partes(entrada):
    return {t: _parte(entrada, t) for t in ("tienda", "charla", "pedido_anotado", "mostrado", "mensaje_nuevo_del_cliente")}


def _charla_lista(texto):
    """La charla en turnos: cada turno arranca con 'Cliente:' o 'Tienda:' al principio de una linea."""
    if texto in ("", "es el primer mensaje"):
        return []
    out = []
    for linea in texto.split("\n"):
        m = re.match(r"^(Cliente|Tienda): (.*)$", linea)
        if m:
            out.append({"quien": m.group(1), "texto": m.group(2)})
        elif out:
            out[-1]["texto"] += "\n" + linea
    return out


def _filas(texto, letra):
    return [(int(n), t) for n, t in re.findall(rf"^{letra}(\d+): (.+)$", texto, re.M)]


def _extras(texto):
    return [x for x in texto.split("\n") if x.strip() and not re.match(r"^R\d+: ", x) and x.strip() != "nada todavia"]


def _tienda_dict():
    out = {"rubros": RUBROS, "columnas_por_rubro": {}, "temas_de_la_faq": TEMAS}
    for r in RUBROS:
        v = valores(r)
        out["columnas_por_rubro"][r] = {**{c: vs for c, vs in v["cerradas"].items()},
                                        "texto_libre": v["libres"], "si_o_no": v["si_no"], "numeros": v["numeros"],
                                        "origen": "el nombre de un pais, como China"}
    return out


# ── las formas ─────────────────────────────────────────────────────────────────


def f_base(entrada, sistema):
    return entrada, sistema


def f_json(entrada, sistema):
    p = _partes(entrada)
    d = {"tienda": _tienda_dict(),
         "charla": _charla_lista(p["charla"]),
         "pedido_anotado": [{"renglon": n, "texto": t} for n, t in _filas(p["pedido_anotado"], "R")],
         "pedido_otros_datos": _extras(p["pedido_anotado"]),
         "mostrado": [{"numero": n, "producto": t} for n, t in _filas(p["mostrado"], "M")],
         "mensaje_nuevo_del_cliente": p["mensaje_nuevo_del_cliente"]}
    aviso = ("\n\nLa entrada llega como un JSON con las claves tienda, charla, pedido_anotado, mostrado y "
             "mensaje_nuevo_del_cliente. El renglon N del pedido es el R N; el numero N de mostrado es el M N.")
    return json.dumps(d, ensure_ascii=False, separators=(",", ":")), sistema + aviso


def f_tabla(entrada, sistema):
    p = _partes(entrada)
    t = [f"rubros: {', '.join(RUBROS)}", ""]
    for r in RUBROS:
        v = valores(r)
        t += [f"### {r}", "| columna | valores |", "|---|---|"]
        t += [f"| {c} | {' / '.join(vs)} |" for c, vs in v["cerradas"].items()]
        if v["libres"]:
            t.append(f"| texto libre, vale si contiene la palabra | {', '.join(v['libres'])} |")
        t.append(f"| si o no | {', '.join(v['si_no']) or 'ninguna'} |")
        t.append(f"| numeros | {', '.join(v['numeros'])} |")
        t.append("| origen | el nombre de un pais, como China |")
        t.append("")
    t.append("temas de la FAQ: " + ", ".join(TEMAS))
    ch = _charla_lista(p["charla"])
    charla = "\n".join(["| turno | quien | texto |", "|---|---|---|"] +
                       [f"| {i + 1} | {x['quien']} | {x['texto'].replace(chr(10), ' / ')} |" for i, x in enumerate(ch)]) \
        if ch else "es el primer mensaje"
    ren = _filas(p["pedido_anotado"], "R")
    ped = "\n".join(["| R | renglon |", "|---|---|"] + [f"| R{n} | {x.replace(' | ', ' ')} |" for n, x in ren]) if ren else "nada todavia"
    ped += ("\n" + "\n".join(_extras(p["pedido_anotado"]))) if _extras(p["pedido_anotado"]) else ""
    mos = _filas(p["mostrado"], "M")
    mo = "\n".join(["| M | producto y precio |", "|---|---|"] + [f"| M{n} | {x.replace(' | ', ' ')} |" for n, x in mos]) if mos else "nada todavia"
    return (f"<tienda>\n{chr(10).join(t)}\n</tienda>\n<charla>\n{charla}\n</charla>\n"
            f"<pedido_anotado>\n{ped}\n</pedido_anotado>\n<mostrado>\n{mo}\n</mostrado>\n"
            f"<mensaje_nuevo_del_cliente>\n{p['mensaje_nuevo_del_cliente']}\n</mensaje_nuevo_del_cliente>"), sistema


def f_orden(entrada, sistema):
    """El mensaje nuevo primero, despues el pedido, lo mostrado y la charla, la tienda al final, y el mensaje repetido."""
    p = _partes(entrada)
    msj = p["mensaje_nuevo_del_cliente"]
    return (f"<mensaje_nuevo_del_cliente>\n{msj}\n</mensaje_nuevo_del_cliente>\n"
            f"<pedido_anotado>\n{p['pedido_anotado'] or 'nada todavia'}\n</pedido_anotado>\n"
            f"<mostrado>\n{p['mostrado'] or 'nada todavia'}\n</mostrado>\n"
            f"<charla>\n{p['charla'] or 'es el primer mensaje'}\n</charla>\n"
            f"<tienda>\n{p['tienda']}\n</tienda>\n"
            f"<de_nuevo_el_mensaje_a_leer>\n{msj}\n</de_nuevo_el_mensaje_a_leer>"), sistema


EJEMPLOS = """

EJEMPLOS de lectura, abreviados: solo los campos que importan. No son de este cliente.

1. "quiero 3 parlantes, dos a Salta y uno a Jujuy, y una webcam tambien a Jujuy"
   L1 comprar parlante, reparto [{destino Salta, cantidad 2}, {destino Jujuy, cantidad 1}]
   L2 comprar webcam, reparto [{destino Jujuy, cantidad 1}]
   Son cuatro articulos: las cantidades de los repartos suman 4, y cada destino dicho esta en algun reparto.

2. Despues de mostrarle dos webcams, M1 y M2: "me gusta la primera, que resolucion tiene?"
   L1 consultar webcam, mostrados [1], datos de resolucion. No es comprar: opinar o preguntar no suma al pedido.

3. Con R1 y R2 en el pedido: "si pago la mitad con transferencia y la mitad con tarjeta, cuanto me queda?"
   pago [{medio transferencia, porcentaje 50}, {medio tarjeta, porcentaje 50}]
   L1 tienda, temas de descuento y formas de pago, datos total_del_pedido. El pago se anota aunque lo diga como
   pregunta.

4. "tenes consolas?" cuando consola no esta en los rubros: L1 listar, rubro "no lo vende la tienda".

5. "un teclado para la oficina" cuando la columna uso del rubro solo trae Gaming: sin filtro de uso; va en datos
   "otro" con dato_dicho "para la oficina". Nunca el valor mas parecido.

6. "sumame un monitor y una webcam, y si pasa de 200 mil saca la webcam":
   L1 comprar monitor; L2 comprar webcam con condicion si_total_no_supera 200000."""


def f_ejemplos(entrada, sistema):
    return entrada, sistema + EJEMPLOS


def f_orden_ejemplos(entrada, sistema):
    """Las dos que mejor dieron en f1, juntas: el orden arreglo el reparto, los ejemplos el tipo de pedido."""
    ent, sis = f_orden(entrada, sistema)
    return ent, sis + EJEMPLOS


FORMAS = {"base": f_base, "json": f_json, "tabla": f_tabla, "orden": f_orden, "ejemplos": f_ejemplos,
          "orden_ejemplos": f_orden_ejemplos}

# Turnos que andaban bien con Luna el 14-dic, para ver que una forma nueva no los rompa
ANDABAN = [("C50", 2), ("C53", 1), ("K10", 6), ("K16", 2), ("Z02", 0)]

# ── el flujo ───────────────────────────────────────────────────────────────────

GRABADAS = {}
for _l in open(os.path.join(REPO, "banco_pruebas/diagnostico_14dic/luna_real.jsonl"), encoding="utf-8"):
    _f = json.loads(_l)
    _fi = [x for x in _f.get("llamadas") or [] if x["modo"] == "ficha"]
    if _fi:
        GRABADAS[(_f["id"], _f["turno"])] = _fi[0]["salida"]

AHORA, REG = {}, {}
_real = FI._llamar


def llamar(entrada, sistema=None, esquema=None, nombre="ficha"):
    if nombre != "ficha":  # la redaccion: los bloques del codigo juntos, sin Luna
        ids = re.findall(r"^B(\d+):", entrada.split("<bloques>", 1)[-1], re.M)
        return {"texto": "\n\n".join("{{B%s}}" % i for i in ids)}
    if not AHORA["objetivo"]:
        return json.loads(json.dumps(GRABADAS[(AHORA["id"], AHORA["turno"])]))
    ent, sis = FORMAS[AHORA["forma"]](entrada, sistema or FI.SISTEMA)
    REG["entrada"] = ent
    REG["sistema_extra"] = sis[len(FI.SISTEMA):]
    t0 = time.time()
    try:
        out = _real(ent, sis, esquema, nombre)
    except Exception as e:  # una forma que Luna no acepta queda anotada y el turno sigue con nada
        REG["error"] = f"{type(e).__name__}: {e}"[:300]
        raise
    REG["salida"] = out
    REG["seg"] = round(time.time() - t0, 1)
    return out


FI._llamar = llamar


async def _sin_aviso(*a, **k):
    return True


N.notificar_lead = _sin_aviso
charlas = {}
fc.get_conversation = lambda user_id, tienda_id=None: json.loads(json.dumps(charlas.get(user_id, {})))


def _guardar(user_id, history, summary="", tienda_id=None, **campos):
    d = charlas.setdefault(user_id, {})
    d.update({"history": history, "summary": summary, **{k: v for k, v in campos.items() if v is not None}})


fc.save_conversation = _guardar
fc.reset_conversation = lambda user_id, tienda_id=None: charlas.pop(user_id, None)
_SIM.install()
_turno_real = FI.turno


def _turno_grabado(raw_message, estado):
    res = _turno_real(raw_message, estado)
    if AHORA["objetivo"]:
        REG["pedido"] = res["ficha"].get("lineas")
        REG["pago"] = res["ficha"].get("pago")
    return res


FI.turno = _turno_grabado


def gastado():
    return sum(costo.dolares(x["entrada"], x["salida"], x["modelo"]) for x in FI.LLAMADAS)


async def pregunta(c, hasta, forma, etq):
    user = f"idioma_{etq}_{forma}_{c['id']}"
    charlas.pop(user, None)
    con = FE.Conector()
    M.get_whatsapp_connector_for_tienda = lambda *a, **k: con
    for i, t in enumerate(c["turnos"][:hasta + 1]):
        REG.clear(); con.mandado.clear()
        AHORA.update(id=c["id"], turno=i, forma=forma, objetivo=(i == hasta))
        await M._process_and_reply_whatsapp("verifika_prod", user, t["texto"], "token_falso", "id_falso")
    return {"id": c["id"], "turno": hasta, "forma": forma, "cliente": c["turnos"][hasta]["texto"],
            "leyo": "\n".join(con.mandado), **REG}


def main():
    etq, formas = sys.argv[1], sys.argv[2].split(",")
    if len(sys.argv) < 4:
        preg = PREGUNTAS
    elif sys.argv[3] in ("andaban", "todas"):
        preg = ANDABAN if sys.argv[3] == "andaban" else PREGUNTAS + ANDABAN
    else:
        preg = [(x.split(":")[0], int(x.split(":")[1])) for x in sys.argv[3].split(",")]
    tope = float(os.environ.get("DOLARES") or 0.15)
    vara = {c["id"]: c for c in json.load(open(REPO + "/banco_pruebas/diagnostico_14dic/vara_luna.json",
                                                encoding="utf-8"))["charlas"]}
    with open(os.path.join(AQUI, f"formas_{etq}.jsonl"), "a", encoding="utf-8") as fh:
        for forma in formas:
            for cid, hasta in preg:
                if gastado() >= tope:
                    print("TOPE", flush=True)
                    return
                fila = asyncio.run(pregunta(vara[cid], hasta, forma, etq))
                fh.write(json.dumps(fila, ensure_ascii=False) + "\n"); fh.flush()
                print(f"{forma} {cid} t{hasta + 1} {fila.get('seg')}s gasto {gastado():.4f}", flush=True)
    print(f"FIN gasto {gastado():.4f} dolares, llamadas {len(FI.LLAMADAS)}")


if __name__ == "__main__":
    main()

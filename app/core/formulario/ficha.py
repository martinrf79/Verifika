"""LA FICHA COMPLETA, rehecha el 13-dic-2026 con el contrato de la FICHA 123, pedido de Martin.

El diagnostico del 13-dic, FICHA 133 seccion 4 bis, mostro que la ficha anterior sostenia el pedido y los destinos y
fallaba en el contrato: solo conocia renglones de pedido, Luna elegia productos sin ver sus datos, las guardas
adivinaban los cambios por palabras y el control de la redaccion era todo o nada. Esta ficha cubre todas las clases a la
vez:

1. LA LECTURA, una llamada a Luna. Recibe la charla, el pedido anotado numerado R1, R2, lo que ya se le mostro al cliente
   numerado M1, M2, y lo que la tienda tiene, sin catalogo. Devuelve una linea por cada cosa que pide el cliente: su
   frase literal, la frase reescrita sin referencias, el tipo, el rubro, los filtros exactos, el orden y de que otra
   linea depende. Los tipos: comprar, consultar un dato, listar, comparar, compatibilidad y pregunta de la tienda. Los
   cambios al pedido van aparte, como operaciones con la frase literal del cliente.
2. EL CODIGO resuelve las lineas en orden de dependencia. El producto lo elige `buscador`, nunca Luna. Solo comprar
   suma al pedido; el pedido vive en el estado y cambia solo por operaciones, asi que nada se borra en silencio. Una
   operacion cuya frase no esta en el mensaje no se aplica y se pregunta. La FAQ entra por temas.
3. LOS BLOQUES: uno por linea, escrito entero por el codigo, mas el pedido y las cuentas cuando hace falta.
4. LA REDACCION, segunda llamada a Luna: une los bloques con sus marcas, {{B1}}, sin llenar ningun dato. El control,
   `redaccion.control`, mira solo el texto fuera de los bloques. Si no pasa, vuelve con el motivo hasta dos veces;
   despues salen los bloques juntos.

Lo que mantiene de la ficha anterior: el pedido a varios destinos, con el envio y el reparto del pago por el codigo, y la
memoria del pedido entre turnos, ahora en el estado y no rehecha por Luna cada turno.
"""
import json
import os
import re
import time

from app.core.formulario.ficha_base import *  # noqa: F401,F403 — lo comun de la ficha
from app.core.formulario.ficha_base import _k, _nombre, _pesos, _precio, n  # noqa: F401
from app.core.formulario.ficha_lineas import Turno, bloque_cuentas, bloque_pedido  # noqa: F401

TURNOS = int(os.environ.get("FICHA_TURNOS", "20"))
MODELO = os.environ.get("FICHA_MODELO") or "gpt-6-luna"
ESFUERZO = os.environ.get("FICHA_ESFUERZO", "low")
VUELTAS = 2  # reintentos de la redaccion con el motivo, despues salen los bloques juntos
LLAMADAS = []


# ---------------------------------------------------------------- lo que devuelve Luna en la lectura

def _nul(t):
    return {"anyOf": [t, {"type": "null"}]}


_FILTRO = {"type": "object", "additionalProperties": False, "properties": {
    "campo": {"type": "string", "enum": CAMPOS},
    "valor": _nul({"type": "string"}),
    "min": _nul({"type": "number"}),
    "max": _nul({"type": "number"}),
    "niega": {"type": "boolean", "description": "true si el cliente lo excluye: que no sea Genius"},
    "preferente": {"type": "boolean", "description": "true si es una preferencia y no una exigencia: preferentemente, "
                                                     "lo menos posible, si hay"}},
    "required": ["campo", "valor", "min", "max", "niega", "preferente"]}

_LINEA = {"type": "object", "additionalProperties": False, "properties": {
    "id": {"type": "string", "description": "L1, L2, en orden"},
    "frase": {"type": "string", "description": "el pedazo literal del mensaje del cliente, copiado tal cual"},
    "reescrita": {"type": "string", "description": "lo que pide, sin referencias a la charla: ese, el otro, el "
                                                   "primero, de esos, quedan reemplazados por lo que nombran"},
    "tipo": {"type": "string", "enum": TIPOS},
    "rubro": {"type": "string", "enum": RUBROS + [TODA, NINGUNO, FUERA]},
    "nombrados": {"type": "array", "items": {"type": "string"},
                  "description": "los modelos que el cliente nombra con marca o codigo, como los escribio: G305, K120"},
    "mostrados": {"type": "array", "items": {"type": "integer"},
                  "description": "los numeros M de lo ya mostrado a los que se refiere: ese, el primero, de esos"},
    "depende_de": _nul({"type": "string"}),
    "filtros": {"type": "array", "items": _FILTRO},
    "orden": _nul({"type": "object", "additionalProperties": False, "properties": {
        "campo": {"type": "string", "enum": B.NUMEROS}, "sentido": {"type": "string", "enum": ["asc", "desc"]}},
        "required": ["campo", "sentido"]}),
    "cuantos": _nul({"type": "integer"}),
    "datos": {"type": "array", "items": {"type": "string", "enum": DATOS}},
    "dato_dicho": _nul({"type": "string"}),
    "temas": {"type": "array", "items": {"type": "string", "enum": TEMAS}},
    "equipo_del_cliente": _nul({"type": "string"}),
    "reparto": {"type": "array", "items": {"type": "object", "additionalProperties": False, "properties": {
        "cantidad": {"type": "integer"}, "destino": _nul({"type": "string"})}, "required": ["cantidad", "destino"]}},
    "condicion": _nul({"type": "object", "additionalProperties": False, "properties": {
        "tipo": {"type": "string", "enum": CONDICIONES}, "linea": _nul({"type": "string"}),
        "monto": _nul({"type": "number"})}, "required": ["tipo", "linea", "monto"]}),
    "aclarar": _nul({"type": "string"})},
    "required": ["id", "frase", "reescrita", "tipo", "rubro", "nombrados", "mostrados", "depende_de", "filtros",
                 "orden", "cuantos", "datos", "dato_dicho", "temas", "equipo_del_cliente", "reparto", "condicion",
                 "aclarar"]}

_OP = {"type": "object", "additionalProperties": False, "properties": {
    "op": {"type": "string", "enum": OPS},
    "renglon": _nul({"type": "integer"}),
    "cantidad": _nul({"type": "integer"}),
    "destino": _nul({"type": "string"}),
    "linea": _nul({"type": "string"}),
    "frase": {"type": "string", "description": "el pedazo literal del mensaje del cliente que pide el cambio"}},
    "required": ["op", "renglon", "cantidad", "destino", "linea", "frase"]}

ESQUEMA = {"type": "object", "additionalProperties": False, "properties": {
    "lineas": {"type": "array", "items": _LINEA},
    "operaciones": {"type": "array", "items": _OP},
    "pago": {"type": "array", "items": {"type": "object", "additionalProperties": False, "properties": {
        "medio": _nul({"type": "string"}), "porcentaje": {"type": "number"}}, "required": ["medio", "porcentaje"]}},
    "nombre_cliente": _nul({"type": "string"}),
    "tope": _nul({"type": "number"}),
    "quiere_cerrar": {"type": "boolean"},
    "total_anunciado": _nul({"type": "integer"})},
    "required": ["lineas", "operaciones", "pago", "nombre_cliente", "tope", "quiere_cerrar", "total_anunciado"]}

SISTEMA = """Sos quien lee los mensajes de los clientes de una tienda de tecnologia de Argentina que atiende por
WhatsApp. No contestas al cliente: pasas su mensaje a un formulario cerrado. El codigo de la tienda busca, elige los
productos, hace las cuentas y escribe los datos. Vos nunca elegis un producto ni escribis un dato.

Recibis lo que la tienda tiene, la charla, el pedido anotado con sus renglones R1, R2, lo que ya se le mostro al
cliente con sus numeros M1, M2, y el mensaje nuevo.

LINEAS: una por cada cosa que pide o pregunta el cliente en el MENSAJE NUEVO. Lo de mensajes anteriores ya se contesto:
no lo repitas, salvo que el mensaje nuevo lo vuelva a pedir.
- frase: el pedazo literal del mensaje nuevo. reescrita: lo mismo sin referencias; "ese", "el otro", "el primero", "de
  esos", "el del principio" quedan reemplazados por lo que nombran en la charla.
- tipo:
  comprar: lo quiere llevar o pide presupuesto con cantidades o destinos. Es lo unico que suma al pedido.
  consultar: pregunta un dato de un producto: precio, stock, color, una caracteristica, o si cumple algo.
  listar: que hay de un rubro, con o sin filtros: que parlantes tenes, los tres mas baratos, el mas caro de la tienda.
  comparar: dos o mas productos, cual es mejor en algo o la diferencia.
  compatibilidad: que producto de un rubro va con otro producto, o con el equipo del cliente.
  tienda: la FAQ de la tienda, envios, pagos, factura, garantia, descuentos; y lo que no es de la tienda.
- rubro: el de la lista. "toda la tienda" si pide sobre todos los rubros. "ninguno" para tienda. "no lo vende la
  tienda" si pide algo que no esta en la lista de rubros.
- nombrados: los modelos que nombra el cliente, como los escribio. mostrados: los numeros M a los que se refiere para
  consultarlos, compararlos o llevarlos. "Otras opciones", "algo distinto" o "mas" es listar sin mostrados: el codigo
  pone primero lo que todavia no vio.
  depende_de: la linea cuyo resultado necesita esta: "el cargador para la notebook mas barata" depende de la linea de la
  notebook; "de esos, el mas barato" sobre una lista del mismo mensaje.
- filtros: SOLO con las columnas del rubro en <tienda>, y el valor copiado exacto de su lista. Si el cliente lo dice
  con otras palabras, elegi el valor de la lista que dice lo mismo: "sin cables" es conexion inalambrico, "mecanicos"
  es switch_teclado mecanico. Si ningun valor de la lista lo dice, NO pongas filtro: va en datos "otro" con sus palabras
  en dato_dicho, y el codigo dira que no tiene el dato. Nunca inventes un valor.
  Si y no: valor "si" o "no". Numeros: min y max, en las unidades de la columna; "menos de 200 mil" es precio max
  200000; "30 lucas" es 30000. origen: el nombre del pais.
  niega: true solo si el cliente dice que NO quiere ese valor; nunca lo deduzcas de lo que pide.
  Un tamano o una medida dicha sin numero, como grandecito, liviano o potente, es orden por la columna numerica que la
  mide, desc o asc. Lo que ya se hablo en la charla y el mensaje nuevo sigue, como "y alguno mecanico?" despues de
  hablar de teclados, es listar del mismo rubro con ese filtro.
  preferente: true si es preferencia y no exigencia, como "preferentemente Logitech" o "lo menos chino posible", que es
  origen China con niega y preferente.
  Lo que el cliente da por cierto de un producto, "el K120, que es inalambrico", va como filtro: el codigo lo verifica.
  Un sistema del cliente que esta en plataformas, como su Mac o su PS5, va como filtro de plataformas.
- orden y cuantos: "el mas barato" es precio asc y cuantos 1; "los tres mas caros", precio desc y cuantos 3; "el mas
  liviano", peso asc.
- datos: lo que pregunta de un producto. "otro" si no esta en la lista, con sus palabras en dato_dicho: el codigo dira
  que no tiene el dato. total_del_pedido si pide el total, cuanto es todo o como queda.
- temas: para tienda, los temas de la FAQ que contestan la pregunta. Si pregunta el costo de envio a un lugar, tema
  costo_envio y el lugar en reparto, con cantidad 0. Si no es de la tienda, como la capital de un pais, temas vacio.
- equipo_del_cliente: un equipo suyo que no es de la tienda ni de la lista de plataformas: su notebook, su placa, su PC.
- reparto: para comprar, cuantas unidades van a cada destino, como lo dijo. Si dos unidades del mismo rubro van a lugares
  distintos, dos entradas. Lo que va a "los otros", "el resto" o "lo demas" va a ese destino. Sin destino dicho, una
  entrada con destino null. Cada linea de comprar es UN rubro: "dos auriculares y dos mouse" son dos lineas.
- condicion: si la compra depende de algo. si_no_hay: solo si la linea indicada no encontro producto, "si no hay G502
  en negro, pasame el G305". si_cumple y si_no_cumple: segun la linea de consultar indicada, "si anda con Mac me lo
  llevo". si_total_no_supera con monto: "si pasa de 300 mil saca el MX".
- aclarar: solo si sin preguntar no se puede saber que quiere; la pregunta, en voseo, sin numeros ni marcas.

OPERACIONES: los cambios a lo que ya esta en el pedido anotado, con el numero de renglon R y la frase literal del mensaje
nuevo que lo pide.
- quitar: saca el renglon; con cantidad, saca solo esas unidades.
- cantidad: la cantidad nueva del renglon.
- destino: el destino nuevo; con cantidad, solo esas unidades van al destino nuevo.
- cambiar: el renglon pasa al producto de una linea de comprar del mismo mensaje, que va en linea; esa linea no suma
  aparte. "El teclado era una memoria", "mejor el otro", "pasame a los mas baratos".
- confirmar: el cliente acepta lo propuesto; sin renglon, todo.
Lo que ya esta anotado no se vuelve a anotar como comprar. Nada se saca sin que el cliente lo pida.

pago: los porcentajes y medios que dijo; medio null si dijo el porcentaje sin el medio. nombre_cliente: si lo dijo.
tope: lo maximo que quiere gastar en total. quiere_cerrar: si pide confirmar, ordenar o comprar ya. total_anunciado: solo
si escribio cuantos articulos son en total."""


def _llamar(entrada, sistema=None, esquema=None, nombre="ficha"):
    from openai import OpenAI
    cli = OpenAI(api_key=(os.environ.get("OPENAI_API_KEY") or "").split()[0], timeout=120, max_retries=1)
    t0 = time.time()
    r = cli.responses.create(model=MODELO, instructions=sistema or SISTEMA, input=entrada,
                             reasoning={"effort": ESFUERZO},
                             text={"format": {"type": "json_schema", "name": nombre, "schema": esquema or ESQUEMA,
                                              "strict": True}})
    del LLAMADAS[:-100]
    LLAMADAS.append({"modelo": MODELO, "entrada": r.usage.input_tokens, "salida": r.usage.output_tokens,
                     "seg": round(time.time() - t0, 1), "modo": nombre})
    return json.loads(r.output_text)


def _renglon_texto(i, r):
    d = r.get("destino") or "sin destino"
    c = f", {r['color']}" if r.get("color") else ""
    p = r.get("producto") or f"{r['que']}, falta elegir"
    return f"R{i}: {r['cantidad']} x {p}{c}, destino {d}, {'elegido' if r.get('elegido_por') == 'cliente' else 'propuesto'}"


def entrada(charla, ficha_anterior, mensaje):
    turnos = "\n".join(f"{quien}: {texto}" for quien, texto in charla[-TURNOS * 2:])
    ren = ficha_anterior.get("lineas") or []
    ped = "\n".join(_renglon_texto(i + 1, r) for i, r in enumerate(ren)) or "nada todavia"
    mos = "\n".join(f"M{m['n']}: {m['id']}, {_pesos(_precio(m['id']))}" for m in ficha_anterior.get("mostrado") or []
                    if _k(m["id"]) in B.F.VISTA) or "nada todavia"
    extra = []
    if ficha_anterior.get("pago"):
        extra.append("pago dicho: " + json.dumps(ficha_anterior["pago"], ensure_ascii=False))
    if ficha_anterior.get("nombre_cliente"):
        extra.append("nombre del cliente: " + ficha_anterior["nombre_cliente"])
    return (f"<tienda>\n{vocabulario_texto()}\n</tienda>\n"
            f"<charla>\n{turnos or 'es el primer mensaje'}\n</charla>\n"
            f"<pedido_anotado>\n{ped}\n{chr(10).join(extra)}\n</pedido_anotado>\n"
            f"<mostrado>\n{mos}\n</mostrado>\n"
            f"<mensaje_nuevo_del_cliente>\n{mensaje}\n</mensaje_nuevo_del_cliente>")


_NUMEROS = "cero un dos tres cuatro cinco seis siete ocho nueve diez".split()


def _total_dicho(total, charla_cliente):
    """El total cuenta solo si el cliente lo escribio, como 6 articulos o los seis productos."""
    num = f"{total}|{_NUMEROS[total]}" if total and total < 11 else str(total)
    return bool(total) and bool(re.search(rf"\b({num}) (articulos|productos|cosas|items|unidades)\b", n(charla_cliente)))


def descuadre(lectura, pedido, mensaje):
    """El total de articulos que escribio el cliente contra las unidades del pedido despues del turno."""
    total = lectura.get("total_anunciado")
    suma = sum(int(r.get("cantidad") or 0) for r in pedido)
    if _total_dicho(total, mensaje) and suma != total:
        return f"Me dijiste {total} artículos y anoté {suma}. ¿Me decís cuál falta o sobra?"
    return None


def pago_incompleto(pago):
    """La pregunta que falta para cerrar con el pago repartido, o None. Una parte sin medio, o partes que no suman el
    total, no se cierran: FICHA 134 defecto 5. Sin reparto dicho, el medio se elige en el link y se cierra."""
    partes = [p for p in pago or [] if p.get("porcentaje")]
    sin, suma = [p for p in partes if not p.get("medio")], sum(float(p["porcentaje"]) for p in partes)
    if sin:
        return "Para cerrar, ¿con qué medio pagás " + " y ".join(f"el {p['porcentaje']:g}%" for p in sin) + "?"
    if partes and abs(suma - 100) > 0.01:
        return f"Para cerrar, el pago que me dijiste suma {suma:g}%: ¿cómo repartís el total?"


# ---------------------------------------------------------------- la redaccion: Luna une los bloques

SISTEMA_R = """Sos el vendedor de una tienda de tecnologia de Argentina y le contestas a un cliente por WhatsApp.
El codigo de la tienda ya busco todo y escribio los datos en bloques. Vos escribis la respuesta que lee el cliente,
uniendo los bloques.

Recibis el mensaje del cliente tal cual, lo ultimo de la charla y los bloques con su marca, B1, B2.

Como escribis:
- Todos los bloques van, cada uno una sola vez, con su marca, {{B1}}, sola en su parrafo. La marca sola se reemplaza
  por el bloque entero: junto a la marca no escribas nada del bloque, no lo copies, no lo resumas y no repitas con tus
  palabras lo que dice.
- Tu texto solo une y ordena: si hace falta, una frase corta al principio, no siempre la misma, y alguna union entre
  bloques. Corto, en voseo rioplatense: vos, tenes, queres, decime.
- En tu texto no va ningun numero, ni con cifras ni con letras, ningun signo de pesos, ninguna marca ni modelo, y
  ninguna afirmacion sobre precio, stock, envio, garantia, compatibilidad o el pedido: eso lo dicen los bloques.
- Tu texto no describe los productos ni la lista: ni livianos, ni economicos, ni buenos, ni que cumplen lo que pidio el
  cliente. Si queres presentarlos, una frase neutra, como "te paso lo que encontre".
- Si queda algo que preguntar, una sola pregunta al final.
- Sin listas con guiones propias, sin asteriscos ni negritas.

Devolve el texto en el campo texto."""

ESQUEMA_R = {"type": "object", "additionalProperties": False,
             "properties": {"texto": {"type": "string"}}, "required": ["texto"]}


def entrada_redaccion(mensaje, charla, bloques):
    ch = "\n".join(f"{q}: {t[:600]}" for q, t in charla[-6:]) or "es el primer mensaje"
    fi = "\n".join(f"B{i + 1}: {b['texto']}" for i, b in enumerate(bloques))
    return (f"<mensaje_del_cliente>\n{mensaje}\n</mensaje_del_cliente>\n<charla_reciente>\n{ch}\n</charla_reciente>\n"
            f"<bloques>\n{fi}\n</bloques>")


def armado(bloques):
    return "\n\n".join(b["texto"] for b in bloques)


def redactar(mensaje, charla, bloques, llamar):
    """El texto de Luna con los bloques puestos, o los bloques juntos si no pasa el control. Devuelve texto y detalle."""
    from app.core.formulario import redaccion as RD
    if not bloques:
        return "¿En qué te puedo ayudar?", {"redaccion": "sin bloques"}
    base = entrada_redaccion(mensaje, charla, bloques)
    ent, intentos = base, []
    for _ in range(VUELTAS + 1):
        try:
            crudo = llamar(ent, SISTEMA_R, ESQUEMA_R, "redaccion")["texto"]
        except Exception as e:  # noqa: BLE001
            intentos.append({"error": f"{type(e).__name__}: {e}"[:200]})
            break
        motivo = RD.control(crudo, len(bloques), (), mensaje, [b["texto"] for b in bloques])
        intentos.append({"crudo": crudo, "motivo": motivo})
        if motivo is None:
            return RD.llenar(crudo, bloques), {"redaccion": "luna", "intentos": intentos}
        ent = (base + f"\n<tu_respuesta_anterior>\n{crudo}\n</tu_respuesta_anterior>\n"
               f"<no_paso_el_control>\n{motivo}. Escribila de nuevo.\n</no_paso_el_control>")
    return armado(bloques), {"redaccion": "armado", "intentos": intentos}


# ---------------------------------------------------------------- el turno

def resolver(lectura, anterior, mensaje):
    """Lo que hace el codigo con la lectura: el pedido nuevo, lo mostrado, los bloques y el detalle."""
    T = Turno(lectura, anterior, mensaje)
    T.correr()
    ficha = {"lineas": T.pedido, "mostrado": T.mostrado,
             "pago": lectura.get("pago") or (anterior or {}).get("pago") or [],
             "nombre_cliente": lectura.get("nombre_cliente") or (anterior or {}).get("nombre_cliente"),
             "tope": lectura.get("tope") or (anterior or {}).get("tope")}
    if lectura.get("pago"):
        T.cambio_pedido = True
    bloques = list(T.bloques)
    cerrar = lectura.get("quiere_cerrar") and T.pedido
    if cerrar:
        for r in T.pedido:
            r["elegido_por"] = "cliente"
    if T.pedido and (T.cambio_pedido or T.pide_total or cerrar or lectura.get("tope")):
        bloques.append({"tipo": "pedido", "texto": "Tu pedido:\n" + bloque_pedido(T.pedido), "linea": None})
        bloques.append({"tipo": "cuentas", "texto": bloque_cuentas(T.pedido, ficha["pago"], ficha["tope"]),
                        "linea": None})
    elif T.pide_total and not T.pedido:
        bloques.append({"tipo": "pedido", "texto": "Todavía no tenés nada anotado en el pedido.", "linea": None})
    preguntas = list(dict.fromkeys(T.preguntas))
    if cerrar:
        from app.config import get_settings
        sin_destino = [r for r in T.pedido if not r.get("destino")]
        falta_pago = pago_incompleto(ficha["pago"])
        if sin_destino:
            preguntas.append("Para cerrar, ¿a qué localidad va lo que no tiene destino?")
        elif falta_pago:
            preguntas.append(falta_pago)
        elif not ficha["nombre_cliente"]:
            preguntas.append("Para cerrar, ¿a nombre de quién hago el pedido?")
        else:
            bloques.append({"tipo": "cierre", "linea": None,
                            "texto": f"Pedido confirmado a nombre de {ficha['nombre_cliente']}. "
                                     f"Para pagar: {get_settings().DEMO_LINK_PAGO}"})
    falta = descuadre(lectura, T.pedido, mensaje)
    if falta:
        preguntas.append(falta)
    if preguntas:
        bloques.append({"tipo": "pregunta", "texto": " ".join(preguntas[:2]), "linea": None})
    return ficha, bloques, {"resultados": T.res, "preguntas": preguntas}


def turno(mensaje, estado=None, leer=None):
    """estado: {"charla": [[quien, texto]...], "ficha": {...}}. leer: la llamada al modelo, para los tests; recibe
    (entrada, sistema, esquema, nombre) y devuelve el JSON."""
    estado = estado or {}
    charla = [tuple(x) for x in estado.get("charla") or []]
    anterior = estado.get("ficha") or {}
    llamar = leer or _llamar
    pedido = entrada(charla, anterior, mensaje)
    lectura = llamar(pedido, SISTEMA, ESQUEMA, "ficha")
    ficha, bloques, detalle = resolver(lectura, anterior, mensaje)
    texto, det_r = redactar(mensaje, charla, bloques, llamar)
    charla = (charla + [("Cliente", mensaje), ("Tienda", texto)])[-TURNOS * 2:]
    return {"texto": texto, "estado": {"charla": [list(x) for x in charla], "ficha": ficha}, "ficha": ficha,
            "detalle": {"lectura": lectura, "bloques": bloques, "redaccion": det_r, **detalle}}

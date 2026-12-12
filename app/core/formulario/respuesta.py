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
import re

import lectura as _lectura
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
# los rubros de genero femenino, para el articulo: "la fuente", "el mouse". Un dato, no una regla por la ultima letra
FEMENINOS = {"memoria ram", "placa de video", "fuente", "notebook", "silla gamer", "tablet", "webcam", "impresora",
             "motherboard"}
OPCIONES = 3  # productos que se muestran cuando el cliente no eligio uno
# lo que el modelo anoto como otra pero tiene columna en la ficha: se contesta con el dato
_PALABRA_COLUMNA = {"chin": "origen", "fabricad": "origen", "origen": "origen", "alumin": "material",
                    "material": "material", "garant": "garantia_meses", "peso": "peso", "pesa": "peso",
                    "pantalla": "pulgadas", "pulgad": "pulgadas"}


# temas de la FAQ cuya respuesta general remite a la ficha de cada producto: la columna, el titulo y la unidad
_FAQ_COLUMNA = {"garantia": ("garantia_meses", "Garantía oficial del fabricante", " meses"),
                "contenido_caja": ("contenido_caja", "Qué trae la caja según la ficha", ""),
                "origen_procedencia": ("origen", "Origen según la ficha", ""),
                "fabricacion": ("origen", "Origen según la ficha", ""),
                "material_composicion": ("material", "Material según la ficha", "")}


# como se le dice al cliente cada columna de la ficha, y su unidad: un dato del esquema, no una regla por frase. Sin
# rotulo, el valor se dice solo, porque ya es una frase: "sensor optico", "Viene con Windows".
ROTULOS = {
    "color": ("color", ""), "conecta_por": ("conexión", ""), "plataformas": ("plataformas", ""),
    "requiere": ("requiere", ""), "provee": ("provee", ""), "no_compatible": ("no es compatible con", ""),
    "retroiluminacion": ("retroiluminación", ""), "bluetooth": ("Bluetooth", ""),
    "resistencia_agua": ("resistencia al agua", ""), "thunderbolt": ("Thunderbolt", ""),
    "tactil": ("pantalla táctil", ""), "ram_ampliable": ("RAM ampliable", ""), "lector_huella": ("lector de huella", ""),
    "lector_tarjetas": ("lector de tarjetas", ""), "camara": ("cámara", ""), "microfono": ("micrófono", ""),
    "cancelacion_ruido": ("cancelación de ruido", ""), "marca": ("marca", ""), "uso": ("pensado para", ""),
    "extra": (None, ""), "nota": (None, ""), "bateria": ("batería", ""), "conexion": ("conexión", ""),
    "puertos": ("puertos", ""), "resolucion": ("resolución", ""), "panel": ("panel", ""), "ram": ("RAM", ""),
    "procesador": ("procesador", ""), "formato": ("formato", ""), "wifi": ("WiFi", ""),
    "switch_teclado": ("switches", ""), "material": ("material", ""), "dimensiones": ("medidas", ""),
    "origen": ("origen", ""), "contenido_caja": ("en la caja", ""), "garantia_detalle": ("garantía", ""),
    "precio": ("precio", ""), "peso": ("peso", " g"), "hz": ("frecuencia", " Hz"), "pulgadas": ("pantalla", " pulgadas"),
    "capacidad_gb": ("capacidad", " GB"), "ram_gb": ("ram", " GB"), "disco_gb": ("disco", " GB"),
    "nucleos": ("núcleos", ""), "potencia_w": ("potencia", " W"), "memoria_video_gb": ("memoria de video", " GB"),
    "fuente_recomendada_w": ("fuente recomendada", " W"), "garantia_meses": ("garantía", " meses"),
}
_ROTULO_FRASE = {"en la caja", "pensado para", "no es compatible con", "requiere", "provee", "plataformas"}
_IDENTIDAD = {"etiqueta", "modelo", "nombre", "marca", "precio", "rubro"}


def _rotulo(campo):
    return ROTULOS.get(campo, (campo.replace("_", " "), ""))[0]


def _con_unidad(campo, v):
    """El valor como se dice: el booleano, si o no; el numero, con su unidad."""
    if isinstance(v, bool):
        return "sí" if v else "no"
    if isinstance(v, dict):  # el dato por color: "Negro 99 g, Blanco 70 g"
        return ", ".join(f"{k} {_con_unidad(campo, x)}" for k, x in v.items())
    t = _valor_legible(v)
    return t + ROTULOS.get(campo, ("", ""))[1] if t != "la ficha no lo dice" else t


def _frase_dato(campo, v, sujeto=""):
    """ "Garantía: 24 meses." "En todas, garantía: 24 meses." Sin rotulo, el valor solo: "Sensor optico." """
    rot, val = _rotulo(campo), _con_unidad(campo, v)
    if rot is None:
        return _mayuscula(f"{sujeto + ': ' if sujeto else ''}{val}") + "."
    return _mayuscula(f"{sujeto + ', ' if sujeto else ''}{rot}: {val}") + "."


def _frase_todas(campo, v):
    """Lo que es igual en todas las opciones: "Todas vienen con ram 16 GB." "Ninguna viene con Bluetooth." Sin rotulo,
    lo que dice la ficha: "La ficha de todas dice: Viene con Windows." """
    rot = _rotulo(campo)
    if rot is None:
        return f"La ficha de todas dice: {_valor_legible(v)}."
    if isinstance(v, bool):
        return f"Todas vienen con {rot}." if v else f"Ninguna viene con {rot}."
    if rot in _ROTULO_FRASE:  # "en la caja", "pensado para": no se dice "vienen con en la caja"
        return f"En todas, {rot}: {_con_unidad(campo, v)}."
    return f"Todas vienen con {rot} {_con_unidad(campo, v)}."


def _en_nombre(id_, campo):
    """El dato ya esta en el nombre del modelo: "Samsung 980 1TB" dice la capacidad, listarla aparte es repetirla."""
    v, nom = _dato(id_, campo), B.n(f"{_fila(id_)['marca']} {_fila(id_)['modelo']}")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        x = int(v)
        return any(t in nom.split() for t in ({f"{x}gb", str(x)} | ({f"{x // 1000}tb"} if x >= 1000 and x % 1000 == 0 else set())))
    return isinstance(v, str) and bool(v) and B.n(v) in nom


def _valor_legible(v):
    """24.0 se dice 24; una lista, separada por comas; sin dato, que la ficha no lo dice."""
    if v in (None, "", []):
        return "la ficha no lo dice"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, list):
        return ", ".join(str(x).replace("_", " ") for x in v)
    return str(v).replace("_", " ").rstrip(".")


def _legible(filtro):
    """ "ram_gb min 64" se dice "ram gb desde 64"; "precio max 200000", "precio hasta $200.000"."""
    import re as _re
    t = filtro.replace("_no ", " que no sea ").replace("_", " ")
    t = _re.sub(r"precio (min|max) (\d+)", lambda m: f"precio {'desde' if m.group(1) == 'min' else 'hasta'} "
                f"{_pesos(float(m.group(2)))}", t)
    return t.replace(" min ", " desde ").replace(" max ", " hasta ")


def _pesos(x):
    return "$" + f"{int(round(x)):,}".replace(",", ".")


def estado_vacio():
    """ultimos: lo que se le mostro en el ultimo turno con productos, para "de las que mencionaste". cliente: nombre,
    direccion y localidad, si los dio."""
    return {"pedido": [], "ofrecidos": [], "ultimos": [], "pendiente": None, "tope": None, "pago": [], "cliente": {},
            "propuesta": [], "pregunto": "", "vigentes": {}, "dichos": []}


def _completar(estado):
    """Un estado grabado antes del 7-dic no trae ultimos ni cliente."""
    for k, v in estado_vacio().items():
        estado.setdefault(k, v)
    return estado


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
        if campo == "etiqueta":
            # la etiqueta filtra contra las etiquetas del producto; si ningun producto del rubro la tiene, va aparte
            # con el nombre de la tienda, para decir que la ficha no lo dice
            et = B.n(c.get("valor"))
            del_rubro_et = [k for k in B.TODAS if rubro in ("cualquiera", None) or B.n(k[0]) == B.n(rubro)]
            if et and any(et in B.ETIQUETAS[k] for k in del_rubro_et):
                clave = "etiqueta" + ("_no" if c.get("niega") else "")
                filtros[clave] = [*(filtros.get(clave) or []), et]
            elif et:
                aparte.append(c.get("valor"))
            continue
        sin_valores = campo not in B.NUMEROS and campo not in B.SI_NO and not _VALORES.get(campo)
        if campo not in COLUMNAS or campo in _TEXTO_LIBRE or campo not in del_rubro or sin_valores:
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
            crudo = c.get("valor")
            if not crudo and c.get("dicho"):
                # Luna dejo el valor vacio pero lo dijo: "que no sea fabricado en china" sin valor se perdia entero
                import re as _re
                crudo = _re.sub(r"^(que\s+)?(no\s+sea[n]?\s+|no\s+|ni\s+|sin\s+)", "", B.n(c["dicho"])).strip()
            if campo == "origen" and crudo:
                # el origen se pregunta por pais: "fabricado en china" es china, y asi tambien sale lo que dice
                # "Taiwan o China segun linea"; antes la frase entera dejaba pasar esas filas y sacaba otras
                import re as _re
                crudo = _re.sub(r"^(fabricad[oa]s?|hech[oa]s?|origen|de|en|\s)+", "", B.n(crudo)).strip() or crudo
            valor = _valor_de_la_tienda(campo, crudo)
            if not valor:
                continue
            if campo in B.LISTAS and isinstance(valor, str) and any(s in B.n(valor) for s in (" y ", ",", "/", "|")):
                import re as _re
                valor = [v.strip() for v in _re.split(r"\s+y\s+|,|/|\|", valor) if v.strip()]
            previo = filtros.get(clave)
            if previo:
                antes = previo if isinstance(previo, list) else [previo]
                filtros[clave] = [*antes, *(valor if isinstance(valor, list) else [valor])]
            else:
                filtros[clave] = valor
    vistos, unicos = set(), []
    for a in aparte:
        k = B.n(a).replace("lleven ", "").replace("que ", "")[:12]
        # "para mas durabilidad" y "mas durabilidad" son la misma frase dicha dos veces
        if a and k not in vistos and not any(B.n(a) in B.n(u) or B.n(u) in B.n(a) for u in unicos):
            vistos.add(k)
            unicos.append(a)
    return filtros, unicos


_VALORES = {c: [B.n(v) for v in vs] for c, vs in B.vocabulario()["valores"].items()}
_VACIAS = {"partes", "parte", "para", "con", "color", "tipo", "material", "hecho", "hecha", "de", "que"}


_COMUNES = {"viene", "tiene", "tenga", "tengan", "quiero", "queria", "sirve", "sirva", "necesito", "puede", "puedo",
            "algun", "alguno", "alguna", "cual", "cuales", "sobre", "entre", "desde", "hasta", "para", "como", "tambien"}


def _ya_dicho(a, partes):
    """Lo pedido aparte ya esta contestado si sus palabras de peso estan en lo que la respuesta acaba de mostrar de la
    ficha: decir despues que la ficha no lo dice es contradecirse."""
    texto = B.n(" ".join(partes))
    pesadas = [w for w in B.n(a).split() if len(w) >= 5 and w not in _COMUNES]
    return bool(pesadas) and all(w in texto for w in pesadas)


_CANTIDADES = {"sea", "sean", "un", "una", "uno", "unos", "unas", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve",
               "diez", "par", "otro", "otra", "otros", "otras"}


def _lo_dice_la_ficha(a, ids, ya=""):
    """Lo pedido aparte que la ficha de cada producto elegido ya tiene, palabra por palabra: "Core i7, 16 gb y 1tb ssd"
    esta en el nombre de la notebook, y "dos auriculares" o "mouse Logitech G203" repiten lo pedido. Decir que la ficha
    no lo dice es falso. Se compara con las palabras del modelo que usa la busqueda: nombre, etiquetas de la tienda y
    cada columna. Las cantidades, el nombre del rubro y lo que ya se aplico, ya: el destino, lo nombrado y los valores
    de los filtros, como "que no sea Genius ni Logitech", no cuentan: son el pedido, no una condicion que falte."""
    if not ids:
        return False
    texto = re.sub(r"\b(\d+)\s+(gb|tb|w|hz|mhz|mm|cm|kg)\b", r"\1\2", B.n(a))
    rubros = {w for i in ids for w in B.n(_clave(i)[0]).split()} | set(B.n(ya).split())
    pesadas = [w for w in texto.split() if len(w) >= 3 and w not in _COMUNES and w not in _CANTIDADES
               and not w.isdigit() and w not in rubros and _raiz(w) not in {_raiz(x) for x in rubros}]
    if not pesadas:
        return True  # "dos auriculares": no pide nada mas que lo que ya se muestra
    for i in ids:
        doc = B._DOC_TOK.get(_clave(i)) or set()
        raices = {_raiz(x) for x in doc}
        if not all(w in doc or _raiz(w) in raices for w in pesadas):
            return False
    return True


def _valor_de_la_tienda(campo, valor):
    """El valor como esta en la tienda. "partes de aluminio" no es ningun valor de material, pero aluminio si: se busca
    por la palabra que la tienda tiene. Si ninguna palabra esta, queda como lo dijo, y la busqueda dice que no hay."""
    if not valor or campo not in _VALORES:
        return valor
    vals = _VALORES[campo]
    if any(B.n(valor) == v for v in vals):
        return valor
    contienen = [v for v in vals if B._contiene(v, valor)]
    if contienen and campo in B.LISTAS:
        # una columna de listas compara el valor entero: "USB" no es ningun valor, pero esta en "puerto usb a" y en
        # "receptor usb"; pedir USB es pedir cualquiera de los que lo nombran, y no "no tengo auriculares USB"
        return contienen if len(contienen) > 1 else contienen[0]
    if contienen:
        return valor
    entero = [v for v in vals if [_raiz(w) for w in v.split()] == [_raiz(w) for w in B.n(valor).split()]]
    if entero:
        return entero[0]  # "negra y azul" es "negro y azul", no "azul"
    palabras = [w for w in B.n(valor).split() if len(w) > 2 and w not in _VACIAS]
    dentro = [w for w in palabras if any(B._contiene(v, w) for v in vals)]
    if dentro:
        return dentro[0]
    for w in palabras:  # lo que la tienda dice con otra palabra, con el ok de Martin del 8-dic
        if _raiz(w) in _SINONIMOS.get(campo, {}):
            return _SINONIMOS[campo][_raiz(w)]
    # plural y genero: "inalambricos" es inalambrico, "negras" es negro; se compara la raiz, sin la vocal final ni la s
    for w in palabras:
        for v in vals:
            for t in v.split():
                if len(t) > 3 and _raiz(t) == _raiz(w):
                    return t
    return valor


def _raiz(w):
    """La palabra sin plural ni genero: "inalambricos" e "inalambrico", "negras" y "negro"."""
    w = B.n(w)
    # "gris" no es plural: una s sola se saca si la palabra es larga, "negras", "rojos"; "grises" pierde el es
    w = w[:-2] if w.endswith("es") and len(w) > 5 else w[:-1] if w.endswith("s") and len(w) > 4 else w
    return w[:-1] if w[-1:] in "aeo" and len(w) > 4 else w


# Martin, 8-dic: "juegos" es lo que la tienda llama gaming. Por la raiz.
_SINONIMOS = {"uso": {"jueg": "gaming", "gamer": "gaming"}}
# "aparte de monitores", "ademas de", "excepto", "salvo": lo nombrado despues sale de la lista de rubros
_APARTE = ("aparte de", "ademas de", "excepto", "salvo", "fuera de", "menos")


# ---------------------------------------------------------------- una linea contra la tienda

def _orden(linea):
    o = linea.get("orden") or {}
    return {"campo": o["campo"], "sentido": o.get("sentido") or "asc"} if o.get("campo") else None


def _clave(id_):
    return tuple(id_.split(" | "))


def _es_listar(linea, filtros):
    """Una pregunta por el catalogo: "que tenes", "cuantos tipos de memorias", "dame seis categorias". La anota la
    lectura como listar; y toda la tienda sin nombre, sin orden y sin un filtro que no sea el uso, tambien lo es."""
    if linea.get("nombrado") or _orden(linea):
        return False  # "el mas caro y el mas barato", "el G305": es una busqueda, aunque la lectura diga listar
    if linea.get("accion") == "listar":
        return True
    return (linea.get("rubro") == "cualquiera" and not linea.get("nombrado") and not _orden(linea)
            and not linea.get("de_lo_ofrecido") and linea.get("accion") in ("consultar", "pedir", None) and not filtros)


def catalogo(linea, filtros):
    """Lo que hay, por codigo: sin rubro, los rubros con cuantos modelos tiene cada uno; con rubro, cuantos modelos,
    entre que precios, de que marcas, y los primeros por precio. El uso filtra aca: "para juegos"."""
    usos = [B.n(_valor_de_la_tienda("uso", c.get("valor"))).split()[0] for c in linea.get("condiciones") or []
            if c.get("campo") == "uso" and B.n(c.get("valor"))]
    # un uso que la tienda no tiene no filtra: decir "no tengo nada para eso" seria inventar que no hay
    usos = [u for u in usos if any(B._contiene(v, u) for v in _VALORES.get("uso", []))]
    rubro = linea.get("rubro")
    ks = B.filtrar("" if rubro in ("cualquiera", None) else rubro, filtros)
    if usos:
        ks = [k for k in ks if any(B._contiene(B.FUENTE[k].get("uso") or "", u) for u in usos)]
    cuantos = linea.get("cantidad") if (linea.get("cantidad") or 1) > 1 else None
    dichos = [c.get("dicho") for c in linea.get("condiciones") or [] if c.get("campo") == "uso" and c.get("dicho")]
    para = (" " + dichos[0] if B.n(dichos[0]).startswith("para") else " para " + dichos[0]) if usos and dichos else ""
    if not ks:
        return {"tipo": "catalogo", "texto": f"No tengo modelos con eso{para}.", "ids": []}, None
    if rubro in ("cualquiera", None):
        dicho = " ".join(B.n(f"{c.get('valor') or ''} {c.get('dicho') or ''}") for c in linea.get("condiciones") or [])
        sacar = set()
        for marca in _APARTE:
            if marca in dicho:
                resto = {_raiz(w) for w in dicho.split(marca, 1)[1].split()}
                sacar |= {k[0] for k in ks if all(_raiz(w) in resto for w in B.n(k[0]).split() if len(w) > 2)}
        ks = [k for k in ks if k[0] not in sacar]
        por = {}
        for k in ks:
            por[k[0]] = por.get(k[0], 0) + 1
        orden = sorted(por.items(), key=lambda x: -x[1])[:cuantos or len(por)]
        t = (f"Tenemos {len(por)} rubros{para}" if not cuantos else f"Estos son {len(orden)} rubros{para}")
        t += ", con cuántos modelos hay de cada uno: " + "; ".join(f"{r} {c}" for r, c in orden) + "."
        return {"tipo": "catalogo", "texto": t, "ids": []}, "¿De qué rubro te muestro modelos?"
    ks = sorted(ks, key=lambda k: (B.FUENTE[k]["precio"], k))
    marcas = list(dict.fromkeys(k[1] for k in ks))
    precios = [B.FUENTE[k]["precio"] for k in ks]
    n_ver = min(len(ks), cuantos or 4, 10)
    t = (f"De {rubro} tengo {len(ks)} modelo{'s' if len(ks) > 1 else ''}{para}, de {_pesos(min(precios))} a "
         f"{_pesos(max(precios))}, de {len(marcas)} marca{'s' if len(marcas) > 1 else ''}: {', '.join(marcas)}. ")
    t += ("Los más económicos: " if n_ver < len(ks) else "Son: ") + "; ".join(
        f"{k[1]} {k[2]} a {_pesos(B.FUENTE[k]['precio'])}" for k in ks[:n_ver]) + "."
    pregunta = "¿Buscás alguna marca, precio o característica?" if n_ver < len(ks) else None
    return {"tipo": "catalogo", "texto": t, "ids": [B.ident(k) for k in ks[:n_ver]]}, pregunta


_JUSTOS = {"pulgadas"}  # los numeros que se piden justos: mas grande es otro producto, no uno mejor

# una cantidad dicha: un numero, "dos", "un par", "todas", "uno"; "el de recien" o "los mouse" no dicen cuantos
_DICE_CANTIDAD = re.compile(r"\b(\d+|un|una|uno|unos|unas|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|"
                            r"docena|par|todas|todos|ambos|ambas|ambas|cada)\b")


def de_lo_ofrecido(linea, estado, filtros):
    """"De las que mencionaste, la mas economica": se elige entre lo que se le mostro en el ultimo turno, no en toda la
    tienda. Devuelve la linea a buscar y, si se pudo elegir, el resultado; None si no hay nada ofrecido."""
    rubro = linea.get("rubro")
    prop = [p for p in estado.get("propuesta") or [] if rubro in ("cualquiera", None) or B.n(p["rubro"]) == B.n(rubro)]
    if prop and not linea.get("nombrado") and not _orden(linea):
        # "si, sumalo": lo que le propusimos, con su cantidad
        return linea, {"linea": linea, "filtros": filtros, "aparte": [], "elegidos": [p["id"] for p in prop],
                       "opciones": [], "veredicto": None, "no_hay": [], "casi": [], "no_cumple": [], "de_ofrecido": True,
                       "cantidades": {i: sum(p["cantidad"] for p in prop if p["id"] == i) for i in {p["id"] for p in prop}}}
    cands = [i for i in (estado.get("ultimos") or estado.get("ofrecidos") or []) if _clave(i) in B.FUENTE]
    if rubro not in ("cualquiera", None):
        cands = [i for i in cands if B.n(_clave(i)[0]) == B.n(rubro)]
    cands = [i for i in cands if all(B.cumple(B.FUENTE[_clave(i)], c, x) is not False for c, x in B.normalizar(filtros))]
    if linea.get("nombrado"):
        # "el otro", "el teclado logi ese": se busca primero en lo ultimo mostrado y despues en todo lo ofrecido; si
        # nada de eso lo nombra, se busca por nombre en la tienda, nunca se elige otro de lo mostrado
        def lo_nombra(ids):
            ids = [i for i in ids if _clave(i) in B.FUENTE and (rubro in ("cualquiera", None)
                                                                or B.n(_clave(i)[0]) == B.n(rubro))]
            return [i for i in ids if B.nombra(linea["nombrado"], _clave(i))]
        cands = lo_nombra(cands) or lo_nombra(estado.get("ofrecidos") or [])
        if not cands:
            return linea, None
        if len(cands) > 1:
            # entre lo mostrado se desempata igual que en toda la tienda: "la HP 245 G9 Core i5 16GB 512GB SSD" es la
            # HP, no la Acer que comparte las palabras de la ficha
            _, ids_ident = identidad(linea["nombrado"], rubro if rubro not in (None,) else "cualquiera", filtros)
            mejor = [i for i in cands if _clave(i) in set(ids_ident or [])]
            if mejor:
                cands = mejor
    if not cands:
        return linea, None
    o = _orden(linea)
    rubros = {_clave(i)[0] for i in cands}
    if o and o["sentido"] in ("asc", "desc") and len(cands) > 1 and not linea.get("nombrado"):
        # "el mas caro" y despues "y el mas barato?": si lo mostrado ya es el extremo opuesto por ese mismo campo, elegir
        # entre eso no tiene sentido; se busca en el mismo alcance, el rubro o la tienda entera
        alcance = B.filtrar("" if rubro in ("cualquiera", None) else rubro, filtros)
        con = [k for k in alcance if B.FUENTE[k].get(o["campo"]) is not None]
        punta = sorted(con, key=lambda k: B.FUENTE[k][o["campo"]], reverse=o["sentido"] == "asc")[:len(cands)]
        if {B.ident(k) for k in punta} == set(cands):
            return linea, None
    if o and o["sentido"] == "medio" and len(rubros) == 1:
        # "uno intermedio" despues de ver el mas barato y el mas caro: el del medio de ese rubro entero
        return {**linea, "rubro": rubros.pop()}, None
    out = {"linea": linea, "filtros": filtros, "aparte": [], "elegidos": [], "opciones": [], "veredicto": None,
           "no_hay": [], "casi": [], "no_cumple": []}
    if o:
        def val(i):
            v = B.FUENTE[_clave(i)].get(o["campo"])
            return v if v is not None else float("inf")
        cands = sorted(cands, key=val)
        elegido = {"asc": cands[0], "desc": cands[-1]}.get(o["sentido"], cands[len(cands) // 2])
        out["elegidos"] = [elegido]
        out["de_ofrecido"] = True
    elif len(cands) == 1:
        out["elegidos"] = cands
        out["de_ofrecido"] = True
    else:
        out["veredicto"] = "ambiguous"
        out["opciones"] = cands[:OPCIONES]
    return linea, out


def lo_tiene(texto):
    """El producto de la tienda que el texto nombra con marca y casi todo el modelo, o None. Mas estricto que la
    identidad: "un rincon de 1.20" no es el Peerless Assassin 120, y "celulares samsung" no es un cargador Samsung."""
    dichos = set(B.n(texto).split())
    mejor = None
    for k in B.CLAVES:
        marca = B.n(k[1]).split()
        modelo = [w for w in B.n(k[2]).split() if len(w) > 1]
        if not modelo or not all(w in dichos for w in marca):
            continue
        parte = sum(w in dichos for w in modelo) / len(modelo)
        if parte >= 0.6 and (not mejor or parte > mejor[0]):
            mejor = (parte, k)
    return mejor[1] if mejor else None


def identidad(nombrado, rubro, filtros, nombrado_solo=None, capacidades=()):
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
    # la capacidad no cuenta como palabra del modelo: "980 1TB" cambiado a 2TB es el 980 2TB, no el 980 PRO 2TB;
    # la capacidad ya la decidio el filtro
    exactos = [k for k in modelos if {w for w in B.n(k[2]).split() if not _CAPACIDAD.match(w)} <= dichas]
    if len(modelos) > 1 and len(exactos) == 1:  # "Samsung 980" es el 980, no el 980 PRO
        modelos = exactos
    if len(modelos) > 1:
        # la capacidad dicha elige entre las versiones del mismo modelo: "Canvio Advance de 1TB" es el de 1TB, no el de
        # 2TB; el filtro de capacidad es "o mas", asi que solo no alcanzaba
        caps = {w for w in dichas if _CAPACIDAD.match(w)} | set(capacidades)
        con_cap = [k for k in modelos if caps & set(B.n(k[2]).split())]
        familia = {(k[1], tuple(w for w in B.n(k[2]).split() if not _CAPACIDAD.match(w))) for k in modelos}
        if caps and con_cap and len(familia) == 1:  # solo entre versiones del mismo modelo, nunca salta de marca
            modelos = con_cap
    if len(modelos) > 1 and len(exactos) > 1:
        # "NT-USB Mini": el NT-USB+ tambien tiene todas sus palabras dichas, pero el Mini tiene una mas; gana el que
        # dice mas de lo que dijo el cliente, si es uno solo
        largo = {k: len({w for w in B.n(k[2]).split() if not _CAPACIDAD.match(w)}) for k in exactos if k in modelos}
        tope = max(largo.values(), default=0)
        mas = [k for k, v in largo.items() if v == tope]
        if len(mas) == 1:
            modelos = mas
    if len(modelos) > 1:
        # las palabras dichas en el orden del nombre: "4070 super" es la 4070 Super, no la 4070 Ti Super, donde el Ti las
        # separa. Gana el que tiene la tira mas larga de palabras seguidas del cliente, si no son todos
        dicho = B.n(nombrado_solo or nombrado).split()
        def _tira(k):
            nom = B.n(f"{k[1]} {k[2]}").split()
            mejor = 0
            for i in range(len(dicho)):
                for j in range(len(nom)):
                    m = 0
                    while i + m < len(dicho) and j + m < len(nom) and dicho[i + m] == nom[j + m]:
                        m += 1
                    mejor = max(mejor, m)
            return mejor
        tira = {k: _tira(k) for k in modelos}
        tope = max(tira.values())
        if tope >= 2 and 0 < sum(v == tope for v in tira.values()) < len(modelos):
            modelos = [k for k in modelos if tira[k] == tope]
    if len(modelos) > 1:
        # lo que va pegado despues del codigo es la version: "4060 Ti", "990 PRO", "7600 XT". Si el cliente no la dijo
        # y hay modelos sin version, "la rtx 4060" es la 4060 y no la 4060 Ti. La linea va antes del codigo, "Dual",
        # "Eagle", y no cuenta; la capacidad tampoco
        dichas_v = set(B.n(nombrado_solo or nombrado).split()) | dichas

        def _version(k):
            ws = B.n(k[2]).split()
            cods = [i for i, w in enumerate(ws) if any(ch.isdigit() for ch in w) and not _CAPACIDAD.match(w)]
            return {w for w in ws[cods[-1] + 1:] if not _CAPACIDAD.match(w)} if cods else set()
        sin_de_mas = [k for k in modelos if _version(k) <= dichas_v]
        if sin_de_mas and len(sin_de_mas) < len(modelos):
            modelos = sin_de_mas
    if len(modelos) > 1:
        # la palabra del modelo que dijo el cliente manda sobre las que coinciden por las condiciones: "Lenovo Legion 5"
        # con 16GB y 1TB es la Legion, no la IdeaPad Slim 5 que tambien tiene 16GB y 1TB
        propias = [w for w in B.n(nombrado_solo or "").split() if len(w) > 2 and not w.isdigit()
                   and not _CAPACIDAD.match(w)]
        cuenta = {k: sum(w in B.n(k[2]).split() for w in propias) for k in modelos}
        tope = max(cuenta.values(), default=0)
        if tope:
            modelos = [k for k in modelos if cuenta[k] == tope]
    if len(modelos) > 1:
        # los numeros sueltos dichos son parte del modelo: "IdeaPad 3 con Ryzen 7" es el IdeaPad 3 Ryzen 7, no el
        # IdeaPad Slim 5 Ryzen 7. Si ninguno los tiene todos, no se achica: "16 de ram" no es parte del nombre
        numeros = [w for w in dichas if w.isdigit()]
        con_numeros = [k for k in modelos if all(w in B.n(k[2]).split() for w in numeros)]
        if numeros and con_numeros:
            modelos = con_numeros
    if len(modelos) == 1:
        return "exists", modelos
    if modelos:
        return "ambiguous", modelos[:OPCIONES]
    return "not_found", []


_CAPACIDAD = __import__("re").compile(r"^\d+(gb|tb)$")


def _capacidades_dichas(linea):
    """La capacidad que dijo el cliente, escrita como en los nombres de la tienda: 1000 es 1tb y 1000gb, 8 es 8gb."""
    out = list(linea.get("capacidades") or [])  # la que el control de la lectura saco del pedazo del mensaje
    for c in linea.get("condiciones") or []:
        if "capacidad" not in str(c.get("campo")) and "memoria_video" not in str(c.get("campo")):
            continue
        for v in (c.get("valor"), c.get("min")):
            try:
                x = float(str(v).lower().replace("tb", "000").replace("gb", "").strip())
            except ValueError:
                continue
            out.append(f"{int(x)}gb")
            if x >= 1000 and x % 1000 == 0:
                out.append(f"{int(x // 1000)}tb")
            break
    return out


def nombrado_real(linea):
    """Lo nombrado solo cuenta como un modelo si trae algo de un modelo: un numero o una palabra de algun nombre de
    modelo del rubro. "Logitech" es una marca, "disco externo" es el rubro: se buscan con filtros, no como identidad, y
    asi no sale "de Logitech tengo mas de uno, cual queres". La marca dicha pasa a condicion."""
    nom = linea.get("nombrado")
    if not nom:
        return linea
    rubro = linea.get("rubro")
    ks = [k for k in B.CLAVES if rubro in ("cualquiera", None) or B.n(k[0]) == B.n(rubro)]
    marcas = {B.n(k[1]): k[1] for k in B.CLAVES}
    del_modelo = {w for k in ks for w in B.n(k[2]).split() if len(w) > 1}
    palabras = B.n(nom).split()
    # la marca puede ser de dos palabras: "Western Digital"
    de_marca = {w for m in marcas for w in m.split() if f" {m} " in f" {B.n(nom)} "}
    if any(any(ch.isdigit() for ch in w) or w in del_modelo for w in palabras if w not in de_marca):
        return linea
    conds = list(linea.get("condiciones") or [])
    tiene_marca = any(c.get("campo") == "marca" for c in conds)
    dicha = [marcas[m] for m in marcas if f" {m} " in f" {B.n(nom)} "]
    if dicha and not tiene_marca:
        conds.append({"campo": "marca", "valor": dicha[0], "min": None, "max": None, "niega": False, "dicho": dicha[0]})
    return {**linea, "nombrado": None, "condiciones": conds}


def _choca(id_, con):
    """El motivo por el que id_ no va con alguno de `con`, con la compatibilidad del bot vivo; None si va o si no hay
    dato. "Otra memoria igual" para una notebook no puede ser un modulo de escritorio."""
    from app.core import compatibilidad as C
    a = _clave(id_)
    for j in con:
        b = _clave(j)
        if a not in B.FUENTE or b not in B.FUENTE or a[0] == b[0]:
            continue
        pa = {"marca": a[1], "modelo": a[2], "categoria": a[0], "nombre": B.FUENTE[a]["nombre"]}
        pb = {"marca": b[1], "modelo": b[2], "categoria": b[0], "nombre": B.FUENTE[b]["nombre"]}
        v, motivo = C.evaluar_par(pb, pa, B.TIENDA)
        if v == "incompatible":
            return motivo or f"no va con {b[1]} {b[2]}"
    return None


_ORDEN_LIBRE = {"peso": "peso", "precio": "precio", "pulgadas": "pulgadas"}


def _libre(linea, filas, out):
    """Lo que no es columna, `libre.py`: el modelo lee las fichas del rubro y cada producto que cumple trae la cita de
    su ficha. Filtra o ordena las filas y deja en out["libre"] lo que se le dice al cliente de cada pedido."""
    import libre
    out["libre"] = []
    for pedido in linea["sin_cubrir"]:
        d = libre.resolver(linea["rubro"], pedido)
        if not d:
            continue
        citas = {c["id"]: c["cita"] for c in d["ok"]}
        if d["como"] == "filtrar":
            quedan = [f for f in filas if f["id"] in citas]
            if quedan:
                filas = quedan
            else:  # lo tiene otro que no cumple lo demas, o no esta entre los que se buscaron: se dice cual
                d = {**d, "como": "otro_lo_tiene"}
        elif d["como"] == "ordenar" and (d.get("orden") or {}).get("dato") in _ORDEN_LIBRE:
            campo = _ORDEN_LIBRE[d["orden"]["dato"]]
            con = [f for f in filas if B.FUENTE[_clave(f["id"])].get(campo) is not None]
            con.sort(key=lambda f: B.FUENTE[_clave(f["id"])][campo], reverse=d["orden"]["sentido"] == "desc")
            filas = con + [f for f in filas if f not in con]
        out["libre"].append((pedido, d, citas))
    return filas


def _libre_texto(r):
    """Lo que se le dice de cada condicion libre: la cita de la ficha, nunca palabras del modelo."""
    partes, sin_dato = [], []
    for pedido, d, citas in r.get("libre") or []:
        elegidos = [i for i in r["elegidos"] if i in citas]
        if d["como"] in ("filtrar", "todas") and (elegidos or citas):
            i = elegidos[0] if elegidos else next(iter(citas))
            f = _fila(i)
            partes.append(f"Sobre \"{pedido}\": la ficha de {f['marca']} {f['modelo']} dice \"{citas[i]}\".")
        elif d["como"] == "otro_lo_tiene":  # lo cumple uno que no quedo entre los mostrados: se ofrece, con su precio
            i = next(iter(citas))
            f = _fila(i)
            partes.append(f"Por \"{pedido}\": {f['marca']} {f['modelo']} a {_pesos(f['precio'])}.")
        elif d["como"] == "ninguna_cumple" and citas:
            partes.append(f"Sobre \"{pedido}\": ninguno, las fichas dicen \"{next(iter(citas.values()))}\".")
        elif d["como"] in ("ordenar", "no_es_del_producto"):
            continue  # ordenar: ya va primero el que mas lo cumple; lo que no es del producto lo contesta otra parte
        else:
            sin_dato.append(f"\"{pedido}\"")
    if sin_dato:  # lo que ninguna ficha dice: la misma frase de antes; el techo de "no lo dice" de test_recorrido no sube
        partes.append("Lo demás que pediste no figura en la ficha.")
    return partes


def resolver_linea(linea, para=None, unidades=1):
    """para: los productos de la linea de la que esta depende; lo que no va con ellos no se elige ni se ofrece.
    unidades: cuantas pide el mensaje entero de esto mismo, sumando los destinos; se elige un modelo que las tenga."""
    linea = nombrado_real(linea)
    rubro = linea.get("rubro")
    # lo que pide como preferencia, "lo menos posible de China", "si se puede negro", no saca productos: ordena, primero
    # los que cumplen, y si el elegido no cumple se dice que dice la ficha. Como filtro, "no tengo" cuando si hay
    prefiere = [] if linea.get("nombrado") else \
        [c for c in linea.get("condiciones") or [] if c.get("campo") != "otra" and c.get("valor")
         and (c.get("prefiere") or _lectura.es_preferencia(c.get("dicho")))]
    fp = filtros_de(prefiere, rubro)[0] if prefiere else {}
    if fp:
        linea = dict(linea, condiciones=[c for c in linea.get("condiciones") or [] if c not in prefiere])
    else:
        prefiere = []  # lo que no se vuelve filtro sigue su camino de siempre: se contesta con lo que dice la ficha
    filtros, aparte = filtros_de(linea.get("condiciones"), rubro)
    out = {"linea": linea, "filtros": filtros, "aparte": aparte, "elegidos": [], "opciones": [], "veredicto": None,
           "no_hay": [], "casi": [], "no_cumple": [], "cumple": []}
    o = _orden(linea)
    if o and o["sentido"] == "medio" and not linea.get("nombrado"):
        # "uno intermedio": el del medio, por ese campo, entre todo lo que cumple
        r = B.buscar("", "" if rubro == "cualquiera" else rubro, filtros, {"campo": o["campo"], "sentido": "asc"},
                     cuantos=1000)
        filas = r["filas"]
        if filas:
            m = len(filas) // 2
            out["elegidos"] = [filas[m]["id"]]
            out["opciones"] = [f["id"] for f in (filas[m - 1:m] + filas[m + 1:m + 2])]
        else:
            out["no_hay"] = r.get("ningun_producto_tiene") or []
        return out
    cuantos_distintos = linea.get("cantidad") if rubro == "cualquiera" and _orden(linea) else 1
    if linea.get("nombrado"):
        # lo nombrado mas los valores que dijo: "el Samsung 980 de 2tb" es el 980 2TB
        texto = " ".join([linea["nombrado"]] + [str(c.get("valor") or "") for c in linea.get("condiciones") or []])
        if filtros and linea.get("accion") != "cambiar":
            # primero quien es, sin las condiciones: "el G502 Hero en negro" es el G502 Hero, y si no viene en negro se
            # dice; con las condiciones adentro, la busqueda saltaba a otro modelo que si cumplia
            ver0, ks0 = identidad(texto, rubro, {}, linea["nombrado"], _capacidades_dichas(linea))
            if ver0 == "exists":
                k = ks0[0]
                out["veredicto"] = "exists"
                out["elegidos"] = [B.ident(k)]
                for campo, x in B.normalizar(filtros):
                    base = campo[:-3] if campo.endswith("_no") else campo
                    if B.cumple(B.FUENTE[k], campo, x) is True:
                        out["cumple"].append((base, x))
                    else:
                        out["no_cumple"].append((base, B.FUENTE[k].get(base)))
                return out
        ver, ks = identidad(texto, rubro, filtros, linea["nombrado"], _capacidades_dichas(linea))
        out["veredicto"] = ver
        if ver == "exists":
            out["elegidos"] = [B.ident(ks[0])]
            # lo que el cliente le pidio a un producto nombrado se confirma: "el G305 anda con Mac?", "el K120, que es
            # inalambrico": si cumple se dice, y si no cumple se corrige con el dato de la ficha
            out["cumple"] = [(c[:-3] if c.endswith("_no") else c, x) for c, x in B.normalizar(filtros)]
            return out
        if ver == "ambiguous":
            out["opciones"] = [B.ident(k) for k in ks]
            return out
        if filtros:
            # primero quien es, despues si cumple: "el Ryzen 5 7600 con partes de aluminio" es el Ryzen 5 7600, que la
            # tienda tiene; lo que no cumple se dice, no se contesta "ese modelo no lo tengo"
            ver2, ks2 = identidad(texto, rubro, {}, linea["nombrado"], _capacidades_dichas(linea))
            if ver2 == "exists":
                k = ks2[0]
                out["veredicto"] = "exists"
                out["elegidos"] = [B.ident(k)]
                for campo, x in B.normalizar(filtros):
                    if B.cumple(B.FUENTE[k], campo, x) is not True:
                        base = campo[:-3] if campo.endswith("_no") else campo
                        out["no_cumple"].append((base, B.FUENTE[k].get(base)))
                return out
        # not_found: lo que hay del rubro va como alternativa, nunca como si fuera lo nombrado
        r = B.buscar("", "" if rubro == "cualquiera" else rubro, filtros, _orden(linea), cuantos=OPCIONES)
        out["opciones"] = [f["id"] for f in r["filas"][:OPCIONES]]
        if not out["opciones"]:
            # con lo que pidio no hay nada, "el 990 PRO de 4TB": lo mas cercano es el mismo modelo en lo que si hay, sin
            # la capacidad ni las condiciones, primero la capacidad mas parecida a la que pidio. Va como alternativa,
            # "ese modelo no lo tengo", nunca como si fuera el
            sin_cap = " ".join(w for w in B.n(linea["nombrado"]).split()
                               if not _CAPACIDAD.match(w) and w not in ("de", "del", "con"))
            ver3, ks3 = identidad(sin_cap, rubro, {}, sin_cap)
            if ver3 in ("exists", "ambiguous") and ks3:
                pedida = next((float(c.get("min") or c.get("valor") or 0) for c in linea.get("condiciones") or []
                               if "capacidad" in str(c.get("campo")) and str(c.get("min") or c.get("valor") or "")
                               .replace(".", "", 1).isdigit()), None)
                if pedida:
                    ks3 = sorted(ks3, key=lambda k: abs(float(B.FUENTE[k].get("capacidad_gb") or 0) - pedida))
                out["opciones"] = [B.ident(k) for k in ks3[:OPCIONES]]
            else:
                # ni el modelo: lo del rubro con la marca que dijo, si dijo una
                marca = {c: x for c, x in filtros.items() if c == "marca"}
                r = B.buscar("", "" if rubro == "cualquiera" else rubro, marca, _orden(linea), cuantos=OPCIONES)
                out["opciones"] = [f["id"] for f in r["filas"][:OPCIONES]]
        return out
    usos = [B.n(_valor_de_la_tienda("uso", c.get("valor"))).split()[0] for c in linea.get("condiciones") or []
            if c.get("campo") == "uso" and B.n(c.get("valor"))]
    # "las menos partes chinas posibles": el origen ordena, primero lo que no es fabricado en China
    evita = [c for c in linea.get("condiciones") or []
             if "chin" in B.n(f"{c.get('valor') or ''} {c.get('dicho') or ''}")
             and any(w in B.n(f"{c.get('valor') or ''} {c.get('dicho') or ''}").split() for w in ("menos", "no", "sin", "nada"))]
    r = B.buscar("", "" if rubro == "cualquiera" else rubro, filtros, _orden(linea),
                 cuantos=500 if usos or para or evita or prefiere or (unidades or 1) > 1 else OPCIONES + 2)
    filas = r["filas"]
    if para and filas:
        filas = [f for f in filas if not _choca(f["id"], para)]
        if not filas:
            ks = [_clave(i) for i in para]
            comun = os.path.commonprefix([k[2] for k in ks]).strip() if len({k[1] for k in ks}) == 1 else ""
            out["no_hay"] = [f"compatible con {ks[0][0]} {ks[0][1]} {comun}".strip()]
            return out
    if not _orden(linea) and filas:
        filas = sorted(filas, key=lambda f: f["precio"])  # sin orden pedido, la opcion mas barata que cumple
    if evita:
        filas = sorted(filas, key=lambda f: "fabricado en china" in B.n(B.FUENTE[_clave(f["id"])].get("origen") or ""))
    cumplen = None
    if prefiere and filas:
        cumplen = {f["id"] for f in B.buscar("", "" if rubro == "cualquiera" else rubro, {**filtros, **fp}, None,
                                             cuantos=1000)["filas"]}
        filas = sorted(filas, key=lambda f: f["id"] not in cumplen)
    justos = [(c["campo"], float(c["min"])) for c in linea.get("condiciones") or []
              if c.get("campo") in _JUSTOS and c.get("min") is not None and c.get("min") == c.get("max")]
    if justos and filas:
        # "de 24 pulgadas" se busca como 24 o mas; si hay de 24, las otras opciones tambien son de 24: uno de 27 es otro
        # producto. Si no hay ninguno de 24, quedan los mas grandes y se dice abajo
        def _justo(f):
            try:
                return all(abs(float(_dato(f["id"], cm) or 0) - v) < 1 for cm, v in justos)
            except (TypeError, ValueError):
                return False
        exactas = [f for f in filas if _justo(f)]
        if exactas:
            filas = exactas
    if linea.get("sin_cubrir") and rubro not in ("cualquiera", "fuera", None) and filas:
        filas = _libre(linea, filas, out)
    if usos:
        # el uso no excluye, ordena: "mouse gamer Logitech" muestra primero los Logitech para gaming
        filas = sorted(filas, key=lambda f: not any(B._contiene(B.FUENTE[_clave(f["id"])].get("uso") or "", u)
                                                    for u in usos))[:OPCIONES + 2]
    if (unidades or 1) > 1 and filas:
        # "20 auriculares": primero los modelos que tienen las 20; ofrecer uno con 18 es prometer lo que no hay
        alcanza = [f for f in filas if (B.FUENTE[_clave(f["id"])].get("stock") or 0) >= unidades]
        if alcanza and alcanza[0] is not filas[0]:
            out["no_alcanza"] = [filas[0]["id"]]  # el que iba primero y no tiene las unidades: se dice cuantas tiene
        filas = alcanza or filas
    if filas:
        n_el = max(1, cuantos_distintos or 1)
        out["elegidos"] = [f["id"] for f in filas[:n_el]]
        # lo que pidio y el elegido cumple porque la busqueda lo filtro: se dice, asi la respuesta muestra por que es
        # ese. Lo que excluye, "que no sea Logitech", no: ya se ve en lo que se muestra
        # ni lo que se pidio evitar, "lo menos chino posible", que ordena y no se cumple
        evitar = {c.get("campo") for c in evita}
        out["cumple"] = [(c, x) for c, x in B.normalizar(filtros) if not c.endswith("_no") and c not in evitar]
        out["con_filtros"] = bool(filtros)
        # se dice solo si el elegido es el primero de la busqueda por ese orden: si las unidades, el uso, lo que va con
        # otro producto o lo libre lo cambiaron, ya no es "el mas caro" y no se dice
        out["por_orden"] = bool(_orden(linea)) and bool(r["filas"]) and out["elegidos"][0] == r["filas"][0]["id"]
        out["opciones"] = [f["id"] for f in filas[n_el:n_el + OPCIONES - 1]]
        if cumplen is not None and out["elegidos"][0] not in cumplen:
            for c in prefiere:
                out["no_cumple"].append((c.get("campo"), B.FUENTE[_clave(out["elegidos"][0])].get(c.get("campo"))))
    else:
        out["no_hay"] = r.get("ningun_producto_tiene") or []
        out["casi"] = [f["id"] for f in (r.get("casi") or [])[:2]]
    return out


def _no_se_cumple(si_cumple, base):
    """(campo, valor) si la condicion de la linea dependiente es un numero que no tiene ninguno de los productos de la
    linea base, y todos comparten el mismo valor en una columna numerica que esa linea pregunta o pide; si no, None.
    "si es la de 8" con tres notebooks de 16 de ram es falso; sin numero o sin dato, no se decide."""
    if not si_cumple or not base:
        return None
    ids = base["elegidos"] or base["opciones"]
    numeros = {float(x) for x in re.findall(r"\d+(?:[.,]\d+)?", si_cumple.replace(",", "."))}
    if not ids or not numeros:
        return None
    l0 = base.get("linea") or {}
    campos = [c for c in (l0.get("consulta") or []) + [x.get("campo") for x in l0.get("condiciones") or []]
              if c in B.NUMEROS and c != "precio"]
    for campo in dict.fromkeys(campos):
        # el numero de la condicion tiene que ser uno que el cliente dijo para esta misma columna en la linea base:
        # "si es la de 8" con "la de 16 de ram o la de 8"; el 3060 de "si para la 3060 hace falta fuente" es un modelo
        dichos = set()
        for x in l0.get("condiciones") or []:
            if x.get("campo") == campo:
                for v in (x.get("min"), x.get("max"), x.get("valor")):
                    try:
                        dichos.add(float(v))
                    except (TypeError, ValueError):
                        pass
                dichos |= {float(y) for y in re.findall(r"\d+(?:\.\d+)?", str(x.get("dicho") or ""))}
        if not numeros & dichos:
            continue
        vals = {_dato(i, campo) for i in ids}
        if len(vals) == 1 and isinstance(next(iter(vals)), (int, float)) and float(next(iter(vals))) not in numeros:
            return campo, next(iter(vals))
    return None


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
            destino = linea.get("destino") or localidad
            tramos = [(cant, destino)]
            # "dale" a lo que le propusimos repartido por destinos: se anota como se propuso, cada parte a su destino;
            # solo si la cantidad que acepta es la propuesta, si no, manda lo que dice ahora
            prev = [p for p in propuesta_antes if p["id"] == i and p.get("destino")]
            if pide and linea.get("de_lo_ofrecido") and not linea.get("destino") and prev \
                    and cant == sum(p["cantidad"] for p in prev if p["id"] == i):
                tramos = [(p["cantidad"], p["destino"]) for p in prev]
            if pide and (not eligio or r.get("no_cumple")):
                propuestas.extend([{"id": i, "rubro": rub, "cantidad": c, "destino": d} for c, d in tramos])
                continue
            renglones.extend([{"id": i, "cantidad": c, "destino": d} for c, d in tramos])
            if not pide:
                consultado_por_destino.extend([{"id": i, "cantidad": c, "destino": d} for c, d in tramos])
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
    estado["propuesta"] = propuestas or (propuesta_antes if sigue else [])
    for x in form.get("lineas") or []:  # lo que busco por rubro sigue valiendo: "que no sea Redragon" y "y mecanico?"
        if x.get("rubro") not in ("cualquiera", "fuera", None) and not x.get("nombrado") and x.get("accion") != "quitar":
            estado["vigentes"][x["rubro"]] = [c for c in x.get("condiciones") or [] if c.get("campo") != "otra"]
    if propuestas:
        # el mismo producto a dos destinos se dice una vez: "2 Genius DX-110, uno a Jujuy y otro a Trelew"
        juntos = {}
        for p in propuestas:
            juntos.setdefault(p["id"], []).append(p)
        def _dicho(ps):
            f = _fila(ps[0]["id"])
            total = sum(p["cantidad"] for p in ps)
            if len({p.get("destino") or "" for p in ps}) < 2:
                return f"{total} {f['marca']} {f['modelo']}"
            return f"{total} {f['marca']} {f['modelo']}, " + ", ".join(
                f"{p['cantidad']} a {p['destino'] or 'sin destino'}" for p in ps)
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
            estado["pago"] = pagos
            partes_pago.append("Pago anotado: " + ", ".join(
                f"{p['medio']}{' ' + str(p['porcentaje']) + ' por ciento' if p.get('porcentaje') else ''}" for p in pagos) + ".")
        if no_acepta:
            partes_pago.append(f"{_mayuscula(', '.join(no_acepta))} no figura entre nuestros medios de pago.")
            form = {**form, "tienda": [*(form.get("tienda") or []), {"tema": "formas_pago", "puntual": ""}]}
        bloques.append({"tipo": "pago", "texto": " ".join(partes_pago)})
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


def _mayuscula(t):
    """La primera letra del bloque en mayuscula, salvo una marca escrita asi, "iPhone"."""
    w = t.split(" ", 1)[0]
    return t[:1].upper() + t[1:] if t[:1].islower() and w[1:] == w[1:].lower() else t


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
    interior la tarifa exacta de la provincia, `ENVIO_INTERIOR_POR_PROVINCIA` de config; el rango, solo si no se sabe."""
    from app.config import get_settings
    from app.core.envio import clasificar_provincia, clasificar_zona
    env = O._envio_faq()
    zona = clasificar_zona(destino)
    if zona is None:
        return "no reconozco el lugar: decime la provincia o el código postal"
    if subtotal > env["envio_gratis"]["umbral_ars"]:
        return 0
    if zona in ("caba", "gba"):
        return int(env["envio_caba_gba"]["monto"])
    prov = clasificar_provincia(destino)
    monto = get_settings().ENVIO_INTERIOR_POR_PROVINCIA.get(prov) if prov else None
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
                      and not x.get("en_duda")})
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
        import formulario as F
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
    import redaccion
    if redaccion.activa():
        res["texto_armado"] = res["texto"]
        res["texto"], res["redaccion"] = redaccion.redactar(mensaje, res["bloques"], res["pregunta"], res["texto"],
                                                            charla, pedido_legible(res["estado"]))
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

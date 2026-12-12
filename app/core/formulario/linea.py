"""LA RESPUESTA, primera mitad: cada linea del pedido contra la tienda, la identidad, el catalogo y lo libre.

Partido de `respuesta.py` el 12-dic-2026 para que ningun archivo pase de 750 lineas de codigo. `respuesta.py` copia
todos estos nombres a los suyos, asi que se usan desde alli igual que antes.
"""
import json
import os
import re

from . import buscador as B
from . import lectura as _lectura

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))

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
    from . import libre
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


def _mayuscula(t):
    """La primera letra del bloque en mayuscula, salvo una marca escrita asi, "iPhone"."""
    w = t.split(" ", 1)[0]
    return t[:1].upper() + t[1:] if t[:1].islower() and w[1:] == w[1:].lower() else t

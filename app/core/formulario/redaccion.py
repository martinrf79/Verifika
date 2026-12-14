"""EL CONTROL DE LA REDACCION DE LUNA, FICHA 132. Lo usa la ficha, `ficha.redactar`: el codigo arma los bloques y Luna
los une con sus marcas, {{B1}}, {{B2}}. Aca esta el control: cada bloque una vez, ninguna marca de mas, y fuera de las
marcas ningun digito, ningun signo de pesos ni ninguna marca de la tienda; y el llenado de las marcas. La redaccion del
formulario viejo, con su llamada y su armado, quedo en `archivo/formulario_viejo_14dic/`, 14-dic.
"""
import re
import unicodedata

def _n(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _marcas_de_la_tienda():
    from . import fuente as FU
    return sorted({_n(r["marca"]) for r in FU._leer("productos.csv") if r["marca"].strip()}, key=len, reverse=True)


MARCAS = _marcas_de_la_tienda()

_NUMEROS = re.compile(r"\b(dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|catorce|quince|dieci\w+|"
                      r"veinte|veinti\w+|treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa|cien|ciento\w*|"
                      r"\w+cientos|mil|millon\w*|docena\w*|mitad|doble|triple)\b")


def control(texto, n, opcionales=(), mensaje="", bloques_txt=()):
    """El motivo por el que no pasa, o None. Devuelve tambien lo de afuera de las marcas, para revisar."""
    usadas = re.findall(r"\{\{\s*B(\d+)\s*\}\}", texto)
    fuera = re.sub(r"\{\{\s*B\d+\s*\}\}", " ", texto)
    if re.search(r"\{\{|\}\}", fuera):
        return "hay una marca mal escrita: va {{B1}}, con dos llaves de cada lado"
    falta = [f"B{i}" for i in range(1, n + 1) if usadas.count(str(i)) == 0 and i not in opcionales]
    doble = sorted({f"B{u}" for u in usadas if usadas.count(u) > 1})
    sobra = sorted({f"B{u}" for u in usadas if not 1 <= int(u) <= n})
    if falta:
        return "faltan los bloques " + ", ".join(falta) + ": los obligatorios van todos"
    if doble:
        return "los bloques " + ", ".join(doble) + " estan mas de una vez: va cada uno una sola vez"
    if sobra:
        return "las marcas " + ", ".join(sobra) + " no existen"
    # lo que cita entre comillas y el cliente escribio tal cual no es texto de Luna: puede llevar sus numeros
    fuera = re.sub(r'["“«]([^"”»]+)["”»]', lambda m: " " if _n(m.group(1)).strip() and _n(m.group(1)).strip() in
                   _n(mensaje) else m.group(0), fuera)
    if re.search(r"\d", fuera):
        return "tu texto, fuera de las marcas, tiene numeros: los numeros solo van en los bloques"
    letras = _NUMEROS.search(_n(fuera))
    if letras:
        return f"tu texto, fuera de las marcas, dice \"{letras.group(0)}\": ningun numero, tampoco con letras"
    if "$" in fuera:
        return "tu texto, fuera de las marcas, tiene un signo de pesos"
    nf = " " + re.sub(r"[^a-z0-9]+", " ", _n(fuera)) + " "
    nombradas = [m for m in MARCAS if f" {re.sub(r'[^a-z0-9]+', ' ', m).strip()} " in nf]
    if nombradas:
        return "tu texto, fuera de las marcas, nombra " + ", ".join(nombradas) + ": las marcas solo van en los bloques"
    for i in opcionales:
        if f"B{i}" in usadas_set(texto):
            continue
        comunes = _palabras(fuera) & _palabras(bloques_txt[i - 1]) if bloques_txt else set()
        if len(comunes) >= 3:
            return (f"dejaste afuera B{i} pero escribiste lo mismo con tus palabras ({', '.join(sorted(comunes)[:4])}): "
                    f"o lo pones con su marca o no lo nombras")
    return None


def usadas_set(texto):
    return {"B" + u for u in re.findall(r"\{\{\s*B(\d+)\s*\}\}", texto)}


def _palabras(t):
    """Las palabras con contenido, de seis letras o mas, sin tildes."""
    return {w for w in re.findall(r"[a-z]+", _n(t)) if len(w) >= 6}


def llenar(texto, ps):
    out = re.sub(r"\{\{\s*B(\d+)\s*\}\}", lambda m: ps[int(m.group(1)) - 1]["texto"], texto)
    out = re.sub(r"[ \t]+\n", "\n", out)
    out = re.sub(r"\n[ \t]+", "\n", out)
    return re.sub(r"\n{3,}", "\n\n", out).strip()

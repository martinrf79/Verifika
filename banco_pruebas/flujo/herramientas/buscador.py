"""LA HERRAMIENTA DE CATALOGO: EL MODELO PIDE, EL CODIGO BUSCA LITERAL (30-nov-2026). Prueba de Martin: que el sistema le
pase la informacion al modelo, como en un chat, en vez de que el codigo razone las condiciones.

El modelo escribe una busqueda: texto libre, rubro, filtros exactos sobre las columnas de la tienda, orden y cuantos.
El codigo no interpreta nada: filtra las columnas tal cual, ordena por el campo pedido, y si no hay orden, junta dos
listas por texto, por palabras y por embeddings, con fusion por rango reciproco. Devuelve filas con sus datos para que
el modelo razone sobre ellas.

Usa lo mismo que el bot vivo: la fuente `data/clientes/<tienda>/productos.csv` leida por `conceptos/fuente.VISTA`, y el
indice de embeddings de la tienda, `app/core/flujo/nuevo/vectores`, con el documento de cada modelo de `rubro.doc_producto`.
Los vectores de las busquedas se guardan en `consultas.json.gz`, con cinco decimales, junto a este archivo: la segunda corrida no pide nada y el
resultado no cambia entre corridas.

    python3 banco_pruebas/flujo/herramientas/buscador.py "auriculares sony wh1000xm5"
    python3 banco_pruebas/flujo/herramientas/buscador.py "" --rubro router --filtros '{"precio": {"max": 100000}}'
"""
import gzip, json, math, os, re, sys, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
sys.path[:0] = [REPO, os.path.join(AQUI, "..", "conceptos")]
import fuente as F  # noqa: E402
from app.core.flujo.nuevo import rubro as NR  # noqa: E402
from app.core.flujo.nuevo import vectores as V  # noqa: E402

TIENDA = F.TIENDA
CACHE = os.path.join(AQUI, "consultas.json.gz")
RRF = 60  # la constante usual de la fusion por rango reciproco


def n(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", t)).strip()


def ident(k):
    return " | ".join(k)


# ---------------------------------------------------------------- la fuente entera, con el tipo de cada columna
#
# 2-dic, FICHA 122: la herramienta leia una lista de columnas escrita a mano, y la fuente trae mas: bluetooth, wifi,
# puertos, procesador, garantia, contenido de la caja, no compatible. Y no miraba el stock: se podia ofrecer un modelo o un
# color agotado. Ahora toda columna de los tres archivos de la tienda entra, y su tipo sale de los datos, no de una lista:
#   LISTAS: las columnas de compatibilidad con valores separados por barra, y el color de las variantes con stock.
#   SI_NO: las columnas donde todo valor empieza con si o no; la fila muestra el texto entero.
#   NUMEROS: los que la vista ya saca del texto, mas la garantia en meses.
#   TEXTOS: todo lo demas; el filtro vale si el texto de la columna contiene las palabras pedidas, en orden.
# Una columna nueva de la tienda entra sola con su tipo. Las internas son las que repiten otras o no son del producto.
INTERNAS = {"id", "nombre", "categoria", "precio_ars", "stock", "descripcion", "descripcion_rica", "tags", "peso_gramos",
            "marca", "modelo", "color", "uso_recomendado", "caracteristicas_extra"}
# Las columnas de specs cuyo numero ya saca la vista, `conceptos/fuente.vista`, con el nombre que lleva el numero.
_NUM_DE = {"hz": "hz", "potencia": "potencia_w", "pulgadas": "pulgadas", "nucleos": "nucleos",
           "memoria_video": "memoria_video_gb", "fuente_recomendada": "fuente_recomendada_w"}
NUMEROS = ["precio", "peso", "hz", "pulgadas", "capacidad_gb", "ram_gb", "disco_gb", "nucleos", "potencia_w",
           "memoria_video_gb", "fuente_recomendada_w", "garantia_meses"]
_SI_NO_RE = re.compile(r"^(si|no)\b")


def _columnas():
    """(LISTAS, SI_NO, TEXTOS) leidas de los encabezados y los valores de la fuente."""
    filas_p = F._leer("productos.csv")
    compat, specs = list(F.COMPAT.values()), list(F.SPECS.values())
    listas = ["color"] + [c for c in (compat[0] if compat else {}) if c not in ("marca", "modelo", "categoria")
                          and any("|" in (r[c] or "") for r in compat)]
    si_no, textos = [], ["marca", "uso", "extra"]
    for origen, filas in (("specs", specs), ("compat", compat), ("productos", filas_p)):
        for c in (filas[0] if filas else {}):
            if c in INTERNAS or c in listas or c in _NUM_DE or c in ("marca", "modelo", "categoria") \
                    or c == "garantia_meses":
                continue
            vals = [n(r[c]) for r in filas if (r[c] or "").strip()]
            if vals and all(_SI_NO_RE.match(x) for x in vals):
                si_no.append(c)
            elif c not in textos:
                textos.append(c)
    return listas, si_no, textos


LISTAS, SI_NO, TEXTOS = _columnas()


def _vista(k):
    """La fila entera de un modelo: la vista de siempre mas las columnas que no leia, el stock por color y la garantia."""
    v = dict(F.VISTA[k])
    variantes = F.MOD[k]
    v["stock"] = sum(int(f["stock"] or 0) for f in variantes)
    v["color"] = [f["color"] for f in variantes if f["color"] and int(f["stock"] or 0) > 0]
    v["sin_stock_color"] = [f["color"] for f in variantes if f["color"] and int(f["stock"] or 0) <= 0]
    p, c, s = variantes[0], F.COMPAT.get(k, {}), F.SPECS.get(k, {})
    v["garantia_meses"] = float(p["garantia_meses"]) if p.get("garantia_meses") else None
    for col in SI_NO + TEXTOS + LISTAS:
        if col in ("color",) or col in ("marca", "uso", "extra"):
            continue
        for fuente_ in (s, c, p):
            if col in fuente_:
                v[col] = (F._lista(fuente_[col]) if col in LISTAS else (fuente_[col] or "").strip())
                break
    # Lo que la fuente da por color, el peso y las medidas, sale de los colores con stock: el numero que se filtra y se
    # ordena es el del color mas liviano que se puede vender, y si los colores difieren, la fila dice el de cada uno. Antes
    # el peso era el minimo de todas las variantes, agotadas incluidas, y las medidas las de la primera.
    vendibles = [f for f in variantes if int(f["stock"] or 0) > 0] or variantes
    for col, campo, conv in (("peso_gramos", "peso", int), ("dimensiones", "dimensiones", str.strip)):
        por_color = {f["color"] or "unico": conv(f[col]) for f in vendibles if f.get(col)}
        if por_color:
            v[campo] = min(por_color.values()) if campo == "peso" else next(iter(por_color.values()))
            v[campo + "_por_color"] = por_color if len(set(por_color.values())) > 1 else None
    return v


_, ALIAS, RUBROS, MODELOS = NR.fuente(TIENDA)
TODAS = list(F.VISTA)
FUENTE = {k: _vista(k) for k in TODAS}
# Lo que se ofrece: los modelos con stock en alguna variante. Los agotados se informan aparte, `sin_stock`.
CLAVES = [k for k in TODAS if FUENTE[k]["stock"] > 0]
DOCS = {k: NR.doc_producto(k, MODELOS[k], ALIAS) for k in TODAS}
NO_VENDE = [d for _, d in NR.indice_rubros(RUBROS, ALIAS, TIENDA) if d.startswith(NR.NO_SE_VENDE)]
SIN_DATO = "la fuente no dice"


# ---------------------------------------------------------------- lo que la tienda tiene, para el modelo

def vocabulario():
    """Los rubros, los campos y sus valores, sacados de la fuente: lo que el modelo puede pedir como filtro."""
    vals = {c: sorted({str(y) for v in FUENTE.values() for y in (v.get(c) or [])}) for c in LISTAS}
    vals.update({c: sorted({str(v[c]) for v in FUENTE.values() if v.get(c)}) for c in TEXTOS})
    return {"rubros": sorted({k[0] for k in TODAS}), "valores": vals, "si_no": SI_NO, "numeros": NUMEROS}


# ---------------------------------------------------------------- los filtros, literales

def tiene_dato(v, campo):
    return v.get(campo) not in (None, "", [])


def _contiene(texto, quiere):
    return re.search(r"(^| )" + re.escape(n(quiere)) + r"( |$)", n(texto)) is not None if n(quiere) else False


def _cumple(v, campo, x):
    """True o False segun la fuente. Sin dato en esa columna es None: la fuente no dice, y no pasa ningun filtro, ni el
    que pide ni el que excluye."""
    if campo == "etiqueta":
        quiere = x if isinstance(x, list) else [x]
        # la etiqueta la tiene el producto, o la dice su nombre: "b650" esta en "TUF B650-Plus WiFi" aunque a esa
        # placa la tienda no le puso la etiqueta
        return bool(set(_ETIQUETAS_DE.get(v.get("nombre")) or []) & {n(q) for q in quiere}) or any(
            _contiene(f"{v.get('marca') or ''} {v.get('modelo') or ''}", q) for q in quiere if n(q))
    if campo not in LISTAS + SI_NO + TEXTOS + NUMEROS:
        raise ValueError(f"campo desconocido: {campo}")
    if not tiene_dato(v, campo):
        return None
    if v.get(campo + "_por_color"):
        # Un dato que cambia por color cumple si lo cumple alguno de los colores con stock: ese es el que se vende.
        return any(_cumple({**v, campo: y, campo + "_por_color": None}, campo, x)
                   for y in v[campo + "_por_color"].values())
    if campo in LISTAS:
        quiere = x if isinstance(x, list) else [x]
        return bool({n(y) for y in v[campo]} & {n(q) for q in quiere})
    if campo in SI_NO:
        return n(v[campo]).startswith("si") == bool(x)
    if campo in TEXTOS:
        # Una columna de texto donde la fuente contesta que no empezando con "no", como wifi, "no, este modelo se
        # conecta solo por USB", se puede pedir con si o no.
        if isinstance(x, bool) or n(x) in ("si", "no", "true", "false"):
            quiere_si = x if isinstance(x, bool) else n(x) in ("si", "true")
            return (not _SI_NO_RE.match(n(v[campo])) or n(v[campo]).startswith("si")) == quiere_si
        quiere = x if isinstance(x, list) else [x]
        return any(n(v[campo]) == n(q) or _contiene(v[campo], q) for q in quiere)
    val = v[campo]
    if isinstance(x, dict):
        return (x.get("min") is None or val >= x["min"]) and (x.get("max") is None or val <= x["max"])
    return float(val) == float(x)


def cumple(v, campo, x):
    """El filtro como lo pide la busqueda, con el _no que excluye: True, False o None si la fuente no dice."""
    niega = campo.endswith("_no")
    r = _cumple(v, campo[:-3] if niega else campo, x)
    return r if r is None or not niega else not r


# Un valor que esta en varias columnas, como wifi en conecta_por, requiere y provee, va a la primera de LISTAS.
_VALOR_DE = {n(y): c for c in reversed(LISTAS) for v in FUENTE.values() for y in (v.get(c) or [])}


def _atajo(campo, x):
    """Un valor de una columna de listas escrito como campo, {"bluetooth": false} o {"wifi": true}, como lo escribio
    Luna el 30-nov: es {"conecta_por_no": "bluetooth"} o {"conecta_por": "wifi"}."""
    base = campo[:-3] if campo.endswith("_no") else campo
    if base in LISTAS + SI_NO + TEXTOS + NUMEROS or n(base) not in _VALOR_DE or not isinstance(x, bool):
        return campo, x
    niega = campo.endswith("_no") == x
    return _VALOR_DE[n(base)] + ("_no" if niega else ""), base


def normalizar(filtros):
    """Los filtros con el atajo resuelto: [(campo, valor)]."""
    return [_atajo(c, x) for c, x in (filtros or {}).items()]


def filtrar(rubro, filtros, claves=None):
    """Las claves que cumplen el rubro y cada filtro. Un filtro que termina en _no excluye. claves: de donde se filtra;
    por defecto, los modelos con stock."""
    ks = [k for k in (CLAVES if claves is None else claves) if not rubro or n(k[0]) == n(rubro)]
    for campo, x in normalizar(filtros):
        ks = [k for k in ks if cumple(FUENTE[k], campo, x) is True]
    return ks


# ---------------------------------------------------------------- el texto: palabras y embeddings

def _tokens(t):
    return n(t).split()


# Las palabras de cada modelo: el nombre, las palabras de busqueda que escribio la tienda, `tags`, y el texto de toda
# columna de la fuente. Asi el texto libre encuentra lo que esta en cualquier columna, "wifi 6" o "hdmi 2.1".
_TAGS = {k: " ".join(f["tags"] for f in F.MOD[k]) for k in TODAS}
# La etiqueta de la tienda como filtro, 10-dic: la lectura cerrada elige una de estas en vez de escribir "otra".
# Fuera de la fila: la fila es lo que leen Luna y sus verificadores. Se busca por el nombre del modelo, que la fila trae.
ETIQUETAS = {k: sorted({n(w) for w in _TAGS[k].split(",")} - {""}) for k in TODAS}
_ETIQUETAS_DE = {FUENTE[k]["nombre"]: ETIQUETAS[k] for k in TODAS}
_DOC_TOK = {k: set(_tokens(" ".join([k[0], k[1], k[2], FUENTE[k]["nombre"], _TAGS[k]]
                                    + [str(FUENTE[k].get(c) or "") for c in TEXTOS + SI_NO]
                                    + [" ".join(FUENTE[k].get(c) or []) for c in LISTAS])))
            for k in TODAS}
_DF = {}
for _ts in _DOC_TOK.values():
    for _w in _ts:
        _DF[_w] = _DF.get(_w, 0) + 1


def por_palabras(texto, ks):
    """Puntaje por palabras, cada palabra pesada por lo rara que es en la tienda. El modelo escrito junto o separado,
    "wh1000xm5" y "WH-1000XM5", calza por la forma compacta."""
    q = _tokens(texto)
    out = {}
    for k in ks:
        compacto = re.sub(r"[^a-z0-9]", "", n(k[2]))
        s = 0.0
        for w in q:
            if w in _DOC_TOK[k]:
                s += math.log(len(TODAS) / _DF[w])
            elif len(w) >= 4 and w in compacto:
                s += math.log(len(TODAS))
        if s:
            out[k] = s
    return out


_CACHE = {}
REINTENTOS = []  # un 1 por cada 429 reintentado: `navegante74` los cuenta para no meter la espera en la latencia

# Martin, 30-nov y 1-dic: "si se traba, utiliza la paga". Solo los embeddings, y solo con BANCO_CLAVE_PAGA=true y la marca
# MARTIN_AUTORIZO_LA_PAGA en el comando, como pide `scripts/guard_clave.sh`: tres 429 seguidos y el pedido va con la paga.
# Vivia en `navegante74`; desde el 1-dic esta aca, el unico lugar que pide vectores, para que lo use todo el banco.
_PAGA = os.environ.get("GEMINI_API_KEY_PROD") if os.environ.get("MARTIN_AUTORIZO_LA_PAGA") \
    and os.environ.get("BANCO_CLAVE_PAGA") == "true" else None


def consultas(textos):
    """Los vectores de unos textos, con reintento ante 429 de la clave gratis, que es la regla del repo."""
    import time
    from app.config import get_settings
    for i in range(8):
        try:
            return V.consultas(textos, TIENDA)
        except Exception as ex:  # noqa: BLE001
            if "429" not in str(ex) or i == 7:
                raise
            REINTENTOS.append(1)
            if _PAGA and i >= 2:
                get_settings().GEMINI_API_KEY = _PAGA
                continue
            time.sleep(10 * (i + 1))


def _vector(texto):
    precargar([texto])
    return _CACHE[texto]


def precargar(textos):
    """Los vectores de varias busquedas en un solo pedido, guardados. FICHA 122: las busquedas de una vuelta piden sus
    vectores juntos, no uno detras de otro. Se escribe a un archivo temporal y se renombra, y antes se vuelve a leer lo
    que haya: dos corridas a la vez no se pisan ni rompen el archivo, como paso el 30-nov."""
    if not _CACHE and os.path.exists(CACHE):
        _CACHE.update(json.load(gzip.open(CACHE, "rt", encoding="utf-8")))
    faltan = list(dict.fromkeys(t for t in textos if t and t not in _CACHE))
    if faltan:
        vs = {}
        for i in range(0, len(faltan), 100):  # la API de embeddings acepta hasta cien textos por pedido
            vs.update(consultas(faltan[i:i + 100]))
        _CACHE.update({t: [round(x, 5) for x in vs[t]] for t in faltan})
        if not _NUEVOS:
            import atexit
            atexit.register(_guardar)
        _NUEVOS.update(faltan)


_NUEVOS = set()


def _guardar():
    """El archivo se escribe una vez, al terminar. FICHA 122: escribirlo en cada vector nuevo tardaba 11 segundos y se
    contaba como latencia de la busqueda; un embedding solo tarda medio segundo."""
    disco = json.load(gzip.open(CACHE, "rt", encoding="utf-8")) if os.path.exists(CACHE) else {}
    disco.update({k: _CACHE[k] for k in _NUEVOS})
    tmp = f"{CACHE}.{os.getpid()}"
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=1) as f:
        json.dump(disco, f, separators=(",", ":"))
    os.replace(tmp, CACHE)


def cache_del_arnes():
    """Los arneses de `probar_catalogo` piden miles de vectores, cada modelo escrito de cuatro formas y cada palabra clave
    de la FAQ: van a su propio archivo, fuera de git, y no engordan el de las corridas de Luna. Se regeneran solos."""
    global CACHE
    if CACHE.endswith("consultas_arnes.json.gz"):
        return
    precargar([])  # lo de las corridas, que el arnes tambien puede usar, queda en memoria
    CACHE = os.path.join(AQUI, "consultas_arnes.json.gz")
    if os.path.exists(CACHE):
        _CACHE.update(json.load(gzip.open(CACHE, "rt", encoding="utf-8")))


def _coseno(q, doc):
    pos, v, d = V.indice(TIENDA)
    i = pos[doc]
    return sum(a * b for a, b in zip(q, v[i * d:(i + 1) * d]))


def por_embeddings(texto, ks):
    q = _vector(texto)
    return {k: _coseno(q, DOCS[k]) for k in ks}


def nombra(texto, k):
    """El texto nombra el modelo k si trae todos sus codigos, las palabras del modelo con cifras, pegados o separados:
    "wh1000xm5" o "WH-1000XM5". Un modelo sin cifras, si trae todas sus palabras."""
    ws = n(k[2]).split()
    codigos = [w for w in ws if any(c.isdigit() for c in w)]
    pegado = n(texto).replace(" ", "")
    if codigos:
        return all(c in pegado for c in codigos if len(c) > 1) and any(len(c) > 1 for c in codigos)
    return bool(ws) and set(ws) <= set(n(texto).split())


def _rangos(puntajes):
    return {k: i for i, k in enumerate(sorted(puntajes, key=lambda k: -puntajes[k]))}


# ---------------------------------------------------------------- la herramienta

# Lo que en un rubro es igual para todos sus modelos, como lo que trae la caja, no ayuda a elegir: va una vez en el
# indice del rubro y no en cada fila.
_COMUN = {}
for _r in {k[0] for k in TODAS}:
    _ks = [k for k in TODAS if k[0] == _r]
    _COMUN[_r] = {c: FUENTE[_ks[0]].get(c) for c in TEXTOS + SI_NO
                  if len(_ks) > 1 and tiene_dato(FUENTE[_ks[0]], c)
                  and all(FUENTE[k].get(c) == FUENTE[_ks[0]].get(c) for k in _ks)}


def fila(k):
    """Lo que el modelo ve de un producto: el identificador y cada columna de la fuente que trae dato, salvo lo comun a
    todo el rubro. Los colores agotados van aparte."""
    v = FUENTE[k]
    out = {"id": ident(k), "rubro": k[0], "marca": k[1], "modelo": k[2], "precio": v["precio"]}
    for c in LISTAS + SI_NO + TEXTOS[1:] + NUMEROS[1:]:
        if tiene_dato(v, c) and c not in _COMUN[k[0]]:
            out[c] = v[c]
    for c in ("peso", "dimensiones"):
        if v.get(c + "_por_color"):
            out[c] = v[c + "_por_color"]
    if v["sin_stock_color"]:
        out["colores_agotados"] = v["sin_stock_color"]
    return out


def _ordenar(ks, texto, orden):
    if orden:
        campo, desc = orden["campo"], orden.get("sentido") == "desc"
        # Los que no traen el dato van al final, no se borran: un producto sin dato no es un producto que no hay,
        # ESQUELETO seccion 5. Antes se borraban, y un rubro sin la columna daba cero filas, W1 y W2 D017.
        sin = [k for k in ks if FUENTE[k].get(campo) is None]
        ks = [k for k in ks if FUENTE[k].get(campo) is not None]

        def val(k):
            # Por color: de menor a mayor cuenta el color mas chico, de mayor a menor el mas grande.
            pc = FUENTE[k].get(campo + "_por_color")
            return (max if desc else min)(pc.values()) if pc else FUENTE[k][campo]
        return sorted(ks, key=lambda k: (-val(k) if desc else val(k), k)) + sorted(sin, key=lambda k: (FUENTE[k]["precio"], k))
    if texto.strip():
        rp, re_ = _rangos(por_palabras(texto, ks)), _rangos(por_embeddings(texto, ks))
        rrf = {k: 1 / (RRF + re_[k]) + (1 / (RRF + rp[k]) if k in rp else 0) for k in ks}
        return sorted(ks, key=lambda k: -rrf[k])
    return sorted(ks, key=lambda k: (FUENTE[k]["precio"], k))


def _nombre_filtro(campo, x):
    if campo.startswith("etiqueta") and isinstance(x, list):
        return f"{campo} " + ", ".join(x)
    if isinstance(x, dict):
        return f"{campo} " + " ".join(f"{a} {x[a]:g}" for a in ("min", "max") if x.get(a) is not None)
    return f"{campo} {x}"


def buscar(texto="", rubro="", filtros=None, orden=None, cuantos=10):
    """{"total", "filas", "no_vende", y cuando hace falta "sin_stock", "casi" y "ningun_producto_tiene"}.

    orden: {"campo": ..., "sentido": "asc" | "desc"} sobre todo lo filtrado; sin orden, por texto; sin texto, por precio.
    no_vende: lo que la tienda declara que no vende y se parece al texto mas que cualquier producto.
    sin_stock: los modelos agotados que cumplen lo pedido y se nombran en el texto, o todos si no queda ninguno con stock.
    casi: si nada cumple todos los filtros, los que cumplen todos menos uno, cada uno con lo que cumple: si, no o la
    fuente no dice. ningun_producto_tiene: los filtros que ningun modelo del rubro cumple, ni agotado. Es la evidencia de
    que no hay, por codigo: el modelo no tiene que deducirla."""
    ks = filtrar(rubro, filtros)
    out = {"total": len(ks), "filas": [], "no_vende": []}
    q = _vector(texto) if texto.strip() else None
    ks = _ordenar(ks, texto, orden)
    out["filas"] = [fila(k) for k in ks[:cuantos]]
    if q is not None:
        pool = ks[:5] or [k for k in CLAVES if not rubro or n(k[0]) == n(rubro)]
        mejor = max((_coseno(q, DOCS[k]) for k in pool), default=-1.0)
        out["no_vende"] = [d[len(NR.NO_SE_VENDE):] for d in NO_VENDE if _coseno(q, d) > mejor]
    # Los agotados que cumplen lo pedido: si no queda ninguno con stock, todos, porque es lo que hay que decir; si quedan,
    # solo los que el texto nombra, "el G24F 2", y no los que comparten una palabra suelta con el texto.
    agotados = filtrar(rubro, filtros, [k for k in TODAS if FUENTE[k]["stock"] <= 0])
    if ks:
        agotados = [k for k in agotados if nombra(texto, k)]
    if agotados:
        out["sin_stock"] = [ident(k) for k in _ordenar(agotados, texto, orden)[:3]]
    fs = normalizar(filtros)
    if not ks and fs:
        rub = [k for k in TODAS if not rubro or n(k[0]) == n(rubro)]
        out["ningun_producto_tiene"] = [_nombre_filtro(c, x) for c, x in fs
                                        if not any(cumple(FUENTE[k], c, x) is True for k in rub)]
        if len(fs) > 1 or rubro:
            casi = [k for k in CLAVES if (not rubro or n(k[0]) == n(rubro))
                    and sum(cumple(FUENTE[k], c, x) is True for c, x in fs) >= len(fs) - 1]
            filas = []
            for k in _ordenar(casi, texto, orden)[:cuantos]:
                f = fila(k)
                f["cumple"] = {_nombre_filtro(c, x): (lambda r: SIN_DATO if r is None else r)(cumple(FUENTE[k], c, x))
                               for c, x in fs}
                filas.append(f)
            out["casi"] = filas
    return out


# ---------------------------------------------------------------- compatibles, FICHA 122 F6

def _prod(k):
    return {"marca": k[1], "modelo": k[2], "categoria": k[0], "nombre": FUENTE[k]["nombre"]}


def compatibles(id_, rubro, cuantos=10):
    """Lo del rubro que va con un producto ya elegido: la fuente para esa placa, la memoria para esa notebook. Usa la
    compatibilidad del bot vivo, `app/core/compatibilidad.evaluar_par`, que cruza lo que uno requiere contra lo que el
    otro provee, por familia de conector, y el no compatible explicito. Tres grupos: compatibles, incompatibles con el
    motivo, y sin dato, cuando ninguno de los dos declara la familia que hace falta: eso no es un si ni un no."""
    from app.core import compatibilidad as C
    k = tuple(str(id_).split(" | "))
    if k not in FUENTE:
        return {"error": f"no existe el producto {id_}"}
    out = {"compatibles": [], "incompatibles": [], "sin_dato": 0}
    for j in _ordenar([j for j in CLAVES if n(j[0]) == n(rubro) and j != k], "", None):
        v, motivo = C.evaluar_par(_prod(k), _prod(j), TIENDA)
        if v == "compatible":
            out["compatibles"].append(fila(j))
        elif v == "incompatible":
            out["incompatibles"].append({"id": ident(j), "motivo": motivo})
        else:
            out["sin_dato"] += 1
    out["total_compatibles"] = len(out["compatibles"])
    out["compatibles"] = out["compatibles"][:cuantos]
    out["incompatibles"] = out["incompatibles"][:3]
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    def opt(x, d=None):
        return a[a.index(x) + 1] if x in a else d
    r = buscar(a[0] if a else "", opt("--rubro", ""), json.loads(opt("--filtros", "{}")),
               json.loads(opt("--orden", "null")), int(opt("--cuantos", 10)))
    print(f"total {r['total']}, no vende {r['no_vende']}")
    for f in r["filas"]:
        print(f"  {f['id']}  ${f['precio']}")

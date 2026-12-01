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

LISTAS = ["color", "conecta_por", "plataformas", "requiere", "provee"]
SI_NO = ["microfono", "cancelacion_ruido", "resistencia_agua", "retroiluminacion", "bateria"]
TEXTOS = ["marca", "panel", "switch_teclado", "uso", "material", "resolucion"]
NUMEROS = ["precio", "peso", "hz", "pulgadas", "capacidad_gb", "ram_gb", "disco_gb", "nucleos", "potencia_w",
           "memoria_video_gb", "fuente_recomendada_w"]


def n(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", t)).strip()


def ident(k):
    return " | ".join(k)


_, ALIAS, RUBROS, MODELOS = NR.fuente(TIENDA)
CLAVES = list(F.VISTA)
DOCS = {k: NR.doc_producto(k, MODELOS[k], ALIAS) for k in CLAVES}
NO_VENDE = [d for _, d in NR.indice_rubros(RUBROS, ALIAS, TIENDA) if d.startswith(NR.NO_SE_VENDE)]


# ---------------------------------------------------------------- lo que la tienda tiene, para el modelo

def vocabulario():
    """Los rubros, los campos y sus valores, sacados de la fuente: lo que el modelo puede pedir como filtro exacto."""
    vals = {c: sorted({str(y) for v in F.VISTA.values() for y in (v[c] or [])}) for c in LISTAS}
    vals.update({c: sorted({str(v[c]) for v in F.VISTA.values() if v[c]}) for c in ("marca", "panel", "switch_teclado",
                                                                                      "uso", "material", "resolucion")})
    return {"rubros": sorted({k[0] for k in CLAVES}), "valores": vals, "si_no": SI_NO, "numeros": NUMEROS}


# ---------------------------------------------------------------- los filtros, literales

def _cumple(v, campo, x):
    if campo in LISTAS:
        quiere = x if isinstance(x, list) else [x]
        return bool({n(y) for y in (v[campo] or [])} & {n(q) for q in quiere})
    if campo in SI_NO:
        return n(v[campo]).startswith("si") if x else n(v[campo]).startswith("no")
    if campo in TEXTOS:
        quiere = x if isinstance(x, list) else [x]
        return n(v[campo]) in {n(q) for q in quiere}
    if campo in NUMEROS:
        val = v[campo]
        if val is None:
            return False
        if isinstance(x, dict):
            return (x.get("min") is None or val >= x["min"]) and (x.get("max") is None or val <= x["max"])
        return float(val) == float(x)
    raise ValueError(f"campo desconocido: {campo}")


# Un valor que esta en varias columnas, como wifi en conecta_por, requiere y provee, va a la primera de LISTAS.
_VALOR_DE = {n(y): c for c in reversed(LISTAS) for v in F.VISTA.values() for y in (v[c] or [])}


def _atajo(campo, x):
    """Un valor de una columna de listas escrito como campo, {"bluetooth": false} o {"wifi": true}, como lo escribio
    Luna el 30-nov: es {"conecta_por_no": "bluetooth"} o {"conecta_por": "wifi"}."""
    base = campo[:-3] if campo.endswith("_no") else campo
    if base in LISTAS + SI_NO + TEXTOS + NUMEROS or n(base) not in _VALOR_DE or not isinstance(x, bool):
        return campo, x
    niega = campo.endswith("_no") == x
    return _VALOR_DE[n(base)] + ("_no" if niega else ""), base


def filtrar(rubro, filtros):
    """Las claves que cumplen el rubro y cada filtro. Un filtro que termina en _no excluye."""
    ks = [k for k in CLAVES if not rubro or n(k[0]) == n(rubro)]
    for campo, x in (filtros or {}).items():
        campo, x = _atajo(campo, x)
        if campo.endswith("_no"):
            ks = [k for k in ks if not _cumple(F.VISTA[k], campo[:-3], x)]
        else:
            ks = [k for k in ks if _cumple(F.VISTA[k], campo, x)]
    return ks


# ---------------------------------------------------------------- el texto: palabras y embeddings

def _tokens(t):
    return n(t).split()


_DOC_TOK = {k: set(_tokens(" ".join([k[0], k[1], k[2], F.VISTA[k]["nombre"], F.VISTA[k]["extra"], F.VISTA[k]["uso"]])))
            for k in CLAVES}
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
                s += math.log(len(CLAVES) / _DF[w])
            elif len(w) >= 4 and w in compacto:
                s += math.log(len(CLAVES))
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
        vs = consultas(faltan)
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


def _coseno(q, doc):
    pos, v, d = V.indice(TIENDA)
    i = pos[doc]
    return sum(a * b for a, b in zip(q, v[i * d:(i + 1) * d]))


def por_embeddings(texto, ks):
    q = _vector(texto)
    return {k: _coseno(q, DOCS[k]) for k in ks}


def _rangos(puntajes):
    return {k: i for i, k in enumerate(sorted(puntajes, key=lambda k: -puntajes[k]))}


# ---------------------------------------------------------------- la herramienta

def fila(k):
    """Lo que el modelo ve de un producto: el identificador y los campos que tiene."""
    v = F.VISTA[k]
    out = {"id": ident(k), "rubro": k[0], "marca": k[1], "modelo": k[2], "precio": v["precio"]}
    for c in LISTAS + SI_NO + TEXTOS[1:] + NUMEROS[1:] + ["extra", "origen"]:
        if v.get(c) not in (None, "", []):
            out[c] = v[c]
    return out


def buscar(texto="", rubro="", filtros=None, orden=None, cuantos=10):
    """{"filas", "total", "no_vende"}. orden: {"campo": ..., "sentido": "asc" | "desc"} sobre todo lo filtrado; sin
    orden, por texto. no_vende: lo que la tienda declara que no vende y se parece al texto mas que cualquier producto."""
    ks = filtrar(rubro, filtros)
    out = {"total": len(ks), "filas": [], "no_vende": []}
    if not ks:
        return out
    if orden:
        campo, desc = orden["campo"], orden.get("sentido") == "desc"
        ks = [k for k in ks if F.VISTA[k][campo] is not None]
        ks = sorted(ks, key=lambda k: (-F.VISTA[k][campo] if desc else F.VISTA[k][campo], k))
    elif texto.strip():
        rp, re_ = _rangos(por_palabras(texto, ks)), _rangos(por_embeddings(texto, ks))
        rrf = {k: 1 / (RRF + re_[k]) + (1 / (RRF + rp[k]) if k in rp else 0) for k in ks}
        ks = sorted(ks, key=lambda k: -rrf[k])
        q = _vector(texto)
        mejor = max(_coseno(q, DOCS[k]) for k in ks[:5])
        out["no_vende"] = [d[len(NR.NO_SE_VENDE):] for d in NO_VENDE if _coseno(q, d) > mejor]
    else:
        ks = sorted(ks, key=lambda k: (F.VISTA[k]["precio"], k))
    out["filas"] = [fila(k) for k in ks[:cuantos]]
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

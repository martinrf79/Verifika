"""LA INFORMACION 2 CON LO LITERAL ATADO (1-dic-2026). FICHA 120, seccion 4, puntos 1, 2 y 6; reemplaza a lo que hacia
`navegante.sistema`, que ahora la llama.

Por cada fila de la traduccion, en este orden:
1. Atar lo literal. Cada concepto que la traduccion ya escribio y que la fuente trae como columna, con el par concepto y
   condicion de `conceptos/conceptos.py`, que ya existia: atributo, plataforma, color y origen filtran; preferencia solo
   se anota. Las marcas del rubro dichas en la fila: la nombrada se prefiere y no filtra, para que entre la alternativa
   de un "si no hay"; la negada, "que no sea Genius ni Logitech", excluye. El tope de plata de la fila filtra; el del
   pedido entero solo filtra si el pedido tiene una sola fila, y si no se anota y lo controla el codigo al final.
2. Filtrar por lo atado, despues ordenar si se pidio orden, y si no, rankear por texto con palabras y embeddings.
3. Sumar al frente el modelo nombrado, si lo hay, cumpla o no: asi "el M170 gris" llega con su color anotado.
4. Si nada cumple todo, los que cumplen todo menos una cosa, con la nota.
5. Cada candidato con lo que cumple: concepto por concepto, si o no, y la marca y el tope.
El codigo no elige: trae y anota. Elige Luna.

La FAQ: los temas que marco la traduccion, los dos mas parecidos al mensaje, y el costo de envio si hay un destino.

    python3 banco_pruebas/flujo/herramientas/informacion2.py      # los casos de la ficha 120, sin modelo
"""
import json, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import buscador as B  # noqa: E402
import otras as O  # noqa: E402
import conceptos as CO  # noqa: E402  la carpeta conceptos la pone en el camino `buscador`
import numeros as NU  # noqa: E402

CONC = json.load(open(os.path.join(AQUI, "..", "conceptos", "conceptos.json"), encoding="utf-8"))
FILTRAN = ("atributo", "plataforma", "color", "origen")
CUANTOS = 8
_ORDENES = {f"orden:{o}": v for o, v in CO.ORDENES.items()}
_NIEGA = re.compile(r"\b(no|ni|sin|salvo|excepto|menos)\b(\s+\w+){0,3}\s*$")
_SI_NO_HAY = re.compile(r"\bsi no (hay|tienen|tenes|tienes|consigo)\b(\s+\w+){0,2}\s*$")


def tope(textos):
    """El tope de plata de unas frases, con el lector de cifras del banco: el menor de los maximos."""
    vs = [o["valor"] for t in textos for o in NU.leer(t or "", None) if o["tipo"] == "plata" and o["op"] == "max"]
    return min(vs) if vs else None


def marcas(texto, rubro):
    """(preferidas, excluidas) entre las marcas que el rubro tiene, dichas en el texto de la fila."""
    t = B.n(texto)
    pref, excl = set(), set()
    for m in {k[1] for k in B.CLAVES if k[0] == rubro}:
        for x in re.finditer(r"\b" + re.escape(B.n(m)) + r"\b", t):
            antes = t[max(0, x.start() - 30):x.start()]
            if _NIEGA.search(antes) and not _SI_NO_HAY.search(antes):
                excl.add(m)
            else:
                pref.add(m)
    return pref - excl, excl - pref


def _conceptos(p):
    return [c for c in p.get("conceptos") or [] if c in CONC and CONC[c]["tipo"] != "rubro"]


SIN_DATO = "la fuente no dice"


def _cumple(k, c):
    """True o False si la fuente trae el dato; None si alguna columna del concepto esta vacia en ese producto: "silencioso"
    se ata al tipo de switch, que un mouse no trae, y eso no es un no. FICHA 120, D004."""
    v = B.F.VISTA[k]
    if any(v.get(cond[0]) in (None, "", []) for cond in CONC[c]["cond"]):
        return None
    return all(CO.cumple(v, cond) for cond in CONC[c]["cond"])


def anotar(k, conc, pref, top):
    """La fila con lo que cumple de lo exigido: si, no o la fuente no dice. Las preferencias, el uso, no van: ordenan y
    no se exigen, como define `conceptos.py`. Si se pasa del tope, por cuanto, para que la resta la haga el codigo."""
    f = B.fila(k)
    f["cumple"] = {CONC[c]["nombre"]: (lambda x: SIN_DATO if x is None else x)(_cumple(k, c))
                   for c in conc if CONC[c]["tipo"] in FILTRAN}
    if pref:
        f["cumple"]["marca " + " o ".join(sorted(pref))] = k[1] in pref
    if top:
        f["cumple"][f"precio hasta {top}"] = B.F.VISTA[k]["precio"] <= top
        if B.F.VISTA[k]["precio"] > top:
            f["se_pasa_del_tope_por"] = B.F.VISTA[k]["precio"] - top
    return f


def fila_con_rubro(p, rv, top_fila, top_pedido):
    conc = _conceptos(p)
    duros = [c for c in conc if CONC[c]["tipo"] in FILTRAN]
    texto = " ".join([p.get("producto") or "", p.get("nombrado") or ""] + list(p.get("condiciones") or [])).strip()
    pref, excl = marcas(" ".join([p.get("nombrado") or ""] + list(p.get("condiciones") or [])), rv)
    top = top_fila or top_pedido
    rubro = [k for k in B.CLAVES if k[0] == rv and k[1] not in excl]
    exigidos = duros + (["tope"] if top_fila else [])

    def pasa(k, salvo=None):
        return all(_cumple(k, c) is not False for c in duros if c != salvo) \
            and (salvo == "tope" or not top_fila or B.F.VISTA[k]["precio"] <= top_fila)

    pool = [k for k in rubro if pasa(k)]
    notas = []
    if duros or excl or top_fila:
        hechos = [CONC[c]["nombre"] for c in duros] + ([f"precio hasta {top_fila}"] if top_fila else []) \
            + ([f"sin {', '.join(sorted(excl))}"] if excl else [])
        notas.append(f"el sistema filtro por {', '.join(hechos)}: cumplen {len(pool)} de {len(rubro)} del rubro")
    primero = []
    if not pool and exigidos:
        casi = [k for k in rubro if any(pasa(k, salvo=c) for c in exigidos)]
        notas.append("ninguna cumple todo lo pedido; van las que cumplen todo menos una cosa")
        pool = casi
        # Si lo unico que falla es el tope, las mas baratas que cumplen todo lo demas van primero: son las mas cercanas.
        if top_fila:
            primero = sorted([k for k in casi if pasa(k, salvo="tope")], key=lambda k: B.F.VISTA[k]["precio"])[:3]
    orden = p.get("orden") if p.get("orden") in _ORDENES else next((c for c in p.get("conceptos") or [] if c in _ORDENES), "")
    if orden:
        campo, sentido = _ORDENES[orden]
        ks = sorted([k for k in pool if B.F.VISTA[k].get(campo) is not None],
                    key=lambda k: (B.F.VISTA[k][campo] * (-1 if sentido == "desc" else 1), k))
        notas.append(f"el sistema ordeno todo lo que cumple por {campo}, "
                     f"{'de menor a mayor' if sentido == 'asc' else 'de mayor a menor'}")
        elegidas = [k for k in ks if k[1] in pref][:3] + [k for k in ks if k[1] not in pref][:3] if pref else ks[:6]
        elegidas = sorted(elegidas, key=ks.index)
    else:
        por_texto = [tuple(f["id"].split(" | ")) for f in B.buscar(texto, rv, cuantos=len(rubro) or 1)["filas"]] \
            if texto else sorted(pool, key=lambda k: B.F.VISTA[k]["precio"])
        rango = {k: i for i, k in enumerate(por_texto)}
        # Las preferencias ordenan: primero lo que las cumple, sin sacar lo demas.
        prefs = [c for c in conc if CONC[c]["tipo"] == "preferencia"]
        ks = sorted(pool, key=lambda k: (-sum(_cumple(k, c) is True for c in prefs), rango.get(k, len(rango))))
        elegidas = ([k for k in ks if k[1] in pref][:4] + [k for k in ks if k[1] not in pref])[:6] if pref else ks[:6]
    nombrado = B.n(p.get("nombrado") or "")
    modelo = " ".join(w for w in nombrado.split() if w not in {B.n(m) for m in pref | excl})
    frente = []
    if modelo:
        # El modelo nombrado: todas sus variantes, "NV2" trae 500GB, 1TB y 2TB, con cada palabra del nombre en el modelo,
        # pegada o separada; si ninguna calza literal, las dos mas parecidas por texto.
        ws = modelo.split()
        frente = [k for k in rubro if all(w in B.n(k[2]).replace(" ", "") or w in B.n(k[2]).split() for w in ws)][:4]
        if not frente:
            frente = [tuple(f["id"].split(" | ")) for f in B.buscar(p.get("nombrado"), rv, cuantos=3)["filas"]]
            frente = [k for k in frente if k[1] not in excl][:2]
    ks = list(dict.fromkeys(frente + primero + elegidas))[:CUANTOS]
    if top_pedido and not top_fila:
        notas.append(f"tope del pedido entero que dijo el cliente: {top_pedido}; el sistema controla la suma al final")
    elif top_fila:
        notas.append(f"tope de precio de esta fila: {top_fila}")
    # Lo pedido que el codigo no ato a ninguna columna, FICHA 120, D018 "resistente a golpes": se le dice a Luna que no es
    # dato comprobado, para que sea no_se_puede_confirmar y no no_hay. Las frases con plata o con una marca ya estan atadas.
    sueltas = [c for c in p.get("condiciones") or [] if not NU.leer(c, None) and not any(marcas(c, rv))]
    if sueltas:
        notas.append(f"lo que pidio y no es un dato que el sistema pueda comprobar: {'; '.join(sueltas)}")
    return {"opciones": [anotar(k, conc, pref, top) for k in ks], "nota": "; ".join(notas)}


def traer(mensaje, ficha):
    """({fila: {"opciones", "nota"}}, faq). La informacion 2 de cada fila y de la FAQ."""
    vivas = [p for p in ficha["productos"] if p.get("estado") != "descartado"]
    con_rubro = [p for p in vivas if p.get("rubro") and p.get("rubro") != "fuera"]
    top_pedido = tope([ficha["pedido"].get("presupuesto") or ""])
    out = {}
    for p in vivas:
        rv = B.n(p["rubro"].replace("rubro:", "").replace("_", " ")) if p in con_rubro else None
        rv = next((r for r in {k[0] for k in B.CLAVES} if B.n(r) == rv), None) if rv else None
        top_fila = tope(list(p.get("condiciones") or []))
        if rv:
            out[p["id"]] = fila_con_rubro(p, rv, top_fila or (top_pedido if len(con_rubro) == 1 else None),
                                          top_pedido if len(con_rubro) > 1 else None)
        else:
            texto = " ".join([p.get("producto") or "", p.get("nombrado") or ""] + list(p.get("condiciones") or [])).strip()
            r = B.buscar(texto or mensaje, "", cuantos=5)
            nota = "la tienda declara que no vende: " + ", ".join(r["no_vende"]) if r["no_vende"] else ""
            out[p["id"]] = {"opciones": r["filas"], "nota": nota}
    temas = [t.replace("tema:", "") for t in (ficha.get("turno") or {}).get("temas") or []]
    temas += [t["tema"] for t in O.faq(mensaje, 2)["temas"]]
    if ficha["pedido"].get("destino") or any(p.get("destino") for p in vivas):
        temas.append("costo_envio")
    faq = [{"tema": t, "respuesta": O._POR_TEMA[t]["respuesta"]} for t in dict.fromkeys(temas) if t in O._POR_TEMA]
    return out, faq


def ajustar(mensaje, productos, cantidades):
    """La cantidad sin decir es 1; y si el mensaje nombra un rubro una sola vez con una cantidad y la traduccion tiene una
    sola fila de ese rubro, va esa cantidad: "un par de auriculares" son 2, decision de Martin del 1-dic. Lo demas lo
    sigue marcando el validador. cantidades: [(posicion, n, rubro)] de `medir.cantidades`."""
    out = [dict(p) for p in productos]
    por_rubro = {}
    for _, n, r in cantidades:
        por_rubro.setdefault(B.n(r), []).append(n)
    for p in out:
        if p.get("estado") == "descartado" or not p.get("rubro") or p["rubro"] == "fuera":
            continue
        r = B.n(p["rubro"].replace("rubro:", "").replace("_", " "))
        mismas = [q for q in out if q.get("estado") != "descartado" and q.get("rubro") == p["rubro"]]
        if len(por_rubro.get(r, [])) == 1 and len(mismas) == 1:
            p["cantidad"] = por_rubro[r][0]
        if not p.get("cantidad"):
            p["cantidad"] = 1
    return out


CASOS = [
    # (descripcion, fila, rubro, lo que se controla)
    ("teclados con cable, los mas baratos: el primero es con cable y el mas barato de los con cable",
     {"id": "p", "producto": "teclados con cable", "rubro": "rubro:teclado", "nombrado": "", "conceptos": ["atributo:con_cable"],
      "condiciones": [], "orden": "orden:mas_barato"}, "teclado",
     lambda o: all(f["cumple"]["con cable"] for f in o["opciones"])),
    ("teclado inalambrico con orden: todos inalambricos, ninguno con cable",
     {"id": "p", "producto": "teclado", "rubro": "rubro:teclado", "nombrado": "", "conceptos": ["atributo:inalambrico"],
      "condiciones": ["de la misma marca que el mouse"], "orden": "orden:mas_barato"}, "teclado",
     lambda o: all(f["cumple"]["inalambrico"] for f in o["opciones"]) and o["opciones"][0]["modelo"] == "K380"),
    ("M170 gris: llega el M170 con el color anotado que no cumple",
     {"id": "p", "producto": "mouse Logitech M170", "rubro": "rubro:mouse", "nombrado": "Logitech M170",
      "conceptos": ["color:gris"], "condiciones": ["si hay"], "orden": ""}, "mouse",
     lambda o: o["opciones"][0]["modelo"] == "M170" and o["opciones"][0]["cumple"]["gris"] is False),
    ("mouse inalambrico Logitech, si no hay de otra marca: Logitech primero y tambien otras marcas, todos inalambricos",
     {"id": "p", "producto": "mouse inalambrico", "rubro": "rubro:mouse", "nombrado": "Logitech",
      "conceptos": ["atributo:inalambrico"], "condiciones": ["si no hay Logitech, que sea inalambrico de otra marca"],
      "orden": ""}, "mouse",
     lambda o: all(f["cumple"]["inalambrico"] for f in o["opciones"]) and o["opciones"][0]["marca"] == "Logitech"
     and any(f["marca"] != "Logitech" for f in o["opciones"])),
    ("que no sea Genius ni Logitech: ninguna de esas marcas",
     {"id": "p", "producto": "mouse", "rubro": "rubro:mouse", "nombrado": "", "conceptos": [],
      "condiciones": ["que no sea Genius ni Logitech"], "orden": ""}, "mouse",
     lambda o: o["opciones"] and all(f["marca"] not in ("Genius", "Logitech") for f in o["opciones"])),
    ("auriculares con microfono para ps5: todos cumplen las dos",
     {"id": "p", "producto": "auriculares", "rubro": "rubro:auriculares", "nombrado": "",
      "conceptos": ["atributo:con_microfono", "plataforma:ps5"], "condiciones": [], "orden": ""}, "auriculares",
     lambda o: all(all(x is True for x in f["cumple"].values()) for f in o["opciones"])),
    ("mouse inalambrico que no haga ruido: silencioso no es dato del mouse, no filtra; llega el M220 Silent",
     {"id": "p", "producto": "mouse", "rubro": "rubro:mouse", "nombrado": "", "conceptos": ["atributo:inalambrico",
      "atributo:silencioso"], "condiciones": ["chiquito", "que no haga ruido al hacer click"], "orden": ""}, "mouse",
     lambda o: any(f["modelo"] == "M220 Silent" for f in o["opciones"])
     and all(f["cumple"]["silencioso"] == SIN_DATO for f in o["opciones"])),
    ("monitor para oficina: la preferencia ordena y no se anota como exigida",
     {"id": "p", "producto": "monitor", "rubro": "rubro:monitor", "nombrado": "", "conceptos": ["preferencia:uso_oficina"],
      "condiciones": [], "orden": ""}, "monitor",
     lambda o: len(o["opciones"]) == 6 and all("uso oficina" not in f["cumple"] for f in o["opciones"])),
]

if __name__ == "__main__":
    mal = 0
    for desc, p, rv, ok in CASOS:
        o = fila_con_rubro(p, rv, None, None)
        bien = bool(ok(o))
        mal += not bien
        print("ok " if bien else "MAL", desc)
        if not bien:
            print("    ", o["nota"], [(f["modelo"], f["marca"], f["precio"], f["cumple"]) for f in o["opciones"]])
    print(f"{len(CASOS) - mal} de {len(CASOS)} casos")
    print(tope(["todo por no más de 600 mil"]), ajustar("", [{"rubro": "rubro:auriculares", "cantidad": 1, "estado": "pedido"},
                                                              {"rubro": "rubro:mouse", "cantidad": 0, "estado": "pedido"}],
                                                        [(1, 2, "auriculares")]))

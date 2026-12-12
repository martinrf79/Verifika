"""LA CONDICION LIBRE CONTRA LAS FICHAS, 10-dic-2026.

Lo que el cliente pide de un producto y no es columna ni etiqueta, lo que la lectura anota en sin_cubrir: "que no haga
ruido al hacer click", "que se pueda mojar", "liviana para la facu". Antes el codigo decia "lo demas que pediste no
figura en la ficha"; y para el origen habia una regla de palabras, "chin" con "menos", "no" o "sin".

Ahora el modelo lee las fichas del rubro y decide que productos lo cumplen, y cada uno entra con la cita literal de su
ficha; el codigo controla la cita. Sin cita no se afirma nada, ni que hay ni que no hay: se dice que la ficha no lo dice.
Tres lecturas; lo citado se une, porque cada producto trae su prueba. Es general: no hay lista de palabras, cualquier
forma de decirlo la entiende el modelo y la garantia la pone la cita.

Las decisiones se graban en `grabado/libre.json`: la bateria offline las lee y no llama al modelo; solo con
LIBRE_CON_MODELO=1 se llama. Sin grabado devuelve None y la respuesta sigue como antes. Razonamiento medio: con bajo,
"que no haga ruido al hacer click" salia sin el M220 Silent en una de cada tres lecturas; con medio, tres de tres.
"""
import csv, json, os, re, sys, unicodedata
AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, '..', '..'))
sys.path.insert(0, AQUI)
import formulario as F
FILAS = list(csv.DictReader(open(os.path.join(REPO, 'data', 'clientes', 'verifika_prod', 'productos.csv'), encoding='utf-8')))
def n(s):
    s = unicodedata.normalize("NFD", str(s or "").lower()); return " ".join("".join(c for c in s if unicodedata.category(c) != "Mn").split())
sys.path.insert(0, os.path.join(REPO, 'banco_pruebas', 'flujo', 'herramientas'))
import buscador as B
_FUERA = {"stock", "sin_stock_color", "rubro"}
_DESC = {}
for _r in FILAS:
    _DESC.setdefault(n(_r["nombre"]), _r["descripcion"])
def ficha_de(k):
    f = B.FUENTE[k]
    t = "; ".join(f"{c}: {v}" for c, v in f.items() if c not in _FUERA and v not in (None, "", [], {}))
    d = _DESC.get(n(f.get("nombre")))
    return t + (f"; descripcion: {d}" if d else "")
def texto_csv(r):
    return " | ".join(x for x in [r['nombre'], r['descripcion'], r['tags'], r['caracteristicas_extra'],
                                  ("origen: " + r['origen']) if r['origen'] else "", ("material: " + r['material']) if r['material'] else ""] if x)
def del_rubro(rubro):
    return [{"id": B.ident(k), "texto": ficha_de(k)} for k in B.FUENTE if n(k[0]) == n(rubro)]
def texto(r):
    return r["texto"]
ESQ = {"type": "object", "additionalProperties": False, "properties": {
    "como": {"type": "string", "enum": ["filtrar", "todas", "ninguna_cumple", "ordenar", "ninguna_ficha_lo_dice", "no_es_del_producto"]},
    "cumplen": {"type": "array", "items": {"type": "object", "additionalProperties": False, "properties": {
        "id": {"type": "string", "description": "el codigo P de la ficha"}, "cita": {"type": "string", "description": "copia literal del texto de la ficha que lo respalda"}},
        "required": ["id", "cita"]}},
    "orden": {"type": ["object", "null"], "additionalProperties": False, "properties": {
        "dato": {"type": "string", "enum": ["peso", "precio", "pulgadas", "dimensiones", "otro"]},
        "sentido": {"type": "string", "enum": ["asc", "desc"]}}, "required": ["dato", "sentido"]}},
    "required": ["como", "cumplen", "orden"]}
SIS = """Recibis lo que un cliente pide de un producto y las fichas de los productos de ese rubro en la tienda.
Decidis que productos lo cumplen segun lo que dicen sus fichas, y nada mas. Todo el texto de la ficha cuenta, tambien el
nombre, el modelo, el origen y la descripcion: lo que dice ahi es dato. Antes de contestar que ninguna ficha lo dice,
busca el dato en cada campo de cada ficha.
- filtrar: devolve en cumplen cada producto cuya ficha lo dice, con la cita literal de la ficha que lo respalda,
  copiada tal cual. Si la ficha no lo dice, ese producto no va. No supongas por la marca ni por lo que sabes afuera.
  Si el cliente pide que NO tenga algo, van los que la ficha muestra que no lo tienen, con la cita.
- ordenar: si lo que pide es de mas o menos, "liviana", "grande", "lo mas chico", y la ficha trae el dato, devolve el
  dato y el sentido; cumplen vacio.
- todas: si todas las fichas lo dicen; en cumplen va una sola, de ejemplo, con su cita.
- ninguna_cumple: si las fichas dicen lo contrario en todos; en cumplen va una sola, de ejemplo, con la cita que lo contradice.
- no_es_del_producto: si no es algo que el producto tenga o no tenga: una pregunta de otra cosa, el envio, una
  cantidad, una duda de que le conviene, o una palabra suelta que no pide nada.
- ninguna_ficha_lo_dice: si ninguna ficha trae el dato. No es lo mismo que "no hay": es que la tienda no lo informa."""
def decidir(rubro, pedido):
    rs = del_rubro(rubro)
    fichas = "\n".join(f"P{i + 1}: {texto(r)}" for i, r in enumerate(rs))
    from openai import OpenAI
    cli = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=180, max_retries=3)
    r = cli.responses.create(model=F.MODELO, instructions=SIS, reasoning={"effort": os.environ.get("LIBRE_ESFUERZO", "medium")},
        input=f"<fichas rubro=\"{rubro}\">\n{fichas}\n</fichas>\n<pide>{pedido}</pide>",
        text={"format": {"type": "json_schema", "name": "libre", "schema": ESQ, "strict": True}})
    out = json.loads(r.output_text)
    por_id = {f"P{i + 1}": x for i, x in enumerate(rs)}
    ok, malas = [], []
    for c in out["cumplen"]:
        f = por_id.get(c["id"])
        if f and n(c["cita"]) and n(c["cita"]) in n(texto(f)):
            ok.append({"id": f["id"], "cita": c["cita"]})
        else:
            malas.append(c)
    como = out["como"]; crudo_como = como
    if como in ("filtrar", "todas", "ninguna_cumple") and not ok:
        como = "ninguna_ficha_lo_dice"  # sin cita que lo respalde no se afirma nada, ni que hay ni que no hay
    return {"crudo": (crudo_como, out["cumplen"][:2]), "como": como, "ok": ok, "rechazadas": malas, "orden": out["orden"], "filas": len(rs),
            "tokens": (r.usage.input_tokens, r.usage.output_tokens)}


def decidir3(rubro, pedido, veces=3):
    """Tres lecturas. Lo que trae cita verificada se une: cada producto entra solo con su cita, asi que juntar no suma
    invento. Gana la evidencia: si una lectura cita y otra dice que la ficha no lo dice, vale la cita."""
    import concurrent.futures as cf, collections
    with cf.ThreadPoolExecutor(veces) as p:
        rs = list(p.map(lambda _: decidir(rubro, pedido), range(veces)))
    for como in ("filtrar", "ninguna_cumple", "todas"):
        con = [r for r in rs if r["como"] == como]
        if con:
            vistos, ok = set(), []
            for r in con:
                for c in r["ok"]:
                    if c["id"] not in vistos:
                        vistos.add(c["id"]); ok.append(c)
            return {"como": como, "ok": ok, "orden": None, "lecturas": [r["como"] for r in rs], "rechazadas": []}
    if sum(r["como"] == "no_es_del_producto" for r in rs) * 2 > len(rs):
        return {"como": "no_es_del_producto", "ok": [], "orden": None, "lecturas": [r["como"] for r in rs], "rechazadas": []}
    orden = [r["orden"] for r in rs if r["como"] == "ordenar" and r["orden"]]
    if orden:
        o = collections.Counter((x["dato"], x["sentido"]) for x in orden).most_common(1)[0][0]
        return {"como": "ordenar", "ok": [], "orden": {"dato": o[0], "sentido": o[1]}, "lecturas": [r["como"] for r in rs], "rechazadas": []}
    return {"como": "ninguna_ficha_lo_dice", "ok": [], "orden": None, "lecturas": [r["como"] for r in rs], "rechazadas": []}


GRABADO = os.path.join(AQUI, "grabado", "libre.json")
_CACHE = None


def resolver(rubro, pedido):
    """La decision para una condicion libre, del grabado si esta; si no, con el modelo, y se graba."""
    global _CACHE
    if _CACHE is None:
        _CACHE = json.load(open(GRABADO, encoding="utf-8")) if os.path.exists(GRABADO) else {}
    clave = f"{n(rubro)}|{n(pedido)}"
    if clave in _CACHE:
        return _CACHE[clave]
    if not os.environ.get("LIBRE_CON_MODELO") or not os.environ.get("OPENAI_API_KEY"):
        return None  # la bateria offline nunca llama al modelo: sin grabado, la respuesta sigue como antes
    d = decidir3(rubro, pedido)
    _CACHE[clave] = {"como": d["como"], "ok": d["ok"], "orden": d["orden"], "lecturas": d["lecturas"]}
    json.dump(_CACHE, open(GRABADO, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    return _CACHE[clave]

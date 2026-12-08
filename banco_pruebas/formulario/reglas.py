"""LAS REGLAS QUE SE CONTROLAN SOLAS, FICHA 129, 8-dic-2026.

Sobre cada lectura grabada de Luna, el codigo arma la respuesta y estas reglas la controlan contra la fuente, sin oros
escritos antes. Cada regla devuelve hallazgos: (regla, peso, detalle). Peso "mal" es un error; "gris" va a revision a
mano.

    python3 banco_pruebas/formulario/reglas.py                    # los 300 del recorrido, con el codigo de hoy
    python3 banco_pruebas/formulario/reglas.py --codigo 97f8996   # lo mismo con respuesta.py de ese commit
    python3 banco_pruebas/formulario/reglas.py --piloto           # el piloto: contra la revision a mano de la tanda 1
    python3 banco_pruebas/formulario/reglas.py --todo             # las 2.298 lecturas grabadas
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, AQUI)

import recorrido as RC  # noqa: E402
import respuesta as R  # noqa: E402

B = R.B
O = R.O


def _respuesta_de(commit):
    """respuesta.py de un commit, cargado aparte, para medir las reglas contra el codigo de antes."""
    if not commit:
        return R
    codigo = subprocess.run(["git", "show", f"{commit}:banco_pruebas/formulario/respuesta.py"], cwd=REPO,
                            capture_output=True, text=True, check=True).stdout
    ruta = os.path.join(AQUI, f"_respuesta_{commit}.py")  # al lado, para que encuentre el repo; se borra al cargar
    open(ruta, "w", encoding="utf-8").write(codigo)
    try:
        spec = importlib.util.spec_from_file_location(f"respuesta_{commit}", ruta)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        os.remove(ruta)
    return mod


def _ids(res):
    return [i for b in res["bloques"] if b.get("tipo") == "producto" for i in b.get("elegidos") or []]


def _nombre(i):
    k = R._clave(i)
    return f"{k[1]} {k[2]}"


def _medios_que_toma():
    return B.n(R.faq_texto(O._POR_TEMA["formas_pago"]))


# ---------------------------------------------------------------- las reglas

def r_compatibilidad(form, res, cliente):
    """Lo que se ofrece para otra linea, depende_de, tiene que ir con ella; y nada del pedido o la propuesta choca."""
    out = []
    lineas = {x.get("n"): x for x in form.get("lineas") or []}
    ofrecidos = _ids(res) + [p["id"] for p in res["estado"].get("propuesta") or []] + \
        [p["id"] for p in res["estado"].get("pedido") or []]
    for x in lineas.values():
        base = lineas.get(x.get("depende_de"))
        if not base:
            continue
        de_base = [i for i in ofrecidos + list(res["estado"].get("ofrecidos") or []) if B.n(R._clave(i)[0]) == B.n(base.get("rubro"))]
        de_esta = [i for i in ofrecidos if B.n(R._clave(i)[0]) == B.n(x.get("rubro"))]
        for i in de_esta:
            motivo = R._choca(i, de_base) if hasattr(R, "_choca") else _choca(i, de_base)
            if motivo:
                out.append(("compatibilidad", "mal", f"{_nombre(i)} no va con lo de la linea {base.get('n')}: {motivo}"))
    return out


def _choca(id_, con):
    from app.core import compatibilidad as C
    a = R._clave(id_)
    for j in con:
        b = R._clave(j)
        if a[0] == b[0]:
            continue
        pa = {"marca": a[1], "modelo": a[2], "categoria": a[0], "nombre": B.FUENTE[a]["nombre"]}
        pb = {"marca": b[1], "modelo": b[2], "categoria": b[0], "nombre": B.FUENTE[b]["nombre"]}
        v, motivo = C.evaluar_par(pb, pa, B.TIENDA)
        if v == "incompatible":
            return motivo or "incompatible"
    return None


def r_pago(form, res, cliente):
    """No se anota un medio que la tienda no toma, y la respuesta no dice las dos cosas."""
    out = []
    toma = _medios_que_toma()
    genericas = {"tarjeta", "credito", "debito", "pago", "pagos", "con", "por"}
    for p in res["estado"].get("pago") or []:
        palabras = [m for m in B.n(p.get("medio")).split() if len(m) > 3 and m not in genericas]
        if palabras and not all(m in toma for m in palabras):
            out.append(("pago", "mal", f"anotado un medio que no se toma: {p.get('medio')}"))
    if "Pago anotado" in res["texto"] and "no figura" in res["texto"]:
        out.append(("pago", "mal", "anota y dice que no figura"))
    return out


def r_repregunta(form, res, cliente):
    """No se pregunta lo que ya se contesto ni lo que el cliente ya dijo."""
    out = []
    preg = res.get("pregunta") or ""
    contestado = " ".join(B.n(t.get("puntual") or "") for t in form.get("tienda") or []
                          if t.get("tema") in {b.get("tema") for b in res["bloques"]})
    for x in re.findall(r"«([^»]+)»", preg):
        if B.n(x) and B.n(x) in contestado:
            out.append(("repregunta", "mal", f"pregunta por «{x}», que ya contesto un tema"))
    if "proporción" in preg and len([p for p in form.get("pago") or [] if p.get("porcentaje")]) > 1:
        out.append(("repregunta", "mal", "pregunta la proporcion que el cliente ya dio"))
    return out


def r_duda_perdida(form, res, cliente):
    """Una duda de Luna sobre el pedido, no sobre el esquema, tiene que llegar a la pregunta o estar resuelta."""
    out = []
    preg = B.n(res.get("pregunta") or "")
    contestado = " ".join(B.n(t.get("puntual") or "") for t in form.get("tienda") or []
                          if t.get("tema") in {b.get("tema") for b in res["bloques"]})
    for d in form.get("dudas") or []:
        frags = re.findall(r"«([^»]+)»", d)
        if frags and all(B.n(x) in contestado for x in frags):
            continue  # la duda era sobre algo que un tema ya contesto
        if d in ("hay cosas sin destino", "las lecturas no coinciden") or d.startswith(("no hay acuerdo", "dijo ",
                                                                                         "no alcanzan", "no queda")):
            continue
        if any(w in B.n(d) for w in ("esquema", "formulario", "casilla", "campo", "linea")):
            continue
        claves = [w for w in re.findall(r"[a-z]{5,}", B.n(d))][:6]
        if claves and sum(w in preg for w in claves) < max(1, len(claves) // 3):
            out.append(("duda perdida", "mal", d[:120]))
    return out


def r_al_azar(form, res, cliente):
    """Un producto elegido para una linea sin rubro, sin condicion, sin nombre y sin orden es al azar."""
    out = []
    for x in form.get("lineas") or []:
        if x.get("rubro") == "cualquiera" and not x.get("nombrado") and not (x.get("orden") or {}).get("campo") \
                and not [c for c in x.get("condiciones") or [] if c.get("campo") not in ("otra", None)] \
                and not x.get("de_lo_ofrecido") \
                and any(b.get("tipo") == "producto" and b.get("n") == x.get("n") and b.get("elegidos") for b in res["bloques"]):
            out.append(("al azar", "mal", "elige un producto para una linea vacia"))
    return out


def r_repetido(form, res, cliente):
    """El mismo dato del mismo producto dicho dos veces: "Redragon Zeus X, Marca Redragon de China" por la consulta y
    otra vez por el texto aparte."""
    ids = list(dict.fromkeys(_ids(res) + [o for b in res["bloques"] for o in b.get("opciones") or []]))
    for i in ids:
        dichos = [B.n(x) for x in re.findall(re.escape(_nombre(i)) + r", ([^;]{8,60})", res["texto"])]
        dobles = {x for x in dichos if dichos.count(x) > 1}
        if dobles:
            return [("repetido", "mal", f"{_nombre(i)}: {sorted(dobles)[0][:50]}")]
    return []


def r_plazo(form, res, cliente):
    """Con el destino dicho, el plazo es el de ese destino, no el texto entero."""
    destino = [x.get("destino") for x in form.get("lineas") or [] if x.get("destino")] or \
        ([cliente] if re.search(r"\ba (rosario|cordoba|mendoza|salta|tucuman)\b", B.n(cliente)) else [])
    if destino and "CABA y GBA 2 a 3" in res["texto"] and "Interior 4 a 7" in res["texto"]:
        return [("plazo", "gris", "el plazo no mira el destino dicho")]
    return []


def r_fuente_por_rubro(form, res, cliente):
    """Un dato de la ficha que es igual en todo un rubro grande es sospechoso de estar puesto por rubro: va a mano."""
    out = []
    for i in _ids(res) + [o for b in res["bloques"] for o in b.get("opciones") or []]:
        k = R._clave(i)
        for campo in ("material",):
            if campo in res["texto"].lower() or campo in B.n(cliente):
                vals = {str(f.get(campo)) for kk, f in B.FUENTE.items() if kk[0] == k[0]}
                n = sum(1 for kk in B.FUENTE if kk[0] == k[0])
                if len(vals) == 1 and n >= 8 and vals - {"", "None"}:
                    out.append(("fuente por rubro", "mal", f"{campo} igual en los {n} de {k[0]}"))
    mostrados = {R._clave(i)[0] for i in _ids(res) + [o for b in res["bloques"] for o in b.get("opciones") or []]}
    for x in form.get("lineas") or []:
        for c in x.get("condiciones") or []:
            if c.get("campo") != "material":
                continue
            for rub in ([x["rubro"]] if x.get("rubro") not in ("cualquiera", None) else []) + sorted(mostrados):
                vals = {str(f.get("material")) for kk, f in B.FUENTE.items() if kk[0] == rub}
                if len(vals) == 1 and vals - {"", "None"}:
                    out.append(("fuente por rubro", "mal", f"material igual en todo {rub}"))
    return out[:1]


def r_verificador(form, res, cliente):
    """El verificador del bot vivo: lo que dice el texto, contra las filas mostradas, la FAQ y el mensaje."""
    from app.core.flujo import verificador as V
    ids = list(dict.fromkeys(_ids(res) + [o for b in res["bloques"] for o in b.get("opciones") or []]
                             + [p["id"] for p in res["estado"].get("propuesta") or []]
                             + [p["id"] for p in res["estado"].get("pedido") or []]))
    fuente = json.dumps([B.FUENTE[R._clave(i)] for i in ids if R._clave(i) in B.FUENTE], ensure_ascii=False, default=str)
    fuente += " " + cliente + " " + " ".join(b["texto"] for b in res["bloques"] if b.get("tipo") in ("faq", "cuentas", "envio"))
    pegados = [b["texto"] for b in res["bloques"] if b.get("tipo") in ("faq", "cuentas", "envio", "pago")]
    try:
        hall = V.verificar(res["texto"], fuente, B.TIENDA, pegados)
    except Exception as e:  # noqa: BLE001
        return [("verificador", "gris", f"no corrio: {e}")]
    return [("verificador " + c, "gris", str(d)[:100]) for c, d in hall]


def _raiz(w):
    w = B.n(w)
    w = w[:-2] if w.endswith("es") and len(w) > 5 else w[:-1] if w.endswith("s") else w
    return w[:-1] if w[-1:] in "aeo" and len(w) > 4 else w


def r_no_hay_falso(form, res, cliente):
    """Si el codigo dice que no tiene un rubro con un valor, la fuente lo confirma: ningun producto del rubro tiene ese
    valor, buscado por la raiz de la palabra y sin la lista de la tienda."""
    out = []
    for x in form.get("lineas") or []:
        rub = x.get("rubro")
        if not rub or rub in ("cualquiera", "fuera") or f"No tengo {rub} con" not in res["texto"]:
            continue
        for c in x.get("condiciones") or []:
            campo, v = c.get("campo"), c.get("valor")
            if c.get("niega") or not v or campo not in (B.LISTAS + B.TEXTOS) or campo in ("otra", "uso"):
                continue
            r = _raiz(str(v).split()[0])
            hay = [k for k, f in B.FUENTE.items() if B.n(k[0]) == B.n(rub)
                   and r in " ".join(_raiz(w) for w in B.n(json.dumps(f.get(campo), ensure_ascii=False)).split())]
            if hay and f"con {campo}" in res["texto"]:
                out.append(("no hay falso", "mal", f"dice que no tiene {rub} con {campo} {v}; la fuente tiene {len(hay)}"))
    return out


def r_marca(form, res, cliente):
    """Lo que se elige para una linea con marca pedida es de esa marca."""
    out = []
    for x in form.get("lineas") or []:
        marcas = [m.strip() for c in x.get("condiciones") or [] if c.get("campo") == "marca"
                  and not c.get("niega") and c.get("valor") for m in re.split(r" o |/|,| y ", B.n(c["valor"]))]
        nom = B.n(x.get("nombrado") or "")
        todas = {B.n(kk[1]) for kk in B.CLAVES}
        if nom in todas:  # lo nombrado es solo una marca: "2 SSD Western Digital"; con modelo es una referencia
            marcas.append(nom)
        if not marcas or not x.get("rubro"):
            continue
        mismas = [y for y in form.get("lineas") or [] if B.n(y.get("rubro") or "") == B.n(x["rubro"])]
        for b in res["bloques"]:
            if b.get("tipo") != "producto":
                continue
            if x.get("n") is not None and b.get("n") != x.get("n"):
                continue
            if x.get("n") is None and (len(mismas) > 1 or B.n(b.get("rubro") or "") != B.n(x["rubro"])):
                continue  # lecturas viejas sin numero de linea: solo si la linea es la unica de su rubro
            for i in b.get("elegidos") or []:
                if not any(m.startswith(B.n(R._clave(i)[1])) for m in marcas):  # "asus rog strix" es Asus
                    out.append(("marca", "mal", f"pidio {marcas[0]} y sale {_nombre(i)}"))
    return out[:1]


def r_no_vendemos_falso(form, res, cliente):
    """"X: no lo vendemos" con X que la tienda tiene por nombre es mentirle al cliente y perder la venta."""
    out = []
    for b in res["bloques"]:
        if b.get("tipo") != "no_vendemos":
            continue
        que = b["texto"].split(": no lo vendemos")[0]
        if R.lo_tiene(que) if hasattr(R, "lo_tiene") else None:
            out.append(("no vendemos falso", "mal", f"dice que no vende {que} y la tienda lo tiene"))
    return out


# r_verificador no entra: el verificador vivo lee el catalogo de Firestore y el banco corre sin credenciales
REGLAS = [r_compatibilidad, r_pago, r_repregunta, r_duda_perdida, r_al_azar, r_repetido, r_plazo, r_fuente_por_rubro,
          r_no_hay_falso, r_marca, r_no_vendemos_falso]


def controlar(form, res, cliente):
    out = []
    for r in REGLAS:
        out += r(form or {}, res, cliente)
    return out


# ---------------------------------------------------------------- correr

def correr(commit=None, solo=None):
    """Los procesos del recorrido con el respuesta.py de hoy o de un commit; devuelve [(n, mensaje, lectura, hallazgos)]."""
    mod = _respuesta_de(commit)
    global R
    guardado, R = R, mod
    try:
        reales, gs = RC.elegir()
        out = []
        for corrida in ("RA1", "RA2", "RA3"):
            leidas = {d["clave"]: d.get("formulario") for d in RC._grabado(corrida)}
            for clave, m in reales.items():
                if solo and clave not in solo:
                    continue
                form = leidas.get(clave) or {"lineas": [], "dudas": ["las lecturas no coinciden"]}
                res = mod.armar(form)
                out.append((clave, corrida, controlar(form, res, m.split("AHORA ESCRIBE:")[-1]), res["texto"]))
        if not solo:
            for corrida in ("M1", "M2", "M3"):
                charla, estado = None, None
                for d in RC._grabado(corrida):
                    if d["charla"] != charla:
                        charla, estado = d["charla"], mod.estado_vacio()
                    form = d["formulario"] or {"lineas": [], "dudas": ["las lecturas no coinciden"]}
                    res = mod.armar(form, estado)
                    estado = res["estado"]
                    out.append((f"{d['charla']} t{d['turno']}", corrida, controlar(form, res, d["cliente"]), res["texto"]))
            for corrida in ("G1L1", "G1L2", "G1L3"):
                leidas = {d["clave"]: d.get("formulario") for d in RC._grabado(corrida)}
                for clave, m in gs.items():
                    form = leidas.get(clave) or {"lineas": [], "dudas": ["las lecturas no coinciden"]}
                    res = mod.armar(form)
                    out.append((clave, corrida, controlar(form, res, m), res["texto"]))
        return out
    finally:
        R = guardado


SUELTAS = ("RA1", "RA2", "RA3", "R1", "R2", "R3", "L1", "L2", "L3", "RC", "G1L1", "G1L2", "G1L3", "G1A1", "G1A2", "G1C")
CHARLAS = ("M1", "M2", "M3", "V1")


def correr_todo():
    """Todas las lecturas grabadas: los mensajes sueltos de cada corrida y las charlas turno a turno. El texto del
    cliente sale de formulario.mensajes() para los reales y de casos/G1.json para los generados."""
    import formulario as F
    reales = {k: m.split("AHORA ESCRIBE:")[-1] for k, m in F.mensajes().items()}
    gs = {c["clave"]: c["mensaje"] for c in json.load(open(os.path.join(AQUI, "casos", "G1.json"), encoding="utf-8"))}
    out = []
    for corrida in SUELTAS:
        for d in RC._grabado(corrida):
            form = d.get("formulario") or {"lineas": [], "dudas": ["las lecturas no coinciden"]}
            res = R.armar(form)
            cli = reales.get(d["clave"]) or gs.get(d["clave"]) or ""
            out.append((d["clave"], corrida, controlar(form, res, cli), res["texto"]))
    for corrida in CHARLAS:
        charla, estado = None, None
        for d in RC._grabado(corrida):
            if d["charla"] != charla:
                charla, estado = d["charla"], R.estado_vacio()
            form = d["formulario"] or {"lineas": [], "dudas": ["las lecturas no coinciden"]}
            res = R.armar(form, estado)
            estado = res["estado"]
            out.append((f"{d['charla']} t{d['turno']}", corrida, controlar(form, res, d["cliente"]), res["texto"]))
    return out


# Lo que encontro la revision a mano de la tanda 1, recorrido/REVISION.md: mal o repregunta innecesaria antes de los
# arreglos, commit 97f8996. M4 RA1 y RA2 son del modelo, el rubro perdido: las reglas solo pueden ver la fuente.
# M6 RA1 es del modelo y no se puede ver sin oro: queda fuera de lo que se le pide al piloto.
PILOTO_MAL = {("P123|5", "RA1"), ("P123|5", "RA2"), ("P123|5", "RA3"), ("K20|0", "RA2"), ("K20|0", "RA3"),
              ("P133|7", "RA1"), ("P133|7", "RA2"), ("P133|7", "RA3"), ("P136|6", "RA2"),
              ("D015|0", "RA1"), ("D015|0", "RA2"), ("D015|0", "RA3"),
              ("P129|2", "RA1"), ("P129|2", "RA2"), ("P129|2", "RA3")}
PILOTO_FUERA = {("P136|6", "RA1")}
TANDA1 = ["P123|5", "P131|9", "K20|0", "P133|7", "P067|0", "P136|6", "P129|2", "D017|0", "D015|0"]


def piloto():
    for etiqueta, commit in (("antes, 97f8996", "97f8996"), ("hoy", None)):
        filas = correr(commit, solo=TANDA1)
        cazadas = {(m, l) for m, l, h, _ in filas if any(p == "mal" for _, p, _ in h)}
        print(f"\n== {etiqueta}")
        for m, l, h, _ in filas:
            marca = "MAL " if (m, l) in cazadas else "ok  "
            print(f"  {marca}{m} {l}: " + "; ".join(f"{r}: {d}" for r, p, d in h if p == "mal")
                  + ("  gris: " + "; ".join(f"{r}: {d}" for r, p, d in h if p == "gris") if any(p == "gris" for _, p, _ in h) else ""))
        if commit:
            faltan = PILOTO_MAL - cazadas
            print(f"  a mano {len(PILOTO_MAL)}, cazadas {len(PILOTO_MAL & cazadas)}, se escapan {sorted(faltan)}, "
                  f"de mas {sorted(cazadas - PILOTO_MAL - PILOTO_FUERA)}")
        else:
            print(f"  marcadas hoy {len(cazadas)}: {sorted(cazadas)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--piloto" in a:
        piloto()
    else:
        filas = correr_todo() if "--todo" in a else correr(a[a.index("--codigo") + 1] if "--codigo" in a else None)
        mal = [f for f in filas if any(p == "mal" for _, p, _ in f[2])]
        gris = [f for f in filas if f not in mal and f[2]]
        print(f"{len(filas)} procesos: mal {len(mal)}, gris {len(gris)}, limpios {len(filas) - len(mal) - len(gris)}")
        for m, l, h, _ in mal:
            print(f"  {m} {l}: " + "; ".join(f"{r}: {d}" for r, p, d in h if p == "mal"))

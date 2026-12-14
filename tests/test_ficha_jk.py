"""LOS CINCO DEFECTOS DE LA FICHA 134, CONTROLADOS POR EL FLUJO ENTERO, 14-dic-2026. Sin modelo y sin gasto.

Pedido de Martin: lo arreglado no vuelve. Todo entra por la puerta de WhatsApp, `app.main._process_and_reply_whatsapp`,
con `banco_pruebas/diagnostico_13dic/diag.py`; lo unico reemplazado es la lectura de Luna:

1. Las 31 charlas J y K de `vara_58.json`, con las lecturas escritas por Claude, `lecturas_claude.json`. Cada lectura
   vale para la entrada contra la que se escribio, `entradas_claude.json`: si un cambio del codigo cambia lo que recibe
   Luna en un turno, el test falla en ese turno y la lectura se revisa con `ver_cambio.py` y `aceptar.py`.
2. Una charla corta por cada defecto, armada aca, para los que ninguna J ni K despierta.

Sobre cada turno de las dos tandas se controlan las cinco propiedades, mirando los datos que grabo el flujo y no el texto
armado a mano: cada unidad de comprar termina en el pedido o en una pregunta; comprar N con orden da N productos o dice
cuantos hay; un destino escrito de dos formas es uno; un listar con filtro sobre un rubro ya mostrado contesta por lo ya
mostrado; no se cierra con una parte del pago sin medio o que no suma el total.
"""
import json
import os
import subprocess
import sys

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(AQUI)
DIAG = os.path.join(REPO, "banco_pruebas", "diagnostico_13dic")
sys.path.insert(0, REPO)

from app.core.formulario.ficha_base import RUBROS, n  # noqa: E402


def _correr(tmp_path, ids, vara=None, lecturas=None):
    salida = tmp_path / "diag.jsonl"
    env = dict(os.environ, FICHA_LECTURA="claude", DIAG_SALIDA=str(salida))
    if vara:
        env["DIAG_VARA"] = vara
    if lecturas:
        env["DIAG_LECTURAS"] = lecturas
    r = subprocess.run([sys.executable, "diag.py", "test", ",".join(ids)], cwd=DIAG, env=env, capture_output=True,
                       text=True, timeout=600)
    corte = [x for x in r.stdout.splitlines() if x.startswith(("CAMBIO", "FALTA"))]
    assert not corte, f"la corrida paro en {corte}: la entrada de Luna cambio, revisar con ver_cambio.py"
    assert r.returncode == 0 and "FIN" in r.stdout, r.stdout[-2000:] + r.stderr[-2000:]
    filas = [json.loads(x) for x in open(salida, encoding="utf-8")]
    # la funcion real del bot contesto cada turno, sin caer al respaldo, y el log de cada uno dice lo que leyo Luna y lo
    # que puso el codigo: es lo que separa en produccion una falla de Luna de una del codigo
    log = [json.loads(x) for x in (r.stdout + r.stderr).splitlines() if x.startswith("{") and '"event"' in x]
    assert not [e for e in log if e["event"] in ("formulario_error", "whatsapp_processing_error")]
    fichas = [e for e in log if e["event"] == "ficha_turno"]
    frenados = [e for e in log if e["event"] == "antijailbreak_bloqueo"]  # K14: no llega a la ficha, y esta bien
    assert len(fichas) + len(frenados) == len(filas) and all(e.get("lectura") and e.get("bloques") and e.get("mensaje") for e in fichas)
    return filas


# ---------------------------------------------------------------- las cinco propiedades, sobre lo que grabo el flujo

def _lectura(f):
    return next((c["salida"] for c in f.get("llamadas") or [] if c["modo"] == "ficha"), {})


def _mostrado_antes(f):
    ent = next((c["entrada_sin_tienda"] for c in f.get("llamadas") or [] if c["modo"] == "ficha"), "")
    sec = ent.split("<mostrado>", 1)[-1].split("</mostrado>", 1)[0]
    return [x.split(": ", 1)[1].rsplit(", $", 1)[0] for x in sec.splitlines() if x.startswith("M")]


def violaciones(f):
    """Lo que el turno rompe de las cinco propiedades. Devuelve una lista de textos; vacia si el turno las cumple."""
    lec, out = _lectura(f), []
    pedido = {r.get("producto") for r in f.get("pedido") or []}
    cambiadas = {o.get("linea") for o in lec.get("operaciones") or [] if o.get("op") == "cambiar"}
    for l in lec.get("lineas") or []:
        res = (f.get("resultados") or {}).get(l["id"]) or {}
        unidades = any(int(r.get("cantidad") or 0) > 0 for r in l.get("reparto") or [])
        duda = l.get("aclarar") and (l.get("nombrados") or l.get("mostrados") or not unidades)
        if duda and l["tipo"] == "comprar" and "?" not in f["leyo"]:
            out.append(f"1 {l['id']}: la compra en duda no se pregunto")
        if l["tipo"] == "comprar" and l.get("rubro") in RUBROS and not l.get("condicion") and l["id"] not in cambiadas \
                and not duda:
            # 1. cada unidad de comprar termina en el pedido o en una pregunta del turno
            if res.get("ks") and not set(res["ks"]) <= pedido:
                out.append(f"1 {l['id']}: elegido {res['ks']} y no esta en el pedido")
            # con su rubro, la compra se busca siempre, aunque traiga algo para aclarar: sin producto, se dice por que
            if not res.get("ks") and not any(x in f["leyo"] for x in ("No tengo", "no encontré", "No encontré",
                                                                       "no lo tengo", "más de un modelo")):
                out.append(f"1 {l['id']}: la compra no quedo en el pedido ni se dijo por que")
            # 2. comprar N con orden da N productos, o dice cuantos encontro
            if l.get("orden") and (l.get("cuantos") or 1) > 1 and len(res.get("ks") or []) != l["cuantos"] \
                    and "Pediste" not in f["leyo"]:
                out.append(f"2 {l['id']}: pidio {l['cuantos']} y anoto {len(res.get('ks') or [])}")
        # 4. listar con filtro sobre un rubro ya mostrado contesta por lo ya mostrado
        if l["tipo"] == "listar" and l.get("filtros") and not l.get("orden") and not l.get("cuantos") \
                and not l.get("mostrados") and not l.get("nombrados") and l.get("rubro") in RUBROS \
                and any(n(m.split(" | ")[0]) == n(l["rubro"]) for m in _mostrado_antes(f)) \
                and "De los que ya te mostré" not in f["leyo"]:
            out.append(f"4 {l['id']}: no contesta por lo ya mostrado")
    # 3. un destino escrito de dos formas es uno
    formas = {}
    for r in f.get("pedido") or []:
        if r.get("destino"):
            formas.setdefault(n(r["destino"]), set()).add(r["destino"])
    out += [f"3 destino escrito de varias formas: {sorted(v)}" for v in formas.values() if len(v) > 1]
    # 5. no se cierra con el pago incompleto
    if "Pedido confirmado" in f["leyo"]:
        partes = [p for p in f.get("pago") or [] if p.get("porcentaje")]
        if partes and (any(not p.get("medio") for p in partes) or abs(sum(p["porcentaje"] for p in partes) - 100) > .01):
            out.append(f"5 cerro con el pago incompleto: {partes}")
    return out


# ---------------------------------------------------------------- las J y las K

def test_las_j_y_las_k_por_whatsapp_cumplen_las_cinco_propiedades(tmp_path):
    ids = open(os.path.join(DIAG, "ids_jk.txt")).read().split()[0].split(",")
    filas = _correr(tmp_path, ids)
    assert len(filas) == 60, len(filas)
    malos = {f"{f['id']} t{f['turno'] + 1}": v for f in filas for v in [violaciones(f)] if v}
    print(f"\n{len(filas)} turnos de {len(ids)} charlas, {len(filas) - len(malos)} sin violaciones")
    assert not malos, malos
    por = {(f["id"], f["turno"]): f for f in filas}
    # los turnos donde se vieron los defectos en c1, con lo que el cliente lee ahora
    assert "Kingston Fury Beast" in por[("K20", 0)]["leyo"]                      # 1
    assert sum(1 for r in por[("K01", 0)]["pedido"]) == 4                         # 2
    assert "concordia:" not in por[("K21", 1)]["leyo"]                            # 3
    assert "HyperX Cloud II" in por[("K10", 3)]["leyo"]                           # 4
    assert "Pedido confirmado" not in por[("K21", 4)]["leyo"]                     # 5, frena por el destino


# ---------------------------------------------------------------- una charla corta por defecto

def _linea(i, frase, tipo, rubro, **k):
    base = {"id": i, "frase": frase, "reescrita": frase, "tipo": tipo, "rubro": rubro, "nombrados": [], "mostrados": [],
            "depende_de": None, "filtros": [], "orden": None, "cuantos": None, "datos": [], "dato_dicho": None,
            "temas": [], "equipo_del_cliente": None, "reparto": [], "condicion": None, "aclarar": None}
    return dict(base, **k)


def _lec(lineas=(), ops=(), pago=(), nombre=None, cerrar=False):
    return {"lineas": list(lineas), "operaciones": list(ops), "pago": list(pago), "nombre_cliente": nombre,
            "tope": None, "quiere_cerrar": cerrar, "total_anunciado": None}


def _filtro(campo, valor):
    return {"campo": campo, "valor": valor, "min": None, "max": None, "niega": False, "preferente": False}


ASC = {"campo": "precio", "sentido": "asc"}
CORTAS = {
    # 1: la compra con algo para aclarar queda anotada, y la pregunta va
    "Z1": [("dos mouse y algo para el escritorio", _lec([_linea(
        "L1", "dos mouse", "comprar", "mouse", reparto=[{"cantidad": 2, "destino": None}],
        aclarar="¿Qué querés para el escritorio?")]))],
    # 1, el otro lado: sin unidades dichas, la duda es si lo quiere, y no se anota
    "Z1B": [("y un teclado tambien?", _lec([_linea("L1", "un teclado", "comprar", "teclado",
                                                    aclarar="¿Querés que sume un teclado?")]))],
    # 2: los tres mouse mas baratos son tres productos
    "Z2": [("anotame los tres mouse mas baratos", _lec([_linea(
        "L1", "los tres mouse mas baratos", "comprar", "mouse", orden=ASC, cuantos=3,
        reparto=[{"cantidad": 1, "destino": None}])]))],
    # 3: Rosario, rosario y ROSARIO son un destino, por comprar y por la operacion destino
    "Z3": [("un mouse para Rosario", _lec([_linea("L1", "un mouse para Rosario", "comprar", "mouse",
                                                  reparto=[{"cantidad": 1, "destino": "Rosario"}])])),
           ("y un teclado para rosario", _lec([_linea("L1", "un teclado para rosario", "comprar", "teclado",
                                                      reparto=[{"cantidad": 1, "destino": "rosario"}])])),
           ("el teclado mandalo a ROSARIO", _lec(ops=[{"op": "destino", "renglon": 2, "cantidad": None,
                                                       "destino": "ROSARIO", "linea": None,
                                                       "frase": "el teclado mandalo a ROSARIO"}]))],
    # 4: "alguno tiene microfono?" despues de ver auriculares contesta por los que vio
    "Z4": [("que auriculares tenes", _lec([_linea("L1", "que auriculares tenes", "listar", "auriculares")])),
           ("alguno tiene microfono?", _lec([_linea("L1", "alguno tiene microfono?", "listar", "auriculares",
                                                    filtros=[_filtro("microfono", "si")])]))],
    # 5: con una parte del pago sin medio no se cierra; con los dos medios, si
    "Z5": [("un mouse para Rosario, a nombre de Ana, mitad transferencia y mitad no se, cerralo",
            _lec([_linea("L1", "un mouse para Rosario", "comprar", "mouse",
                         reparto=[{"cantidad": 1, "destino": "Rosario"}])],
                 pago=[{"medio": "transferencia", "porcentaje": 50}, {"medio": None, "porcentaje": 50}],
                 nombre="Ana", cerrar=True)),
           ("la otra mitad con tarjeta, cerralo",
            _lec(pago=[{"medio": "transferencia", "porcentaje": 50}, {"medio": "tarjeta", "porcentaje": 50}],
                 cerrar=True))],
}


def test_una_charla_corta_por_defecto_por_whatsapp(tmp_path):
    vara = {"charlas": [{"id": i, "clase": "FICHA_134", "turnos": [{"texto": t} for t, _ in ts]}
                        for i, ts in CORTAS.items()]}
    lec = {f"{i} t{j + 1}": l for i, ts in CORTAS.items() for j, (_, l) in enumerate(ts)}
    (tmp_path / "vara.json").write_text(json.dumps(vara, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "lecturas_cortas.json").write_text(json.dumps(lec, ensure_ascii=False), encoding="utf-8")
    filas = _correr(tmp_path, list(CORTAS), str(tmp_path / "vara.json"), str(tmp_path / "lecturas_cortas.json"))
    por = {(f["id"], f["turno"]): f for f in filas}
    malos = {f"{f['id']} t{f['turno'] + 1}": v for f in filas for v in [violaciones(f)] if v}
    assert not malos, malos
    z1 = por[("Z1", 0)]
    assert sum(r["cantidad"] for r in z1["pedido"]) == 2 and "escritorio?" in z1["leyo"]
    assert not por[("Z1B", 0)]["pedido"] and "¿Querés que sume un teclado?" in por[("Z1B", 0)]["leyo"]
    assert len({r["producto"] for r in por[("Z2", 0)]["pedido"]}) == 3
    z3 = por[("Z3", 2)]
    assert {r["destino"] for r in z3["pedido"]} == {"Rosario"} and z3["leyo"].count("envío") <= 3
    assert "De los que ya te mostré" in por[("Z4", 1)]["leyo"]
    assert "Pedido confirmado" not in por[("Z5", 0)]["leyo"] and "¿con qué medio pagás el 50%?" in por[("Z5", 0)]["leyo"]
    assert "Pedido confirmado a nombre de Ana" in por[("Z5", 1)]["leyo"]


_COMPRA = {"modo": "ficha", "entrada_sin_tienda": "", "salida": _lec([_linea(
    "L1", "dos mouse", "comprar", "mouse", reparto=[{"cantidad": 2, "destino": None}], aclarar="¿Qué más querés?")])}


@pytest.mark.parametrize("fila,regla", [
    ({"leyo": "¿Qué más querés?", "llamadas": [_COMPRA], "resultados": {"L1": {"ks": []}}}, "1"),
    ({"leyo": "Pedido confirmado", "pago": [{"medio": None, "porcentaje": 30}, {"medio": "x", "porcentaje": 70}]}, "5"),
    ({"leyo": "", "pedido": [{"destino": "Concordia"}, {"destino": "concordia"}]}, "3"),
])
def test_las_propiedades_cazan_el_defecto_metido_a_proposito(fila, regla):
    """Una propiedad que no caza su defecto no controla nada: se le da el turno roto y tiene que marcarlo."""
    assert any(v.startswith(regla) for v in violaciones(dict({"pedido": [], "llamadas": []}, **fila)))

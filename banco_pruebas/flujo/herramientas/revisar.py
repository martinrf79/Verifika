"""EL REVISOR DE AFIRMACIONES SOBRE TEXTOS GRABADOS, FICHA 125 paso 4, 5-dic-2026.

Toma el texto que escribio Luna, no el final con lo que agrega el codigo debajo, de cada turno de las corridas que se le
pasen, con los ids que vio en el turno, y corre `agente.validar_afirmaciones` k veces. Graba cada revision en
revisar_<etiqueta>.jsonl y muestra las frases que juzgo falsas, para leerlas a mano contra la fuente: cazada o falsa
alarma, por clase.

    python3 banco_pruebas/flujo/herramientas/revisar.py V1 3 R1,R2,S1,R3,R4,R5,R6
    python3 banco_pruebas/flujo/herramientas/revisar.py --ver V1
"""
import concurrent.futures as cf
import json
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)


def textos(corridas):
    """(corrida, clave, mensaje, texto de Luna, vistos) de cada turno con respuesta."""
    import agente as A
    out = []
    for et in corridas:
        for r in map(json.loads, open(os.path.join(H, f"calibrar_{et}.jsonl"), encoding="utf-8")):
            resp = [t for t in r["traza"] if t["herramienta"] == "responder" and isinstance(t["args"], dict)]
            if not resp or not r["final"].get("texto"):
                continue
            vistos = {f["id"] for t in r["traza"] if isinstance(t["resultado"], dict) for f in A.filas_de(t["resultado"])}
            ofrecidos = [i for l in resp[-1]["args"].get("lineas") or [] for i in l.get("ids") or []]
            out.append((et, r["clave"], r["mensaje"], resp[-1]["args"].get("texto") or "", sorted(vistos), ofrecidos))
    return out


def correr(et, k, corridas):
    import agente as A
    cli = A._cliente()
    salida = os.path.join(H, f"revisar_{et}.jsonl")
    trabajos = [(t, i) for t in textos(corridas) for i in range(k)]

    def uno(x):
        (cor, clave, mensaje, texto, vistos, ofrecidos), i = x
        rech, rev, uso = A.validar_afirmaciones(cli, A._llamar, texto, mensaje, ofrecidos)
        fila = {"corrida": cor, "clave": clave, "vez": i, "texto": texto, "vistos": vistos, "ofrecidos": ofrecidos,
                "revisadas": rev, "uso": uso}
        open(salida, "a", encoding="utf-8").write(json.dumps(fila, ensure_ascii=False) + "\n")
        return fila

    with cf.ThreadPoolExecutor(6) as ex:
        for f in ex.map(uno, trabajos):
            falsas = [x for x in f["revisadas"] if x["juicio"] == "falsa"]
            print(f"{f['corrida']} {f['clave']} vez {f['vez']}: {len(f['revisadas'])} revisadas, {len(falsas)} falsas",
                  flush=True)


def rejuzgar(f):
    """Lo que extrajo el revisor, juzgado otra vez con el codigo de ahora: cambiar un verificador no gasta modelo."""
    import agente as A
    if "ofrecidos" not in f:
        f["ofrecidos"] = next(t[5] for t in _TEXTOS() if (t[0], t[1]) == (f["corrida"], f["clave"]))
    out = []
    for x in f["revisadas"]:
        if "negacion" in x:  # V1 traia tambien F2, que se saco el 5-dic
            out.append(A.juzgar_negacion(x["negacion"], f["texto"], set(f["ofrecidos"]))[0])
    return out


_CACHE_TEXTOS = []


def _TEXTOS():
    if not _CACHE_TEXTOS:
        _CACHE_TEXTOS.extend(textos(["R1", "R2", "S1", "R3", "R4", "R5", "R6"]))
    return _CACHE_TEXTOS


def ver(et):
    filas = [json.loads(l) for l in open(os.path.join(H, f"revisar_{et}.jsonl"), encoding="utf-8")]
    for f in filas:
        f["revisadas"] = rejuzgar(f)
    gasto = sum(f["uso"][0] * 0.10 + f["uso"][1] * 0.50 for f in filas) / 1e6
    por = {}
    for f in filas:
        for x in f["revisadas"]:
            clase = "F2" if "sin_dato" in x else "E2"
            d = x.get("sin_dato") or x.get("negacion")
            por.setdefault((f["corrida"], f["clave"], clase, d.get("dice")), []).append(x)
    n = {"E2": 0, "F2": 0}
    for (cor, clave, clase, dice), xs in sorted(por.items()):
        n[clase] += len(xs)
        falsas = [x for x in xs if x["juicio"] == "falsa"]
        if falsas:
            ev = falsas[0].get("valor") or falsas[0].get("filas")
            print(f"{cor} {clave} {clase} {len(falsas)}/{len(xs)} falsa: {dice!r} -> {str(ev)[:160]}")
    print(f"revisiones {len(filas)}, frases E2 {n['E2']}, F2 {n['F2']}, {gasto * 100:.1f} centavos")


if __name__ == "__main__":
    if sys.argv[1] == "--ver":
        ver(sys.argv[2])
    else:
        correr(sys.argv[1], int(sys.argv[2]), sys.argv[3].split(","))

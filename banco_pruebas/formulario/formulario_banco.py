"""Lo del banco de formulario: se agrega al modulo de app al importarlo desde el banco. Ver banco_pruebas/enlace_app.py."""
import json
import os
import sys
import time

AQUI = AQUI_BANCO  # la carpeta del banco, la pone banco_pruebas/enlace_app.py
REPO = os.path.abspath(os.path.join(AQUI, "..", ".."))
HERR = os.path.join(REPO, "banco_pruebas", "flujo", "herramientas")
GRABADO = os.path.join(AQUI, "grabado")
TOPE_DOLARES = 0.60  # por corrida: 300 casos del generador cuestan unos 35 centavos

def mensajes():
    """Los treinta mensajes con respuestas de Luna grabadas, W1 y T1: los de la FICHA 126 seccion 6."""
    out = {}
    for f in ("calibrar_W1.jsonl", "calibrar_T1.jsonl"):
        for linea in open(os.path.join(HERR, f), encoding="utf-8"):
            d = json.loads(linea)
            out[d["clave"]] = d["mensaje"]
    return out


def correr(corrida, solo=None, casos=None, v2=False, v3=False):
    os.makedirs(GRABADO, exist_ok=True)
    ruta = os.path.join(GRABADO, corrida + ".jsonl")
    if casos:
        import generador
        textos = {k: m for k, (m, _) in generador.cargar(casos).items()}
    else:
        textos = mensajes()
    hechos = set()
    if os.path.exists(ruta):
        hechos = {json.loads(x)["clave"] for x in open(ruta, encoding="utf-8")}
    gastado = 0.0
    for clave, texto in textos.items():
        if (solo and clave not in solo) or clave in hechos:
            continue
        t0 = time.time()
        detalle = None
        if v3:
            form, detalle, ent, sal = leer_completo(texto)
            leido, crudo = detalle["lecturas"][0], "-"
        elif v2:
            import lectura
            crudo, ent, sal = _llamar(lectura.entrada(texto), lectura.SISTEMA, lectura.ESQUEMA)
        else:
            crudo, ent, sal = _llamar(texto)
        gastado += ent * PRECIO[0] / 1e6 + sal * PRECIO[1] / 1e6
        if not v3:
            try:
                leido = json.loads(crudo)
            except json.JSONDecodeError:
                leido = None
            form = lectura.resolver(leido, texto) if v2 else leido
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(json.dumps({"clave": clave, "modelo": MODELO, "esfuerzo": ESFUERZO, "seg": round(time.time() - t0, 1),
                                "tokens": [ent, sal], "formulario": form, "lectura": leido if (v2 or v3) else None,
                                "detalle": detalle,
                                "crudo": None if leido else crudo},
                               ensure_ascii=False) + "\n")
        print(f"{clave:14} {time.time() - t0:5.1f} s  {gastado:.4f} usd")
        if gastado > TOPE_DOLARES * (3 if v3 else 1):
            raise SystemExit(f"tope de {TOPE_DOLARES} dolares por corrida")
    print("grabado en", os.path.relpath(ruta, REPO))


def re_resolver(corrida, casos=None):
    """Vuelve a pasar por el resolver lo que el modelo ya leyo, sin llamarlo: sirve cuando cambia el codigo."""
    import lectura
    if casos:
        import generador
        textos = {k: m for k, (m, _) in generador.cargar(casos).items()}
    else:
        textos = mensajes()
    ruta = os.path.join(GRABADO, corrida + ".jsonl")
    filas = [json.loads(x) for x in open(ruta, encoding="utf-8")]
    import consenso
    for d in filas:
        if d["clave"] not in textos:
            continue
        if d.get("detalle"):  # el arnes de tres lecturas: se vuelve a unir
            forms = [lectura.resolver(json.loads(json.dumps(x)), textos[d["clave"]]) if x else None
                     for x in d["detalle"]["lecturas"]]
            d["detalle"]["formularios"] = forms
            d["formulario"] = consenso.unir_casilla(forms)[0]
        elif d.get("lectura") is not None:
            d["formulario"] = lectura.resolver(d["lectura"], textos[d["clave"]])
    with open(ruta, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(d, ensure_ascii=False) + "\n" for d in filas)


def _cli():
    if sys.argv[1:2] == ["--re-resolver"]:
        a = sys.argv[2:]
        casos = a[a.index("--casos") + 1] if "--casos" in a else None
        re_resolver(a[0], casos)
        raise SystemExit
    a = sys.argv[1:]
    if a[:1] == ["--ver"]:
        print(SISTEMA)
        print(entrada(mensajes()[a[1]]))
        print(f"\n{len(SISTEMA)} caracteres de sistema")
    elif a[:1] == ["--correr"]:
        casos = a[a.index("--casos") + 1] if "--casos" in a else None
        resto = [x for x in a[2:] if x not in ("--casos", casos)]
        resto = [x for x in resto if x not in ("--v2", "--v3")]
        correr(a[1], set(resto) or None, casos, "--v2" in a, "--v3" in a)
    else:
        print(__doc__)

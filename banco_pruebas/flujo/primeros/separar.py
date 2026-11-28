"""SEPARAR SOLO, CON Y SIN RAZONAMIENTO (28-nov-2026). FICHA 113, seccion 7, punto 1.

El prompt `s1` es la primera parte del v14f1b, la que separa, sin la parte que marca el vocabulario y sin la ficha:
cada fila lleva las palabras del cliente con solo la ortografia corregida. Lo unico que cambia entre las variantes es
el razonamiento de Luna: `luna-none` sin razonamiento, `luna` con razonamiento bajo. Dos corridas por variante, sobre
las 52 reales del pozo, `reales.json`, y las 138 del examen, `examen/examen.json`. Graba en `separar.jsonl`.

    python3 primeros/separar.py --correr          # las cuatro corridas, retoma lo grabado
    python3 primeros/separar.py                   # sin gasto: latencia, costo y el primer filtro de perdidas
    python3 primeros/separar.py --ver ID ...      # el mensaje y las filas de cada corrida
"""
import collections, concurrent.futures, json, os, statistics, sys, threading, time

AQUI = os.path.dirname(os.path.abspath(__file__))
FL = os.path.join(AQUI, "..")
sys.path[:0] = [FL, os.path.join(FL, "..", "..")]
sys.dont_write_bytecode = True
import llamada0_modelos as L  # noqa: E402

L.PROMPTS["s1"] = """Sos el primer paso de una tienda online. No contestas ni decidis nada. La unica fuente de verdad es el mensaje del cliente.
Separa el mensaje en filas: una por cada producto que pide y una por cada pregunta que hace. Cada palabra del mensaje que pide, pregunta o dice como tiene que ser algo tiene que quedar en alguna fila, aunque el mensaje sea largo. Lo que vale para varias filas, como el lugar de envio, la forma de pago o "todo inalambrico", copialo en cada fila a la que se aplica. Los codigos y modelos de producto, como G305 o K120, quedan como estan.
En cada fila van las palabras del cliente, con solo la ortografia corregida, sin cambiar, traducir ni agregar ninguna.
No elijas entre opciones y no resuelvas lo que el cliente no dijo."""
L.ESQUEMAS["s1"] = L.ESQUEMAS["v10"]
# s2, 28-nov, Martin: separar cada cosa que el cliente pide o pregunta, sin copiar ni repartir. El s1 copiaba lo global
# en cada fila, y repartir los destinos es donde Luna inventaba.
L.PROMPTS["s2"] = """Sos el primer paso de una tienda online. No contestas ni decidis nada. La unica fuente de verdad es el mensaje del cliente.
Separa el mensaje en fragmentos, en el orden del mensaje: uno por cada cosa que el cliente pide, pregunta o indica. Cada producto es un fragmento, aunque este nombrado junto a otros, como "dos mouse y un teclado". Cada pregunta, cada destino de envio, cada forma de pago y cada presupuesto es otro fragmento.
Lo que el cliente dice de un solo producto, como "inalambrico" o "el mas barato", va en el fragmento de ese producto. Lo que dice para varios productos o para todo el pedido va en su propio fragmento, una sola vez.
Si el cliente dice a donde va cada cosa, como "dos mouse y un teclado a Rosario", esas palabras van juntas en un fragmento, tal cual: no repartas destinos ni pagos entre los productos.
Cada fragmento lleva las palabras del cliente, con solo la ortografia corregida, sin cambiar, traducir ni agregar ninguna. No copies palabras de un fragmento a otro. Los codigos y modelos de producto, como G305 o K120, quedan como estan. No elijas entre opciones y no resuelvas lo que el cliente no dijo."""
L.ESQUEMAS["s2"] = L.ESQUEMAS["v10"]
# s3, 28-nov: los errores del s2 que quedan salen de que Luna reescribe: corrige mal, copia, resume. En el s3 cada
# fragmento es un pedazo literal del mensaje, y `control` lo verifica: que este en el mensaje, sin repetir, y que entre
# todos cubran el mensaje entero. Si falla, se pide otra vez; si falla de nuevo, el mensaje entero es un fragmento.
L.PROMPTS["s3"] = """Sos el primer paso de una tienda online. No contestas ni decidis nada.
Corta el mensaje del cliente en fragmentos. Cada fragmento es un pedazo del mensaje copiado tal cual, letra por letra, aunque tenga errores de ortografia: no corrijas, cambies, agregues ni saques ninguna palabra. Entre todos los fragmentos tiene que estar el mensaje entero, en orden, sin repetir ninguna parte.
Corta donde empieza otra cosa que el cliente pide, pregunta o indica: cada producto, cada pregunta, cada destino de envio, cada forma de pago, cada presupuesto. Un saludo o un comentario va en su propio fragmento.
Lo que el cliente dice de un solo producto, como "inalambrico" o "el mas barato", queda con ese producto. Lo que dice para varios, como "dame precio de" en "dame precio de dos teclados y dos mouse", o "los mas baratos", queda en su propio fragmento.
No cortes una pregunta que relaciona dos cosas, como "el ryzen 5 va en la asus prime" o "que diferencia hay entre el C6 y el AX23", ni una alternativa con o, como "notebook o tablet", ni un destino dicho con sus productos, como "dos mouse y un teclado a Rosario"."""
L.ESQUEMAS["s3"] = L.ESQUEMAS["v10"]
LIBRES = {"y", "e"}  # lo unico que puede quedar afuera de los fragmentos


def _pal(t):
    import unicodedata, re
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", t)


def control(texto, textos):
    """Lista de problemas: un fragmento que no esta tal cual en el mensaje o repite una parte, y las palabras del
    mensaje que no quedaron en ningun fragmento. Vacia si la separacion es un corte del mensaje."""
    if not textos:
        return ["sin fragmentos"]
    msg, usado, prob = _pal(texto), set(), []
    for f in textos:
        fw = _pal(f)
        if not fw:
            continue
        pos = next((i for i in range(len(msg) - len(fw) + 1)
                    if msg[i:i + len(fw)] == fw and not usado & set(range(i, i + len(fw)))), None)
        if pos is None:
            prob.append(f"no literal: {f}")
        else:
            usado |= set(range(pos, pos + len(fw)))
    afuera = [w for i, w in enumerate(msg) if i not in usado and w not in LIBRES]
    if afuera:
        prob.append("afuera: " + " ".join(afuera))
    return prob

SALIDA = os.path.join(AQUI, "separar.jsonl")
VARIANTES = [(c, p + s) for p in ("s1", "s2") for c in ("luna-none", "luna") for s in ("", "#2")]
TOPE = 0.40  # dolares; el estimado es de unos 20 centavos
_lock = threading.Lock()


def mensajes():
    r = [dict(e, conj="reales") for e in json.load(open(os.path.join(AQUI, "reales.json"), encoding="utf-8"))]
    x = [dict(e, conj="examen") for e in json.load(open(os.path.join(FL, "examen", "examen.json"), encoding="utf-8"))]
    return r + x


def grabado():
    if not os.path.exists(SALIDA):
        return {}
    return {(d["corrida"], d["prompt"], d["id"]): d for d in map(json.loads, open(SALIDA, encoding="utf-8"))}


def uno(corrida, prompt, m):
    for intento in range(4):
        try:
            salida, ent, sal, seg, dol, _ = L.pedir(corrida, prompt, m["texto"])
            break
        except Exception as ex:  # noqa: BLE001
            if intento == 3:
                print("fallo", corrida, prompt, m["id"], ex)
                return None
            time.sleep(2 ** intento)
    d = {"corrida": corrida, "prompt": prompt, "id": m["id"], "conj": m["conj"],
         "textos": (salida or {}).get("textos"), "entrada": ent, "salida_tokens": sal, "seg": seg, "dolares": dol}
    with _lock:
        with open(SALIDA, "a", encoding="utf-8") as f:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    return d


def correr():
    hay = grabado()
    gasto = sum(d["dolares"] for d in hay.values())
    for corrida, prompt in VARIANTES:
        faltan = [m for m in mensajes() if (corrida, prompt, m["id"]) not in hay]
        print(f"{corrida} {prompt}: {len(faltan)} por correr")
        with concurrent.futures.ThreadPoolExecutor(6) as ex:
            for d in ex.map(lambda m: uno(corrida, prompt, m), faltan):
                if d:
                    gasto += d["dolares"]
                if gasto > TOPE:
                    raise SystemExit(f"tope de {TOPE} dolares alcanzado")
    print(f"gasto total grabado: {gasto:.4f} dolares")


def resumen():
    sys.argv = ["x"]
    import perdidas as P
    ms = {m["id"]: m for m in mensajes()}
    hay = grabado()
    for corrida, prompt in VARIANTES:
        ds = [d for (c, p, _), d in hay.items() if c == corrida and p == prompt]
        if not ds:
            continue
        segs = sorted(d["seg"] for d in ds)
        n = collections.Counter()
        for d in ds:
            m = ms[d["id"]]
            lt = " | ".join(d["textos"] or [])
            for ped in m["pedidos"]:
                for c in ped["cas"]:
                    if c["tipo"] == "cantidad" or (c["tipo"] == "fuera" and c["valor"] == "ignorar"):
                        continue
                    n[(m["conj"], "total")] += 1
                    if not P.esta(c["palabras"], lt):
                        n[(m["conj"], "falta")] += 1
            n[(m["conj"], "filas")] += len(d["textos"] or [])
            n[(m["conj"], "pedidos")] += len(m["pedidos"])
        print(f"{corrida:10} {prompt:5} {len(ds):4} msj  mediana {statistics.median(segs):.2f} s  "
              f"p90 {segs[int(len(segs) * 0.9) - 1]:.2f} s  maximo {segs[-1]:.2f} s  "
              f"costo {sum(d['dolares'] for d in ds) * 100:.2f} centavos")
        for conj in ("reales", "examen"):
            print(f"{'':17}{conj:7} casilleros sin hallar {n[(conj, 'falta')]}/{n[(conj, 'total')]}  "
                  f"filas {n[(conj, 'filas')]} contra {n[(conj, 'pedidos')]} pedidos de la etiqueta")


def ver(ids):
    ms = {m["id"]: m for m in mensajes()}
    hay = grabado()
    for i in ids:
        print(f"\n== {i}  {ms[i]['texto']}")
        for corrida, prompt in VARIANTES:
            d = hay.get((corrida, prompt, i))
            if d:
                print(f"  {corrida:10} {prompt:5} {d['seg']:5.2f} s")
                for t in d["textos"] or []:
                    print(f"      - {t}")


if __name__ == "__main__":
    if "--correr" in sys.argv:
        correr()
    elif "--ver" in sys.argv:
        ver(sys.argv[sys.argv.index("--ver") + 1:])
    else:
        resumen()

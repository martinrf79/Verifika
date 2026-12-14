#!/usr/bin/env python3
"""LA SONDA DEL ARNES, 11-dic-2026, por orden de Martin: un turno del arnes por dentro, con el modelo enchufable.

Corre `respuesta.turno`, el arnes de `arquitectura/ARNES.md`, y muestra cada paso como pide la forma de medir del
11-dic: que recibio el modelo, que devolvio en cada una de las tres lecturas, que hizo el codigo y que leyo el cliente.
Los mensajes con charla anterior se juegan turno por turno, con la memoria como estado.

El proveedor es un parametro: gemini, el default, con GEMINI_API_KEY; openai, la Luna, con OPENAI_API_KEY; u
openrouter. No toca produccion ni Firestore: lee la tienda de data/clientes/verifika_prod y escribe solo la salida.

    python3 banco_pruebas/formulario/sonda_arnes.py --casos K07|0,P129|2
    python3 banco_pruebas/formulario/sonda_arnes.py --proveedor openai "hola, tenes mouse inalambrico?"
    python3 banco_pruebas/formulario/sonda_arnes.py --lista       # las claves de los 30 mensajes reales, sin gastar

Corta sola cuando lo gastado pasa el tope, --tope en dolares, 0,50 por defecto.
"""
import argparse
import json
import os
import sys
import time
import traceback

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)


def _corto(v, tope):
    t = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str)
    return t if len(t) <= tope else t[:tope] + f" ... [cortado, largo real {len(t)}]"


def _titulo(t):
    print("\n" + "=" * 72 + "\n" + t + "\n" + "=" * 72)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proveedor", default="gemini")
    ap.add_argument("--modelo", default="")
    ap.add_argument("--casos", default="")
    ap.add_argument("--tope", type=float, default=0.50)
    ap.add_argument("--largo", type=int, default=3000, help="caracteres por valor impreso")
    ap.add_argument("--json", default="")
    ap.add_argument("--lista", action="store_true")
    ap.add_argument("mensaje", nargs="*")
    a = ap.parse_args()

    os.environ["FORMULARIO_PROVEEDOR"] = a.proveedor
    if a.modelo:
        os.environ["FORMULARIO_MODELO"] = a.modelo
    import charlas as C
    import formulario as F
    import respuesta as R
    # por si formulario ya estaba importado: el proveedor y el modelo de esta corrida
    F.PROVEEDOR = a.proveedor
    F.MODELO = a.modelo or os.environ.get("FORMULARIO_MODELO") or (
        "gemini-3.1-flash-lite" if a.proveedor == "gemini" else "gpt-6-luna")
    F.PRECIO = (0.25, 1.50) if a.proveedor == "gemini" else (0.10, 0.50)

    reales = F.mensajes()
    con_charla = C.charlas()
    # el grupo guardado del loop de mejora, banco_pruebas/loop/guardado.json: mensajes reescritos, claves X01 en adelante
    ruta_g = os.path.join(AQUI, "..", "loop", "guardado.json")
    if os.path.exists(ruta_g):
        for k, v in json.load(open(ruta_g, encoding="utf-8"))["casos"].items():
            con_charla[k] = v["turnos"]
    if a.lista:
        for k, m in reales.items():
            print(k, "|", ("charla de " + str(len(con_charla[k])) + " turnos") if k in con_charla else "un turno", "|",
                  m.split("AHORA ESCRIBE:")[-1].strip()[:120].replace("\n", " "))
        return

    casos, rejuego = [], []
    for k in [x.strip() for x in a.casos.split(",") if x.strip()]:
        # palabras del loop de mejora, banco_pruebas/loop/BITACORA.md: redaccion prende la FICHA 132; libre, la
        # condicion libre con el modelo; rejugar-FOTO-FUENTE redacta sobre los bloques grabados en una foto, sin leer
        if k == "redaccion":
            os.environ["FORMULARIO_REDACCION"] = "luna"
            continue
        if k == "libre":
            os.environ["LIBRE_CON_MODELO"] = "1"
            continue
        if k.startswith("rejugar-"):
            rejuego.append(k.split("-")[1:])
            continue
        if k.startswith("rearmar-"):  # las lecturas grabadas de una corrida, con el armado y la redaccion de hoy
            rejuego.append(["rearmar", k.split("-", 1)[1]])
            continue
        if k in con_charla:
            casos.append((k, con_charla[k]))
        elif k in reales:
            casos.append((k, [reales[k].split("AHORA ESCRIBE:")[-1].strip()]))
        else:
            print("AVISO: no existe el caso " + k + "; las claves salen con --lista")
    if a.mensaje:
        casos.append(("libre", [" ".join(a.mensaje)]))
    if rejuego:
        return _rejugar(rejuego, a, F)
    if not casos:
        raise SystemExit("Sin casos ni mensaje. Las claves salen con --lista.")

    clave_env = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY", "openrouter": "OPENROUTER_API_KEY"}
    env = clave_env.get(a.proveedor, "")
    print(f"proveedor {a.proveedor}, modelo {F.MODELO}, razonamiento {F.ESFUERZO}")
    print(f"clave {env}: {'presente' if env and os.environ.get(env) else 'NO ESTA, la corrida no mide nada'}")
    print(f"casos: {', '.join(k for k, _ in casos)}; tope {a.tope} dolares")

    luna = {}  # lo que leyo Luna en la corrida RA1 de los 30 reales, para separar el modelo del codigo
    ruta_ra1 = os.path.join(AQUI, "grabado", "RA1.jsonl")
    if os.path.exists(ruta_ra1):
        for x in open(ruta_ra1, encoding="utf-8"):
            d = json.loads(x)
            if d.get("formulario"):
                luna[d["clave"]] = d["formulario"]
    registro = []
    t_total = time.time()
    for clave, turnos in casos:
        estado, charla = R.estado_vacio(), []
        for i, msg in enumerate(turnos):
            gastado = sum(x["entrada"] * F.PRECIO[0] + x["salida"] * F.PRECIO[1] for x in F.LLAMADAS) / 1e6
            if gastado > a.tope:
                print(f"\nCORTE: lo gastado, {gastado:.3f} dolares, paso el tope de {a.tope}.")
                break
            _titulo(f"{clave}  turno {i + 1} de {len(turnos)}")
            print("CLIENTE: " + msg)
            memoria = R.estado_para_lectura(estado)
            print("\n1. LA MEMORIA QUE ENTRA A LA LECTURA\n" + _corto(memoria, a.largo))
            n0, t0 = len(F.LLAMADAS), time.time()
            fila = {"caso": clave, "turno": i + 1, "cliente": msg, "memoria": memoria}
            try:
                res = R.turno(msg, estado, charla=charla[-6:])
            except Exception as e:  # noqa: BLE001
                print("\nEL TURNO SE ROMPIO: " + type(e).__name__ + ": " + str(e)[:800])
                traceback.print_exc()
                fila["error"] = type(e).__name__ + ": " + str(e)[:800]
                registro.append(fila)
                break
            det = res.get("detalle") or {}
            print("\n2. LO QUE DEVOLVIO EL MODELO, LECTURA POR LECTURA")
            for j, lec in enumerate(det.get("lecturas") or []):
                falt = (det.get("cobertura") or [None] * 3)[j]
                print(f"  lectura {j + 1}: " + _corto(lec, a.largo))
                if falt:
                    print(f"    la cobertura marco sin anotar {_corto(falt, 400)}: se pidio una relectura")
            print("\n3. LO QUE ARMO EL CODIGO CON CADA LECTURA, Y LA MAYORIA")
            for j, fo in enumerate(det.get("formularios") or []):
                print(f"  formulario {j + 1}: " + _corto(fo, a.largo))
            print("  acuerdo: " + _corto(det.get("acuerdo"), 600))
            print("  formulario unido: " + _corto(res.get("formulario"), a.largo))
            print("\n4. LO QUE HIZO EL CODIGO CONTRA LA TIENDA, BLOQUE POR BLOQUE")
            for b in res.get("bloques") or []:
                print("  " + _corto({k: v for k, v in b.items() if k != "cuentas"}, 800))
            print("  pregunta: " + str(res.get("pregunta")))
            print("\n5. LO QUE LEE EL CLIENTE\n" + res.get("texto", ""))
            estado = res["estado"]
            charla += [("cliente", msg), ("vendedor", res.get("texto", ""))]
            ped = [p.get("id", "?") + " x" + str(p.get("cantidad")) for p in estado.get("pedido") or []]
            print("\n6. LA MEMORIA QUE SALE\n  pedido: " + str(ped) + "\n  pendiente: " + str(estado.get("pendiente")))
            ll = F.LLAMADAS[n0:]
            if len(turnos) == 1 and clave in luna:
                otro = R.armar(luna[clave], R.estado_vacio())
                print("\n7. LO MISMO CON LO QUE LEYO LUNA EN RA1, GRABADO, ARMADO CON EL CODIGO DE HOY, SIN GASTAR")
                print("  formulario de Luna: " + _corto(luna[clave], a.largo))
                print("  lee el cliente:\n" + otro["texto"])
                fila["luna_ra1"] = otro["texto"]
            print(f"\nllamadas {len(ll)}, tokens {sum(x['entrada'] for x in ll)} de entrada y "
                  f"{sum(x['salida'] for x in ll)} de salida, modos {sorted({x['modo'] for x in ll})}, "
                  f"{round(time.time() - t0, 1)} s")
            fila.update({"lecturas": det.get("lecturas"), "cobertura": det.get("cobertura"),
                         "formularios": det.get("formularios"), "acuerdo": det.get("acuerdo"),
                         "formulario": res.get("formulario"), "bloques": res.get("bloques"),
                         "pregunta": res.get("pregunta"), "texto": res.get("texto"), "pedido": ped,
                         "pendiente": estado.get("pendiente"), "llamadas": ll,
                         "texto_armado": res.get("texto_armado"), "redaccion": res.get("redaccion")})
            registro.append(fila)

    e = sum(x["entrada"] for x in F.LLAMADAS)
    s = sum(x["salida"] for x in F.LLAMADAS)
    dol = (e * F.PRECIO[0] + s * F.PRECIO[1]) / 1e6
    _titulo("TOTAL")
    print(f"turnos {len(registro)}, llamadas {len(F.LLAMADAS)}, tokens {e} de entrada y {s} de salida")
    print(f"gasto estimado {dol:.4f} dolares a {F.PRECIO[0]} y {F.PRECIO[1]} por millon, "
          f"{round(time.time() - t_total)} s")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"proveedor": a.proveedor, "modelo": F.MODELO, "esfuerzo": F.ESFUERZO, "dolares": round(dol, 4),
                       "turnos": registro, "libre_nuevo": _libre_nuevo()}, f, ensure_ascii=False, indent=1,
                      default=str)
        print("capturado en " + a.json)


def _rejugar(pedidos, a, F):
    """La FICHA 132 sola: Luna redacta sobre los bloques que grabo una foto del loop, sin volver a leer. Cada pedido
    es [foto, fuente]: la fuente es el comienzo de la etiqueta, RA1 o luna_, o guardado para ese grupo."""
    import redaccion
    os.environ["FORMULARIO_REDACCION"] = "luna"
    filas = []
    if pedidos and pedidos[0][0] == "rearmar":
        return _rearmar([p[1] for p in pedidos], a, F)
    for foto, fuente in pedidos:
        ruta = os.path.join(AQUI, "..", "loop", "fotos", foto + ".json")
        todo = json.load(open(ruta, encoding="utf-8"))
        filas += [f for f in todo if (f["grupo"] == "guardado" if fuente == "guardado" else
                                      f["fuente"].startswith(fuente))]
    print(f"rejuego de la redaccion: {len(filas)} turnos, tope {a.tope} dolares")
    out, charla, previo = [], [], None
    for f in filas:
        gastado = sum(x["entrada"] * F.PRECIO[0] + x["salida"] * F.PRECIO[1] for x in F.LLAMADAS) / 1e6
        if gastado > a.tope:
            print(f"CORTE: lo gastado, {gastado:.3f} dolares, paso el tope de {a.tope}.")
            break
        if (f["fuente"], f["caso"]) != previo:
            previo, charla = (f["fuente"], f["caso"]), []
        bloques = f.get("bloques") or []
        texto, det = redaccion.redactar(f["cliente"], bloques, f.get("pregunta"), f["texto"], charla[-6:],
                                        f.get("pedido_legible") or [])
        _titulo(f"{f['fuente']} {f['caso']} turno {f['turno']} ({f['grupo']}): {det.get('redaccion')}")
        print("CLIENTE: " + f["cliente"] + "\n\nARMADO:\n" + f["texto"] + "\n\nLUNA:\n" + texto)
        charla += [("cliente", f["cliente"]), ("vendedor", texto)]
        out.append({**{k: f[k] for k in ("fuente", "caso", "turno", "grupo", "cliente")}, "armado": f["texto"],
                    "texto": texto, "detalle": det})
    e = sum(x["entrada"] for x in F.LLAMADAS)
    s = sum(x["salida"] for x in F.LLAMADAS)
    dol = (e * F.PRECIO[0] + s * F.PRECIO[1]) / 1e6
    _titulo("TOTAL")
    pasaron = sum(1 for x in out if x["detalle"].get("redaccion") == "luna")
    print(f"turnos {len(out)}, pasaron el control {pasaron}, llamadas {len(F.LLAMADAS)}, gasto estimado {dol:.4f}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"proveedor": a.proveedor, "modelo": F.MODELO, "dolares": round(dol, 4), "redaccion": out}, fh,
                      ensure_ascii=False, indent=1, default=str)


_LIBRE_ANTES = set(json.load(open(os.path.join(AQUI, "grabado", "libre.json"), encoding="utf-8"))) if os.path.exists(
    os.path.join(AQUI, "grabado", "libre.json")) else set()


def _libre_nuevo():
    """Las decisiones de la condicion libre que tomo esta corrida, para que el rejuego gratis las tenga."""
    import libre
    return {k: v for k, v in (libre._CACHE or {}).items() if k not in _LIBRE_ANTES}


def _rearmar(ids, a, F):
    """Las lecturas que Luna ya hizo en otra corrida, sin volver a leer: resolver, consenso, armado, la condicion
    libre si esta prendida y la redaccion si esta prendida. Lo que cuesta es solo lo libre y la redaccion."""
    import consenso
    import lectura
    import libre
    import respuesta as R
    viejo = dict(json.load(open(libre.GRABADO, encoding="utf-8"))) if os.path.exists(libre.GRABADO) else {}
    registro = []
    for id_ in ids:
        d = json.load(open(os.path.join(AQUI, "..", "salidas", f"arnes_{id_}.json"), encoding="utf-8"))
        caso, estado, charla = None, None, []
        for t in d.get("turnos") or []:
            gastado = sum(x["entrada"] * F.PRECIO[0] + x["salida"] * F.PRECIO[1] for x in F.LLAMADAS) / 1e6
            if gastado > a.tope:
                print(f"CORTE: lo gastado, {gastado:.3f} dolares, paso el tope de {a.tope}.")
                break
            if t["caso"] != caso:
                caso, estado, charla = t["caso"], R.estado_vacio(), []
            if not t.get("lecturas"):
                continue
            lecs = t["lecturas"]

            def leer(mensaje, memoria="", lecs=lecs):
                forms = [lectura.resolver(json.loads(json.dumps(x)), mensaje) if x else None for x in lecs]
                unido, acuerdo = consenso.unir_casilla(forms)
                return unido, {"lecturas": lecs, "formularios": forms, "acuerdo": acuerdo}, 0, 0
            res = R.turno(t["cliente"], estado, leer=leer, charla=charla[-6:])
            estado = res["estado"]
            charla += [("cliente", t["cliente"]), ("vendedor", res["texto"])]
            _titulo(f"{id_} {t['caso']} turno {t['turno']}")
            print("CLIENTE: " + t["cliente"] + "\n\nLEE EL CLIENTE:\n" + res["texto"])
            registro.append({"caso": t["caso"], "turno": t["turno"], "cliente": t["cliente"], "texto": res["texto"],
                             "texto_armado": res.get("texto_armado"), "redaccion": res.get("redaccion"),
                             "bloques": res.get("bloques"), "pedido": R.pedido_legible(estado)})
    e = sum(x["entrada"] for x in F.LLAMADAS)
    s = sum(x["salida"] for x in F.LLAMADAS)
    dol = (e * F.PRECIO[0] + s * F.PRECIO[1]) / 1e6
    _titulo("TOTAL")
    print(f"turnos {len(registro)}, llamadas {len(F.LLAMADAS)}, gasto estimado {dol:.4f}")
    nuevo = {k: v for k, v in (libre._CACHE or {}).items() if k not in viejo}
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"proveedor": a.proveedor, "modelo": F.MODELO, "dolares": round(dol, 4), "rearmado": registro,
                       "libre_nuevo": nuevo}, fh, ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()

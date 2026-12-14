"""LA LISTA CERRADA DE VALORES, PROBADA CON LUNA, 13-dic-2026, pedido de Martin: de a diez casos, y si elige mal se le
pregunta por que.

Luna recibe, por rubro, cada columna con sus valores exactos de la tienda, `ficha_base.valores`, y la orden de copiar el
valor tal cual o, si ninguno lo dice, no poner filtro. Se probo asi antes de pasarlo a la ficha: tandas a, b y c. El codigo controla que cada valor este en la lista del rubro. Cada turno arranca del
estado que deja la lectura perfecta, como `lectura_luna.py`.

    python3 lista_cerrada.py ETIQUETA C06:0,C17:0 [--porque]
"""
import json, os, re, sys
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, REPO); sys.path.insert(0, REPO + "/banco_pruebas"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(REPO)
from app.core.formulario import ficha as FI
from app.core.formulario import buscador as B
from app.core.formulario.ficha_base import RUBROS, TEMAS, n
from lecturas_perfectas import LECTURAS
import costo

from app.core.formulario.ficha_base import valores as _valores

# la lista cerrada y las instrucciones ya estan en la ficha; la sonda usa las de la ficha
SISTEMA = FI.SISTEMA


def valores(rubro):
    v = _valores(rubro)
    return v["cerradas"], v["si_no"], v["numeros"]


def control(lec):
    """Los filtros cuyo valor no esta en la lista del rubro."""
    malos = []
    for l in lec.get("lineas") or []:
        if l.get("rubro") not in RUBROS:
            continue
        cols, sn, nu = valores(l["rubro"])
        for f in l.get("filtros") or []:
            c, v = f["campo"], f.get("valor")
            if c in cols:
                ok = n(v) in {n(x) for x in cols[c]}
            elif c in sn:
                ok = n(v) in ("si", "no")
            elif c in nu:
                ok = f.get("min") is not None or f.get("max") is not None or v not in (None, "")
            elif c == "origen":
                ok = bool(v)
            else:
                ok = False
            if not ok:
                malos.append((l["id"], c, v))
    return malos


def _numero(patron, filas):
    p, _, k = str(patron).partition("#")
    hall = [int(a) for a, b in filas if p.lower() in b.lower()]
    return hall[int(k or 1) - 1] if len(hall) >= int(k or 1) else None


def perfecta(cid, i, entrada):
    lec = json.loads(json.dumps(LECTURAS[cid][i]))
    mos = re.findall(r"^M(\d+): (.+)$", entrada.split("<mostrado>")[1].split("</mostrado>")[0], re.M)
    ren = re.findall(r"^R(\d+): (.+)$", entrada.split("<pedido_anotado>")[1].split("</pedido_anotado>")[0], re.M)
    for l in lec["lineas"]:
        l["mostrados"] = [x for x in (_numero(m, mos[::-1]) for m in l["mostrados"]) if x is not None]
    for o in lec["operaciones"]:
        o["renglon"] = _numero(o["renglon"], ren) if o["renglon"] is not None else None
    return lec


def porque(entrada, lec, malos):
    """Se le pregunta a Luna por que eligio esos valores."""
    from openai import OpenAI
    cli = OpenAI(api_key=(os.environ.get("OPENAI_API_KEY") or "").split()[0], timeout=120, max_retries=1)
    if isinstance(malos, list) and malos:
        q = (f"{entrada}\n\nTu lectura fue:\n{json.dumps(lec, ensure_ascii=False)}\n\nEstos filtros no estan en la lista "
             f"del rubro: {malos}. En dos o tres lineas: por que pusiste esos valores, y que en las instrucciones o en la "
             f"lista te llevo a eso.")
    else:
        q = (f"{entrada}\n\nTu lectura fue:\n{json.dumps(lec, ensure_ascii=False)}\n\nEn tres o cuatro lineas: por que "
             f"leiste asi el mensaje nuevo, el tipo de cada linea, el reparto, las operaciones y los filtros, y que en las "
             f"instrucciones te llevo a eso.")
    r = cli.responses.create(model=FI.MODELO, instructions=SISTEMA, input=q, reasoning={"effort": FI.ESFUERZO})
    FI.LLAMADAS.append({"modelo": FI.MODELO, "entrada": r.usage.input_tokens, "salida": r.usage.output_tokens,
                        "seg": 0, "modo": "porque"})
    return r.output_text.strip()


def lectura_txt(lec):
    """La lectura entera, corta: cada linea con tipo, rubro, referencias, reparto y aclarar, y las operaciones."""
    out = []
    for l in lec.get("lineas") or []:
        out.append(f"{l['id']} {l['tipo']} {l['rubro']} nom={l.get('nombrados')} mos={l.get('mostrados')}"
                   f" dep={l.get('depende_de')} orden={l.get('orden')} rep={[(r['cantidad'], r['destino']) for r in l.get('reparto') or []]}"
                   f" cond={l.get('condicion')} temas={l.get('temas')} aclarar={l.get('aclarar')}")
    out += [f"OP {o['op']} R{o.get('renglon')} cant={o.get('cantidad')} dest={o.get('destino')} linea={o.get('linea')}"
            f" frase={o.get('frase')!r}" for o in lec.get("operaciones") or []]
    return "\n      ".join(out)


def filtros_txt(lec):
    return "; ".join(f"{l['id']} {l['tipo']} {l['rubro']}: "
                     + ", ".join(f"{f['campo']}={f.get('valor')}{' min ' + str(f['min']) if f.get('min') is not None else ''}"
                                 f"{' max ' + str(f['max']) if f.get('max') is not None else ''}{' NO' if f.get('niega') else ''}"
                                 f"{' pref' if f.get('preferente') else ''}" for f in l.get("filtros") or [])
                     + (f" otro={l.get('dato_dicho')}" if "otro" in (l.get("datos") or []) else "")
                     for l in lec.get("lineas") or [])


if __name__ == "__main__":
    etq, casos = sys.argv[1], [(c.split(":")[0], int(c.split(":")[1])) for c in sys.argv[2].split(",")]
    preguntar = "--porque" in sys.argv
    vara = {c["id"]: c for c in json.load(open(REPO + "/banco_pruebas/vara_58.json", encoding="utf-8"))["charlas"]}
    salida = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"cerrada_{etq}.jsonl")
    with open(salida, "a", encoding="utf-8") as fh:
        for cid, ti in casos:
            charla, anterior = [], {}
            for i, t in enumerate(vara[cid]["turnos"][:ti + 1]):
                ent = FI.entrada(charla, anterior, t["texto"])
                perf = perfecta(cid, i, ent)
                if i < ti:
                    fp, bp, _ = FI.resolver(json.loads(json.dumps(perf)), anterior, t["texto"])
                    charla += [("Cliente", t["texto"]), ("Tienda", FI.armado(bp))]
                    anterior = fp
                    continue
                lec = FI._llamar(ent, SISTEMA, FI.ESQUEMA, "ficha")
                malos = control(lec)
                fl, bl, _ = FI.resolver(json.loads(json.dumps(lec)), anterior, t["texto"])
                fila = {"id": cid, "turno": ti, "cliente": t["texto"], "luna": lec, "malos": malos,
                        "bloques": [b["texto"] for b in bl]}
                print(f"=== {cid} t{ti + 1}: {t['texto']}")
                print("  luna:", filtros_txt(lec))
                print("  perf:", filtros_txt(perf))
                print("  fuera de la lista:", malos or "ninguno")
                print("  luna entera:", lectura_txt(lec))
                print("  perf entera:", lectura_txt(perf))
                for b in fila["bloques"]:
                    print("  |", b.replace("\n", " / ")[:260])
                if preguntar and (malos or "--porque-todo" in sys.argv):
                    fila["porque"] = porque(ent, lec, malos or "ninguno; explica igual por que esos filtros, ese tipo y ese orden")
                    print("  por que:", fila["porque"].replace("\n", " "))
                fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
    g = sum(costo.dolares(x["entrada"], x["salida"], x["modelo"]) for x in FI.LLAMADAS)
    print(f"FIN gasto {g:.3f} dolares, llamadas {len(FI.LLAMADAS)}")

"""EL FLUJO DE DOS LLAMADAS SOBRE LOS PRIMEROS MENSAJES CON ORO (30-nov-2026). Orden de Martin: las 54 primeras
llamadas de los 74 turnos con oro, `ficha/oro.ORO` y `ORO_VAL`; los turnos siguientes de las charlas quedan para cuando
la venta reciba la charla.

Dos pruebas, una variable: la traduccion con el razonamiento de hoy, "low", etiqueta E, y sin razonamiento, "none",
etiqueta R. Dos corridas cada una. Todo lo demas es `navegante.py` en modo sistema: los nexos con embeddings y el codigo,
y la venta con Luna.

    python3 banco_pruebas/flujo/herramientas/navegante74.py --traducir E1      # E1 E2 R1 R2
    python3 banco_pruebas/flujo/herramientas/navegante74.py --vender E1
    python3 banco_pruebas/flujo/herramientas/navegante74.py --tabla [--ver]
"""
import concurrent.futures as cf, json, glob, os, statistics as st, sys, threading

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import navegante as N  # noqa: E402

AG, M = N.AG, N.M
I = M.I
FICHA = os.path.join(AQUI, "..", "ficha")
TEXTOS = {r["clave"]: r["mensaje"] for f in glob.glob(os.path.join(FICHA, "medir_H*[0-9].jsonl"))
          for r in map(json.loads, open(f, encoding="utf-8"))}
MENSAJES = sorted(k for k in list(M.ORO) + list(M.ORO_VAL) if k.endswith("|0"))
assert len(MENSAJES) == 54 and all(k in TEXTOS for k in MENSAJES)
ESFUERZO = {"E": "low", "R": "none"}

# La clave gratis de embeddings tira 429 cuando se le pide seguido: se reintenta con espera, regla del repo. La espera
# no entra en la latencia: `seg_embeddings` mide un pedido aparte, y si ese pedido reintenta se anota.
_consultas = N.B.V.consultas
REINTENTOS = []


# Martin, 30-nov: "si se traba, utiliza la paga". Solo los embeddings, y solo con BANCO_CLAVE_PAGA=true y la marca
# MARTIN_AUTORIZO_LA_PAGA en el comando, como pide `scripts/guard_clave.sh`: tres 429 seguidos y el pedido va con la paga.
_PAGA = os.environ.get("GEMINI_API_KEY_PROD") if os.environ.get("MARTIN_AUTORIZO_LA_PAGA") \
    and os.environ.get("BANCO_CLAVE_PAGA") == "true" else None


def _con_reintento(textos, tid=None, docs=()):
    import time
    from app.config import get_settings
    for i in range(8):
        try:
            return _consultas(textos, tid, docs)
        except Exception as ex:  # noqa: BLE001
            if "429" not in str(ex) or i == 7:
                raise
            REINTENTOS.append(1)
            if _PAGA and i >= 2:
                get_settings().GEMINI_API_KEY = _PAGA
                continue
            time.sleep(10 * (i + 1))


N.B.V.consultas = _con_reintento
TOPE = 0.40
_lock = threading.Lock()


def _f(et, tipo):
    return os.path.join(AQUI, f"n74_{tipo}_{et}.jsonl")


def _leer(et, tipo):
    f = _f(et, tipo)
    return {r["clave"]: r for r in map(json.loads, open(f, encoding="utf-8"))} if os.path.exists(f) else {}


def traducir(et):
    hay = _leer(et, "trad")
    viejo = I.MOTORES["luna"]
    I.MOTORES["luna"] = (viejo[0], viejo[1], ESFUERZO[et[0]], viejo[3], viejo[4])

    def uno(clave):
        texto = TEXTOS[clave]
        sal, uso = M.pedir(M.ESQUEMA_B, M.SISTEMA_E, M.usuario("E", [{"mensaje": texto, "respuesta": ""}], 0, None))
        r = {"clave": clave, "mensaje": texto, **sal, **uso, "revision": M.validar(texto, M.normal(sal, "E"))}
        with _lock:
            open(_f(et, "trad"), "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
        print(et, clave, uso["seg"], "s", r["revision"] or "")
    try:
        with cf.ThreadPoolExecutor(6) as ex:
            list(ex.map(uno, [k for k in MENSAJES if k not in hay]))
    finally:
        I.MOTORES["luna"] = viejo


def vender(et):
    trad, hay = _leer(et, "trad"), _leer(et, "venta")
    N._trad = lambda clave, n: trad[clave]
    cli = AG._cliente()
    gasto = sum(r["dolares"] for r in hay.values())
    for clave in MENSAJES:
        if clave in hay:
            continue
        if gasto > TOPE:
            raise SystemExit(f"tope de {TOPE} dolares")
        antes = len(REINTENTOS)
        r = N.turno(cli, clave, et, "sistema")
        r["reintentos_429"] = len(REINTENTOS) - antes
        r["dolares_traduccion"] = trad[clave]["dolares"]
        gasto += r["dolares"]
        open(_f(et, "venta"), "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
        print(et, clave, "traduccion", r["seg_traduccion"], "embeddings", r["seg_embeddings"], "venta", r["seg_venta"])


def _p(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(len(xs) * q))]


def tabla(ver):
    for et in ("E1", "E2", "R1", "R2"):
        g = _leer(et, "venta")
        if not g:
            continue
        lineas, ok, inv, plata, tt, te, tv, tot, dol = [], 0, 0, 0, [], [], [], [], 0
        for clave in MENSAJES:
            if clave not in g:
                continue
            r = g[clave]
            c = AG.corregir(clave, r["final"])
            mi = AG.montos_inventados(r)
            lineas += c
            ok += all(s for _, s, _ in c) and not r["inventados"] and not mi
            inv += bool(r["inventados"])
            plata += bool(mi)
            tt.append(r["seg_traduccion"])
            if not r.get("reintentos_429"):
                te.append(r["seg_embeddings"])
            tv.append(r["seg_venta"])
            tot.append(r["seg_traduccion"] + r["seg_venta"] + (r["seg_embeddings"] if not r.get("reintentos_429") else 0.5))

            dol += r["dolares"] + r["dolares_traduccion"]
            if ver:
                for b, s, m in c:
                    if not s:
                        print(f"   {et} {clave} MAL: {m}")
                if r["inventados"]:
                    print(f"   {et} {clave} ids inventados: {r['inventados']}")
                if mi:
                    print(f"   {et} {clave} montos que no salieron del sistema: {mi}")
        k = len(lineas)
        print(f"{et}: {len(tot)} mensajes; lineas acierta {sum(b for b, _, _ in lineas)} de {k}, bien para el cliente "
              f"{sum(s for _, s, _ in lineas)} de {k}; mensajes enteros bien {ok}; ids inventados {inv}, montos {plata}; "
              f"traduccion mediana {st.median(tt):.1f} p90 {_p(tt, .9):.1f}; embeddings mediana {st.median(te):.2f}; venta "
              f"mediana {st.median(tv):.1f}; total mediana {st.median(tot):.1f} p90 {_p(tot, .9):.1f} maximo {max(tot):.1f}; "
              f"{dol * 100:.1f} centavos")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--traducir" in a:
        traducir(a[a.index("--traducir") + 1])
    elif "--vender" in a:
        vender(a[a.index("--vender") + 1])
    else:
        tabla("--ver" in a)

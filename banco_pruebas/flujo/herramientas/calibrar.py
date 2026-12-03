"""LA CALIBRACION DE LUNA, FICHA 124, 2-dic-2026. Diez mensajes complejos por la Luna actual, `agente.turno_d`, con una
variable cambiada por ronda, grabados en calibrar_<etiqueta>.jsonl. Se analiza a mano contra la fuente, sin oro previo.

    python3 banco_pruebas/flujo/herramientas/calibrar.py C0                       # la Luna actual
    VARIANTE=faq python3 banco_pruebas/flujo/herramientas/calibrar.py F1          # ronda 1: la FAQ por temas
    python3 banco_pruebas/flujo/herramientas/calibrar_ver.py banco_pruebas/flujo/herramientas/calibrar_F1.jsonl

Los embeddings con la paga solo con la marca de Martin en el comando, como pide `scripts/guard_clave.sh`.
"""
import concurrent.futures as cf, json, os, sys
H = "/home/user/Verifika/banco_pruebas/flujo/herramientas"
sys.path.insert(0, H); sys.path.insert(0, "/home/user/Verifika")
_a, sys.argv = sys.argv, ["x"]
import luna_lotes as L, agente as A
sys.argv = _a
import otras as O
VAR = os.environ.get("VARIANTE", "")
if "faq" in VAR:
    TEMAS = list(O._POR_TEMA)
    _viejo_h, _viejo_e = A.herramientas_d, A.ejecutar
    def _kw(t):
        k = O._POR_TEMA[t].get("keywords") or []
        return ", ".join(k if isinstance(k, list) else [str(k)])[:90]
    def herramientas_d(forma=None):
        hs = _viejo_h(forma)
        for h in hs:
            if h["function"]["name"] == "consultar_faq":
                h["function"] = {"name": "consultar_faq", "strict": True,
                    "description": "Las respuestas literales de la FAQ de la tienda, por tema. Un tema por cada pregunta "
                    "del cliente sobre envio, pago, factura, garantia, cambios, local, horario y demas. Los temas: "
                    + "; ".join(f"{t} ({_kw(t)})" for t in TEMAS),
                    "parameters": {"type": "object", "additionalProperties": False, "properties": {
                        "temas": {"type": "array", "items": {"type": "string", "enum": TEMAS}}},
                        "required": ["temas"]}}
        return hs
    def ejecutar(nombre, args):
        if nombre == "consultar_faq":
            return {"temas": [{"tema": t, "respuesta": O._POR_TEMA[t]["respuesta"]} for t in dict.fromkeys(args.get("temas") or []) if t in O._POR_TEMA]}
        return _viejo_e(nombre, args)
    A.herramientas_d, A.ejecutar = herramientas_d, ejecutar
DIEZ = ["K07|0", "D009|0", "D006|0", "D040|0", "D013|0", "D010|0", "06d02631b7|0", "P110|0", "P133|5", "P103|0"]
et = sys.argv[1]
solo = sys.argv[2].split(",") if len(sys.argv) > 2 else DIEZ
salida = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"calibrar_{et}.jsonl")
ms = {**L.mensajes("54"), **L.mensajes("nuevas")}
cli = A._cliente()


def uno(c):
    r = A.turno_d(cli, c, "A", mensaje=ms[c])
    open(salida, "a").write(json.dumps(r, ensure_ascii=False) + "\n")
    return f"{c} vueltas {r['vueltas']} {r['seg']}s {r['dolares']*100:.2f}c rech {len(r['rechazos'])} {r['fallo'][:60]}"


with cf.ThreadPoolExecutor(5) as ex:
    for l in ex.map(uno, solo):
        print(l, flush=True)

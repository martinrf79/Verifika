"""LA CLASIFICACION DE LOS MENSAJES DEL BANCO EN DOS EJES (30-nov-2026). Orden de Martin: antes de disenar el flujo, saber
que tipos de pregunta hay de verdad y como dependen sus partes entre si.

Todos los mensajes del banco, sin repetir: los 75 turnos de las 26 charlas, `primeros/largos40.json`, `reales.json`,
`examen.json`, `muestras.json` y `congelado.json`. Cada uno etiquetado a mano en `etiquetas.txt`, leyendolo entero; las
charlas, turno por turno con lo anterior a la vista.

    python3 banco_pruebas/flujo/clasificacion/clasificar.py           # las tablas
    python3 banco_pruebas/flujo/clasificacion/clasificar.py --ver X   # los mensajes que llevan el codigo X

EJE 1, que pide cada parte. Un mensaje lleva todos los que tiene.
  NOM     un modelo nombrado: "el G305", "la rtx 4070 super"
  CON     un producto con condiciones que la tienda trae como dato: marca, color, capacidad, pulgadas, precio tope
  SIN     condiciones que la tienda no trae: "que no haga ruido", "resistente a golpes", "que dure"
  RUB     un rubro sin condiciones: "tenes webcams?", "pasame precios de tablets"
  DESC    el producto descrito sin su nombre: "el cerebro de la compu", "lo que da internet en toda la casa"
  ORD     un orden o un extremo: "el mas barato", "el mas caro que vendes", "el mas rapido"
  CMP     comparar productos: "la 4070 super o la 7800 xt", "estoy entre el G203 y el G305"
  COMPAT  compatibilidad con otra cosa: "entra en la ps5", "anda con la mac", "le sirve a mi pc"
  DATO    pregunta un dato de un producto: "es inalambrico?", "tiene stock?", "cuantos dpi"
  ASE     asesoramiento abierto: "que me recomendas", "no se por donde empezar"
  NOV     algo que la tienda no vende: celulares, consolas, cables, fundas
  FAQ     un tema de la FAQ: envio, pago, cuotas, factura, garantia, originales, mayoristas, reservas, usados
  CTA     cuentas: cantidades, total, presupuesto, pago partido, envio a varios destinos
  MOD     cambia el pedido: sumar, sacar, corregir, elegir uno de los mostrados
  INFO    el cliente da un dato: destino, nombre, medio de pago
  NEG     regateo: "mejorame el precio"
  GES     posventa o gestion: un cambio, un defectuoso, una sena, tomar un usado
  CONF    confirma: "si", "sip"
  OTRO    lo que no es pedido: apuro, insulto, un descuento inventado, pedir fotos

EJE 2, como dependen las partes entre si. Un mensaje lleva todos los que tiene.
  UNA       una sola parte
  IND       varias partes, cada una se contesta sola
  REF       una parte se refiere a otra del mismo mensaje: "de la misma marca que el mouse", "para la que me recomienden"
  COMP      una restriccion compartida: un total, un destino para todo, un pago partido, "dos pc iguales", "todo negro"
  COND      una condicional o una alternativa: "si no hay zurdo, ambidiestro", "el G502 o si no el G203"
  CHARLA    se refiere a la charla anterior: "y teclados?", "el mas barato de esos", "el otro"
  CLI       algo del cliente condiciona la respuesta: "tengo una mac", "mi fuente es de 550", "para la tablet de mi viejo"
  NOCIERRA  el mensaje se contradice: seis articulos nombrados y siete repartidos

partes: cuantos productos o temas distintos pide.
"""
import collections, json, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
FL = os.path.join(AQUI, "..")
EJE1 = "NOM CON SIN RUB DESC ORD CMP COMPAT DATO ASE NOV FAQ CTA MOD INFO NEG GES CONF OTRO".split()
EJE2 = "UNA IND REF COMP COND CHARLA CLI NOCIERRA".split()
# Lo que una parte necesita de afuera de si misma para contestarse: lo dificil del eje 2.
DEPENDE = {"REF", "COMP", "COND", "CHARLA", "CLI", "NOCIERRA"}


def mensajes():
    """{id: texto} de todo el banco, con el mismo id que `etiquetas.txt`."""
    sys.path[:0] = [os.path.join(FL, "ficha"), FL, os.path.join(FL, "..", "..")]
    _argv, sys.argv = sys.argv, ["x"]
    import interpretar as I
    sys.argv = _argv
    out = {f"{c}|{i}": t["mensaje"] for c, ts in I.R._charlas().items() for i, t in enumerate(ts)}
    for f, pre in (("largos40", ""), ("reales", ""), ("examen", ""), ("muestras", "M:"), ("congelado", "Z:")):
        for x in json.load(open(os.path.join(FL, "primeros", f + ".json"), encoding="utf-8")):
            out[pre + x["id"]] = x["texto"]
    return out


def etiquetas():
    """{id: (eje1, eje2, partes)}."""
    out = {}
    for linea in open(os.path.join(AQUI, "etiquetas.txt"), encoding="utf-8"):
        if not linea.strip() or linea.startswith("#"):
            continue
        k, e1, e2, n = [x.strip() for x in linea.split("|")] if linea.count("|") == 3 else \
            [x.strip() for x in re.split(r" \| ", linea)]
        assert k not in out, f"repetido {k}"
        out[k] = (e1.split(), e2.split(), int(n))
    return out


def controlar(M, E):
    falta, sobra = sorted(set(M) - set(E)), sorted(set(E) - set(M))
    assert not falta and not sobra, (falta[:10], sobra[:10])
    for k, (e1, e2, n) in E.items():
        assert e1 and set(e1) <= set(EJE1), (k, e1)
        assert e2 and set(e2) <= set(EJE2), (k, e2)
        assert ("UNA" in e2) == (n == 1 and not set(e2) - {"UNA"}) or "UNA" not in e2, (k, e2, n)


def tablas(E):
    N = len(E)
    pc = lambda x: f"{x:4d}  {100 * x / N:5.1f}"  # noqa: E731
    print(f"{N} mensajes clasificados, todos los del banco sin repetir\n")
    print("EJE 1, que pide: mensajes que lo llevan")
    c1 = collections.Counter(c for e1, _, _ in E.values() for c in set(e1))
    for c in EJE1:
        print(f"  {c:7} {pc(c1[c])}")
    print("\nEJE 2, como dependen: mensajes que lo llevan")
    c2 = collections.Counter(c for _, e2, _ in E.values() for c in set(e2))
    for c in EJE2:
        print(f"  {c:9} {pc(c2[c])}")
    dep = [k for k, (_, e2, _) in E.items() if set(e2) & DEPENDE]
    print(f"\n  con alguna parte que depende de afuera de si misma: {pc(len(dep))}")
    print("\nPARTES por mensaje")
    cp = collections.Counter(min(n, 4) for _, _, n in E.values())
    for n in sorted(cp):
        print(f"  {'4 o mas' if n == 4 else n:7} {pc(cp[n])}")
    print("\nEL CRUCE: para cada tipo del eje 1, cuantos dependen de afuera y cuantos no")
    for c in EJE1:
        ks = [k for k, (e1, _, _) in E.items() if c in e1]
        d = sum(1 for k in ks if set(E[k][1]) & DEPENDE)
        print(f"  {c:7} {len(ks):4d}   solos {len(ks) - d:4d}   dependen {d:4d}")
    print("\nPOR FUENTE: mensajes y cuantos dependen de afuera")
    def fuente(k):
        return ("charlas" if "|" in k else "largos" if k[0] == "D" else "reales" if k[0] == "P" else "examen"
                if k[0] == "S" else "muestras" if k.startswith("M:") else "congelado")
    cf = collections.Counter(fuente(k) for k in E)
    cd = collections.Counter(fuente(k) for k in dep)
    for f in cf:
        print(f"  {f:10} {cf[f]:4d}   dependen {cd[f]:4d}")


if __name__ == "__main__":
    M, E = mensajes(), etiquetas()
    controlar(M, E)
    if "--ver" in sys.argv:
        c = sys.argv[sys.argv.index("--ver") + 1]
        for k, (e1, e2, n) in E.items():
            if c in e1 + e2:
                print(f"{k} [{' '.join(e1)} | {' '.join(e2)}] {M[k][:150]}")
    else:
        tablas(E)

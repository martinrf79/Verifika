"""Lo del banco de fuente: se agrega al modulo de app al importarlo desde el banco."""

def _cli():
    import collections
    llenos = collections.Counter(f for v in VISTA.values() for f, x in v.items() if x not in (None, "", []))
    print("campos con dato, por modelos:", dict(llenos))
    print("monitores sin pulgadas:", [k[2] for k, v in VISTA.items() if k[0] == "monitor" and not v["pulgadas"]])

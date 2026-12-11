"""El guardian de las tres corridas: por turno, lo que difiere entre corridas y lo que el codigo vio fallar."""
import collections, json, os, re, sys
D = os.path.dirname(os.path.abspath(__file__)) + "/"
corr = {e: [json.loads(l) for l in open(f"{D}final_{e}.jsonl")] for e in ("R1", "R2", "R3")}
cuenta = collections.Counter()
por_turno = collections.defaultdict(dict)
for e, L in corr.items():
    for d in L:
        por_turno[(d["charla"], d["turno"])][e] = d
        h = d["herramientas"]
        cuenta[e, "turnos"] += 1
        cuenta[e, "rechazos"] += sum("rechazo" in x for x in h)
        cuenta[e, "no_paso"] += "NO PASO" in d["bot"] or "SIN RESPUESTA" in d["bot"]
        cuenta[e, "duplicado_frenado"] += sum("ya esta anotado" in x.get("resultado", "") for x in h)
        cuenta[e, "rotulo_repetido"] += sum(any("ya dice" in m for m in x.get("rechazo", [])) for x in h)
        cuenta[e, "seg"] += d["seg"]
        if re.search(r"\{\{", d["bot"]):
            cuenta[e, "marca_sin_llenar"] += 1
for e in corr:
    print(e, {k[1]: round(v, 1) for k, v in cuenta.items() if k[0] == e})
print("\nTURNOS DONDE EL PEDIDO DIFIERE ENTRE CORRIDAS")
dif = 0
for k, rs in sorted(por_turno.items(), key=lambda x: (x[0][0], x[0][1])):
    peds = {e: rs[e]["pedido"] for e in rs}
    if len(set(peds.values())) > 1:
        dif += 1
        print(f"\n{k[0]} {k[1]} C: {next(iter(rs.values()))['cliente'][:120]}")
        for e, p in peds.items():
            print(f"  {e}: {p.replace(chr(10), ' | ')[42:300]}")
print("\ntotal de turnos con pedido distinto:", dif, "de", len(por_turno))

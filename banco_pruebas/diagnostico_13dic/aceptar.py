"""Acepta la lectura de un turno para su entrada nueva, despues de revisar el cambio con ver_cambio.py.
uso: python3 aceptar.py                 # la lectura de antes sigue valiendo con la entrada nueva
     python3 aceptar.py nueva.json      # la lectura se rehizo leyendo la entrada nueva"""
import json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
p = open(os.path.join(AQUI, "pendiente_claude.txt"), encoding="utf-8").read()
clave = p.split("\n", 1)[0].replace(" CAMBIO LA ENTRADA", "")
ent_arch, lec_arch = os.path.join(AQUI, "entradas_claude.json"), os.path.join(AQUI, "lecturas_claude.json")
ent, lec = json.load(open(ent_arch, encoding="utf-8")), json.load(open(lec_arch, encoding="utf-8"))
ent[clave] = p.split("\n", 1)[1][:6000]
if len(sys.argv) > 1:
    lec[clave] = json.load(open(sys.argv[1], encoding="utf-8"))
json.dump(ent, open(ent_arch, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(lec, open(lec_arch, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("aceptada", clave, "con lectura nueva" if len(sys.argv) > 1 else "con la lectura de antes")

"""Lo que cambio en la entrada de Luna de un turno, contra la que se escribio su lectura. uso: python3 ver_cambio.py"""
import difflib, json, os
AQUI = os.path.dirname(os.path.abspath(__file__))
p = open(os.path.join(AQUI, "pendiente_claude.txt"), encoding="utf-8").read()
clave = p.split("\n", 1)[0].replace(" CAMBIO LA ENTRADA", "")
nueva = p.split("\n", 1)[1][:6000]
vieja = json.load(open(os.path.join(AQUI, "entradas_claude.json"), encoding="utf-8")).get(clave, "")
print(clave)
for x in difflib.unified_diff(vieja.splitlines(), nueva.splitlines(), lineterm="", n=0):
    print(x)
print("LECTURA:", json.dumps(json.load(open(os.path.join(AQUI, "lecturas_claude.json"), encoding="utf-8"))[clave], ensure_ascii=False)[:1500])

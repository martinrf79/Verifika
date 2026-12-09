"""EL ARTICULO, EL DATO DOS, 9-dic-2026: el articulo que elige el codigo, controlado contra la tienda con un filtro escrito aparte,
sobre las lecturas grabadas de los 300 casos generados. Sin modelo.

    python3 banco_pruebas/formulario/articulo.py G1L1 G1L2 G1L3
"""
import sys, json, csv, unicodedata
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, os.path.join(AQUI, '..', '..'))
import respuesta as R
def n(s): return unicodedata.normalize('NFKD', str(s or '')).encode('ascii','ignore').decode().lower().strip()
filas = {r['id']: r for r in csv.DictReader(open(os.path.join(AQUI, '../../data')+'/clientes/verifika_prod/productos.csv'))}
def permitidos(rubro, oro):
    rs = [r for r in filas.values() if r['categoria'] == rubro and int(r['stock']) > 0]
    verif = True
    for c in oro.get('condiciones', []):
        f = c['campos'][0]
        if f == 'marca':
            vs = [n(v) for v in c['valores']]; rs = [r for r in rs if (n(r['marca']) in vs) != c.get('niega', False)]
        elif f == 'color':
            vs = [n(v) for v in c['valores']]; rs = [r for r in rs if (n(r['color']) in vs) != c.get('niega', False)]
        elif f == 'precio':
            if 'max' in c: rs = [r for r in rs if int(r['precio_ars']) <= c['max']]
            if 'min' in c: rs = [r for r in rs if int(r['precio_ars']) >= c['min']]
        else: verif = False
    if oro.get('nombrado'):
        nm = n(oro['nombrado']); rs2 = [r for r in rs if nm in n(r['nombre'])]
        if rs2: rs = rs2
        else: verif = False
    o = oro.get('orden')
    if o and rs:
        p = sorted(int(r['precio_ars']) for r in rs); ext = p[0] if o.endswith('asc') else p[-1]
        rs = [r for r in rs if int(r['precio_ars']) == ext]
    return {f"{r['categoria']} | {r['marca']} | {r['modelo']}" for r in rs}, verif
casos = {x['clave']: x for x in json.load(open(os.path.join(AQUI, 'casos/G1.json')))}
def medir(corrida):
    """Cuantas lineas verificables, cuantas bien y cuales mal, de una corrida grabada."""
    tot = ok = nover = 0; malos = []
    for l in open(os.path.join(AQUI, f'grabado/{corrida}.jsonl')):
        d = json.loads(l); caso = casos.get(d['clave'])
        if not caso: continue
        for rubro, oro in caso['oro']['rubros'].items():
            lineas = [x for x in d['formulario'].get('lineas', []) if x.get('rubro') == rubro]
            nombrado = next((p.get('nombrado') for p in caso['plan']['lineas'] if p['rubro'] == rubro), None)
            perm, verif = permitidos(rubro, {**oro, 'nombrado': nombrado})
            if not verif: nover += 1; continue
            tot += 1
            if not lineas: malos.append((corrida, d['clave'], rubro, 'sin linea')); continue
            eleg = set()
            for x in lineas:
                eleg |= set(R.resolver_linea(x)['elegidos'])
            if (eleg and eleg <= perm) or (not perm and not eleg): ok += 1
            else: malos.append((corrida, d['clave'], rubro, sorted(eleg)[:3], len(perm)))
    return tot, ok, nover, malos


if __name__ == '__main__':
    for cor in sys.argv[1:]:
        tot, ok, nover, malos = medir(cor)
        print(f'{cor}: lineas verificables {tot}, bien {ok}, mal {tot - ok}; no verificables por fichas {nover}')
        for m in malos[:25]: print(m)

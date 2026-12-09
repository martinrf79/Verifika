"""EL ARTICULO, EL DATO DOS, 9-dic-2026: el articulo que elige el codigo, controlado contra la tienda con un filtro escrito aparte,
sobre las lecturas grabadas de los 300 casos generados. Sin modelo.

    python3 banco_pruebas/formulario/articulo.py G1L1 G1L2 G1L3
    python3 banco_pruebas/formulario/articulo.py --techo G1L1 G1L2 G1L3   # solo donde Luna leyo bien: el techo del codigo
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


def _formulario(d):
    """Lo que leyo Luna pasado por la lectura de hoy, sin modelo: asi cuenta el control de la lectura. Lo grabado queda
    como estaba."""
    import lectura
    if d.get('lectura') and d['clave'] in casos:
        return lectura.resolver(json.loads(json.dumps(d['lectura'])), casos[d['clave']]['mensaje']) or d['formulario']
    return d['formulario']
def dato1_ok(lineas, oro):
    """Luna leyo bien la linea: la cantidad, el orden y cada condicion del oro, con su valor o su tope."""
    if not lineas or sum(int(x.get('cantidad') or 1) for x in lineas) != oro['cantidad']:
        return False
    for x in lineas:
        lo = x.get('orden') or {}
        if (f"{lo.get('campo')}:{lo.get('sentido')}" if lo.get('campo') else None) != oro.get('orden'):
            return False
        cs = x.get('condiciones') or []
        for c in oro.get('condiciones', []):
            hit = [y for y in cs if y.get('campo') in c['campos'] and bool(y.get('niega')) == bool(c.get('niega'))]
            if not hit:
                return False
            if 'max' in c and not any((y.get('max') or 0) == c['max'] for y in hit):
                return False
            if 'valores' in c and not any(any(n(v) in n(y.get('valor') or y.get('dicho')) for v in c['valores'])
                                          for y in hit):
                return False
    return True


def medir(corrida, techo=False):
    """Cuantas lineas verificables, cuantas bien y cuales mal, de una corrida grabada. Con techo, solo las lineas que
    Luna leyo bien: lo que mide es el codigo solo."""
    tot = ok = nover = 0; malos = []
    for l in open(os.path.join(AQUI, f'grabado/{corrida}.jsonl')):
        d = json.loads(l); caso = casos.get(d['clave'])
        if not caso: continue
        form = _formulario(d)
        for rubro, oro in caso['oro']['rubros'].items():
            lineas = [x for x in form.get('lineas', []) if x.get('rubro') == rubro]
            nombrado = next((p.get('nombrado') for p in caso['plan']['lineas'] if p['rubro'] == rubro), None)
            if techo and not dato1_ok(lineas, oro): continue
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
    techo = '--techo' in sys.argv
    for cor in [a for a in sys.argv[1:] if a != '--techo']:
        tot, ok, nover, malos = medir(cor, techo)
        print(f'{cor}: lineas verificables {tot}, bien {ok}, mal {tot - ok}; no verificables por fichas {nover}')
        for m in malos[:25]: print(m)

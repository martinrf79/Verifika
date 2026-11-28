"""El s3 con su control: cada mensaje, hasta dos pedidos a Luna; si el corte no pasa `separar.control`, el mensaje entero
es un fragmento. Graba en `separar_s3.jsonl`. 28-nov, FICHA 113."""
import sys,json,time,threading,concurrent.futures as cf;sys.path.insert(0,'/home/user/Verifika/banco_pruebas/flujo/primeros');sys.argv=['x']
import separar as S, llamada0_modelos as L
OUT='/home/user/Verifika/banco_pruebas/flujo/primeros/separar_s3.jsonl'
lock=threading.Lock()
def uno(c,p,m):
    intentos=[];seg=0;dol=0
    for k in range(2):
        for r in range(4):
            try: sal,e,s,sg,dl,_=L.pedir(c,p,m['texto']);break
            except Exception as ex:
                if r==3: raise
                time.sleep(2**r)
        ts=(sal or {}).get('textos') or [];pr=S.control(m['texto'],ts)
        seg+=sg;dol+=dl;intentos.append({'textos':ts,'problemas':pr,'seg':sg})
        if not pr: break
    final=intentos[-1]['textos'] if not intentos[-1]['problemas'] else [m['texto']]
    d={'corrida':c,'prompt':p,'id':m['id'],'conj':m['conj'],'intentos':intentos,'textos':final,'seg':round(seg,2),'dolares':dol,'cayo':bool(intentos[-1]['problemas'])}
    with lock: open(OUT,'a').write(json.dumps(d,ensure_ascii=False)+'\n')
    return d
hay=set()
try: hay={(d['corrida'],d['prompt'],d['id']) for d in map(json.loads,open(OUT))}
except FileNotFoundError: pass
ms=S.mensajes();g=0
for c,p in [('luna-none','s3'),('luna-none','s3#2'),('luna','s3'),('luna','s3#2')]:
    f=[m for m in ms if (c,p,m['id']) not in hay]
    with cf.ThreadPoolExecutor(6) as ex:
        for d in ex.map(lambda m:uno(c,p,m),f): g+=d['dolares']
print('gasto',round(g*100,2),'centavos')

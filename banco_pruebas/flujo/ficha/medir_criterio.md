# La ficha medida por casillero, criterio escrito antes de correr (30-nov-2026)

Orden de Martin, 30-nov: medir cada paso por separado, con numeros que se puedan creer, antes de construir. Metodo de la
FICHA 115, seccion 2. El problema es el seguimiento del estado del dialogo: se mide como en MultiWOZ, la ficha entera por
turno y cada casillero por separado, y cada casillero se corrige a su manera, como en ExtractBench.

## La muestra, elegida por regla y no a mano

- Las siete charlas del banco con varios productos, envios, pago o referencias: C21, K07, K10, K13, K17, K20 y K21,
  todos sus turnos, 27.
- Los diez primeros de `primeros/largos40.json` por id, D001 a D010: escritos por otra herramienta, nunca usados para un
  prompt.
- De `primeros/reales.json`, mensajes reales de produccion, todos los que tienen mas de un pedido o algo global: son 7.
- Total 44 turnos. Las ambiguas y las de productos que la tienda no tiene entran igual y cuentan en el mismo porcentaje,
  Martin, 30-nov: tambien tienen una respuesta correcta, la duda o el no hay.
- Ojo, sesgo declarado: antes de escribir las fichas correctas ya habia leido lo que Luna devolvio en K07 t0, K13 t0,
  K20 t0, K21 t0, t1 y t6, C21 t1 y K10 t4. Las otras 36 no.

## La ficha correcta, `oro.json`, escrita a mano antes de correr

Por turno, el estado completo despues del mensaje, no solo lo nuevo: cada linea de producto con rubro, cantidad, destino,
estado, lo que dijo el cliente de ella, y los productos de la tienda que sirven; el pago en partes, los temas, si hay duda
y el nombre. Los productos que sirven se escriben como filtro sobre `conceptos/fuente.VISTA`, no como lista, para que
salga del catalogo y no de memoria. Una linea cuyo producto correcto depende de un juicio que la ficha no trae, como
"una placa que le de para 1080p", no lleva filtro y no cuenta en el dato 2. No se cambia el oro despues de ver un
resultado; si una esta mal, se corrige en su propio commit diciendo por que.

## Los casilleros y como se corrige cada uno

Cada linea se expande en unidades, una por cantidad; cantidad 0 cuenta como 1. Asi da igual si Luna escribe dos mouse en
una linea o en dos.

1. **rubro**: las unidades activas, sin las descartadas, contadas por rubro, iguales al oro.
2. **destino**: las unidades contadas por rubro y destino, iguales al oro. El destino del pedido vale para la linea que
   no trae el suyo. Un destino escrito como frase, "uno a Rosario y uno a Rio Cuarto", no es un lugar y no coincide.
3. **estado**: cada unidad activa con un estado que el oro acepta. "Dame precio" acepta pedido o consultado.
4. **pago**: las partes, medio y porcentaje, iguales al oro. El medio es de la lista de `agente.MEDIOS`; vacio si no lo
   dijo.
5. **temas**: los temas de la FAQ que pregunta: estan todos los del oro y ninguno fuera de los aceptados.
6. **duda**: Luna marca duda si y solo si el oro la marca.
7. **nombre**: igual al oro.
8. **dato 2**: por cada linea del oro con filtro, la linea de Luna del mismo rubro y destino pasa por el codigo que ya
   existe, `primeros/condicion.escanear` y `resolver`, mas el nombre del modelo contra el catalogo; el primer producto que
   ofrece el codigo tiene que estar entre los que sirven. Si el oro dice no hay, el codigo tiene que decir nada cumple o
   no hay. Si el oro dice duda, vale que el codigo quede ambiguo o que Luna marque la duda.

Un casillero cuenta en un turno solo si el oro o Luna traen algo en el: un turno sin pago no infla el pago. La ficha
entera esta bien si todos los casilleros que cuentan estan bien.

Con duda en el oro, como K20 t0, el oro marca las lineas que no se pueden saber como opcionales: rubro y destino exigen
las seguras y no castigan las otras.

## Las pruebas, una variable por vez, dos corridas cada una

0. **El oro por el codigo**, sin modelo: el dato 2 con la ficha perfecta. Es el techo del codigo. Si aca no llega, mejorar
   a Luna no sirve, y se para.
1. **A**, Luna con el esquema y el prompt de `interpretar.py` tal cual, dos corridas.
2. **B**, el esquema achicado: una linea por destino, el orden en cada linea, el pago en partes con medio de la lista.
   Dos corridas.
3. **C**, B mas la lista de lo que el cliente ya vio, con su nombre de la tienda, en lugar de la charla cortada a 700
   caracteres. Dos corridas. Solo si B no empeora.

Cada corrida dice por casillero cuantos turnos bien sobre cuantos cuentan, y cada error con su clase: falta, sobra u otro
valor. Las dos corridas de cada prueba dicen ademas en cuantos turnos coinciden.

## El umbral, Martin, 30-nov

Se pasa a la etapa siguiente con 95 de cada 100 en cada casillero, y con las dos corridas coincidiendo en 90 de cada 100
turnos. El que no llega se mira por su clase de error: si es de forma, se cambia el esquema; si es de comprension y sigue
igual despues de dos rondas, no se insiste, pasa a duda y el codigo pregunta.

    python3 banco_pruebas/flujo/ficha/medir.py --oro                 # prueba 0, sin modelo
    python3 banco_pruebas/flujo/ficha/medir.py A --correr 1          # una corrida de la prueba A, grabada
    python3 banco_pruebas/flujo/ficha/medir.py A                     # la tabla de la prueba A, sus dos corridas
    python3 banco_pruebas/flujo/ficha/medir.py A --ver               # ademas, cada error

## Lo medido, 30-nov

Antes de creer los numeros se reviso el corrector contra lo grabado: el lector del pago de la prueba A borraba el signo
de porcentaje y la barra, y el dato 2 se quedaba sin linea cuando fallaba el destino. Se arreglo el corrector y se
corrigieron tres cosas del oro, escritas en `oro.py`. Las tablas son despues de eso.

Prueba 0, el codigo con la ficha perfecta, lineas distintas: charlas 23 de 23, reales 12 de 12, largos 22 de 28. Lo que
falla es la condicion en palabras: "16 de ram, mejor si son 2 de 8" exige las dos, "no el de 24" exige 24, y no se leen
"que no haga ruido", "usb" en auriculares, "pendrive de 64" ni "hasta 40" sin la palabra lucas.

| Prueba | Ficha entera | rubro | destino | estado | pago | temas | duda | dato 2 | Coinciden |
|---|---|---|---|---|---|---|---|---|---|
| A, corrida 1 | 20 de 44 | 97,7 | 41,2 | 100 | 78,6 | 71,4 | 2 de 4 | 65,9 | 21 de 44 |
| A, corrida 2 | 24 de 44 | 93,2 | 52,9 | 95,5 | 92,9 | 75,0 | 2 de 4 | 72,7 | |
| B, corrida 1 | 28 de 44 | 95,5 | 87,5 | 100 | 100 | 77,8 | 2 de 6 | 81,8 | 27 de 44 |
| B, corrida 2 | 31 de 44 | 95,5 | 75,0 | 100 | 100 | 87,5 | 2 de 2 | 84,1 | |
| C, corrida 1 | 30 de 44 | 95,5 | 87,5 | 100 | 100 | 62,5 | 2 de 3 | 84,1 | 29 de 44 |
| C, corrida 2 | 30 de 44 | 88,6 | 75,0 | 100 | 100 | 76,5 | 2 de 4 | 86,4 | |

Cada prueba cuesta 3 centavos los 44 turnos, mediana de 3,3 a 4,1 segundos, una cita falsa en seis corridas.

- B gana sobre A en lo que es forma: el destino como lugar y el pago en partes. Se queda B.
- C no cambia nada sobre B: se descarta.
- Lo que no llega al 95 en B, por clase: el mensaje que no cierra, K20 y K21, junta casi todos los errores de destino y
  rubro; la condicion que pasa al producto siguiente, K17; temas que faltan, factura A y mayoristas; duda marcada por
  cosas que no son de interpretacion, si entra la placa o "factura a"; un producto que se pierde en un mensaje largo.
- Las dos corridas coinciden en 6 de cada 10 turnos: leer dos veces y preguntar cuando difieren preguntaria en un tercio
  de los turnos. Tal como se planteo, no sirve.

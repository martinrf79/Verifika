# FICHA 117 — LO NO ENTENDIDO SE REPREGUNTA (30-nov-2026, para la sesion siguiente)

Se lee con la FICHA 116, de la que es la clase primera del orden. Martin, 30-nov.

## 1. El defecto, medido

Cuando el codigo del dato 2 no tiene regla para una condicion del cliente, la deja como sin dato, no filtra, y ofrece
igual como si cumpliera. En la prueba 0 de `banco_pruebas/flujo/ficha/medir.py`, D004: "un mouse inalambrico chiquito que
no haga ruido al hacer click" ofrece el G Pro X Superlight; existe el M220 Silent. Es el error que va a dar toda pregunta
nueva, porque ninguna regla la preve, y parece una respuesta correcta.

## 2. La regla, de clase

Nada de lo que dijo el cliente desaparece. Lo que ninguna regla toma:

1. Si cambia que producto corresponde, se repregunta en una linea: "con que no haga ruido, ¿buscas un mouse silencioso?".
2. Si la tienda no trae ese dato en ningun producto del rubro, repreguntar no ayuda: se dice que eso no se puede
   confirmar y se ofrece lo que cumple todo lo demas.
3. Nunca se ofrece algo como si cumpliera lo que no se leyo.
4. Lo comun no se pregunta: si todo lo dicho se leyo, como el M170, se contesta.

## 3. Como se mide antes de cablear

En `medir.py`, un veredicto nuevo del codigo, repregunta o no se puede confirmar, y el oro acepta cualquiera de los dos
donde la condicion no tiene regla. Se mide sin modelo, `--oro`, y sobre las corridas B grabadas. Lo que no puede pasar:
que una linea con algo sin leer salga ofrecida como si cumpliera. Lo que hay que vigilar: que no se repregunte de mas en
lo que si se leyo. El candado, en `tests/test_reglas_sin_choques.py` o en uno propio, con el registro de la 116.

## 4. El contrato entre los procesos, para que una falla tenga un solo duenio (30-nov, Martin)

Martin, 30-nov: que si algo falla sea por como se juntan las herramientas, no por como esta hecha cada una, y que eso se
pueda ver. Por eso cada proceso se prueba solo contra lo que tiene que entregar, y la union aparte.

La causa de D004 no estaba en ninguna de las dos piezas sino entre ellas. Luna, en las dos corridas B, entrego bien el
concepto `atributo:silencioso` y aparte "chiquito". El banco volvia a juntar todo en un texto y lo releia con el lexico:
el concepto se perdia, y "silencioso" en la tienda es un campo del teclado, que el mouse no trae. `condicion.resolver`
ya devolvia eso como sin dato, y el banco lo tiraba.

El contrato, lo que el dato 2 recibe por linea, escrito en `ficha/oro.PARTES`:
1. El nombrado, que lee la capa producto.
2. Los conceptos de la lista cerrada, que se atan por su condicion de `conceptos.json`, sin releer su nombre.
3. Las condiciones del producto en palabras del cliente, una por cosa que pide, con su modo pegado: "mejor si son 2 de
   8". Nada que no sea del producto, "urgente", "si hay", "para la facu". La referencia a otra linea resuelta, "la
   misma marca que el mouse" es Logitech. Lo que dice un concepto no se repite.
4. El orden.

El codigo, `ficha/medir.codigo`: cada condicion se lee sola; la que ninguna regla lee queda sin leer, entera; lo leido
que la tienda no trae como campo en el rubro, tambien. Si algo queda sin leer y lo leido existe, el veredicto es sin
leer, no se ofrece. La preferencia sin dato no cuenta, y nada cumple sigue siendo no hay.

El orden de la medicion, que es el orden de los procesos:
1. Prueba 0, el dato 2 solo con la entrada perfecta en la forma del contrato: `medir.py --oro`.
2. La interpretacion sola, por casillero contra el mismo oro: `medir.py B`.
3. La union: lo que hace el codigo con cada linea de Luna. Cada falla va a un proceso: si el codigo acierta con la linea
   del oro, la falla es de lo que le llego, la interpretacion; si no, del dato 2, y ya esta en la prueba 0. Una falla
   que no cae en ninguna seria de la union, y hoy no hay.

## 5. Lo medido, 30-nov, sin modelo

Prueba 0, 63 lineas distintas. Antes: 57 bien, y 4 que ofrecian lo que no sirve: D004 el G Pro X, D005 un G435, D007
un disco Seagate por un pendrive, D009 un Cloud II. Despues: 58 bien, D004 incluido; 0 ofrecidas que no sirven; 0 sin
leer de mas; 3 sin leer honestos, D005, D007 y D009, que son D2; 2 no hay de mas, D001 y D003, que son D1.

La union con las corridas B grabadas, 131 lineas por turno en cada una:

| | corrida 1 | corrida 2 |
|---|---|---|
| acierta | 121 | 119 |
| ofrece lo que no sirve, de la interpretacion | 4 | 2 |
| sin leer de mas, de la interpretacion | 3 | 6 |
| sin leer honesto, del dato 2 | 2 | 2 |
| sin leer honesto, de la interpretacion | 0 | 1 |
| no hay de mas, del dato 2 | 1 | 1 |

El casillero dato 2 de la tabla B baja de 36 a 35 y de 37 a 33 de 44, y es a la vista: antes el codigo ignoraba lo que
Luna ponia como condicion sin ser del producto, ahora lo repregunta. Esas condiciones son "necesito YA", "mejorame el
precio", "urgente para hoy", "retiro por el local", "para mi jefa", "para hablar con los amigos". Es la clase I6 del
registro: el prompt B pide "lo que pide y la lista no dice", sin decir que sea del producto. Lo ofrecido que no sirve
que queda es todo lo que Luna no entrego: K17, la condicion que no pasa al teclado, I4; D005, "como 60 lucas"
perdido; D006, el 3060 perdido. El codigo no puede ver lo que no le llega.

Candado: `tests/test_lo_no_leido.py`, ninguna linea de la prueba 0 ofrecida sin servir ni repreguntada de mas, y toda
linea del oro con su contrato.

Lo que sigue, en este orden: I6 en el prompt B, con el contrato de la seccion 4, dos corridas con Luna, comparando
todos los casilleros y la union; despues D1, D3 y D4 en codigo, con la prueba 0.

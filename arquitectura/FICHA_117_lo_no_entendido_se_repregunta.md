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

## 6. Lo hecho despues, 30-nov: el contrato en el prompt y D1 y D4 en el codigo

Una variable por prueba, con Luna y el oro de 44 turnos, y la prueba 0 y la union despues de cada arreglo de codigo.

1. Prueba D, `medir.SISTEMA_D`: B con el contrato de la seccion 4 en la definicion de las condiciones, con ejemplos que no
   estan en la muestra. Clase I6.
2. D1 en `primeros/condicion._numero`: el valor exacto toma el modo como cualquier condicion, "no el de 24" saca el de 24;
   el tope y el piso ya traen su direccion en el operador de `numeros.leer` y el modo no se les aplica. Sobre los cuatro
   conjuntos de `condicion.py --atar` da lo mismo que antes; tres casos escritos nuevos.
3. D4 en `medir.por_modelo`: las palabras del nombrado que son del vocabulario de modelos de la tienda, sacado de la
   fuente, tienen que estar todas en el modelo ofrecido; si ningun producto las trae, no hay, y no se ofrece otro. Varios
   modelos que calzan son duda salvo que el cliente de un orden, "la Fury Beast mas barata".
4. Prueba E, `medir.SISTEMA_E`: D con el tope de plata de cada producto en sus condiciones y no en el presupuesto del
   total. En B y en D, D005 dejaba "como 60 lucas" en el presupuesto y el codigo ofrecia sin tope.

Tres corridas de D y de E, dos de B, con el codigo de los puntos 2 y 3:

| | B | D | E |
|---|---|---|---|
| ficha entera, de 44 | 28, 29 | 32, 34, 30 | 32, 29, 34 |
| dato 2, de 44 | 35, 33 | 37, 36, 36 | 37, 38, 38 |
| union, ofrece lo que no sirve, de 131 | 4, 2 | 3, 3, 3 | 2, 3, 3 |
| union, sin leer de mas | 3, 6 | 1, 1, 1 | 1, 1, 1 |
| condiciones que no son del producto | 7, 11 | 1, 2 | 1, 2 |
| las corridas coinciden, de a dos | 27 | 34, 33, 34 | 29, 30, 29 |
| coinciden sin contar el estado | 27 | 35, 33, 35 | 31, 34, 31 |

Prueba 0: 59 de 63 lineas bien, ninguna ofrecida sin servir; D003 pasa por D1. Lo que queda: D001, "mejor si son 2 de 8"
exige las dos, porque "mejor si" no esta entre las formas de preferir de `condicion.PREFIERE`, y sumarla es sumar una
expresion a una lista, que se consulta con Martin; y los tres sin leer honestos de D2.

D queda como base: mejora a B en todo. E corrige D005 en las tres corridas, un dato 2 mas por corrida, pero sus corridas
coinciden menos, sobre todo en los temas, y la causa no esta probada: por la regla de la FICHA 116, lo que baja se explica
o no entra. Decide Martin. La diferencia de estado entre corridas, pedido o consultado, la mayoria en turnos donde el oro
acepta los dos, la cuenta la coincidencia y no el casillero estado.

Prueba F, `medir.SISTEMA_F`, clase I3: D con cada tema explicado por las palabras clave de la FAQ de la tienda. Tres
corridas: temas 15 de 18, 16 de 18 y 12 de 17, apenas mejor que D, pero rubro 34, 41 y 40 de 44 y destino 7, 8 y 13 de
16; ficha entera 25, 27 y 26 contra 32, 34 y 30; las corridas coinciden 23, 21 y 25 de 44. La lista mas larga le saca
atencion a los productos. No entra: I3 sigue abierta, y lo que queda probar es darle a Luna solo los temas que el
mensaje puede tocar, no la FAQ entera, o reconocer el tema por codigo con las mismas palabras de la FAQ.

## 7. Que ninguna decision pise a otra: las lecturas se comparan en el catalogo (30-nov, Martin)

Martin, 30-nov: si se elige un camino entre A, B y C, las preguntas de los otros quedan mal y las funciones chocan. Lo
que se cuenta como bien, por pedido suyo: lo que acierta, y lo que repregunta o dice que no tiene el dato sin que se
caiga la venta. El codigo no elige una lectura: las calcula contra la fuente y decide por el resultado, como la
aclaracion selectiva de la literatura, CLAM y "Clarify When Necessary": se pregunta solo si las lecturas dan respuestas
distintas.

1. Nada cumple todo: no hay, con lo mas cercano y lo que no cumple, `medir.codigo`, veredicto cercano. Ya lo calculaba
   `condicion.resolver`; el banco lo tiraba. D001 sale sin decidir si "mejor si son 2 de 8" exige o prefiere.
2. Las dos lecturas, `medir.con_lecturas`: un producto sin condiciones propias se lee tambien con las condiciones de lo
   que el cliente habia dicho antes de pedirlo. Si el catalogo da lo mismo, se contesta; si da distinto, se muestran los
   dos. K17 sale sin decidir si la condicion pasa al teclado. Lo dicho en el mismo mensaje no se hereda, y lo que el
   rubro no trae como campo no es una lectura suya.
3. El orden del mensaje, `medir.orden_del_mensaje`: el codigo lee el mensaje con el mismo lexico y agrega el orden a las
   lineas a las que se refiere el turno, si no lo traen. Luna pierde "cual es el mas barato de esos teclados?" en seis de
   ocho corridas, porque lo toma como pregunta.

Dato 2 bien para el cliente, por turno, de 44, y turnos que terminan en pregunta:

| | corrida 1 | corrida 2 | corrida 3 |
|---|---|---|---|
| B | 42, 7 preguntas | 44, 11 | |
| D | 43, 6 | 42, 6 | 41, 7 |
| E | 44, 6 | 43, 5 | 43, 5 |

Las dos lecturas se activan solo en K17|1 y K17|2, en las ocho corridas: no hay preguntas de mas por esta regla. Con
la ficha perfecta, 60 de 63 lineas bien y las 3 restantes sin leer honestos.

Lo que queda mal, por proceso: en D, D005, el tope en el presupuesto, que es justo lo que corrige E, y lineas que Luna
pierde en mensajes largos, D008, K20 y K21, clase I5; en E, D009, donde Luna pierde "USB" en dos corridas. El codigo no
ve lo que no le llega.

Con esto la prueba E queda por encima de D en el dato 2 en las tres corridas, 97,7 a 100 contra 93,2 a 97,7, y su menor
coincidencia entre corridas esta en los temas y el estado, que no tocan el dato 2. Lo que falta para creerlo fuera de
lo mirado: la validacion con D011 a D040, con su oro escrito a mano antes de correr.

## 8. La informacion rotativa, prueba G (30-nov, Martin)

Martin: darle a Luna informacion que cambia con cada mensaje, sobre todo en las multipreguntas. `medir.pista` lee cada
mensaje con lo que la fuente ya trae: los rubros por los alias, los temas por las palabras de la FAQ y de los alias, solo
los de la lista de Luna, las cifras, las caracteristicas del lexico sin las que se pisan, las marcas y las palabras de
nombres de productos que estan en pocos modelos. Es un solo lector para toda pregunta: lo rotativo es el resultado, no
la herramienta. Lo que no reconoce es lo que la fuente no trae escrito, y se suma a la fuente, no a otra herramienta.
G es E con ese bloque en cada mensaje y una regla: cada cosa del bloque queda donde corresponde o no corresponde.

Tres corridas, con E:

| | E | G |
|---|---|---|
| dato 2 bien para el cliente, de 44 | 44, 43, 43 | 44, 44, 43 |
| turnos con pregunta | 6, 5, 5 | 6, 7, 7 |
| union, ofrece lo que no sirve | 0, 1, 1 | 0, 0, 0 |
| destino, de 16 | 14, 13, 14 | 9, 8, 14 |
| ficha entera, de 44 | 34, 29, 34 | 28, 24, 32 |
| coinciden sin estado | 31, 34, 31 | 30, 28, 28 |

G no pierde el USB de D009, que es lo que le faltaba a E, y en ninguna corrida ofrece lo que no sirve. Pero el destino
cae en dos corridas, casi todo en K20 y K21, el mensaje de los siete articulos que no cierra, I1, donde un error se
repite en hasta seis turnos. La causa no esta probada: por la regla de la FICHA 116 no entra como base. Lo que queda mal
en el dato 2, con E o con G, son lineas que Luna cuenta o pierde en mensajes largos, I1 e I5: lo siguiente es el
validador de I1, el codigo cuenta las unidades por destino contra el mensaje y le devuelve a Luna el error concreto una
vez, que es la informacion rotativa en la otra direccion.

## 9. El validador de la cuenta, prueba H, clase I1 (30-nov)

`medir.validar` lee las cantidades del mensaje y controla que la ficha de Luna cierre, con cuatro controles
aritmeticos: por producto, en el primer mensaje, entre la mayor cantidad nombrada y la suma de todas, sin lo que el
cliente dice que ya tiene; el total dicho, "son 7 articulos", "los otros dos"; el resto, "lo demas", en toda la charla
del cliente, sin unidades sin destino; y un destino de la ficha anterior no se pierde si el mensaje no habla de
destinos. Si no cierra, se le devuelve a Luna su ficha y el error concreto una vez, con la salida "si estaba bien,
devolvela igual; si no se puede saber, ponelo en duda". De la segunda respuesta se toman los productos y la duda; el
pago, el nombre y el presupuesto quedan los de la primera: en una corrida sin eso Luna rehizo la ficha y perdio el pago
70/30 por cuatro turnos, `medir_H_rehace_ficha*.jsonl`.

Arnes sin modelo, sobre las once corridas grabadas de B, D, E y G: marca 33 fichas que estan mal y no ve 9; las 18
que marca bien hechas son K20|0 y K21|0, los mensajes que no cierran y donde el oro pide duda. Con el oro no marca nada
fuera de esos dos; con una ficha rota no se cae.

Tres corridas de H, que es E con el validador, revisando 3 a 6 turnos por corrida:

| | E | H |
|---|---|---|
| dato 2 bien para el cliente, de 44 | 44, 43, 43 | 43, 44, 44 |
| ofrece lo que no sirve | 0, 1, 1 | 0, 0, 0 |
| rubro, de 44 | 42, 41, 42 | 42, 43, 44 |
| destino | 14, 13, 14 | 15 de 16, 13 de 16, 17 de 17 |
| ficha entera, de 44 | 34, 29, 34 | 34, 31, 35 |
| coinciden sin estado | 31, 34, 31 | 33, 32, 30 |

H queda igual o mejor que E en todo lo que toca, y en ninguna corrida ofrece lo que no sirve. Lo que no mueve: la
coincidencia entre corridas sigue lejos del 90 de Martin, y los temas siguen entre 10 y 15 de 16 a 18, I3. La
variacion de Luna entre corridas pesa tanto como cualquier cambio: tres corridas por prueba es lo minimo para leer
algo.

Lo que todavia ofrece lo que no sirve en la union de D es de la interpretacion: K17, la condicion que no pasa al teclado,
I4, espera a Martin; D005, el tope en el presupuesto, I7, lo que mide E. La referencia a otra linea, "de la misma marca
que el mouse", Luna no la resuelve aunque el prompt lo pide: sale sin leer, honesto.

## 10. La validacion fuera de lo mirado, D011 a D040 (30-nov)

Lo pedido en la FICHA 116, seccion 2: los treinta largos que no se habian leido, con el oro escrito a mano antes de
correr, `ficha/oro.ORO_VAL`, y la base H corrida tres veces, `medir.py H --val`. Antes de creer los numeros se reviso el
corrector contra lo grabado: tres errores del oro, corregidos en sus commits y escritos en `oro.py`, y ninguno del
corrector que cambie un veredicto. Queda anotado que el dato 2 empareja por rubro en orden: en D020 y D034 la linea del
oro cayo con otra de Luna del mismo rubro, y con la pareja correcta el resultado era el mismo.

Prueba 0, la ficha perfecta por el codigo, 81 lineas: acierta 74, sin leer honesto 4, sin leer de mas 1, y ofrece lo
que no sirve 2, contra 0 en los 44. Las dos son clases nuevas: "wifi 6" leido como wifi, y el auricular USB para una
tablet.

| | los 44 mirados, H | los 30 de la validacion, H |
|---|---|---|
| dato 2 bien para el cliente | 43, 44 y 44 de 44 | 24, 21 y 23 de 29 |
| ofrece lo que no sirve, lineas | 0, 0, 0 | 2, 2, 3 |
| rubro | 42, 43, 44 de 44 | 28, 25, 27 de 30 |
| temas | 10 a 15 de 16 a 18 | 14, 12, 13 de 18 a 19 |
| ficha entera | 34, 31, 35 de 44 | 14, 11, 14 de 30 |
| coinciden, por par | 30 a 33 de 44 | 15 y 16 de 30 |

Lo arreglado no generaliza entero. Los 19 turnos mal para el cliente en las tres corridas, por clase:

- 9, D5, el nombrado: el codigo lee el nombrado solo contra los modelos. El modelo escrito junto, "wh1000xm5", da no hay;
  "rtx", del vocabulario de las placas, deja sin la TUF F15 a la notebook "con la RTX 4050"; lo que no es modelo,
  "ergonomico partido", "laser", "ATX 3.0", se pierde sin avisar y se ofrece cualquiera o se dice no hay. Es del dato 2,
  en el codigo, y sin modelo: lo no leido del nombrado tiene que quedar sin leer, como las condiciones.
- 5, I9, el rubro vecino: Luna pone los routers mesh como fuera y la tarjeta micro SD como almacenamiento externo, donde
  el codigo ofreceria un pendrive. Es de la interpretacion.
- 2, R1 ampliada: "red" se lee como el color rojo y "blanco y negro" como dos colores; y "wifi 6" se lee a medias.
- 2, I7 ampliada: el tope "hasta 80 lucas" dicho para dos alternativas queda en una sola.
- 1, I5: los mouse pads de la oficina se pierden en el mensaje largo.

Lo que no cambia de los 44: Luna sigue poniendo como condicion lo que no es del producto, "para editar video", "uno para
cada PC", que sale sin leer, honesto; marca duda de mas, I2; y los temas no llegan, I3. Lo nuevo de la interpretacion
es el rubro vecino. Las corridas coinciden en la mitad de los turnos, peor que en los 44: los mensajes largos varian mas.

Los candados de lo que queda abierto, como tests que fallan: `tests/test_validacion_fuera_de_lo_mirado.py`. Lo que
sigue, por peso: D5 en el codigo, sin modelo; despues R1 en el lexico; despues I9 e I3 en la interpretacion.

# BITÁCORA DEL LOOP DE MEJORA — desde el 11-dic-2026

Pedido de Martín el 11-dic: un loop que prueba cambios generales sobre el arnés del banco, `banco_pruebas/formulario/`,
con pruebas reales, para que el bot venda y no alucine, y que lo arreglado sirva para preguntas parecidas. No toca
`app/` ni producción.

## Cómo se trabaja

- **Dos grupos.** Arreglar: 20 de los 30 reales, sus tres corridas de Luna RA1 a RA3, las charlas M1 a M3 y las 58
  clases de V1. Guardado: los otros 10 reales y 17 mensajes reescritos con otras palabras, `guardado.json`, claves X01
  a X17. Lo guardado no se mira para diseñar un cambio.
- **Gratis primero.** `rejugar.py --foto <etiqueta>` pasa todo lo grabado por el código de hoy en unos segundos.
  `--comparar` muestra solo los turnos que un cambio movió; se revisan a mano con los cuatro casilleros.
- **Un cambio general por vuelta.** Si un turno que salía bien sale mal, el cambio se deshace.
- **Real después.** Solo cuando un cambio toca la lectura del modelo hace falta volver a llamar a Luna.

## Topes de Martín, 11-dic

Luna hasta 1 dólar, Gemini hasta 1 dólar y solo si hace falta. Lo gastado, al precio del repo, 0,10 y 0,50 dólares por
millón de tokens de Luna:

| Corrida | Qué | Tope pedido | Gastado estimado | Acumulado Luna |
| --- | --- | --- | --- | --- |
| 48880586428 | Punto de partida del guardado: X01 a X17, 22 turnos, lectura y armado | 0,35 | 0,158 | 0,158 |
| 48882073385 | Vuelta 1, forma a: redacción sobre 181 turnos grabados | 0,15 | 0,028 | 0,186 |
| 48883501188 | Vuelta 1, forma b: la FAQ general opcional | 0,10 | 0,026 | 0,211 |
| 48884505452 | Vuelta 1, forma c: tres veces los mismos 181 turnos | 0,15 | 0,077 | 0,288 |
| 48888209723 | Guardado rearmado sobre sus lecturas, con condición libre y redacción | 0,15 | 0,003 | 0,291 |
| 48890804051 | Guardado rearmado tras las vueltas 2 y 3 | 0,05 | 0,004 | 0,295 |
| 48892872534 | Guardado rearmado tras la vuelta 5 | 0,05 | 0,004 | 0,299 |
| 48895658619 | Guardado rearmado tras la vuelta 6 | 0,05 | 0,003 | 0,302 |
| 48899102747 | Punto de partida del guardado ampliado: Y01 a Y30 y los 10 originales, 80 turnos, lectura y armado | 0,62 | 0,584 | 0,886 |
| 48922281748 | Casos nuevos Z01 a Z36, 44 turnos, con libre y redacción, tope de Luna subido a 2 dólares | 0,45 | 0,335 | 1,221 |

## Las vueltas

### Punto de partida, guardado, 11-dic

Luna leyó los 17 reescritos, corrida 48880586428; el armado de hoy, sin redacción de Luna y sin la condición libre
con el modelo. Revisado a mano: 8 de 17 bien, X02, X03, X07, X09, X10, X11, X15, X16. Mal o a medias: X01 garantía
genérica y "Todas vienen con extra sensor óptico"; X04 no dice que dos tablets solas ya pasan el tope; X05 ofrece las
Ti Super como si fueran la 4070 Super y no contesta la diferencia; X06 y X13 "lo demás no figura en la ficha", aunque
el origen es columna; X08 "Cumple lo que pediste: etiqueta" y la reserva no se confirma; X12 lee "los tres más baratos
y el más caro" como tres unidades del más caro; X14 ignora "silencioso" y escribe "Todas vienen con nota"; X17 el
total del turno 4 separa lo "sin anotar" aunque el cliente lo pidió.

Clases que más se repiten, en los dos grupos: texto de máquina y párrafos genéricos de la FAQ, que nacen en la
redacción del código; preferencias blandas ignoradas, que nacen en la condición libre apagada en el arnés; y modelos
parecidos ofrecidos como el mismo.

### Vuelta 1: Luna redacta sobre los bloques, FICHA 132

Cambio general: `redaccion.py`. Luna recibe el mensaje literal, la charla, el pedido y un bloque por marca, y escribe
el texto que une los bloques; el código controla que estén todos una vez y que fuera de las marcas no haya números,
pesos ni marcas de la tienda; dos reintentos con el motivo y si no, sale el armado. Apagado por defecto:
`FORMULARIO_REDACCION=luna`. En el issue 31, la palabra `redaccion` en casos lo prende, y `rejugar-FOTO-FUENTE`
redacta sobre los bloques grabados sin volver a leer, que es lo barato.

Medido sobre 181 turnos grabados del grupo arreglar, RA1, Gemini y V1, redactando sin volver a leer:

- Forma a, todos los bloques obligatorios: pasa el control casi siempre, pero Luna repite con sus palabras lo que ya
  dice un bloque y escribe conclusiones, "dieciséis GB" en letras para esquivar el control de números, "dentro de tu
  presupuesto", "viene en su caja sellada". Más largo que el armado. No sirve así.
- Forma b: la FAQ general es opcional, lo que la tienda no informa va en una lista aparte para que Luna lo diga una
  vez, y el control también rechaza números escritos con letras. 181 de 181 pasan. Aparecen dos fallas nuevas: C13
  deja afuera el bloque de reventa y lo escribe con sus palabras, y K11 dice "te anoto el teclado".
- Forma c: el control rechaza el bloque opcional contado con otras palabras, por las palabras largas que comparte, y
  el texto propio no habla del pedido. Tres corridas: 542 de 543 pasan el control, una sale con el armado.

Revisado a mano en las tres corridas: el texto propio de Luna queda en una frase de apertura y, cuando hace falta, una
sola frase de "no tengo el dato de..." que reemplaza las frases de máquina "Sobre ...: la ficha no lo dice". Ningún
dato inventado en lo revisado. "Te dejo anotado" aparece en tres turnos y en los tres el código sí lo había anotado.
Lo que no cambia: Luna deja afuera la FAQ general solo en el 4 por ciento de los turnos, y la jerga de los bloques
sigue, porque está dentro de las marcas. La redacción suma unos dos segundos por turno y una décima de centavo.

Veredicto: no peor que el armado en ningún turno revisado, mejor en los que tienen algo sin dato. Queda prendible con
`redaccion` en el issue 31. Falta verlo sobre el guardado.

### Vuelta 2: cómo se dice un dato de la ficha — en espera del ok de Martín

Cambio general: una tabla con el rótulo y la unidad de cada columna de la ficha, que es un dato del esquema, y tres
frases: "Garantía: 24 meses", "En todas, RAM: 16 GB", y, cuando lo preguntado cambia entre las opciones, el dato de
cada una. "Cumple lo que pediste" ya no repite el nombre ni lo que se contesta abajo. Gratis, sobre lo grabado: 32
turnos cambian de 310, todos en la forma; ningún pedido cambia. Sale "capacidad gb: ..., 8" y entra "Capacidad: ...,
8 GB"; sale "Cumple lo que pediste: etiqueta 27gp850"; en X05 aparece la memoria de video de cada placa.

Frena en un test: `test_recorrido.py::test_d015` pide la frase literal "Todas vienen con ram 16 GB". El texto nuevo
dice "En todas, RAM: 16 GB". Por CLAUDE.md un test no se cambia sin Martín: el cambio queda en
`vuelta2_rotulos.patch`, sin aplicar.


## Medida sobre el guardado, 11-dic

Corrida 48888209723: las lecturas grabadas de X01 a X17 pasan por el armado de hoy, con la condición libre encendida
y la redacción de la vuelta 1. Costó 0,003 dólares.

Bien 9 de 17, antes 8: X02, X03, X06, X07, X09, X10, X11, X15, X16. Sube X06: ahora dice qué silla es reclinable
según la ficha y dice que no tiene el dato de los 180 grados, el apoyapiés y la altura.

Mejoran en sinceridad sin llegar a bien: X05 dice que no tiene el dato de la diferencia; X08 turno 2 dice que no tiene
confirmado si puede apartarlo; X14 ahora encuentra el mouse silencioso por la condición libre.

Siguen mal: X01 garantía genérica y "Todas vienen con extra"; X04 no propone nada ante el tope; X05 ofrece la Ti Super
como 4070 Super; X08 "Cumple lo que pediste: etiqueta" y la reserva no se hace; X12 lee mal el pedido; X13 la redacción
dice que no tiene el origen y la ficha sí lo dice, Taiwan o China según línea, la condición libre lo da como que
ninguna ficha lo dice; X14 "Todas vienen con nota"; X17 turno 4 el total separado.

Lectura: la redacción no inventó nada en los 22 turnos. Lo que falta para el 90 está casi todo en la comprensión y el
armado, no en la redacción.

## Vuelta 3, 11-dic: la FAQ que remite a la ficha se contesta con la ficha

Falla de partida, en el armado: cuando la FAQ general dice que el dato figura en la ficha de cada producto, garantía,
qué trae la caja, origen o material, y en pantalla hay productos sin uno elegido, salía la frase general.

Cambio general: esos temas se contestan con la columna de la ficha de lo que se muestra, lo elegido o si no las
opciones a la vista. Si ninguna tiene el dato, queda la frase general. Un solo mapa de tema a columna, sin frases.

Rejuego gratis: 6 turnos de 310 cambian en el grupo para arreglar, todos a mejor o igual. D013 pregunta si la silla
viene armada y ahora sale "Silla desarmada en caja, kit de tornillos, herramientas"; D015 dice 12 meses por cada
notebook. D035 suma lo que trae la caja sin que lo pregunte: queda como opcional para la redacción.
Guardado: 1 de 74 cambia, X01 ahora dice 24 meses de cada G502, que contesta los 2 años.
Tests del arnés: 76 pasan. Sin gasto.

## Vuelta 4, 11-dic: modelos parecidos, deshecha

Cambio probado: entre varios modelos que nombra el cliente, gana el que tiene seguidas las palabras que dijo, "4070
super" es la 4070 Super y no la 4070 Ti Super. Rejuego: 0 turnos cambian en el grupo para arreglar y 1 en el guardado,
X05, que pasa a ofrecer solo la Asus Dual RTX 4070 Super.

Lo deshice porque la idea salió de mirar X05, que es del grupo guardado, y el grupo para arreglar no tiene ningún caso
que lo pida. Aplicarlo ensuciaría la medida del guardado. Queda en vuelta4_tira.patch para cuando aparezca un caso del
grupo para arreglar con el mismo problema, o para aplicarlo sacando X05 de la cuenta.

## Vuelta 2 rehecha, 11-dic: rótulos legibles sin tocar el test

La vuelta 2 rompía tests/test_recorrido.py::test_d015, que pide "Todas vienen con ram 16 GB". En vez de cambiar el
test, la frase de lo común a todas las opciones conserva esa forma: "Todas vienen con" más el rótulo y el valor con su
unidad. Con rótulo que no entra ahí, "En todas, en la caja: ...". Sin rótulo, extra o nota, "La ficha de todas dice:".
Los valores con guion bajo se dicen con espacio. La lista por opción no se repite cuando el dato ya está en el nombre
del modelo, como la capacidad del Samsung 980 1TB.

Rejuego gratis: 28 turnos de 310 cambian en el grupo para arreglar, ninguno cambia el pedido. Se van "Cumple lo que
pediste: etiqueta g203", "capacidad gb: 8", "potencia w: 600", "nota: Viene con Windows"; quedan "Capacidad: 8 GB",
"Potencia: 600 W", "Viene con Windows". Guardado: 8 de 74 cambian; X01 "La ficha de todas dice: sensor optico", X05
muestra la memoria de video de cada placa, X08 pierde el "Cumple lo que pediste: etiqueta", X14 pierde "con nota".
Tests del arnés: 76 pasan, sin tocar ninguno. Sin gasto. fotos/base.json queda con el código de hoy.

## Medida del guardado tras las vueltas 2 y 3, 11-dic

Corrida 48890804051, rearmado de X01 a X17 con condición libre y redacción, 0,004 dólares. Aparece una falla nueva de
la redacción: en X10 dice "No tengo el dato de si es inalámbrico" y el Keychron K2 sí es inalámbrico; el armado lo eligió
por ese filtro pero el bloque no lo decía. Lo vi primero en X10, que es del guardado. Antes de tocar nada busqué la
misma clase en el grupo para arreglar, en las corridas de la vuelta 1: K04 "no tengo el dato de cuál es el mouse más
liviano", C27 "no tengo el dato para comparar cuál es el más barato", los dos elegidos por orden y sin decirlo. El
cambio se diseñó con esos.

## Vuelta 5, 11-dic: el armado dice por qué eligió cada producto

Cambio general: en una búsqueda sin modelo nombrado, el producto elegido lleva lo que pidió y cumple porque la
búsqueda lo filtró, "Cumple lo que pediste: conexión inalámbrico", y si se eligió por un orden, "Es el más barato que
tengo", "Es el de menor peso que tengo: 70 g". Lo que el cliente pidió evitar, "lo menos chino posible", no se dice
como cumplido. El peso por color se dice por color.

Rejuego gratis: 43 turnos de 310 cambian en el grupo para arreglar, ninguno cambia el pedido; 15 de 74 en el guardado.
Revisé las frases nuevas: 36 "Es el más barato que tengo", 13 "el más caro", 18 "color Negro", 10 "conexión
inalámbrico"; la de origen china salió mal en C08 y la corregí antes de cerrar. Tests del arnés: 76 pasan. Sin gasto.

## Medida del guardado tras la vuelta 5, 11-dic

Corrida 48892872534, 0,004 dólares. Bien 11 de 17, antes 9 y al principio 8: X01, X02, X03, X06, X07, X09, X10, X11,
X14, X15, X16. Suben X01, garantía de cada G502 y sin "Todas vienen con extra"; X10, dice que es inalámbrico; X14, sin
"con nota" y con el mouse silencioso.

Siguen mal: X04 no propone nada ante el tope; X05 ofrece la Ti Super entre las 4070 Super; X08 turno 2 no aparta;
X12 lee "los tres más baratos y el más caro" como tres unidades; X13 dice que no tiene el origen y la ficha lo tiene;
X17 turno 4 separa lo sin anotar del total.

En X12 apareció "Es el más caro que tengo" sobre un modelo que no era el más caro, porque el primero no tenía stock
para tres. Lo corregí en general: el orden se dice solo si el elegido es el primero de la búsqueda por ese orden. El
rejuego no saca ninguna otra frase, así que no había otra falsa.

## Vuelta 6, 11-dic: decir lo que quedó anotado o reservado

Falla de partida, en el grupo para arreglar: P103 pide reservar la notebook y la anota en el pedido, pero la respuesta
no lo dice; la redacción terminaba en "no tengo el dato sobre cómo reservarla". Lo mismo en K10, K11, C48 y otros:
se anota uno solo, sin destino, y no hay cuenta que lo muestre.

Cambio general: si el turno anotó o cambió algo del pedido y no hay cuenta ni resumen en la respuesta, va un bloque
"Quedó anotado en el pedido: 1 Acer Nitro 5 Core i5 16GB 512GB SSD, reservado." con lo de este turno solo y sin montos.
La primera forma, con el resumen entero y el total, rompía los turnos congelados de test_charla_memoria, que son la vara
y no se tocan; esta forma los respeta.

Rejuego gratis: 25 turnos de 310 cambian en el grupo para arreglar, 4 de 74 en el guardado; ningún pedido cambia.
Quedan a la vista dos fallas que ya estaban, de la lectura y la memoria, no de esta vuelta: C55 "me gusta el G305"
anota el mouse, y K16 deja 1 Genius DX-110 cuando eran 2. Antes no se veían; ahora el cliente puede corregirlas.
Tests del arnés: 76 pasan. Sin gasto.

## Medida tras la vuelta 6, 11-dic, corrida 48895658619

Rearmado de las lecturas grabadas del guardado con el código de hoy, redacción y libre con Luna. Gasto 0,0030.
Leído a mano: 14 de 17 bien, dos de ellos justos.
- Mejoran: X04 ahora propone y dice que se pasa del tope de 400 mil, cosa que no tiene arreglo porque dos tablets
  ya pasan el tope; falta repartir el pago 70 y 30. X08 dice que quedó reservado y que no tiene el dato de si se
  puede retirar el sábado. X12 lee bien los tres más baratos y el más caro; ese cambio viene de la parte que Luna
  vuelve a leer en cada corrida, no de una vuelta, y no lo cuento como logro del loop.
- Siguen mal: X05, ofrece la 4070 Ti Super como si fuera la 4070 Super y no contesta la diferencia. X13, dice que no
  tiene el dato del origen y la ficha sí lo tiene. X17 turno 4, separa lo sin anotar del total.
Falta para el 90 por ciento: 16 de 17.

## Vuelta 7 deshecha, 11-dic: la frase que nombra una columna

X13: la lectura dejó "lo menos posible de china" como pedido libre y el modelo de libre dijo que ninguna ficha lo
dice; cuando la misma frase llega como condición, K20 y K02 del grupo para arreglar contestan con el origen de cada
producto. El cambio, mandar al dato de la columna toda frase libre que nombra una columna que el rubro tiene, arregla
X13 y no cambia ningún turno del grupo para arreglar. Como la idea salió del guardado, se deshace, igual que la
vuelta 4, y queda en `vuelta7_columna_nombrada.patch` por si aparece la misma falla en el grupo para arreglar.

## Guardado ampliado, 11-dic, a pedido de Martín

Martín pidió que la medida abarque más preguntas complejas del repo. Se sumaron 30 casos Y, de 64 turnos, sacados
de los casetes de sonda del 25-ago, la vara de guiones, los guiones y las charlas reales del examen, todos con poco
parecido a los mensajes del grupo para arreglar; cada charla cortada a sus primeros turnos para no pasar el tope.
El guardado queda en 57 casos: 17 X, 30 Y y los 10 originales.

Punto de partida, corrida 48899102747, leído a mano: 39 de 57, el 68 por ciento. X 14 de 17; Y 18 de 30;
originales 7 de 10. El 90 por ciento pide 52.

Las fallas de los Y, por clase, sin mirar cómo arreglarlas:
- memoria que pierde cantidad o destino: Y01 el negro deja 1 de 2, Y04 olvida los destinos al confirmar, Y06, Y14
  "todas las que tengas" anota 1;
- anota sin que el cliente lo pida: Y05, D040;
- identidad: Y13 ofrece una Acer como si fuera la HP 245 G9, Y18 ofrece el G5 de 32 sin decir que el de 27 no está;
- dice que no tiene un dato que la ficha tiene: Y16 origen, Y22 gaming, P120;
- pedidos vagos o charla: Y09 regateo sin respuesta, Y10 regalo con presupuesto, Y17 4K, P136 "cuál es tu nombre".
La memoria que pierde cantidad y el dato que se niega ya se vieron en el grupo para arreglar, K16, K04 y C27; las otras clases hay que buscarlas ahí antes de tocarlas.

## 12-dic: el código con el modelo simulado, por pedido de Martín

Martín pidió no subir el tope todavía y probar primero la parte que no es del modelo. `loop/simulado.py` pasa los 57
casos del guardado por el código de hoy, sin redacción, con la lectura grabada de cada turno; donde la lectura de Luna
estaba mal, la reemplaza la lectura correcta escrita a mano en `loop/lectura_correcta.json`. Si con la lectura correcta
el turno sale mal, la falla es del código. Gasto cero.

Con las lecturas grabadas, sin corregir nada, el código solo ya da mejor que la corrida real en varios casos donde la
falla era de la redacción: P120, Y16, Y22, X17, P136 t3 en parte. Lecturas corregidas a mano, 13 turnos: X13 t1, Y05
t1 a t3, Y06 t2 y t3, Y09 t2, Y10 t1 y t2, Y14 t2, Y17 t1, P136 t3, D040 t1.

Con la lectura correcta pasan 48 de 57. Fallas que quedan, todas del código: Y01 t4 cambiar sin cantidad vuelve a 1;
Y04 t2 al aceptar lo propuesto se pierden los destinos; X05 y Y13 t2 identidad de modelos parecidos; Y18 t1 lo nombrado
no cumple las pulgadas y no lo dice; Y06 t3 dos mouse con condiciones distintas se juntan; Y10 t1 algo de toda la tienda
para jugar dice que no figura; X13 lo menos posible de China da que no hay nada; Y17 sin dato en la ficha propone el
más barato.

Aviso de método: desde acá el guardado se usa para arreglar el código, así que deja de ser un grupo limpio. La próxima
medida con Luna tiene que ser sobre casos nuevos o paráfrasis que no se miraron.

## Vuelta 8, 12-dic: aceptar lo propuesto conserva destinos y cantidades, pendiente del ok de Martín

Si el cliente acepta lo que se le propuso repartido por destinos, se anota como se propuso, cada parte a su destino,
solo si la cantidad que acepta es la propuesta. Arregla Y04 t2. En el grupo para arreglar cambia K21, que mejora: el
teclado que el cliente mandó a Concordia queda con ese destino. Pero K21 t5 es un turno congelado y su huella cambia,
y la huella solo se regenera con el ok de Martín. Queda en `vuelta8_aceptar_propuesta.patch`, sin aplicar.

## Vuelta 9, 12-dic: dos líneas del mismo rubro con lo suyo no se juntan

En el consenso, las condiciones se votaban por rubro y se le ponían a todas las líneas del rubro. "El mío que sea gamer,
el de ella barato y blanco" quedaba como dos mouse blancos. Ahora, si las lecturas coinciden en cuántas líneas hay y
cada línea trae sus propias condiciones u orden, cada una vota las suyas con la línea de la misma posición. Si una
línea no trae nada propio, "la notebook que te pregunté primero", hereda las del rubro como antes.

Rejuego: en el grupo para arreglar cambia D035 en las tres corridas. RA1 mejora: ya no dice que el XM5 es el XM4, dice
que el XM4 no lo tiene. RA2 y RA3 quedan iguales en lo que afirman; en RA2 las alternativas al XM4 pasan a ser las más
baratas en vez de las que cancelan ruido. En el simulado arregla Y06. 76 tests pasan.

## Vuelta 10, 12-dic: la vuelta 4 aplicada, modelos parecidos

La vuelta 4 se había deshecho para no ensuciar el guardado. Con el pedido de Martín de probar el código sobre los 57
casos, se aplica: entre varios modelos que nombra el cliente, gana el que tiene seguidas las palabras que dijo. Rejuego:
0 turnos cambian en el grupo para arreglar; en el simulado, X05 pasa a decir que la 3070 no la tiene y a dar la Asus
Dual RTX 4070 Super, sin las Ti Super. 76 tests pasan.

## Vuelta 11, 12-dic: lo nombrado entre lo mostrado se desempata como en toda la tienda

"La HP 245 G9 gris" después de mostrar notebooks daba la HP y la Acer Aspire 5 como si fueran el mismo modelo, porque
la elección entre lo ofrecido solo miraba si el nombre coincidía. Ahora, si coincide más de uno, se queda con los que
elegiría la identidad en toda la tienda. Rejuego: 0 turnos cambian en el grupo para arreglar; en el simulado, Y13 t2 da
el precio de la HP. 76 tests pasan.

## Vuelta 12, 12-dic: cambiar sin decir cuántos conserva la cantidad

La lectura anota cantidad 1 cuando el cliente no dice cuántos, y el código no podía distinguir "1" de "no dijo". "El de
recién que sea negro" con dos mouse en el pedido dejaba uno. Ahora, en un cambio, si lo pedido no trae ninguna palabra
de cantidad, ni número ni "dos", "un par", "todas", "uno", quedan los que había en el pedido de ese rubro. Rejuego: 0
turnos cambian en el grupo para arreglar; en el simulado, Y01 t4 queda con dos Logitech M170. 76 tests pasan.

No arregla K16 t2, "dejame solo los mouse" después de consultar dos: ahí no es un cambio y la cantidad consultada no se
guarda en la memoria. Queda anotado como pendiente.

## Vuelta 13, 12-dic: el tamaño pedido justo que no se tiene se dice

"El Odyssey G5 de 27 pulgadas" se buscaba como 27 o más, a propósito, y salía el G5 32 sin decir que no es de 27. Ahora,
si el cliente dijo un número de pulgadas justo y el elegido tiene otro, se dice: "Pediste 27 pulgadas de pantalla: este
tiene 32 pulgadas; con 27 pulgadas no lo tengo." Solo pulgadas: probado con todos los números, decía que un monitor de
165 Hz no era de 120 Hz, y ahí más es mejor. Rejuego: 0 turnos cambian en el grupo para arreglar; en el simulado
arregla Y18 t1. 76 tests pasan.

## Vuelta 14, 12-dic: algo de toda la tienda con un uso va al catálogo de ese uso

"Algo para que juegue mi hijo" se leía como cualquier rubro con uso Gaming y un pedazo sin cubrir, y el código contestaba
"Eso no figura en la ficha. ¿De qué producto me preguntás?". Ahora, si la única condición es un uso, va al catálogo de
rubros de ese uso: "Tenemos 8 rubros... ¿De qué rubro te muestro modelos?". Rejuego: 0 turnos cambian de 310; en el
simulado arregla Y10 t1. Pasan los 106 tests del banco, con 2 xfail que ya estaban.

Queda abierto Y10 t2: el uso que vino de la memoria se cae porque la palabra "jueguitos" no está en el mensaje actual, y
respaldada saca toda condición que no se ve en el mensaje. Tocar eso es cambiar una regla de la lectura que protege de
inventos, así que queda para consultar.

## Vuelta 8 aplicada, 12-dic: aceptar lo propuesto lo anota como se propuso

Con el ok de Martín se aplicó el arreglo guardado de la vuelta 8: cuando el cliente dice que sí a lo que le propusimos
repartido por destinos, se anota cada parte a su destino. Se regeneró solo el congelado V1 K21 t5, con su ok: el teclado
ahora queda anotado a Concordia, como se le había propuesto. Rejuego: 5 turnos cambian, todos de K21 y por esa misma
razón, ahora las cuentas separan Concordia de lo que no tiene destino. En el simulado arregla Y04: "dale, confirmame el
total" deja el pedido por destinos con el envío. Pasan los 106 tests del banco. Con el modelo simulado, 54 de 57.

## Vuelta 15, 12-dic: lo que el cliente dijo antes sigue valiendo si está en sus palabras

Martín eligió el punto medio. "Busco algo para mi hijo que arranca con los jueguitos" y después "tengo hasta 60 mil": el
uso Gaming venía de la memoria y se caía, porque "jueguitos" no está en el mensaje nuevo. Ahora el turno guarda los
últimos cuatro mensajes del cliente, solo sus palabras, y la lectura los usa como respaldo: una condición vale si está en
el mensaje actual o en uno anterior del cliente. El modelo no ve esos mensajes; con memoria, la lectura sigue tomando
solo el mensaje nuevo. En los mensajes anteriores, que son más largos, el respaldo es más estricto: no cuentan palabras
como "para" o "que". Dos tests nuevos: lo dicho antes vale, y un uso que nadie dijo se sigue descartando.

Rejuego: 0 cambios en los 464 turnos. En el simulado arregla Y10 t2: muestra los 4 rubros de gaming que entran en 60 mil.
Pasan los 108 tests del banco. Con el modelo simulado, 55 de 57.

Visto de paso, sin tocar: en el mensaje actual, "para" sí cuenta como respaldo; un "para jugar" del modelo se respalda con
el "para" de "para mi hijo". Es la misma regla de antes y no rompió nada medido, queda anotado.

## Vuelta 16, 12-dic: lo que se pide como preferencia ordena y no saca productos

"Tres memorias y dos ssd, que tengan lo menos posible de China" se leía como origen que no sea China, y como todas las
memorias tienen algo de China el código contestaba "No tengo memoria ram con origen que no sea china", sin cotizar nada.
Ahora una condición dicha como preferencia, con "lo menos", "menos posible", "si se puede", "preferentemente", "en lo
posible" u "ojalá", no saca productos: ordena, primero los que cumplen, y si el elegido no cumple se dice qué dice la
ficha. La lectura marca la condición como preferencia antes de sacarle el dicho. Solo con valor y fuera de "otra": si no
se vuelve filtro, sigue su camino de siempre, como en C08 "una tablet, lo menos china posible". Un test nuevo.

Rejuego: 0 cambios en los 464 turnos. En el simulado arregla X13: cotiza las memorias y los ssd con su origen, por
destino y con el pago. Pasan los 109 tests del banco. Con el modelo simulado, 56 de 57.


## Medida con Luna sobre casos nuevos, 12-dic, corrida 48922281748

Martín subió el tope de Luna a 2 dólares. 36 casos nuevos, Z01 a Z36, 44 turnos, escritos con lo esperado antes de
correrlos, con libre y redacción. Gasto 0,335 dólares, acumulado de Luna 1,221. Revisado a mano: 23 de 36 bien, 3 a
medias, 10 mal. No se compara directo con el 68 por ciento del guardado: son otras preguntas.

Bien: Z01, Z02, Z05, Z08, Z09, Z11, Z12, Z13, Z14, Z15, Z17, Z18, Z19, Z20, Z22, Z23, Z24, Z25, Z26, Z28, Z30, Z31, Z32.

A medias, del código:
- Z04 elige bien el monitor de 24, pero entre las otras opciones muestra uno de 27, porque las pulgadas se buscan como
  ese número o más.
- Z10 la garantía de las fuentes sale solo para una.
- Z27 el presupuesto anota el procesador como pedido y propone el resto; "una b650" no elige la más barata.

Mal, del código:
- Z03 "RTX 4060" toma también las 4060 Ti, y "Todas vienen con potencia 160 W" cuando dos tienen 115.
- Z07 un modelo que no está, "990 PRO de 4TB", no ofrece lo más cercano.
- Z21 "uno JBL y el otro el que quieras pero más barato" junta las dos líneas en 2 JBL Go 3.
- Z29 t1 "full hd" como etiqueta que no existe no pasa a la condición libre, y la redacción dice que no tiene el dato;
  en t2 la libre encuentra "Full HD 1080p".
- Z34 "efectivo y tarjeta en 6 cuotas" dice que nada de eso figura, cuando las cuotas sí.
- Z35 micrófono que no sea chino: todos son fabricados en China y solo dice "no tengo", sin mostrar el origen.
- Z36 "sacame el router" sin pedido contesta el saludo genérico, no que no hay pedido.

Mal, del modelo:
- Z16 lee solo la 4060 y deja afuera la 4070, que sí hay.
- Z33 anota wifi "WiFi 6 AX1800" en vez de "WiFi 6" y salen 2 routers de 5.
- Z06 "que imprima a color" queda sin cubrir y sale la Brother láser monocromática; la redacción además saca la frase
  de que lo demás no figura.

De 13 que no están bien, 10 son del código y se pueden trabajar sin gastar.

## Vuelta 17, 12-dic: sacar algo que no está en el pedido

Falla Z36: "sacame el router del pedido" con el pedido vacío contestaba el saludo genérico, porque la línea de quitar no
dejaba nada cuando no encontraba qué sacar.

Arreglo general en respuesta.py: si lo que se pide sacar no está en el pedido ni se le mostró antes, se dice que no
está y qué hay en el pedido, o que está vacío. Si se le mostró, "el teclado sacalo" descarta una opción y no se dice
nada, como antes.

La primera versión no miraba lo mostrado y cambió C44 y K16, donde el cliente descarta una opción ofrecida; con la
condición de lo mostrado, el rejuego de los 464 turnos da 0 cambios. 109 tests pasan. El simulado de Z36 dice
"Router: no está en tu pedido. Tu pedido está vacío."

simulado.py suma la corrida 48922281748 de los casos Z y carga lo libre que esa corrida decidió.

## Vuelta 18, 12-dic: la versión pegada al código y de cuáles habla "todas"

Falla Z03: "la rtx 4060 y la 4060 ti" metía las 4060 Ti entre las 4060, y "Todas vienen con potencia 160 W" no decía
de qué grupo hablaba.

Arreglo general en respuesta.py, dos partes:
- En identidad, lo que va después del código en el nombre del modelo es la versión: "4060 Ti", "980 PRO", "7600 XT".
  Si el cliente no la dijo y hay modelos sin versión, se queda con esos. La línea que va antes del código, "Dual",
  "Eagle", no cuenta, y la capacidad tampoco. No es una lista de palabras: es la posición en el nombre.
- Cuando en el mismo mensaje hay más de un modelo nombrado con varias opciones, lo que es igual en todas empieza con
  "Sobre RTX 4060," para que se sepa de cuáles.

Rejuego de 508 turnos: 3 cambios. Z03 bien. P131 "samsung 980 de 1tb" ya no ofrece el 980 PRO. D035 agrega "Sobre
Sony WH-1000XM4," a una comparación que ya estaba. 109 tests pasan.

## Vuelta 19, 12-dic: un modelo que no está ofrece lo más cercano

Falla Z07: "el samsung 990 pro de 4tb" decía "ese modelo no lo tengo" y nada más, porque la alternativa se buscaba con
las mismas condiciones, marca y 4 TB, y no hay ningún SSD de 4 TB.

Arreglo general en respuesta.py: cuando no está y con lo que pidió no hay nada, se busca el mismo modelo sin la capacidad
ni las condiciones, con la capacidad más parecida primero. Si ni el modelo está, lo del rubro con la marca que dijo.
Sigue diciendo "ese modelo no lo tengo", así nunca pasa por el mismo.

Rejuego de 508 turnos: 1 cambio, Z07, que ahora ofrece el 990 PRO de 2 TB, 1 TB y 500 GB. 109 tests pasan.

## Vuelta 20, 12-dic: dos líneas del mismo rubro son dos productos

Falla Z21: "2 parlantes bluetooth, uno jbl y el otro el que quieras pero mas barato" proponía 2 JBL Go 3, porque el Go 3
es a la vez el JBL más barato y el parlante más barato.

Arreglo general en respuesta.py: en un mismo mensaje, una línea de pedido abierta, sin modelo nombrado, del mismo rubro
que otra ya elegida, no repite el producto: toma el siguiente que cumple y dice de cuál es distinto. Si el orden era
el más barato, lo explica: "Distinto del JBL Go 3, que ya es el más barato, es el que sigue."

Rejuego de 508 turnos: 1 cambio, Z21, que ahora propone 1 JBL Go 3 y 1 Logitech Z207. 109 tests pasan.

## Vuelta 21, 12-dic: la etiqueta pedida se confirma

Falla Z29 t1: "quiero un webcam full hd". El código sí filtraba por la etiqueta "full hd", que tienen todas las webcams,
pero no lo decía, y la redacción de Luna escribió "No tengo el dato de si alguna es Full HD". Lo que el código calla, la
redacción lo puede contar como que no se sabe.

Arreglo general en respuesta.py: la etiqueta de la tienda que el cliente pidió se suma a "Cumple lo que pediste", salvo
que ya la diga el nombre del producto o del rubro, como "ram ddr5 32gb" en una memoria DDR5 de 32GB.

Rejuego de 508 turnos: 2 cambios. Z29 "Cumple lo que pediste: full hd". Z20 "Cumple lo que pediste: 750w", en una fuente
de 750 W. 109 tests pasan.

## Vuelta 22, 12-dic: un reparto de pago con una parte que no se puede

Falla Z34: "mitad en efectivo y mitad con tarjeta en 6 cuotas" contestaba que ninguno de los dos figura, cuando las
cuotas sí están, y después preguntaba con qué medio paga cada mitad, que ya lo había dicho.

Arreglo general en respuesta.py, dos partes:
- Lo que la tienda dice de pagos se lee de los dos temas, medios y cuotas, así "tarjeta en 6 cuotas" se reconoce.
- Si en un reparto una parte no se puede, el reparto no se anota a medias: se dice qué sí y qué no, y se pregunta con
  qué otro medio paga la parte que no va.

Rejuego de 508 turnos: 1 cambio, Z34, que dice "Tarjeta en 6 cuotas sí se puede. Efectivo no figura entre nuestros
medios de pago." y pregunta con qué paga el 50 por ciento del efectivo. 109 tests pasan.

## Vuelta 23, 12-dic: cuando un valor no está, qué dice la ficha de lo que sí hay

Falla Z35: "un micrófono usb que no sea chino" contestaba solo "No tengo micrófono con origen que no sea china", sin
decir que todos los que hay son fabricados en China.

Arreglo general en respuesta.py: cuando falta un valor, no un número, se dice qué tiene esa columna en lo que hay del
rubro con stock, solo para la condición que faltó. Si todos dicen lo pedido, "En todos los que tengo, la ficha de origen
dice China." Si todos tienen el mismo valor, ese valor. Si hay hasta cuatro valores distintos, la lista.

La primera versión miraba todas las condiciones y en D037, que no tenía 4K, agregaba las plataformas, que no venían al
caso, y el guardián lo frenó. Con solo la condición que faltó pasa.

Rejuego de 508 turnos: 2 cambios. Z35. C37 "tengo una notebook, que memoria ram le sirve?" agrega que todas las memorias
que hay son para pc de escritorio. 109 tests pasan.

## Vuelta 24, 12-dic: los tres a medias, Z04, Z10 y Z27

Se midieron juntos en un rejuego, pero son cuatro cambios separados, cada uno general:
- Z04, "monitor de 24 pulgadas": las pulgadas se piden justas. Si hay de 24, las otras opciones también son de 24; antes
  aparecía uno de 27. Si no hay ninguno de 24, queda como estaba.
- Z10, "tienen garantía las fuentes?": la pregunta es por el rubro, así que la garantía va de todas las que se muestran,
  no solo de la primera. Si el dato es igual en todas, se dice una vez: "en las 3 que te muestro: 60 meses".
- Z27, presupuesto de una pc: si en el mismo mensaje el código elige alguna pieza, lo nombrado también se propone, así
  hay una sola pregunta y nada queda anotado sin decirlo. Antes el procesador quedaba anotado en silencio.
- Z27, "una b650": la etiqueta pedida también vale si la dice el nombre del modelo. La tienda no le puso la etiqueta b650
  a las Asus B650-Plus, y solo salía la Tomahawk; ahora sale la más barata, la Asus Prime B650-Plus. Este cambio es en
  buscador.py del banco.

Rejuego de 508 turnos: 8 cambios. Los cuatro de arriba. D013, D015 y X01 ahora dicen la garantía o lo que trae la caja
una sola vez cuando es igual en todas, en vez de repetirlo por producto. 109 tests pasan.

## Cierre del 12-dic: las 10 fallas del código y la latencia

Las 10 fallas del código de los casos Z quedaron corregidas con el modelo simulado: Z36, Z03, Z07, Z21, Z29, Z34, Z35 y
los tres a medias Z04, Z10 y Z27, en las vueltas 17 a 24. Cada vuelta pasó el rejuego de todo lo grabado sin romper un
caso bueno y los 109 tests.

Las tres del modelo, con la lectura correcta escrita a mano en lectura_correcta.json:
- Z33 sale bien: tres routers WiFi 6.
- Z16 sale a medias: ahora separa la 4060 de la 4070 y elige la 4070 común, pero no compara datos para jugar.
- Z06 no se arregla desde el código: lo libre solo puede decir qué productos cumplen con cita, no cuáles no cumplen. La
  ficha de la Brother HL-1212W dice "laser monocromatica" y ninguna dice que imprima a color.

Latencia por turno, de las tres corridas de Luna ya grabadas, sin gasto nuevo:
- 48880586428, 22 turnos: mediana 3,1 s, 9 de cada 10 en 4,9 s o menos, máximo 7,8 s.
- 48899102747, 80 turnos: mediana 4,1 s, 9 de cada 10 en 6,9 s o menos, máximo 11,8 s.
- 48922281748, 44 turnos: mediana 4,5 s, 9 de cada 10 en 7 s o menos, máximo 11,9 s.
- De eso, la lectura, la más lenta de las tres en paralelo, tiene mediana 2,8 s y la redacción 1,2 s.
- El código solo, sin modelo, hace los 146 turnos del simulado en 2,6 s: unos 17 milisegundos por turno.

Gasto: nada nuevo de Luna ni de Gemini en esta tanda. Luna sigue en 1,22 de 2 dólares.

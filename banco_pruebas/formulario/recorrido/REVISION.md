# EL RECORRIDO POR DENTRO — revisión a mano, 8-dic-2026

Los 100 mensajes más complejos, tres lecturas grabadas de Luna cada uno, 300 procesos pasados por el código de hoy sin
modelo. Los arma `banco_pruebas/formulario/recorrido.py`, la salida entera está en `procesos.jsonl`, y se leen con
`recorrido.py --ver 1 9`, los mensajes del 1 al 9.

Los 100: los 30 reales con RA1 a RA3, los 40 turnos con memoria con M1 a M3, los 30 G más complejos con G1L1 a G1L3.

Casilleros, CLAUDE.md sección 1: bien, repregunta justificada, repregunta innecesaria, mal. Mal se separa en entendió
mal, olvidó o inventó. Cada falla dice si es del modelo, del código o de la fuente, y en qué operación del código cae:
buscar, filtrar, ordenar, elegir, cuentas, tema, anotar, preguntar.

Se revisa contra la fuente, `data/clientes/verifika_prod/`, no contra oros escritos antes.

---

## Tanda 1, mensajes 1 a 9, 27 procesos

| Mensaje | RA1 | RA2 | RA3 | Dónde falla |
| --- | --- | --- | --- | --- |
| 1 P123 t5, "Tarjeta naranja" | mal | mal | mal | código, anotar: anota el medio y en la misma respuesta dice que no lo toma |
| 2 P131 t9, ssd cambialo por el de 2tb | bien | bien | bien | |
| 3 K20, seis artículos, menos partes chinas, tres destinos, 70/30 | rep. justificada con defectos | mal | mal | código, preguntar; código, ordenar; código, tema; modelo |
| 4 P133 t7, alguno con partes de aluminio | mal | mal | mal | modelo perdió el rubro en RA1 y RA2; fuente, material inventado por rubro |
| 5 P067, siete artículos a tres destinos, cupón, plazo, quién sos | bien con defectos | bien con defectos | rep. justificada | modelo en RA3; modelo, "quién sos" leído como contacto humano |
| 6 P136 t6, para revender, en qué tenés más variedad | mal | mal | bien | código, elegir; modelo en RA1 |
| 7 P129 t2, ram de 16gb, cuánto tarda a Rosario, aceptan t | rep. innecesaria | rep. innecesaria | rep. innecesaria | código, preguntar; código, tema |
| 8 D017, tablet para el abuelo, funda, auriculares con cable | bien con defectos | bien con defectos | bien con defectos | código, tema: "la ficha no lo dice" de más |
| 9 D015, Asus TUF F15, 8 o 16 de ram, agregar otra igual | mal | mal | mal | código, elegir: ofrece una memoria que no entra |

Cuenta de la tanda: bien 9, de ellos 8 con defectos de concisión; repregunta justificada 2; repregunta innecesaria 3;
mal 13. Inventó: 2 mensajes, el 4 por la fuente y el 9 por el código.

### Lo que se encontró, por causa

**C1. El medio de pago que no se toma igual se anota.** Mensaje 1, las tres lecturas. Luna lee bien "Tarjeta naranja"; el
código responde "Pago anotado: Tarjeta naranja. Tarjeta naranja no figura entre nuestros medios de pago". Se contradice
en dos renglones. Operación anotar: el medio se valida contra la FAQ antes de anotarlo, y si no se toma no se anota. Es
el P123 t6 de PENDIENTE.

**C2. Las dudas de Luna se pierden al armar la pregunta.** Mensaje 3: RA1 traía cuatro dudas, el teclado que no estaba en
la lista, "los otros dos artículos" y "hay cosas sin destino", y sale una sola; RA3 traía la del teclado y no sale, y
el código suma el teclado a la cuenta sin preguntar. El segundo auricular no tiene destino, no entra en las cuentas y el
bot no lo dice. Operación preguntar.

**C3. La duda que ya contestó un tema.** Mensaje 7: "aceptan t" va al tema formas de pago, que contesta con los medios, y
además sale "¿Qué quisiste decir con «t»?". Si un tema ya contestó lo puntual de una duda, la duda no se pregunta.
Operación preguntar.

**C4. "Lo menos X posible" no ordena.** Mensaje 3: "las menos partes chinas posibles" queda como texto aparte; el código
elige el más barato y pega el origen de los tres. Origen es columna: tendría que ordenar por esa columna, primero lo
que no es fabricado en China, y decir si no hay ninguno. Operación ordenar.

**C5. El mismo dato dos veces.** Mensaje 3 RA2: el origen sale una vez por `consulta: origen` y otra por el texto aparte,
con las mismas palabras. Operación tema.

**C6. Una línea sin rubro ni condición termina en un producto al azar.** Mensaje 6 RA2: "pedir 1 cualquiera", sin nada,
sale "mouse Genius DX-110" y "¿Te sumo al pedido 1 Genius DX-110?". RA3 lee lo mismo como listar y sale bien, la lista
de rubros con cuántos modelos hay. Una línea cualquiera, sin condición, sin nombrado y sin orden, se contesta como
listar. Operación elegir. Con eso las lecturas RA2 y RA3 dan la misma respuesta.

**C7. La línea que depende de otra no mira la otra.** Mensaje 9, las tres lecturas: el cliente quiere "otra memoria
igual" SOLO si la notebook es de 8; las tres TUF F15 de la tienda vienen con 16GB. El código ignora la condición y
ofrece "1 Kingston Fury Beast DDR4 3200 8GB", cuya ficha dice "En una notebook NO entra". Es una venta equivocada. Dos
arreglos en la misma operación, elegir: la línea con `depende_de` se resuelve después de la línea de la que depende, y
lo que se ofrece para un producto tiene que ser compatible con él, por `no_compatible` y `requiere`. Además, si las
tres opciones de la notebook comparten el dato preguntado, 16GB, se contesta el dato y no se pregunta cuál.

**C8. "La ficha no lo dice" de más.** Mensajes 4, 8 y 3. Sale para palabras que ya se cumplieron, "todo lo más económico
posible", que ya ordenó por precio; para palabras que tienen columna, "pantalla grande", que es `pulgadas` y tendría que
mostrar las pulgadas; y para palabras vagas, "comunes", "fácil de usar", "para más durabilidad". Operación tema. Es el
SIGUE 4 de PENDIENTE, respuestas cortas.

**C9. El plazo de envío no mira el destino.** Mensaje 7: pregunta cuánto tarda a Rosario y sale el texto entero de la FAQ,
CABA y GBA, interior. Rosario es interior: 4 a 7 días hábiles. Mensaje 5 igual con "no pueden durar más de 4 días".
Operación tema.

**F1. La fuente: el material está puesto por rubro, no por producto.** Todos los teclados dicen Aluminio, los 24,
incluido el Genius KB-110X de $12.000; las 57 notebooks dicen Aluminio, incluida la TUF F15; los 36 de almacenamiento
externo y las 9 tablets también; los 19 procesadores dicen Silicio. Es dato inventado en la fuente, y el bot lo repite.
Lo honesto es dejar vacío el material donde está puesto por rubro, así sale "la ficha no lo dice". Va con el ok de
Martín y su comando de Cloud Shell.

**Del modelo, sin arreglo de código:** mensaje 4 RA1 y RA2 pierden que se hablaba de procesadores; mensaje 6 RA1 no lee la
variedad; mensaje 5 RA3 pierde Villa María, y el código lo detecta y pregunta; mensaje 5, "dime quién eres" leído como
contacto humano.

### Tanda 1 arreglada, 8-dic

Arreglado en `respuesta.py`, cada uno en su operación, sin funciones por caso: C1 anotar; C2 y C3 preguntar, con la
proporción ya dicha se pregunta solo el medio, y hasta tres preguntas juntas; C4 ordenar por origen; C5 y C8 tema, lo
que la ficha no dice va en una sola frase y "pantalla grande" muestra las pulgadas si la ficha las tiene; C6 elegir; C7
elegir con la compatibilidad del bot vivo, `app/core/compatibilidad.evaluar_par`, y el dato igual en todas las opciones
se contesta; C9 tema, el plazo por destino.

Después: bien 19, repregunta justificada 4, repregunta innecesaria 0, mal 4. Antes: 9, 2, 3 y 13. Las cuatro mal que
quedan son del modelo, mensaje 4 RA1 y RA2 y mensaje 6 RA1, y de la fuente, mensaje 4, el material por rubro, que
espera el ok de Martín.

Congelado en `tests/test_recorrido.py`, sobre las tres lecturas de cada mensaje. La batería entera: 586 pasan.

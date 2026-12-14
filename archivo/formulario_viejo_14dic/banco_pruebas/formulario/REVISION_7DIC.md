# REVISIÓN A MANO DE LOS 30 REALES — 7-dic-2026

Lo que entendió la lectura 2, `lectura.py`, en la corrida R1, contra el mensaje y la tienda, con los cuatro casilleros de
`arquitectura/ARNES.md`. Solo la interpretación: todavía no hay respuesta al cliente. R2 y R3 se miraron para ver si el
error se repite o cambia de corrida en corrida.

## Resultado de R1

- Bien: 20.
- Repregunta justificada: 1, K20: pregunta por el teclado que no estaba en la lista y por el reparto setenta treinta.
- Repregunta innecesaria: 1, D035: pregunta para qué modelo es el estuche, que no hacía falta.
- Mal: 8. Por tipo: olvidó 3, inventó 1, arrastró lo de turnos anteriores 2, entendió mal 2.

La Luna con herramientas, en lo que le entrega al código, sacaba 16 de 30 bien en las tres corridas. K07 y P067, que
contaba mal, ahora salen bien: el reparto lo hace el código.

## Los 8 mal, uno por uno

| Caso | Tipo | Qué pasó | Se repite en R2 y R3 |
| --- | --- | --- | --- |
| P123/5 | arrastró | el cliente solo dice "Tarjeta naranja" y la lectura vuelve a anotar la placa del turno anterior y dos temas que no pidió | sí |
| P129/2 | arrastró | suma un mouse y un iPhone de turnos anteriores a la pregunta por la memoria | en R2 sí, en R3 no |
| P133/7 | olvidó | "alguno con partes de aluminio" queda vacío: sin la charla anterior no sabe de qué rubro habla | sí |
| D012 | olvidó | anota tres cosas que no se venden sin decir cuáles | no, R2 y R3 bien |
| D006 | olvidó | la placa 3060 queda sin el modelo | no, R2 bien |
| D004 | inventó | le pone uso gaming al mouse silencioso para estudiar | en R3 sí, en R2 no |
| D040 | entendió mal | el monitor con un píxel muerto lo anota como compra nueva, no como cambio por falla | en R2 no |
| 06d | entendió mal, dudoso | "un par de auriculares" lo toma como dos | sí |

## Lo que dice esto

1. Los errores de contar y repartir, que eran los de Luna, desaparecieron.
2. Tres de los ocho vienen de cómo llega la charla anterior: hoy llega como texto y la lectura la vuelve a leer como
   pedido nuevo. El arnés manda la memoria como estado, el pedido y la pregunta pendiente, no como texto: es el paso 7,
   y hay que adelantarlo.
3. Cuatro de los ocho cambian de corrida en corrida: las tres lecturas con mayoría casilla por casilla los cubren.
4. El invento de D004 lo puede frenar el código: una condición cuyo dicho no está en el mensaje se descarta.

## Los casos generados, para comparar

Sobre 270 casos generados desde la fuente, con el oro exacto, la lectura 2 da entre 94 y 95 por ciento bien por corrida
y entre 2 y 4 por ciento mal. Los mal que quedan son de ambigüedad del mensaje, "un par", "esos", o preguntas a la tienda
que se olvidan. Se sacaron 30 casos mal armados por el generador; ya no los arma.

## Segunda revisión: el arnés de la lectura entero, `--v3`, corridas RA1 y RA2

Tres lecturas, relectura por cobertura, mayoría casilla por casilla, charla anterior aparte y control de invento. Antes
de revisar se arregló un error de la mayoría: tomaba como distintas dos formas de la misma condición, 1tb y mil gigas, y
la descartaba. Se volvió a unir sin llamar al modelo.

| | RA1 | RA2 |
| --- | --- | --- |
| Bien, contando las repreguntas justificadas | 27 | 26 |
| Repregunta innecesaria | 1, D035 | 0 |
| Mal | 2: D006 duplica la placa; 06d, el par de auriculares, dudoso | 4: P133/5 pierde el orden; D013 pierde el destino; D001 anota solo Intel; 06d, dudoso |

Lo que se arregló contra la primera revisión: P123 y P129 ya no arrastran la charla anterior; P133/7 entiende el
aluminio; D004 ya no inventa el uso gaming; D012 y D040 salen bien.

Generados: 252 de 270 bien, 10 mal, sobre `G1A1`. Ahí el arnés no cambia el número: los errores que quedan son de
mensajes ambiguos y se repiten iguales en las tres lecturas.

Costo de la corrida: 1,02 dólares. Tiempo por mensaje: 3 a 5 segundos.

# FICHA 125 — LAS AFIRMACIONES CERRADAS: LO QUE LUNA LE DICE AL CLIENTE, CADA CLASE CON SU PRUEBA POR CODIGO (5-dic-2026)

Se lee entera antes de proponer, junto con `arquitectura/ESQUELETO.md`, la FICHA 123 y la FICHA 124. Es el plan de la
sesion que sigue, escrito para hacerse con el contexto lleno.

## 1. POR QUE

Martin, 5-dic: se le dijo que lo que recibe Luna estaba corregido, y en la ronda siguiente Luna fallo en lo mismo. Lo que
estaba hecho era que la informacion llegue; que Luna la use no estaba medido, y se informo como resuelto. Las dos fallas
de esa ronda, R1 y R2 en `banco_pruebas/flujo/herramientas/`, fueron negaciones falsas con la informacion delante:

- P120: "las fichas indican fabricacion en China, no puedo confirmarte un articulo que no lo sea". Luna recibe la columna
  origen con sus frases, y la tienda tiene procesadores, discos y memorias fabricados en otros paises.
- D001: "las opciones son modulos de 16 GB, no kits de 2x8". Luna recibe la instruccion escrita para "dos de 8", y la
  tienda tiene modulos de 8 GB.

Sonnet, con lo mismo, acerto esos dos y fallo otros dos: en D004 dijo que no sabia cual mouse era silencioso con el M220
Silent en la tienda, y en D001 puso el envio solo en un renglon. Cambiar de modelo cambia que se equivoca, no que se
equivoque. Una instruccion en el prompt es un pedido: el modelo la sigue a veces.

La FICHA 123 cerro lo que Luna le pide al codigo: las preguntas de los clientes son infinitas, los pedidos de Luna no.
Esta ficha cierra el otro lado: **lo que Luna le afirma al cliente tambien es finito**. Hay pocas clases de afirmacion, y
cada una se puede comprobar contra la fuente con codigo. La pregunta del cliente puede requerir razonamiento; la
afirmacion que sale, no: o la respalda una fila, una cuenta o la FAQ, o no sale.

## 2. LO QUE DICE ANTHROPIC, LEIDO EL 5-DIC

Paginas A3, A4 y A6 de `arquitectura/REFERENCIAS_ANTHROPIC.md`.

- A6: cada afirmacion con su respaldo; si no se encuentra, se retira. Permitir decir que no se sabe. Varias respuestas
  que no coinciden indican alucinacion. Las tecnicas reducen, no eliminan.
- A3: una instancia que revisa lo que escribio otra funciona mejor que pedirle a la misma que se controle. Un paso de
  control entre pasos, por codigo. Sumar complejidad solo si mejora lo medido.
- A4: graders por codigo donde se pueda, por modelo donde haga falta; medir pass^k, que acierte todas las veces; casos
  donde algo debe pasar y donde no; leer las transcripciones.

## 3. LO QUE YA ESTA, MEDIDO EL 5-DIC

D6, las negaciones de existencia, en `agente.py`, `validar_negaciones`: otra llamada a Luna, que no escribio el texto,
cita cada "no hay" y lo traduce a una busqueda cerrada; el codigo la corre; si aparece un producto que el texto no
presenta, vuelve a Luna con las filas. Lo que el codigo no puede comprobar no se juzga.

Medido sobre los textos grabados de R1, R2, S1, R3 y R4, cincuenta, tres veces cada uno: 11 de 12 negaciones falsas
cazadas y 4 falsas alarmas en unas 140 revisiones. Razonamiento bajo y medio dieron igual. **No medido**: una corrida de
turnos enteros con la version final del revisor.

## 4. LAS CLASES DE AFIRMACION

Lo que el texto de Luna le puede decir al cliente. Cada clase con su respaldo y la prueba por codigo. Las de arriba ya
tienen gancho; lo que falta esta marcado.

| Clase | Ejemplo | Respaldo | Prueba por codigo | Hoy |
|---|---|---|---|---|
| E1 existe y cumple | "el G305 es inalambrico" | una fila vista | el id salio de una herramienta, D2; **falta**: que la fila cumpla las condiciones que el texto le atribuye | D2 a medias; el nombrado cambiado por otro, E1 por modelo, medido sobre 854 grabadas |
| E2 no existe | "no tenemos de 8 GB" | una busqueda vacia | la busqueda cerrada no trae nada que el texto no presente | D6, medido: 12 de 12 cazadas, 6 falsas alarmas en 195 frases, textos de R1 a R6 |
| F1 dato de la ficha | "tiene un slot libre", "dos HDMI" | el campo de la fila | el valor afirmado esta en ese campo de esa fila | **falta** |
| F2 la ficha no dice | "no tengo el dato de los DPI" | el campo vacio | la fila vista no trae ese campo; si lo trae, es falsa. Es la falla de Sonnet en D004 | **falta** |
| N1 monto o cuenta | "$36.000", "te queda en" | hacer_cuentas | D5: ningun monto que no salio de una herramienta | D5; las cantidades de la cuenta, N1, medido sobre 259 grabadas |
| N2 comparacion | "esta por debajo de 15 lucas", "se pasa del tope", "el mas barato" | evaluar o hacer_cuentas | **falta** en palabras: R3 y R4 D001 dicen "puede quedar fuera del presupuesto" sin cuenta | evaluar, a medias |
| C1 compatibilidad | "va con tu Ryzen" | compatibles | el par salio de compatibles como compatible | **falta** |
| T1 la tienda | "6 cuotas sin interes", "envian por Andreani" | la FAQ por temas | el tema se consulto en el turno y el dato esta en su respuesta literal | **falta**; W1 a W3 P123: "Tarjeta naranja", contesta "Sí, aceptamos Visa, Mastercard y American Express" y la FAQ no nombra Naranja |
| P1 pregunta o no se | "¿con cable o inalambrico?" | ninguno | libre: decir que no se sabe esta permitido, A6; F2 cuida que no se use de mas | libre |

Nueve clases. Si la ronda encuentra una afirmacion que no entra en ninguna, se agrega la clase en esta tabla, con su
prueba, antes de tocar codigo: es la senal de que el diseño cambia, no un caso suelto.

## 5. EL DISEÑO: UN SOLO REVISOR, UNA SOLA ETAPA

Lo que no se hace: un gancho nuevo por cada falla, cada uno con su llamada y su mensaje. Es el patron que trajo la maraña.

Lo que se hace: D6 pasa a ser **la revision de afirmaciones**, una sola llamada que extrae todas las afirmaciones del
texto, cada una con su clase cerrada y sus campos cerrados, y un verificador por codigo por clase.

- **La herramienta**, `verificar_afirmaciones`: una lista; cada item con la frase citada literal, la clase del enum de la
  seccion 4 y los campos de esa clase: id, columna y valor para F1 y F2; rubro, filtros y modelo para E2; ids, campo,
  comparacion y valor para N2; tema para T1; el par de ids para C1.
- **Los verificadores**, una funcion por clase, sin modelo, probadas offline con casos fijos, los de esta ficha. Cada
  una devuelve sostiene, falsa con la evidencia, o no se comprueba.
- **Una sola salida para Luna**: todas las falsas juntas en un rechazo, D6, con la evidencia de cada una. Una vuelta,
  no una por clase.
- **Lo que revisa es solo el texto de Luna.** Lo que escribe el codigo debajo, presupuesto y veredictos de evaluar, no
  entra: es del codigo. En la prueba del 5-dic el revisor marco "la tienda no tiene el dato de hz", que es una linea del
  codigo, porque se le paso el texto final.

## 6. DONDE PUEDE PISARSE UNA CONFIGURACION CON OTRA, Y COMO SE EVITA

Cada punto, con su decision. Lo que no se pueda decidir con lo medido se consulta a Martin.

1. **El presupuesto de vueltas.** Hoy D1, D3 y D6 gastan vueltas del mismo turno, y VUELTAS_BUSQUEDA fuerza la respuesta.
   Una revision que rechaza puede empujar al turno a la respuesta forzada. Decision: un tope de dos rechazos de D6 por
   turno; en el segundo, o en la forzada, **la frase falsa se retira del texto por codigo**, por su cita literal, y el
   codigo agrega debajo lo que encontro, como ya hace con el presupuesto. Es el "si no tiene respaldo, se retira" de A6,
   y evita la respuesta vacia.
2. **El prompt contra el gancho.** Lo que un verificador cuida por codigo no se repite como instruccion en `SISTEMA_D`, o
   se repite una sola vez, corto: A1 pide lo justo. Al pasar cada clase, se mide sin la instruccion vieja. La de "dos de
   8" es la primera candidata.
3. **El orden de los ganchos.** D2 y D3 primero, que son de forma y no gastan modelo; D5 despues; la revision al final,
   solo sobre una respuesta que ya paso lo anterior. D5 queda como esta: es codigo puro y no se mete en el revisor.
4. **La falsa alarma.** Una alarma falsa hace que Luna "corrija" algo cierto: puede empeorar el texto. Tres frenos, en
   este orden y uno por ronda: la regla de que una fila que el texto ya presenta no refuta, que ya esta; cada clase
   juzga solo con campos cerrados que validan contra el indice; y si la ronda da mas falsas alarmas que el umbral de
   Martin, dos revisores y se rechaza solo si coinciden, la tecnica de varias respuestas de A6.
5. **La FICHA 123.** Lo que Luna pide queda como esta. Esta ficha no cambia esquemas de buscar, evaluar ni hacer_cuentas;
   si una clase necesita un campo que la herramienta no tiene, se dice en la ronda y se consulta.
6. **Produccion.** Todo esto es del banco. El bot sigue con la FICHA 102. El pase a produccion es la FICHA 123, cuando
   las clases esten medidas; no se mezcla en esta.
7. **El costo y la latencia.** Una llamada mas por turno, unas decimas de centavo y unos segundos. Se anota `seg` de la
   revision en la traza y se informa en cada ronda.

## 7. EL PLAN DE LA SESION QUE SIGUE, EN ORDEN

Cada paso termina con un numero y su alcance, con las palabras de la seccion 8.

1. **Leer**: esta ficha, el esqueleto, la 123, la 124, y `calibrar_R3.jsonl` y `R4` con `calibrar_ver.py`.
2. **La corrida que falta de D6**: dos corridas de turnos enteros de los diez de condicion con la version final,
   `calibrar.py R5` y `R6`. Se lee cada turno contra la fuente. Unos 15 centavos.
3. **Los verificadores por codigo, offline**: uno por clase, con un test por clase en `tests/`, casos donde la
   afirmacion es cierta y donde es falsa, sacados de lo grabado: P120, D001, D004 con el M220, D037 con los HDMI, P128
   con la garantia, e993 con el precio. Sin modelo. Lo que no pasa queda como xfail con su motivo.
4. **La herramienta unica**: D6 pasa de `verificar_negaciones` a `verificar_afirmaciones`, empezando solo con E2 y F2,
   que son las dos clases de las fallas vistas. Se mide sobre los cincuenta textos, tres veces: cazadas y falsas alarmas
   por clase. Despues una clase por ronda: N2, F1, T1, C1, E1.
5. **La salida**: el tope de dos rechazos y la frase retirada por codigo, con su prueba en `agente.py --rota`.
6. **Turnos enteros**: los diez de condicion y los diez de la ronda 0 de la FICHA 124, tres corridas cada uno. Se informa
   pass^3 por mensaje: el mensaje esta bien solo si esta bien las tres veces.
7. **Diez mensajes nuevos**, que no se usaron para escribir nada, de `luna_lotes.py`, tres corridas. Recien este numero
   se informa como medido para la clase.
8. **Cerrar**: la tabla de la seccion 4 con cada clase medida o no medida; el esqueleto, seccion 4; `PENDIENTE.md`.

Lo que se consulta a Martin antes de correr: el umbral de falsas alarmas del punto 4 de la seccion 6, y la paga de los
embeddings con fecha.

## 8. COMO SE INFORMA, DESDE ESTA FICHA

Propuesto a Martin el 5-dic, para pasar a `CLAUDE.md` con su ok. Ninguna sesion dice "resuelto", "corregido" ni
"robusto" a secas. Dice una de tres:

- **llega**: la informacion esta en lo que recibe el modelo, con su control;
- **medido**: tantos de tantos, en que mensajes, cuantas corridas, y si esos mensajes se usaron para escribir el arreglo;
- **no medido**.

Medido sin mensajes nuevos es medido sobre los casos que lo motivaron, y se dice asi.

## 9. LO HECHO EL 5-DIC, SEGUNDA SESION, CON SU ALCANCE

El umbral lo dejo Martin a criterio de la sesion, porque repreguntar no es problema y lo primero es vender y no alucinar:
el revisor tiene que cazar al menos 90 de cada 100 afirmaciones falsas, con no mas de 5 falsas alarmas cada 100
revisiones. Una falsa alarma en el peor caso retira una frase cierta, que equivale a repreguntar.

**R5 y R6, los diez de condicion con D6 final, leidos a mano contra la fuente:** 8 y 9 de 10 bien para el cliente, 7 de
10 bien las dos veces. D6 cazo en vivo el "no son kits de 2 de 8" de R6 D001 y Luna corrigio. Dos clases nuevas, ya con
su arreglo:

- **El turno vacio por rechazos en bucle**, R6 D035: D3 rechazo cuatro veces la misma linea, y las respuestas rechazadas
  no contaban para la forzada. Ahora dos rechazos como maximo, seccion 6.1, y en la forzada lo que D6 refuta se retira
  por codigo. Medido sin modelo: `agente.py --rota`, 15 de 15.
- **E1, el nombrado cambiado por otro**, R5 D004: pidio la IdeaPad 3 Ryzen 7, la tienda la tiene, y Luna ofrecio la LOQ
  15 con la ficha de la LOQ. Verificador por codigo, sin modelo y sin lista escrita: las palabras de modelo salen de la
  fuente. Medido sobre 854 respuestas grabadas del banco: marca solo R5 D004. No medido en turnos nuevos.

**E2 con el revisor unico, `revisar.py V1`:** 70 textos grabados de R1 a R6 y S1, tres veces, 207 revisiones, 19
centavos; lo extraido se vuelve a juzgar sin modelo con `revisar.py --ver`. Dos reglas cambiadas por lo medido: lo que la
respuesta presenta, en el texto o en los ids de sus lineas, no refuta, aunque lo nombre en la frase misma; asi cayeron
las falsas alarmas de "con cable y que no sean JBL" y "hay dos QHD, no 4K". Resultado, un revisor: 10 de 12 cazadas, 3
falsas alarmas en 195. Dos revisores en paralelo, cuenta lo que marca cualquiera: 12 de 12, 6 en 195, todas el mismo
caso discutible, un monitor de 49 pulgadas con HDMI 2.1 cuando el cliente pidio de 32 a 43. Quedan dos. Alcance: los
textos que motivaron el arreglo.

**F2 se probo y se saco.** Juzgar "no tengo el dato" por la presencia de la columna dio solo falsas alarmas: "2 HDMI" no
dice si son 2.1, "lo que trae la caja" no dice si trae estuche, "si, cancelacion activa" no dice que tan efectiva es. Ni
una cazada real en los 70 textos. Para volver a probarlo hace falta un verificador que compare el valor con lo que se
pregunta, no la presencia.

### Diez mensajes nuevos, tres corridas, W1 a W3

Los diez mensajes mas largos de `luna_lotes.py` que no se usaron para escribir nada: K20|0, P067|0, P133|7, P131|9,
P123|5, D012|0, D017|0, P136|6, P129|2 y D015|0. Leidos a mano contra la fuente. Ninguna corrida vacia, ningun producto ni
precio inventado en las treinta respuestas.

- Bien las tres veces, pass^3: P133|7, P131|9, P136|6 y D015|0, cuatro de diez. Por respuesta, 22 de 30.
- P129|2, "cuanto sale", nombraba la memoria sin precio las tres veces: D5 le cierra los montos a Luna y P2 solo escribia
  lo que el texto no nombraba. Arreglo de la clase: P2 escribe el precio de lo ofrecido, tambien con veredicto no se
  puede confirmar, si ningun renglon del texto lo nombra con monto. Rejuzgado sobre lo grabado sin gastar, P129 pasa las
  tres; con eso pass^3 es cinco de diez, y 23 de 30 por respuesta. Sobre T1 a W3 cambia 54 de 90 respuestas, ninguna con
  presupuesto. Medido offline, no con el modelo.
- Lo que sigue mal: P123|5 las tres, un medio de pago que la FAQ no nombra contestado con "Sí", clase T1 de la tabla 4.
  P067|0 W1 cuenta cinco memorias donde eran cuatro y W2 reparte tres y dos donde eran dos y tres, la misma falla que
  06d. K20|0 W2 no da la cuenta del 70/30. D012|0 W2 ofrece un brazo y en la frase siguiente dice que no lo encontro.
  D017|0 W2 dice "tablet grande" sin dato de pulgadas en la fuente.
- Gasto de las tres corridas, unos 20 centavos.


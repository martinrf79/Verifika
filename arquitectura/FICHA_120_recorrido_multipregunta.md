# FICHA 120 — EL RECORRIDO DE UN MULTIPREGUNTA Y EL MAPA DE CONFIGURACIONES (1-dic-2026)

Orden de Martin, 1-dic: antes de editar, categorizar las preguntas complejas, recorrer un multipregunta paso por paso
por el flujo de la FICHA 119 tal como esta en el banco, y anotar que se puede mejorar del diseno, del orden de los
procesos y de las funciones. Nada de esto toca el bot. Se lee junto con la 119.

Lo recorrido:
- **D002 y P617**, grabados en `banco_pruebas/flujo/herramientas/n74_venta_{E1,E2,R1,R2}.jsonl`, cuatro corridas cada uno.
- **X**, un mensaje nuevo con lo que esos dos no traen, corrido con Luna: `herramientas/multipregunta.py`, grabado en
  `multipregunta_X1.json` y `multipregunta_X2.json`. La segunda, con la paga solo para los embeddings por orden de
  Martin del 1-dic, porque la gratis se agoto: 10,7 s y menos de un centavo.

## 1. Los tipos de pregunta compleja

Sale de la clasificacion a mano de los 684 mensajes del banco, `banco_pruebas/flujo/clasificacion/`. Lo complejo no es
cuantas partes tiene un mensaje sino como dependen entre si: el 27 por ciento tiene alguna parte que depende de afuera.

| Familia | Ejemplo | Mensajes | Nexo de la 119 que la cubre | Cubierta |
|---|---|---|---|---|
| IND, partes sueltas | "mouse, teclado y auriculares" | 14 % | todos, fila por fila | si |
| REF, una parte mira a otra | "de la misma marca que el mouse" | 3,8 % | segunda ronda de la eleccion | falta el campo de dependencia |
| COMP, restriccion compartida | "todo por menos de 600 mil", pago partido, destinos | 6 % | cuentas, solo codigo | el tope total no tiene nexo |
| COND, condicional | "si no hay Logitech, el mas barato de otra marca" | 5,1 % | ninguno | no |
| CHARLA | "y teclados?", "el otro" | 9,1 % | nexo 7 | sin oro todavia |
| CLI, dato del cliente | "que ande con la ps5", "tengo una mac" | 9,4 % | condicion | si, si la columna existe |
| NOCIERRA | seis articulos nombrados, siete repartidos | 0,4 % | validador de la cuenta | si |

Del eje de que se pide, los que piden un nexo propio: ORD 11,7 %, FAQ 17,1 %, NOV 14 %, CTA 11,4 %, SIN 16,1 %, CMP 4,1 %.
Comparar dos productos, CMP, no tiene nexo en la 119: hoy cae en el de condicion.

## 2. El recorrido, paso por paso

### D002: tres mouse M170, dos negros y uno gris si hay; tres teclados con cable baratos y el de la jefa inalambrico de la misma marca; Lanus; factura A

1. **Traduccion.** Cuatro filas bien en las cuatro corridas. La referencia "misma marca que el mouse" queda como texto
   en condiciones; en R1 Luna ya la resolvio a "Logitech M170".
2. **Informacion 2.** Teclados con cable, con orden: el codigo ordena el rubro entero por precio sin filtrar "con
   cable"; llego bien porque los mas baratos son con cable. Teclado inalambrico: en E1 la traduccion le puso orden y
   el inalambrico mas barato, K380, llego cuarto entre cinco con cable. Llego por el texto, no porque el sistema lo
   buscara.
3. **Eleccion.** Bien en las cuatro corridas, salvo el gris: dos veces no hay y dos veces no se puede confirmar. La
   fuente trae el color como lista; es un dato literal y el veredicto no deberia depender de la corrida.
4. **Venta.** En las cuatro corridas pide **CUIT** para la factura A. CLAUDE.md, seccion 5: el bot pide el nombre y nada
   mas. La respuesta de la FAQ que recibe no lo pide; la curada de `faq.json` si, y eso es de la fuente: decide Martin.
5. **Cuentas.** Correctas, 106.000 con envio a Lanus. No se agregan al texto: el paso de redaccion del codigo no existe
   todavia en el banco.

### P617: tres mouse, dos teclados y un par de auriculares, no mas de 600 mil, dos destinos, una webcam, pago partido

1. **Traduccion.** Seis filas y el reparto por destino bien. "Un par de auriculares" queda en cantidad 1.
2. **Informacion 2.** El tope "no mas de 600 mil" **no se lee**: el lector de cifras del banco entiende "menos de" y
   "hasta" pero no "no mas de". Ninguna opcion lleva si entra en el tope. Error de ingenieria.
3. **Eleccion.** Bien por fila. Pero el tope es del pedido entero y nadie mira la combinacion.
4. **Venta.** En E1 y E2 el texto entero es una sola pregunta, "pedis un par y **la ficha** quedo con 1": no ofrece
   nada de las otras cinco filas y nombra una pieza interna. El corrector lo da por bueno en cinco de seis lineas,
   porque mide las lineas estructuradas y no el texto que lee el cliente.

### X, el nuevo: mouse inalambrico Logitech, si no hay el mas barato de otra marca; teclado de la misma marca; auriculares con microfono para ps5; todo por menos de 200 mil; celulares; 3 cuotas; Mendoza

1. **Traduccion, 5,6 s.** El condicional se pierde: la fila del mouse lleva orden "mas barato" para todo, cuando el
   barato era solo para la alternativa. La marca va al campo del modelo nombrado. El teclado ya sale con "Logitech":
   la referencia se resolvio antes de saber que mouse hay. Cantidad 0 en mouse y teclado.
2. **Informacion 2.** Mouse: el rubro ordenado por precio, sin filtrar inalambrico, mezcla cuatro inalambricos y dos
   con cable. "Inalambrico" no es una columna: se deduce de `conecta_por`, receptor o bluetooth, y nadie lo anota. El
   tope total de 200 mil se aplica a cada fila por separado: cada producto puede entrar y el pedido no.
3. **Eleccion.** M170, K120, Cloud II: bien, con la PS5 en `plataformas`. Celulares, no hay, con la nota de lo que la
   tienda no vende.
4. **Venta, 3,6 s.** Bien y breve. Dice "los tres suman menos de 200.000", una comparacion que escribe la venta y no el
   codigo. No da el costo del envio a Mendoza: la FAQ trae el rango del interior, pero el tema del costo no llego, solo
   el de envios.
5. **Cuentas.** 152.000 y el envio "entre 5000 y 12000". No llegan al texto.

**La segunda corrida, X2.** La traduccion cambia de una corrida a otra: cantidad 1 en vez de 0, sin el orden "mas barato"
en el mouse, y el teclado sin la marca resuelta de antemano. Lo elegido es lo mismo, M170, K120 y Cloud II, y la venta
repite lo de la primera: mezcla de inalambricos y con cable en las opciones del mouse, "suman menos de $200.000" escrito
por la venta, y sin el costo del envio a Mendoza. La traduccion de este mensaje no es estable entre corridas; la
eleccion si, porque los candidatos alcanzaron. Con candidatos peores, la diferencia de traduccion pesaria.

## 3. Lo encontrado, por clase y por lugar

| N | Falla | Clase | Donde vive | Visto en |
|---|---|---|---|---|
| 1 | El orden ordena el rubro sin aplicar antes lo literal ya traducido: con cable, inalambrico, marca, color | informacion 2 | `navegante.sistema` | D002, X |
| 2 | Los conceptos no se anotan en cada candidato: la 119 lo pide, el banco solo anota el tope | informacion 2 | `navegante.sistema` | D002, X |
| 3 | La traduccion no tiene campo para de que fila depende ni para la alternativa: resuelve la referencia sola o pierde el condicional | traduccion | `ficha/interpretar.ESQUEMA_B` | X |
| 4 | Cantidad 0 y "un par" | traduccion | esquema y normal | X, P617 |
| 5 | El tope del pedido entero no tiene nexo y se aplica por fila | diseno | la 119, seccion 2 | P617, X |
| 6 | "no mas de" no se lee | ingenieria | `navegante._tope` | P617 |
| 7 | Una duda frena toda la respuesta y la venta nombra la ficha | venta | `navegante.SISTEMA` | P617 |
| 8 | La venta pide CUIT | venta y fuente | `navegante.SISTEMA`, `faq.json` curada | D002 |
| 9 | El veredicto de un dato literal cambia entre corridas | eleccion | sale de la 2 | D002 |
| 10 | El costo de envio no llega cuando hay destino | informacion 2 | FAQ por embeddings | X |
| 11 | Las cuentas no llegan al texto: el paso 4 de la 119 no existe en el banco | ingenieria | `navegante.turno` | todos |
| 12 | El corrector mide las lineas estructuradas, no el texto | ingenieria de la prueba | `agente.corregir` | P617 |
| 13 | La clave gratis de embeddings corta corridas | ingenieria de la prueba | `buscador`, `V.consultas` | X |

De trece, cinco son de ingenieria o de la prueba, y se arreglan antes de creer el proximo numero. Solo una es del modelo
eligiendo, la 9, y desaparece si el codigo anota el dato literal.

## 4. Lo que propongo cambiar de la 119

1. **Un paso de codigo entre la traduccion y la busqueda: atar lo literal.** Cada concepto que la traduccion ya escribio
   y que la fuente trae como columna, marca, color, conexion, plataforma, microfono, precio, se ata a su columna. No es
   razonar: es leer literal, como ya hace `catalogo.atar`. Lo que no ata, lo SIN, sigue a Luna.
2. **La informacion 2 en este orden:** filtrar por lo atado, despues ordenar si se pidio orden, despues sumar por texto
   y embeddings lo que no se ato. Cada candidato anotado, concepto por concepto: cumple, no cumple, la fuente no dice.
   Asi el nexo 4, el orden, ordena sobre lo que de verdad cumple, y la 9 se vuelve determinista.
3. **La traduccion marca dependencias y no las resuelve.** Por fila: de que fila depende, REF; cual es su alternativa,
   COND; y aparte las restricciones del pedido entero, COMP. Son tres campos, pero reemplazan a lo que hoy la traduccion
   resuelve sola y mal. Se consulta antes de sumarlos, por la regla de no sumar campos.
4. **La eleccion por rondas segun las dependencias:** primero las filas sueltas; despues las que dependen, con la
   informacion 1 de la que dependen ya elegida; si una fila dice no hay, entra su alternativa. Al final el codigo mira lo
   compartido: si el total pasa el tope, vuelve a elegir con lo que queda. Es la segunda ronda de la 119, con orden fijo.
5. **La venta recibe tres reglas cerradas:** una duda no frena el resto; no se nombran piezas internas; no se piden
   datos fuera del nombre. El verificador suma esas tres clases a ids, montos y comparaciones.
6. **El destino trae su costo**, siempre, con el tema del costo de envio, no solo el de envios.
7. **Se mide el texto,** no solo las lineas: cada fila ofrecida tiene que aparecer en lo que lee el cliente.

## 5. Sobre el navegante, y si hay algo mejor

El navegante es la forma correcta de medir el techo de una pieza: se le da la entrada perfecta y se ve cuanto rinde
sola. Lo que le falta es lo que muestra este recorrido: **las fallas estan en las uniones**, y el navegante las salta.
Tres cosas lo complementan, sin reemplazarlo:

1. **El primer punto de divergencia, automatico.** Cada corrida ya graba todos los pasos. Un guion que compara cada paso
   contra el oro, en orden, y marca el primero que se aparta. Asi cada falla se clasifica sola por paso, sin leerla a mano,
   y se sabe cuantas son de cada union.
2. **Contratos en cada union, controlados por codigo en vivo.** Lo que sale de cada paso tiene invariantes: cantidad al
   menos 1, cada concepto atado o marcado SIN, cada fila con dependencia existente, el tope leido si hay cifra. Si un
   contrato falla, se sabe en el momento y en que paso, en el banco y en produccion.
3. **Inyectar fallas en la informacion 2,** como `alucinaciones.py` hace con la venta: sacar el candidato correcto o meter
   uno que no cumple, y ver si Luna dice no hay en vez de elegir mal. Mide la robustez, no solo el techo.

## 6. El mapa de configuraciones

Cada pieza con quien la hace, que configura y como se mide. Las fallas son las de la seccion 3.

| Paso | Quien | Entrada | Salida | Configura | Archivo del banco | Se mide con | Fallas |
|---|---|---|---|---|---|---|---|
| 1 Traduccion | Luna | mensaje, charla | filas con palabras del cliente, dependencias | modelo, esfuerzo, esquema | `ficha/interpretar.py` | `ficha/medir.py` por casillero | 3, 4 |
| 1b Atar lo literal | codigo | filas | conceptos atados a columnas, tope, cantidad | vocabulario de columnas | `catalogo.atar` | sin modelo, contra el oro | 1, 6 |
| 2 Informacion 2 | codigo y embeddings | filas atadas | candidatos anotados por concepto | cuantos, filtros, orden, fusion de palabras y embeddings | `herramientas/buscador.py`, `navegante.sistema` | `navegante.py --arnes`, si llega el correcto | 1, 2, 10, 13 |
| 2b FAQ | embeddings y codigo | mensaje, temas, destino | temas con respuesta literal | cuantos temas, umbral | `otras.faq` | temas del oro | 10 |
| 3 Eleccion | Luna | candidatos anotados | informacion 1 con cita y veredicto | modelo, rondas | a construir | navegante con informacion 2 perfecta | 9 |
| 3b Compartido | codigo | informacion 1 | tope, destinos, pago | ninguna | `otras.cuentas` | sin modelo | 5 |
| 4 Redaccion | codigo | informacion 1, cuentas | frases de datos | plantillas | a construir | sin modelo | 11 |
| 5 Venta | Luna | frases | texto | modelo, reglas cerradas | `navegante.SISTEMA` | corrector de texto | 7, 8 |
| 6 Control | codigo | texto, informacion 1 | aprobado o el texto del codigo | clases | `alucinaciones.py` | inyeccion | 8 |
| 7 Memoria | codigo | informacion 1 | memoria | ninguna | a construir | turnos siguientes | sin medir |

## 7. Lo que espera a Martin

- **El CUIT:** la respuesta curada de factura en `faq.json` pide CUIT, contra CLAUDE.md. La fuente no se toca sin permiso.
- **"Un par de auriculares":** una unidad o dos.
- **Los tres campos de dependencia** en la traduccion, propuesta 3.
- **El orden de trabajo propuesto:** primero lo de ingenieria, 6, 11, 12 y 13; despues el paso de atar lo literal y la
  informacion 2 anotada, 1, 2 y 10, medidos sin modelo; despues las dependencias y la eleccion por rondas; al final la
  venta y el control.

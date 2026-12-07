# EL ARNÉS — CÓMO TRABAJAN JUNTOS EL MODELO, EL CÓDIGO Y LAS DOS FUENTES DE VERDAD (6-dic-2026)

Diseño pedido por Martín el 6-dic para que quede y sirva también fuera de Verifika. Lo que cambia de una tienda o de un
proyecto a otro es solo la fuente 1. El resto es el arnés.

## 0. QUÉ ES CORRECTO

Hay dos fuentes de verdad. La fuente 1 es la tienda: catálogo, fichas, FAQ, envíos y medios de pago. La fuente 2 es lo que
dijo el cliente, con sus errores, su jerga y sus contradicciones.

**Una respuesta es correcta cuando contesta todo lo que coincide entre las dos fuentes, y sobre lo que no coincide hace
una de tres cosas: lo dice, ofrece lo más cercano que la tienda tiene, o pregunta una sola vez.**

Ejemplo, K20: pide seis artículos y después reparte un séptimo, un teclado. Correcto es cotizar los seis y preguntar por
el teclado y su envío; o cotizar también el teclado y avisar que lo sumó. Incorrecto es repetirle la pregunta sin
contestar nada, cotizar un número de artículos que no dijo sin avisar, o inventar un dato.

Al revisar a mano, cada respuesta va a uno de cuatro casilleros: bien; repregunta justificada; repregunta innecesaria;
mal. Mal se separa en entendió mal, olvidó algo, o inventó.

Meta en el banco: 95 por ciento sin ningún mal, y menos de una repregunta cada diez mensajes.

## 1. EL RECORRIDO DE UN MENSAJE

El modelo hace una sola cosa: leer al cliente con el vocabulario de la tienda. Todo lo demás es código.

**Paso 1. El contexto, por código, antes del modelo.**
- El índice de la tienda: rubros, columnas y valores que existen, temas de la FAQ, localidades y medios de pago.
- Los candidatos: con los embeddings del mensaje contra el índice de la tienda, los productos, rubros y temas más
  parecidos a lo que escribió. El modelo elige de ahí, no inventa. Es el avance de los nexos con embeddings, que se
  recupera.
- La memoria: el pedido hasta ahora, lo ofrecido con su número, la pregunta que quedó pendiente y sus opciones.

**Paso 2. La lectura, el modelo.** Una llamada con esquema cerrado. Devuelve:
- las unidades en el orden en que el cliente las nombró, cada una con rubro o fuera, lo nombrado, el candidato elegido
  si lo hay, y sus condiciones sobre columnas del índice; lo que no es columna va como otra, con las palabras del cliente;
- el reparto por referencia, sin hacer cuentas: "las dos primeras a La Plata", "el resto a Toledo";
- las referencias a la memoria, como "el mismo" u "el de antes", con el número de lo ofrecido;
- las preguntas a la tienda, con tema y lo puntual; el tope y el pago;
- para cada cosa anotada, el pedazo del mensaje de donde salió.

**Paso 3. Tres lecturas.** Dos con el modelo principal y una con otro modelo o con el mensaje dicho de otra forma, en
paralelo. Lo que coincide en las tres sigue. Lo que difiere es una duda, solo sobre esa casilla.

**Paso 4. El cruce, por código.** Por cada unidad, contra la fuente 1:
- identidad: existe, ambiguo o no existe;
- cada condición: cumple, la ficha no lo dice, o no cumple;
- rubro fuera: no se vende, y lo más cercano de los candidatos;
- el reparto, resuelto por código: cuántas unidades van a cada destino, y si la suma da;
- la cobertura: cada pedazo con contenido del mensaje tiene que estar anotado; si quedó uno afuera, es una duda.

Sale la tabla del cruce: cada cosa con su estado. Coincide, no está en la tienda, ambiguo, contradice lo que el mismo
cliente dijo, o no se entendió.

**Paso 5. La decisión, por código, con reglas fijas.**
- Lo que coincide se contesta, siempre, aunque haya dudas en otra parte.
- Lo que no está se dice, con lo más cercano.
- Todas las dudas del mensaje se juntan en una sola pregunta, al final de la misma respuesta.
- Si el pedido tiene varios destinos o varias líneas, la respuesta muestra lo entendido junto con la cotización.

**Paso 6. La respuesta.** El código escribe todos los datos, en bloques: productos con precio, estados de cada condición,
la cuenta, las respuestas literales de la FAQ, la pregunta. El modelo solo escribe la apertura y une los bloques. Si en
su texto aparece un número, una marca, un modelo o un medio de pago que no está en los bloques, sale el texto del código.

**Paso 7. La memoria, por código.** Se actualiza desde la tabla del cruce: el pedido, lo ofrecido con su número y la
pregunta pendiente con sus opciones. En el turno siguiente, la respuesta del cliente se lee primero como respuesta a esa
pregunta.

## 1 BIS. LAS UNIONES: QUÉ ENTREGA CADA PASO, QUÉ SE CONTROLA Y QUÉ PASA SI FALLA

Cada unión tiene un contrato cerrado, un control por código y una salida si falla. Ningún paso recibe texto libre del
anterior. Cada unión se graba con el `trace_id`, así se ve en cuál se rompió un mensaje.

| Unión | Entrega | Control | Si falla |
| --- | --- | --- | --- |
| U0 memoria a contexto | el pedido con ids certificados, lo ofrecido numerado, la pregunta pendiente con sus opciones | cada id existe en la fuente | se arma sin ese dato y se anota |
| U1 contexto a lectura | el índice; hasta veinte candidatos con id, nombre, rubro y parecido; la memoria | cada candidato existe y tiene stock | sin candidatos, la lectura usa solo el índice |
| U2 lectura a consenso | el esquema cerrado; cada cosa con su pedazo del mensaje | JSON válido, valores del índice, cada pedazo está en el mensaje, ids de candidatos o de memoria | se pide otra vez una sola; si sigue mal, esa lectura se descarta |
| U3 consenso a cruce | una lectura unida y la lista de casillas en duda | hay al menos dos lecturas válidas; las unidades se alinean por orden y rubro | con menos de dos lecturas, todo el mensaje es una duda |
| U4 cruce a decisión | la tabla: cada cosa con un solo estado, ids certificados, el reparto resuelto, lo que quedó sin cubrir | cada unidad tiene estado, el reparto suma, la cobertura da completa | lo que no cierra pasa a duda, nunca a dato |
| U5 decisión a respuesta | los bloques con sus datos y una sola pregunta | todo lo que coincide tiene bloque; a lo sumo una pregunta | sale la respuesta solo con los bloques |
| U6 respuesta a cliente | el texto final | cada número, marca, modelo y medio del texto está en los bloques | sale el texto armado por el código |
| U7 respuesta a memoria | el estado nuevo de la charla | el pedido solo lleva ids certificados; la pregunta pendiente guarda sus opciones | se guarda el estado anterior y se anota |

La regla de todas las uniones: lo que no pasa el control se vuelve duda o se cae al texto del código. Nunca se vuelve
un dato para el cliente.

## 2. CÓMO SE MIDE

- **Casos generados desde la fuente 1, con oro exacto.** El código elige un pedido al azar: rubros, cantidades,
  destinos, condiciones, algo que no se vende, una contradicción. Otro modelo lo escribe como un cliente desordenado, con
  jerga y errores. El oro es el pedido que eligió el código: nadie lo escribe a mano. Trescientos casos de un turno, y
  después charlas de varios turnos.
- **Por paso y por unión.** La lectura contra el oro generado. El cruce, la decisión y la respuesta son código y se
  prueban con tests comunes. Cada falla se anota en la unión donde apareció, de U0 a U7.
- **Los mensajes reales**, como los 30 de W y T y lo que venga de WhatsApp, se revisan a mano con los cuatro
  casilleros. El oro generado no decide sobre ellos.

## 3. EL ORDEN DE CONSTRUCCIÓN

Cada paso se cierra con su número antes del siguiente. Todo en el banco hasta el pase.

1. El generador de casos desde la fuente, con su oro exacto.
2. La lectura con unidades, reparto por referencia, candidatos de embeddings y cobertura. Parte de
   `banco_pruebas/formulario/`, que es su primera versión.
3. Las tres lecturas y el consenso.
4. El cruce y la decisión, con tests.
5. La respuesta por bloques.
6. La memoria, con charlas de varios turnos generadas desde la fuente.
7. El pase a producción cuando el banco dé la meta en casos generados y en los reales revisados a mano.

## 3 BIS. DÓNDE VA, 7-dic

Pasos 1 a 7 hechos en el banco, `banco_pruebas/formulario/`, sin tocar producción: el generador, la lectura con reparto
por código, las tres lecturas con mayoría y relectura, el cruce y la respuesta por bloques en `respuesta.py`, y la memoria
como estado en `respuesta.turno`. Medido: 252 de 270 generados bien; los reales, 27 y 26 de 30 bien a mano en la
interpretación. Falta: medir la memoria con el modelo en charlas de varios turnos, conectar `respuesta.turno` al camino
vivo, y una corrida con el modelo de producción antes del pase.

## 4. LO QUE SE REUSA

El índice, `agente.indice_texto` y `glosario`; los embeddings, `app/core/flujo/nuevo/vectores.py`; la identidad,
`motor._certificar_id`; las condiciones, `buscador._cumple`; las cuentas, `calculadora` y `hacer_cuentas`; la FAQ por
temas; el control de números del texto; los campos de `memoria_agente`. Lo nuevo es la lectura por unidades con
cobertura, las tres lecturas, la tabla del cruce, la decisión y el generador.

## 5. PARA OTRO PROYECTO

Se cambia la fuente 1 y su índice. El esquema de la lectura se arma solo desde ese índice. El cruce, la decisión, la
respuesta por bloques, la memoria y el generador no cambian.

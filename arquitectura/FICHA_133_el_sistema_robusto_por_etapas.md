# FICHA 133 — EL SISTEMA ROBUSTO, ETAPA POR ETAPA, Y EL REGISTRO DE LO QUE FUNCIONA (13-dic-2026)

Martín, 13-dic. El bot de producción queda como estaba. En el banco, `banco_pruebas/formulario/` y lo que ya vive en
`app/core/formulario/`, se rearma un sistema robusto por etapas, empezando por la traducción y la interpretación. La
FICHA 132, Luna redacta sin llenar datos, pasa a ser la etapa 5 de este plan y no se pierde nada de ella.

Martín trajo dos respuestas de otra fuente, sobre cómo se resuelve esto en producción en la industria. **No se
desestiman a la primera:** cada propuesta se prueba en el banco con la forma de medir de la FICHA 132 sección 1, y
recién con lo medido entra al registro de la sección 4 o queda descartada por escrito, con la corrida que lo mostró.

## 1. Las etapas, en orden

| Etapa | Qué resuelve | Lo que hay hoy | Lo que falta |
| --- | --- | --- | --- |
| 1. Traducción | Pasar jerga, modismos y referencias a la charla a texto limpio: "algo piola para laburar", "¿y ese en negro?" | La lectura de Luna, `app/core/formulario/lectura.py`, traduce y separa en la misma llamada | Probar la reescritura conversacional como paso propio, antes de separar. El 6-dic se vio que separar y traducir juntos erraba hasta en frases que debían quedar literales |
| 2. Interpretación | Pasar el mensaje a un objeto cerrado: texto para buscar y filtros exactos, precio con tope, orden por precio, stock, compatibilidad | La lectura ya anota `orden`, `condiciones` con mínimo y máximo, `tope`, `consulta` y `si_cumple` | Medir cada campo por separado contra lo que dijo el cliente, con la entrada perfecta, como pide la nota de los dos procesos |
| 3. Subpreguntas | Partir la pregunta compuesta en pasos que dependen uno de otro: "¿qué cargador le sirve a la notebook más barata?" es primero buscar la más barata y después el cargador de ese modelo | La lectura tiene `depende_de` entre grupos, pero el código no ejecuta un plan en orden ni pasa el resultado de un paso al siguiente | **Es lo que el bot no tiene.** Un plan de subpreguntas con sus dependencias, que el código ejecuta en secuencia |
| 4. Razonamiento y orden | Que el código, no el modelo, filtre, ordene, cuente y decida la plata, el stock, el envío y la compatibilidad, y ordene lo encontrado antes de mostrarlo | Las herramientas del banco filtran literal y ordenan; la calculadora hace las cuentas | Probar un reordenador de resultados sobre lo que ya filtró el código, cuando la jerga trae falsos positivos |
| 5. Redacción | Que el texto suene humano sin que el modelo escriba ningún dato | FICHA 132: bloques del código con marcas, control del texto, dos vueltas y salida del armado | Cablearla en `respuesta.turno`, su prueba de muerte, FICHA 132 sección 5 |

Se trabaja una etapa a la vez, en este orden. Una etapa se mide con la entrada perfecta de la anterior, para saber en
qué etapa nace cada error. Después se juntan y se mide el flujo entero, mensaje por mensaje, como entra uno real.

## 2. Lo que traen las dos respuestas, y a qué etapa va cada cosa

Ninguna se da por buena ni por mala sin probarla. La columna del medio dice qué del repo se parece, para no repetir lo
ya probado sin decirlo.

| Propuesta | Etapa | Qué se parece en el repo | Qué se prueba |
| --- | --- | --- | --- |
| Reescritura conversacional: resolver referencias y jerga antes de buscar | 1 | Nada como paso propio | Un paso que reescribe el mensaje con la charla, antes de la lectura, medido contra lo que quiso decir el cliente |
| Glosario de modismos rápido antes del modelo | 1 | El léxico de condiciones, FICHA 116, que no generalizó el 30-nov | Sólo como ayuda al modelo, no como regla que decide; se compara con y sin glosario |
| Construcción de la consulta con salida estructurada estricta: texto limpio más filtros exactos | 2 | El formulario cerrado de la lectura, con esquema | Validación del esquema con reintento cuando el formato falla, al estilo Instructor con Pydantic |
| Self-querying: filtros con mayor, menor, igual, y, o, sobre los datos de la tienda | 2 y 4 | Las herramientas de búsqueda con filtros exactos, FICHA 118 | Que el filtro se aplique antes de la búsqueda por parecido, y no después |
| Descomposición en subpreguntas encadenadas, con plan de pasos | 3 | `depende_de` en la lectura, sin ejecutor | El plan de subpreguntas y su ejecución en orden, pasando el dato de un paso al siguiente |
| Enrutador que clasifica: búsqueda simple, filtro u orden, compatibilidad o varios pasos | 2 y 3 | La lectura anota `accion` por línea | Si clasificar primero y llenar después da menos errores que llenar todo de una vez |
| Búsqueda híbrida, palabras exactas más vectores, y reordenador | 4 | Embeddings y Jev en el camino vivo; búsqueda literal en el banco | Un reordenador sobre los candidatos ya filtrados, medido en los casos con jerga |
| DSPy, optimizar el prompt con ejemplos reales | 1 y 2 | Nada | Sólo con charlas que la sesión no escribió, y midiendo con otras, para no ajustar sobre lo mismo que se mide |
| Marcas en lugar de datos, el código las llena antes de mandar | 5 | Es la FICHA 132 | Lo que dice la FICHA 132 |
| Respuesta por casilleros: introducción, productos por id, regla de la FAQ por id, cierre | 5 | Parecido a los bloques de la FICHA 132 | Comparar contra la redacción con marcas, en los mismos turnos |
| Estado cerrado para condiciones: el código decide "llega antes del viernes: no, motivo tal" y el modelo sólo lo explica | 4 y 5 | El veredicto del envío gratis de la FICHA 132, 3.5 | Extenderlo a cada condición de negocio que el código pueda decidir |
| Verificador final de que cada afirmación esté en la fuente | 5 | El verificador del camino vivo, que caza el 99,3% de las alucinaciones inyectadas | Usarlo en el banco sobre el texto de la etapa 5 |

Las herramientas que nombran, Instructor, LangChain, LlamaIndex, DSPy, Cohere o BGE, NeMo Guardrails, Guardrails AI,
Jinja2: se toma el patrón, no la librería. Sumar una librería se consulta con Martín antes, porque toca
`requirements.txt`.

## 3. Cómo se mide cada etapa

La forma de la FICHA 132 sección 1, sin cambios: dos fuentes de verdad, la tienda y lo que dijo el cliente; los cuatro
casilleros por turno; tres corridas por cambio; revisión turno por turno de qué recibió Luna, qué devolvió, qué hizo el
código y qué leyó el cliente. Las pruebas recorren el mensaje entero como entra uno real, no piezas sueltas ni lecturas
grabadas, salvo cuando se mide una etapa con la entrada perfecta, y eso se dice. Se mide con charlas que la sesión no
escribió.

## 4. El registro de lo que funciona

Acá se va subiendo, etapa por etapa, el proceso y la configuración que mejor funcionó, con la corrida que lo prueba.
Una fila entra sólo con tres corridas revisadas. Si después algo la supera, la fila se reemplaza y el commit lo dice.
Lo descartado va en la tabla de abajo, para que ninguna sesión lo vuelva a proponer sin saberlo.

### 4.1 Lo que funciona

| Etapa | Proceso o configuración | Con qué charlas se probó | Resultado en casilleros | Corrida o commit |
| --- | --- | --- | --- | --- |
| 5. Redacción | Datos puestos por el código, nunca por Luna | Diez charlas del 11-dic, siete corridas | Cero errores donde el dato lo puso el código | `banco_pruebas/experimento_redaccion/` |
| 2. Interpretación | Ejemplos de lectura en el sistema de la ficha: el uso que no está en la lista y lo que la tienda no vende | K11 y K12, tres corridas, 15-dic | Bien en las tres; con la entrada de hoy, mal | `banco_pruebas/idioma_luna/RESULTADO_f1.md`, f2a a f2c |
| 2. Interpretación | Ejemplos a medida: el código elige por embeddings las tres lecturas correctas más parecidas de un banco por clase | Las diez del 14-dic, seis corridas | K04, K06, K07 y J08 bien en las seis; con la clase en el banco, K11, K12 y Z01 nueve de nueve | `banco_pruebas/idioma_luna/RESULTADO_f1.md`, m1, m2 y c1 |
| 2. Interpretación | Control de que cada número y lugar del mensaje esté usado en la lectura, como aviso | Lecturas de f1, f2 y m1 | Marca todas las malas de K20, K06, K04, C31 y C55, ninguna buena | `formas.py`, `_sin_leer` |

### 4.2 Lo probado y descartado

| Etapa | Qué se probó | Por qué no | Dónde está |
| --- | --- | --- | --- |
| 1 y 2 | Separar y traducir en la misma llamada | Erraba hasta en frases que debían quedar literales, 6-dic | Nota de Martín del 6-dic, FICHA 126 |
| 2 | Léxico de condiciones arreglado por clase | No generalizó en D011 a D040, 30-nov | FICHA 116 y FICHA 118 |
| Todas | Modelos más grandes | Probados cuatro o cinco veces; Sonnet dio parecido a Luna, 6-dic | FICHAS 100 y 102 |
| Todas | La vara automática y el oro como decisión | Números que no coincidían con lo que leía el cliente, 11-dic | FICHA 132 sección 1 |
| 2 | La entrada a Luna en tablas o en JSON | Sin mejora sobre la de hoy en diez preguntas, una corrida, 15-dic | `banco_pruebas/idioma_luna/RESULTADO_f1.md` |
| 2 | Cambiar la forma de la entrada para el reparto de mensajes largos y el tipo compra o lista | Varía de corrida a corrida con cualquier forma; va a herramientas, FICHA 135 sección 8 | `banco_pruebas/idioma_luna/RESULTADO_f1.md` |
| 2 | Devolverle a Luna la lectura con el motivo, una vez | C31 y C55 salieron iguales en cinco de cinco revisiones, 15-dic | `banco_pruebas/idioma_luna/RESULTADO_f1.md`, c1 |

## 4 BIS. Diagnóstico de punta a punta, 13-dic

Corrida d1: las 58, las diez J, K10, K20 y K21, 105 turnos, por la puerta de WhatsApp,
`_process_and_reply_whatsapp`, con la ficha completa de `app/core/formulario/ficha.py` y Luna real. Una corrida,
38 centavos. Cada turno grabado con lo que recibió Luna, lo que devolvió, lo que hizo el código y lo que leyó el
cliente: `banco_pruebas/diagnostico_13dic/diag_d1.jsonl`, se lee con `ver.py`. Revisado a mano turno por turno.
Límite: la Firestore no se leyó desde el entorno, así que el nombre de la tienda salió por defecto.

**Lo que anda.** Los pedidos de varios artículos a varios destinos: K20 y K21 arman las seis líneas bien en el
primer turno, K20 aplica "el teclado era una memoria" y K21 sostiene el pedido siete turnos. La jerga, J01 a J09,
llega al rubro correcto. Las cuentas, el envío por destino y el reparto del pago, puestos por el código, salen bien.

**Lo que falla, por etapa, con los turnos:**

1. **Organización: la ficha sólo conoce renglones de pedido.** Todo lo que no es comprar no tiene lugar.
   - Consultas convertidas en pedido, con total y "¿a qué localidad?": C01, C04, C09, C17, C27, C38, C44, C49, C52,
     C53, C55, K10. C49 suma tres productos al pedido por preguntar "¿tenés webcams?".
   - Consultas que se pierden: C02, C03, C10, C11, C12, C13, C14, C19, C22, C37, C40, C41, C43, C57, C58, J10. El
     cliente lee "Te paso cómo queda el pedido" y nada más.
   - Pedir la lista da un solo producto: C02, C17, C27, C52.
2. **Razonamiento: Luna elige el producto sin ver sus datos.** El catálogo que recibe trae id, precio y origen;
   no trae conexión, color, tipo, memoria, compatibilidad, stock ni garantía. Cada condición se adivina o no se
   contesta: C05, C06, C17, C23, C25, C28, C30, C35, C45, C46, C53. Afirma compatibilidad con Mac sin el dato, C29
   y C36. Dice que no tiene el stock cuando la tienda lo trae, C44 y C49.
3. **Interpretación: cambios que Luna no anota.** La corrección de destino, C34 t2; el destino que su propio texto
   dice y la línea no, C48 t2; "el otro" sin sacar el primero, C55 t3; "el primero", C50 t3.
4. **Control del código: las guardas pelean contra cambios correctos.** "Nada se borra en silencio" y "el destino
   no cambia si no nombra el rubro" dependen de que la palabra del rubro esté en el mensaje: devuelven lo viejo en
   C34 t2, C48 t2, C55 t3 y K10 t6 a t8, donde el cliente cambió, sumó o sacó algo.
5. **Redacción: el control tira la respuesta buena.** Un texto con cualquier dígito o marca se descarta entero, y
   también uno sin el hueco del pedido. Se pierden la corrección "es con cable" de C04, la respuesta de C03, C29,
   C30, C33, C39, C42 y C46. El texto de Luna contradice el bloque del código en C18, C26 y C48 t2.
6. **La fuente: la ficha no ve la FAQ.** Factura, descuentos, envío gratis, garantía y cuotas no se contestan. Y
   las tarifas de envío de `config.py` no coinciden con las casillas de la vara: Córdoba 6.000 contra 7.500,
   Rosario 6.000 contra 7.000, Concordia 6.000 contra 6.500. Martín decide cuál vale.
7. **El cierre.** Con el nombre dado, K21 t5 a t7 no llega al cobro; 70 transferencia y 30 sin medio no aplica el
   descuento.

**El diagnóstico general.** La ficha resolvió la memoria del pedido y el reparto a destinos. Lo que falla está en el
contrato: sólo tiene pedido, Luna elige productos sin datos, las guardas adivinan cambios por palabras y el control
de la redacción es todo o nada. Es la forma de la FICHA 123 la que falta: una línea por cada cosa que pide el
cliente, con su tipo, sus filtros, su orden y su dependencia; el código busca con `buscador.buscar` y arma un bloque
por línea; los cambios se declaran como operaciones con la frase literal del cliente, en lugar de guardas; y Luna
redacta uniendo bloques, con el control sólo fuera de los bloques.

## 5. La sesión que sigue

1. Etapa 1 y 2: juntar mensajes reales con jerga, referencias a la charla, topes de precio y comparaciones, que la
   sesión no haya escrito. Grabar qué devuelve hoy la lectura para cada uno y clasificar los errores en los cuatro
   casilleros, separando traducción de interpretación.
2. Probar la reescritura conversacional como paso propio, antes de la lectura, en tres corridas, y comparar en los
   mismos mensajes.
3. Diseñar el plan de subpreguntas de la etapa 3 sobre lo que mostró el punto 1, con su ejecutor en el código.
4. Lo que mejore, al registro de la sección 4.1; lo que no, a la 4.2.
5. Antes de correr con el modelo, se le dice a Martín cuánto cuesta.

# FICHA 126 — LA VARA FIJA Y LA RESPUESTA ESCRITA POR EL CODIGO (6-dic-2026)

Se lee entera, con el esqueleto, antes de proponer. Reemplaza como plan a la FICHA 125: sus defensas quedan en el banco
hasta que esta ficha las mida y decida cuales se borran.

## 1. POR QUE

Martin, 6-dic: cada sesion hace lo que dice su ficha, arregla unas pocas fallas, deja otras para despues, y sumadas cinco
o diez sesiones la aguja no se mueve. Viene asi hace meses. Pidio un plan que cambie la forma de avanzar, con el
diagnostico de por que se cambio lo que se cambio, para no volver a dar vueltas.

## 2. EL DIAGNOSTICO, CON SU EVIDENCIA

Hecho el 6-dic con el historial completo, desde el 1-jun, las charlas de produccion y las corridas grabadas, sin gastar.

**Por que no se mueve la aguja.**
- Desde el 25-oct cambio la arquitectura de la busqueda casi cada semana, fichas 81 a 125, y cada una se midio con otros
  mensajes. Nunca hubo un numero comparable de una sesion a la otra.
- Produccion no cambio desde el 17-nov. Todo lo de Luna vive en el banco.
- Medir es a mano: diez a veinte mensajes por sesion, leidos contra la fuente.
- Los controles se miden contra errores inyectados por nosotros, y ante errores reales no cazan. El verificador de
  produccion, `app/core/flujo/verificador.py`, da 99,3% sobre lo inyectado de `banco_pruebas/alucinaciones.py`. Pasado
  el 6-dic sobre los treinta textos de Luna de W1 a W3, con el clon local, cazo cero de los ocho errores reales y marco
  siete frases correctas, como "no puedo garantizar que llegue en cuatro dias". La D6 de la FICHA 125 se midio sobre
  doce negaciones reales: tampoco es una muestra que alcance.

**La respuesta atada no fallo; fallo la busqueda.**
- 1195ab3a y 07582b23, 5-nov: la respuesta atada, el modelo cita por numero y el codigo pega los datos, sobre 113 turnos
  de las 42 charlas reales. Ningun dato de producto ni de plata inventado. Salio peor que el agente libre, 17 mal contra
  10, por tres causas: once turnos de una sola, el orden de "lo menos chino" por pais en orden alfabetico, que es de la
  busqueda; las reglas de la tienda que no salian, porque el control borraba el texto del modelo y no habia bloque para
  ellas; y el texto seco, con saludo en cada turno.
- 80cdbe5d, 7-nov: entro al bot. 8a917cf5, 17-nov: se borro `respuesta.py` con el agente archivado, al pasar al flujo
  nuevo. El flujo nuevo conservo la idea: el codigo arma el texto, la segunda llamada lo retoca, y si el verificador
  marca, sale el del codigo.
- Lo que se cambio una y otra vez fue la busqueda: llamada 0 con nexos, lexico de condiciones, reglas. La FICHA 117
  seccion 10 mostro por que: con mensajes nuevos lo bien entendido cayo de 44 de 44 a unos 23 de 29, porque cada forma
  nueva de decir una condicion pedia otra regla. La FICHA 118 paso a Luna con herramientas, que busca bien: 144 de 144
  productos sobre los dos oros, FICHA 122 seccion 7.9.
- Al armar Luna en el banco se le devolvio el texto libre en `responder`. Con eso volvieron las alucinaciones de texto
  que la atada habia cerrado, y la FICHA 125 las persiguio con un verificador por clase.

**Produccion.** Del 17-nov al 6-dic, cuatro charlas, todas pruebas de Martin, `produccion.py --desde 480h`. Lo simple
sale bien: el G203 a Rosario con el total, la lista de notebooks. K20 sale mal: renglones repetidos y "partes chinas" sin
entender. No inventa; no entiende. Hay muy poco trafico real: la vara no puede salir solo de produccion.

**La union, probada sin modelo sobre W1 a W3.** Luna ya entrega lo que el codigo necesita: cada linea con ids, veredicto y
cantidad; la cuenta por `hacer_cuentas`; las preguntas de la tienda por tema. Le faltan dos cosas para que el codigo
escriba sin perder contenido:
1. Por linea, la condicion que pidio el cliente y su estado: cumple, la ficha no lo dice, no cumple. Sin eso, D017
   "pantalla grande" desaparece en silencio, porque la tablet no tiene la columna pulgadas.
2. Dentro de un tema de la tienda, que pregunto puntualmente el cliente y su estado. P123 "Tarjeta naranja": el tema es
   formas de pago y Naranja no figura.

De los ocho errores de W1 a W3, escribir por codigo con esas dos cosas evita cinco: P123 tres veces, D017 W2 y D012 W2.
Los otros tres son de entender el pedido: P067 W1 cuenta cinco memorias donde eran cuatro, P067 W2 reparte tres y dos
donde eran dos y tres, K20 W2 no hace la cuenta. Esos solo se ven con un pedido anotado a mano.

Riesgo conocido, el del 5-nov: perder las explicaciones buenas, como garantia e instalacion en D015 o "el material no
asegura durabilidad" en P133|7.

## 3. EL PLAN, EN ORDEN

Cada paso se cierra con su numero antes de pasar al siguiente. Nada se informa como robusto sin decir sobre que mensajes.

### Paso 1. La vara fija, automatica, que no se cambia mas

- Cien mensajes: los de los dos oros de `luna_lotes.py`, `ORO` y `NUEVAS`, que ya traen los productos aceptables, mas los diez de W1 a W3 y los de produccion de `examen/pozo.json`, sin repetir, hasta cien. Se eligen por
  regla escrita antes, no a ojo.
- El oro de cada uno se extiende con lo que hoy no tiene: por linea, rubro, cantidad, destino y cada condicion con su
  estado esperado contra la fuente; las preguntas de la tienda con tema, lo puntual y su estado; lo que no se vende.
- Setenta para trabajar y treinta guardados, congelados con hash como `examen.json`. Los treinta se corren solo al
  final de cada paso.
- El puntaje sale por codigo, comparando lo estructurado que entrega Luna con el oro: por mensaje bien, repregunta o
  mal; por casillero, cuantos bien. Sin leer a mano.
- El oro lo escribe la sesion; Martin controla una muestra de veinte. Si encuentra un error del oro, se revisa entero.
- La linea de base: las corridas grabadas de hoy puntuadas con esa vara, sin gastar, y una corrida de Luna como esta.

### Paso 2. Lo que Luna entrega, con las dos cosas que faltan

- En `responder`, cada linea lleva sus condiciones: lo que pidio el cliente, la columna de la fuente si la hay, y el
  estado. El codigo comprueba el estado contra la fila con `buscador._cumple`: un estado que la fila desmiente vuelve a
  Luna. Una condicion sin columna sale como la ficha no lo dice, que es la regla de la FICHA 123 seccion 3.
- Cada pregunta de la tienda lleva su tema, lo puntual y si la respuesta literal lo nombra. El codigo lo comprueba con
  la respuesta literal de `consultar_faq`.
- Es el contrato cerrado de la FICHA 123, nivel condicion y nivel tienda. No es un campo por falla: son las dos clases
  que el diagnostico encontro sin lugar.

### Paso 3. El codigo escribe lo que lee el cliente

- Por linea, segun su veredicto: el producto con su precio, la condicion con su estado, lo que no hay, lo que no se puede
  confirmar. Las preguntas de la tienda con la respuesta literal y lo puntual. La cuenta como hoy.
- Luna escribe solo una apertura y una pregunta, sin datos. El control es el de la FICHA 90: un numero, una marca o
  modelo, un valor de la ficha o un medio de pago en ese texto vuelve una vez a Luna, y si sigue, ese texto no sale.
- Las explicaciones van en un bloque de consejo que solo puede citar un campo de una fila vista o una respuesta de la
  FAQ: Luna da la cita y el codigo pega el texto citado. Es el arreglo de las reglas que no salian el 5-nov.
- Lo seco se mide aparte, al final: si hace falta, un retoque como el de produccion, con el texto del codigo como salida
  si el control marca.

### Paso 4. La medida

- Sobre los setenta y sobre los diez de W, tres corridas. Se compara con la linea de base del paso 1, por mensaje y por
  casillero, y con lo leido a mano de W1 a W3.
- Que cuenta como avance: mas mensajes bien en la vara, ninguno inventado, y las explicaciones de D015 y P133|7 que no se
  pierden.
- Despues, los treinta guardados, una vez.

### Paso 5. Lo que se borra y el pase

- Si el paso 4 sale, se borran del banco las defensas que el texto sin datos vuelve innecesarias: D6, la revision de
  afirmaciones, con `revisar.py`, y lo que E1 y P2 ya no cubran. Por cada cosa nueva, una vieja.
- El pase a produccion se propone a Martin cuando el banco le gane al bot de produccion en la misma vara.

## 4. LO QUE NO SE HACE

- No se cambia la busqueda de Luna mientras dure esta ficha. Lo que falle de entender se anota por causa en la vara.
- No se suma un verificador por falla. Una falla nueva se clasifica: entender, contrato o texto.
- No se mide con mensajes nuevos que no esten en la vara. Un mensaje nuevo entra a la vara con su oro, y desde ahi cuenta.

## 5. COSTO

El paso 1 casi no gasta: el oro se escribe a mano y la base sale de lo grabado, mas una corrida de Luna sobre los setenta. W1 a W3 costaron unos 20 centavos por treinta respuestas: una corrida de
setenta, unos 50 centavos. Los pasos 2 a 4, unas cuatro corridas, unos dos dolares, con la clave del banco.

## 6. EL ORDEN CAMBIADO POR MARTIN, 6-DIC, SEGUNDA SESION

Martin: antes de mensajes nuevos se resuelve lo que ya esta grabado; una respuesta esta bien o mal contra la fuente, y la
fuente no se toca. Por eso el paso 1 de cien mensajes pasa despues, y primero se cierran los treinta mensajes con
respuestas de Luna grabadas: los diez de W1 a W3 y los veinte de T1 a T3.

**Lo hecho, sin gastar, leyendo cada llamada grabada contra la fuente.** Cada falla se clasifico: codigo, texto o entender.
Las de codigo, arregladas por clase y medidas sobre todas las llamadas grabadas del banco:
- El orden por una columna que el rubro no trae vaciaba la busqueda: D017 en W1, W2 y DA1, tablets por pulgadas, total 9
  y cero filas. Ahora D1 lo devuelve con el motivo y el buscador deja al final, sin borrarlos, los que no traen el dato.
- Un filtro de texto o de lista sin valor se rechazaba como no_hay, P120 T2 y D037 R5 y R6: ahora se ignora, como el de
  numero.
- C1, la cuenta mal pedida corria igual: un id mal escrito, K20 W2, que dejo al cliente sin el 70/30; ids de turnos
  anteriores, P131 W2; un pago al 10 por ciento, D009 T2, que dejo a un colegio sin cotizacion; cantidad cero que se
  contaba como uno, K07 F1 y T1. Sobre 84 cuentas grabadas marca esas cinco y ninguna correcta.

**Lo que queda, por clase.** Texto: P123 tres veces, "Si" a Naranja; D017 W2, "tablet grande" sin dato; D012 W2, el brazo
ofrecido y negado. Lo cierran los pasos 2 y 3, el codigo escribe lo que lee el cliente. Entender: P067 W1 y W2, cuantas
memorias y a que destino; 06d T2, los destinos. Lo cierra el pedido anotado en la vara.

**Lo que sigue, en orden:** los pasos 2 y 3 sobre esos treinta mensajes, medidos con una corrida de Luna por cambio contra
lo leido a mano. Recien con los treinta bien, el paso 1 con mensajes nuevos.

## 7. LO QUE DICE ANTHROPIC Y EL PLAN DE LA SESION QUE SIGUE, 6-DIC

Martin pidio buscar en la documentacion de Anthropic por que no se llega a robusto, si con Sonnet tambien fallaba igual,
FICHA 125 seccion 1. Lo leido: building-effective-agents, demystifying-evals-for-ai-agents, reduce-hallucinations y
strict-tool-use, en anthropic.com y docs.claude.com.
- Para una tarea definida, un flujo donde el codigo decide los pasos, no un agente: es predecible y se prueba paso a paso.
- El esquema cerrado asegura la forma, no la verdad: cada afirmacion respaldada por una cita de la fuente, o se retira.
- La vara: tareas fijas calificadas por codigo, casos donde algo tiene que pasar y donde no, y la medida es pass^3, las
  tres corridas bien. Lo resuelto pasa a regresion.

Lo que faltaba: medir siempre contra lo mismo, y que el modelo deje de escribir datos. El plan, en orden:
1. La vara sobre los treinta grabados, W1 a W3 y T1 a T3: el oro de cada uno por casillero contra la fuente, el
   puntaje por codigo sobre lo estructurado de Luna, pass^3, y la linea de base de lo grabado sin gastar. Las preguntas
   del alcance entran a la vara como tareas.
2. Los pasos 2 y 3 de esta ficha: Luna solo entiende en campos cerrados, el codigo escribe todo dato que lee el cliente.
3. Fuera del alcance, repregunta o derivar, medido como tarea.
4. Cada falla nueva por clase: entender, contrato o texto; entra a la vara, y un arreglo cuenta si mueve la clase entera.

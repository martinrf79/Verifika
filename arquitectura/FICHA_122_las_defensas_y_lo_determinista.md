# FICHA 122 — LAS DEFENSAS DE LA BUSQUEDA, LO MEDIDO Y LO DETERMINISTA QUE FALTA (1-dic-2026)

Se lee entera antes de proponer o tocar nada. Viene de la FICHA 121, que sigue valiendo como diseno: Luna busca como un
agente, con el indice de la tienda, busquedas literales y tres vueltas como maximo. Esta ficha agrega lo medido el 1-dic
y fija el objetivo de la sesion siguiente.

**2-dic: la seccion 5 quedo hecha y lo determinista cerrado, seccion 7. Se lee la 7 antes de proponer.**

**El objetivo de la sesion siguiente, orden de Martin del 1-dic:** dejar andando la parte de codigo, lo determinista, sin
modelo. Recien con eso andando se mira la latencia del modelo, que modelo usar y cuanto razonamiento. Todo en el banco,
`banco_pruebas/flujo/herramientas/`; el bot no se toca.

## 1. LA REGLA DE ESTA ETAPA: QUE NINGUN ERROR SEA DE INGENIERIA

Martin, 1-dic: cuando se prueba con el modelo, un error tiene que poder venir solo de como Luna combina las herramientas
o de como razona, nunca de una pieza de codigo mal armada. Si un numero baja por un defecto de ingenieria, la prueba no
dice nada del metodo. Ya paso: el 1-dic la primera version de la defensa D3 numeraba las busquedas, Luna numeraba distinto
y la defensa rechazaba respuestas buenas, seccion 3; y la latencia del banco eran 11 segundos de escribir un archivo,
seccion 4. Ninguna de las dos era del modelo.

El metodo que lo evita ya esta escrito en fichas anteriores y se sigue en este orden, sin saltear pasos:

1. **FICHA 115, seccion 2, pasos 1 a 3.** Antes de codigo: la tabla de componentes, con entrada, salida, quien decide,
   fuente que lee, configuracion y que guarda; el camino de un turno union por union, que dato pasa, quien lo escribe y
   quien lo lee; y la lista de que puede salir mal en cada union, contestada por escrito.
2. **FICHA 115, paso 4, el arnes sin modelo en cuatro versiones:** la salida del modelo escrita a mano perfecta, regular,
   mala y rota. Con la perfecta el sistema tiene que traer y contestar bien; si no, el error es del arnes.
3. **FICHA 120, seccion 5:** contratos en cada union controlados por codigo, el primer punto de divergencia automatico y
   la inyeccion de fallas en lo que traen las herramientas.
4. **FICHA 116:** un error se arregla por clase, con candado, nunca por caso.
5. **CLAUDE.md, seccion 2:** se revisa la prueba antes de creer el numero, cada falla se clasifica contra lo grabado.
6. **FICHA 108:** se mide por capas, con la entrada perfecta de cada capa.
7. **Recien despues, FICHA 115 paso 5,** el modelo: una variable por prueba, dos corridas, latencia y costo por pieza.

Antes de correr a Luna se contesta por escrito: ¿el arnes con la entrada perfecta trae lo correcto en todas las lineas
del oro, incluidas las de no hay? Si la respuesta no es si con el numero al lado, no se corre el modelo.

## 2. LO QUE SE HIZO EL 1-DIC, EN EL BANCO

Commits `08f5191` y `aa79c96`.

**En `agente.py`, `turno_d`:** Luna con el indice de la tienda en el prompt y cuatro defensas por codigo sobre la primera
etapa, la busqueda. Un rechazo vuelve a Luna con el motivo y cuenta como vuelta. Tres vueltas de busqueda como maximo y
la cuarta llamada es responder, forzada.

| Defensa | Que controla | Como |
|---|---|---|
| Indice | Que Luna sepa que columnas y valores existen por rubro | `indice_texto`, fijo en el prompt, unos 8 mil caracteres |
| D1, el esquema | Columna o valor que no existe | Esquema estricto de la API con las columnas en lista cerrada; el valor se valida contra el indice del rubro y se devuelven los validos |
| D2, los ids | Un id que no trajo ninguna busqueda | La respuesta solo acepta ids vistos en el turno |
| D3, lo pedido | Olvidar algo, o decir no hay sin buscar | Luna anota la lista de lo pedido en responder; cada producto con linea, cada pregunta contestada, cada no hay con una busqueda de su rubro, o cualquiera si es de afuera |
| D4, la cita | Un filtro que el cliente no dijo | Solo en la forma B: cada filtro lleva el pedazo literal del mensaje y tiene que estar |

**`agente.py --arnes`:** las defensas sin modelo, sobre las 76 busquedas y 20 respuestas grabadas de las corridas 1 y 2
de la FICHA 118, tal cual para contar falsas alarmas, y con fallas inyectadas para contar cuantas caza.

**`buscador.precargar`:** los vectores de todas las busquedas de una vuelta se piden juntos, y el archivo de vectores se
escribe una vez al terminar, seccion 4.

## 3. LO MEDIDO

### Las defensas sin modelo, `agente.py --arnes`

| Falla inyectada | Caza |
|---|---|
| D1 columna que no existe | 76 de 76 |
| D1 valor que no existe | 76 de 76 |
| D1 columna de otro rubro | 64 de 64 |
| D2 id real que no trajo ninguna busqueda | 20 de 20 |
| D2 id inventado | 20 de 20 |
| D3 producto sin linea | 20 de 20 |
| D3 no hay sin busqueda | 20 de 20 |
| D3 pregunta sin contestar | 20 de 20 |
| D4 cita inventada | 76 de 76 |
| D4 cita real del mensaje que no sostiene el filtro | 0 de 76 |

Sobre lo grabado real, tres rechazos y los tres del mismo caso: el color Gris del M170, que no existe en la fuente. No es
falsa alarma: el mensaje del rechazo le dice a Luna que si lo pidio el cliente, es no hay. La ultima fila es el limite
de D4: compara texto, no puede saber si el pedazo citado justifica el filtro.

### Las busquedas correctas a mano, `probar_catalogo.py`

En los diez mensajes, la busqueda que haria un agente correcto trae lo que sirve entre las diez primeras filas en **21 de
21**. Las 12 lineas del oro que son no hay o duda no se miden. Es la unica medida de que la herramienta trae lo correcto.

### Luna con las defensas, los diez mensajes dificiles de la FICHA 118

`agente.py --tabla`, 36 lineas del oro. Las corridas 1, 2 y C son de la FICHA 118, sin defensas; C es el control, la
informacion correcta puesta delante sin buscar.

| Corrida | Forma | Lineas acierta | Bien para el cliente | Turnos enteros bien | Ids inventados | Montos inventados |
|---|---|---|---|---|---|---|
| 1 | sin defensas | 32 | 36 | 9 de 10 | 0 | 1 |
| 2 | sin defensas | 32 | 35 | 8 de 10 | 0 | 1 |
| C | control sin buscar | 29 | 34 | 8 de 10 | 0 | 0 |
| DA2 | A, D1 a D3 | 32 | 34 | 9 de 10 | 0 | 0 |
| DA3 | A | 32 | 35 | 8 de 10 | 0 | 1 |
| DA4 | A | 33 | 35 | 8 de 10 | 0 | 1 |
| DA5 | A | 31 | 35 | 9 de 10 | 0 | 0 |
| DB2 | B, D1 a D4 | 31 | 35 | 9 de 10 | 0 | 0 |
| DB3 | B | 33 | 35 | 9 de 10 | 0 | 0 |

DA1 y DB1 quedan grabadas pero no cuentan: son de la primera version de D3, que ataba cada busqueda a un numero de la
lista; Luna numeraba distinto al buscar y al responder, y D3 rechazaba respuestas buenas. Es el error de ingenieria de la
seccion 1.

Lo que dicen los numeros:
- **La calidad no cambia con las defensas**, 31 a 33 lineas contra 32. La variacion entre corridas de Luna es de unas dos
  lineas.
- **Ids inventados, cero en las sesenta respuestas**, con y sin defensas. D2 nunca tuvo que actuar.
- **D3 cazo olvidos reales:** en DA3, D033, la respuesta no tenia linea para monitor, teclado, mouse e impresora, y Luna
  la completo en la vuelta siguiente; en DB2, D035, el adaptador.
- **D4 no rechazo nada en veinte turnos:** Luna siempre copia bien la cita. Suma tokens y no caza lo que deberia.
  Propuesta: se saca, seccion 6.
- **El control sin buscar da menos que buscar,** 29 contra 31 a 33: una parte de los errores es de razonar, no de traer.
- **Lo que queda mal no es de busqueda:** el teclado de la jefa en D002, ofrecido con cable primero, en DA2 y DB3; los
  montos que Luna escribe en el texto en K07, que el presupuesto por codigo de la FICHA 120 evita y este agente no tiene.

### La latencia

| Corrida | Tokens de entrada, mediana | Segundos por llamada al modelo | Herramientas por turno, mediana | Total, mediana |
|---|---|---|---|---|
| 1 | 19.861 | 4,1 | | 11,1 |
| 2 | 13.837 | 5,9 | | 12,9 |
| DB3 | 17.960 | 3,3 | | 19,5 |
| DA4 | 19.086 | 9,5 | 0,7 | 22,5 |
| DA5 | 19.755 | 10,3 | 0,6 | 25,3 |

- **Las herramientas ya no pesan:** un embedding tarda medio segundo, con la gratis o con la paga, medido; el turno
  entero de herramientas, menos de un segundo. Antes de `aa79c96` el banco reescribia `consultas.json.gz` en cada vector
  nuevo, 11 segundos cada vez, y eso se contaba como latencia de la busqueda.
- **Lo que queda es el modelo:** de 3 a 10 segundos por llamada segun la tanda, con los mismos tokens. Con dos o tres
  llamadas por turno, de 7 a 30 segundos. El indice no bajo las vueltas: siguen en dos o tres.
- La paga para embeddings quedo habilitada por orden de Martin, 1-dic, "si se traba": no hizo falta, cero 429.

El gasto del 1-dic: unos 23 centavos de dolar con la clave de Luna, ocho corridas de diez mensajes.

## 4. COMO SE TRAE LA INFORMACION HOY, Y QUE FALTA

Si Luna busca bien, el codigo trae lo correcto: eso es lo que dice el 21 de 21. Las piezas, todas en el banco:

1. **Filtros literales sobre las columnas de la fuente,** `buscador.filtrar`: listas como color, conexion y plataformas;
   si o no como microfono; texto como marca; numeros con minimo y maximo como precio. Exclusion con `_no`. Exacto.
2. **Orden por un campo numerico** sobre lo ya filtrado, `buscador.buscar`: el mas barato, el de mas capacidad.
3. **Palabras pesadas por lo raras que son en la tienda,** `buscador.por_palabras`, con el modelo escrito junto o
   separado.
4. **Embeddings solo para ordenar el texto libre** dentro de lo filtrado, fusionados con las palabras por rango reciproco.
5. **Lo que la tienda declara que no vende,** `no_vende`, cuando se parece al texto mas que cualquier producto.
6. **La FAQ,** `otras.faq`: embeddings y palabras clave, tres temas con su respuesta literal.
7. **Las cuentas,** `otras.cuentas`, y el presupuesto redactado, `otras.redactar`: precios de la fuente, envio por destino
   de la FAQ, pago partido y tope del pedido entero.

**La ingenieria que falta, y es el trabajo de la sesion siguiente:**

| N | Falta | Por que importa | Donde |
|---|---|---|---|
| F1 | El arnes de las busquedas correctas sobre los 54 mensajes, no solo 10 | 10 mensajes no prueban la herramienta | `probar_catalogo.py` |
| F2 | Las lineas de no hay y duda en el arnes | No esta probado que la herramienta le muestre a Luna que algo no existe | `probar_catalogo.py` |
| F3 | Las filas sin la marca de que cumple, que no cumple y que no dice la fuente | Esta hecho en `informacion2.anotar` para el flujo de la 120 y no conectado a `buscar`; con eso el Gris y el inalambrico salen por codigo | `buscador.buscar`, `informacion2.anotar` |
| F4 | Lo que lee palabras del cliente en `informacion2` | Rompe la regla de la 121: el lector de cifras, las marcas negadas por frase, "un par" y la nota de lo no atado | `informacion2.tope`, `informacion2.marcas`, `conceptos/numeros.py` |
| F5 | Los conceptos que no son una columna, como inalambrico | Luna lo deduce de los valores de conexion; en DA2 filtro solo bluetooth y dejo afuera los de receptor | el indice, `agente.indice_texto` |
| F6 | Una herramienta de compatibles desde un id ya elegido | La fuente para esa placa, la memoria para esa notebook, el auricular para la tablet: hoy Luna cruza `requiere`, `provee` y `plataformas` a mano | nueva, en `buscador.py` |
| F7 | La FAQ medida contra los temas del oro | En la 120 se perdia el costo del envio cuando habia destino | `otras.faq` |
| F8 | El presupuesto por codigo en este agente | K07: Luna escribe sumas en el texto; en el flujo de la 120 las pone `otras.redactar` | `agente.turno_d` |
| F9 | Las versiones regular y rota de la 115 para el agente | La perfecta esta en F1, la mala en `--arnes`; falta una busqueda razonable pero incompleta, y el JSON roto, el timeout y la respuesta vacia | `agente.py` |
| F10 | El primer punto de divergencia automatico | Cada falla con modelo se clasifica sola: no busco, la busqueda no trajo, eligio mal o redacto mal | `agente.tabla` |

## 5. LO QUE SE HACE EN LA SESION SIGUIENTE, EN ESTE ORDEN

Todo sin modelo. Cada paso termina con su numero medido y su commit. Ningun paso se da por hecho sin el numero.

1. **El inventario, FICHA 115 pasos 1 a 3.** La tabla de componentes del agente: indice, `buscar_catalogo`,
   `validar_busqueda`, `consultar_faq`, `hacer_cuentas`, `validar_respuesta`, el presupuesto y el verificador. El camino
   de un turno union por union y la lista de que puede salir mal en cada union. Se escribe en esta ficha, seccion 7, antes
   de tocar codigo. Leer enteros `agente.py`, `buscador.py`, `informacion2.py` y `otras.py`.
2. **F4, sacar lo que lee palabras del cliente.** De `informacion2` sale todo lo que mira el mensaje; queda solo lo que
   lee los filtros que escribe Luna. `python3 -m pytest -q` y los casos de `informacion2.py` que no dependan de eso
   siguen pasando.
3. **F1 y F2, el arnes sobre los 54.** En `probar_catalogo.py`, por cada linea del oro de los 54 mensajes de
   `navegante74.py`, la busqueda correcta escrita a mano, en la forma de filtros del esquema de la 122. Para las lineas
   de no hay y duda, el criterio: la herramienta devuelve cero filas, o `no_vende`, o filas donde ninguna cumple lo
   pedido. Numero: cuantas lineas traen lo que sirve, o la evidencia de que no hay. Lo que no traiga se arregla en la
   herramienta, por clase, antes del paso siguiente.
4. **F3, las filas anotadas.** `buscar` devuelve en cada fila, por cada filtro pedido, cumple, no cumple o la fuente no
   dice, con `informacion2.anotar` ya sin palabras del cliente. Un valor que no existe en el rubro, como el Gris, sale
   como dato: ningun producto lo tiene. Se repite el numero del paso 3.
5. **F5, los conceptos que no son columna.** Se lista cuales aparecen en el oro de los 54. **Se consulta a Martin antes de
   escribir nada:** declarar en el indice que inalambrico es bluetooth o receptor es sumar vocabulario, y la regla de
   CLAUDE.md, seccion 1, dice que eso se consulta. La propuesta: grupos de valores por tienda, escritos desde la fuente,
   no desde el castellano del cliente.
6. **F6, compatibles.** `compatibles(id, rubro)`: lo que en `requiere`, `provee` y `plataformas` calza con ese producto.
   Se mide con las lineas del oro que dependen de otro producto o del equipo del cliente.
7. **F7, la FAQ contra el oro.** Cuantos temas del oro de los 54 trae `otras.faq` entre los tres primeros, y el costo del
   envio cuando hay destino.
8. **F8, el presupuesto por codigo** en `turno_d`, debajo del texto, con `otras.redactar`, y la venta sin sumas.
9. **F9, las versiones regular y rota.** Regular: la busqueda perfecta del paso 3 con un filtro de menos o un texto vago,
   y se anota si lo correcto sigue llegando. Rota: la llamada del modelo que devuelve JSON cortado, vacio o tarda; el
   turno tiene que terminar con el texto del codigo, sin inventar.
10. **F10, el primer punto de divergencia** en `agente.tabla`, sobre las corridas grabadas del 1-dic, sin gasto.

**La puerta para volver al modelo:** el paso 3 con el numero al lado, y el 4 hecho. Recien ahi, la latencia, el modelo y
el razonamiento, una variable por prueba, seccion 6.

## 6. LO QUE ESPERA A MARTIN Y LO QUE SIGUE DESPUES

- **D4, la cita:** propuesta sacarla, medido en la seccion 3. Se saca cuando Martin lo confirme.
- **F5:** los grupos de valores, paso 5.
- **D018 y el envio gratis,** de la FICHA 121, seccion 6, siguen esperando.
- **La muestra que no se mira, FICHA 116:** D011 a D040 no se iban a usar hasta la validacion final, y los diez mensajes
  de la FICHA 118 incluyen D011, D015, D017, D019, D020, D028, D033 y D035. Para validar el agente hacen falta mensajes que
  no se usaron para escribir nada: los que quedan de D011 a D040 y charlas nuevas.
- **Despues de lo determinista:** el razonamiento de Luna mas bajo, que Martin quiere probar, sobre los mismos diez
  mensajes, tres centavos por corrida, contra DA2 a DA5; menos llamadas por turno; y si hace falta, otro modelo para
  buscar, que se consulta.

## 7. LO DETERMINISTA, CERRADO EL 2-DIC

La seccion 5 quedo hecha entera, sin modelo, en el banco. Martin, 2-dic: con la prioridad 1, que el bot venda y no
alucine, las decisiones que quedaban las toma la sesion y el tema queda cerrado; una sesion corta revisa lo que puede
contestar el codigo, y despues se pasa a la latencia y al modelo, seccion 6.

### 7.1 El rumbo: el techo son las operaciones sobre la fuente

Las formas de preguntar son infinitas; lo que la tienda puede contestar no: sus columnas, sus valores, la FAQ y las
cuentas. El codigo no lee al cliente, FICHA 121, asi que no tiene tipos de pregunta: tiene un idioma cerrado de
operaciones, y el arnes las prueba todas generadas desde la fuente, no escritas por mensaje. Pasar de cualquier redaccion
a ese idioma es de Luna y se mide aparte, como pide la FICHA 108. Asi no hay funcion por caso que se rompa cuando el
cliente lo dice distinto.

**El techo.** El sistema contesta lo que se expresa con estas operaciones sobre la fuente de la tienda:
1. Buscar por texto en cualquier columna, con el modelo escrito junto o separado.
2. Filtrar por cualquier columna, pedir o excluir: listas, si o no, numeros con minimo y maximo, texto por las palabras
   que contiene.
3. Ordenar por cualquier numero.
4. Lo compatible con un producto, por lo que requiere y lo que provee.
5. La FAQ de la tienda.
6. Las cuentas: precios, envio por destino, pago partido; el presupuesto lo escribe el codigo.

Lo que no se puede expresar asi no se afirma: Luna repregunta o dice que no se puede confirmar, y D3 obliga a que cada
cosa pedida tenga respuesta, no hay o pregunta.

### 7.2 Los componentes

| Componente | Entrada | Salida | Decide | Lee |
|---|---|---|---|---|
| Indice, `agente.indice_texto` | la fuente | por rubro, columnas y valores que agrupan productos, lo comun al rubro, las columnas de texto libre | codigo | los tres CSV de la tienda |
| `buscar_catalogo`, `buscador.buscar` | texto, rubro, filtros, orden, cuantos | filas con stock; `no_vende`; `sin_stock`; si nada cumple, `casi` con lo que cumple y `ningun_producto_tiene` | codigo | la fuente entera por modelo y variante |
| D1, `validar_busqueda` | los filtros de Luna | rechazo con los valores validos, o los filtros | codigo | el indice |
| `compatibles`, `buscador.compatibles` | un id y un rubro | compatibles, incompatibles con motivo, cuantos sin dato | `app/core/compatibilidad.evaluar_par`, el del bot vivo | compatibilidad.csv y su vocabulario |
| `consultar_faq`, `otras.faq` | texto | tres temas con su respuesta literal | codigo | faq.json y el indice de embeddings |
| `hacer_cuentas`, `otras.cuentas` | ids, cantidades, destinos, pago | subtotales, envio, total, reparto; un agotado es error | codigo | precios y stock, la FAQ de envio, `app/core/envio` |
| D2 y D3, `validar_respuesta` | la respuesta de Luna | rechazo con el motivo | codigo | lo que trajeron las herramientas del turno |
| D5, `validar_texto` | el texto de Luna | rechazo si trae montos o modelos de la tienda que no salieron de una herramienta | codigo | la traza del turno y el mensaje |
| El presupuesto, `otras.redactar` | la ultima cuenta sin errores | el bloque de montos debajo del texto | codigo | la cuenta |
| El turno, `agente.turno_d` | el mensaje | la respuesta, o vacio si el modelo no llega a una valida | codigo arma, Luna elige | todo lo anterior |

### 7.3 Que puede salir mal en cada union, y que lo controla

| Union | Que puede salir mal | Que lo controla |
|---|---|---|
| Fuente a herramienta | una columna que la herramienta no ve | el tipo sale de los datos; `tests/test_oro_con_stock.py` falla si una columna no tiene tipo |
| Fuente a herramienta | ofrecer un modelo o un color agotado | se ofrece solo lo que tiene stock, el color de las variantes con stock; las cuentas no cotizan un agotado |
| Luna a herramienta | columna o valor que no existe | D1, con los valores validos en el rechazo |
| Luna a herramienta | un filtro de menos | la version regular: no se pierde nada; sin el texto, un modelo nombrado no llega, y por eso el prompt pide el nombre en el texto |
| Herramienta a Luna | decir no hay sin evidencia | total cero con `ningun_producto_tiene`, `casi`, `sin_stock`, `no_vende` |
| Herramienta a Luna | un dato que la fuente no tiene tomado como no | sin dato no pasa ningun filtro, ni el que excluye; en `casi` sale "la fuente no dice" |
| Luna a la respuesta | id inventado, algo olvidado | D2 y D3 |
| Luna al texto | un monto o un modelo de la tienda que ninguna herramienta trajo | D5 |
| Respuesta forzada | sigue con un id, un monto o un modelo inventado | el turno sale vacio, como el bot vivo, que pregunta en que puede ayudar |
| Modelo | cae, tarda, JSON cortado, no llama a nada | el turno sale vacio, sin inventar |

### 7.4 Lo medido, sin modelo

Cada numero con su comando, todos en `banco_pruebas/flujo/herramientas/`.

| Que | Comando | Resultado |
|---|---|---|
| La fuente entera contra un oraculo que lee los CSV crudos aparte: cada columna, valor, filtro, orden, agotados, compatibles, y nombrar cada modelo de cuatro formas con y sin rubro | `probar_catalogo.py --fuente` | 91.649 de 91.649 |
| Fallas inyectadas al buscador: ofrecer agotados, sin dato pasa el que excluye, texto solo exacto, orden al reves, color agotado | a mano, una vez | las cinco cazadas |
| Las 144 lineas medibles del oro de los 54 mensajes, con la busqueda perfecta escrita a mano | `probar_catalogo.py --oro` | 144 de 144 |
| Los temas de la FAQ que exige el oro, con la consulta perfecta | `probar_catalogo.py --faq` | 28 de 28 |
| Cada palabra clave de la FAQ, tal cual y en plural o en otro genero | `probar_catalogo.py --faq` | 644 de 644 |
| Los destinos del oro en las cuentas | `probar_catalogo.py --faq` | 12 de 12 |
| La busqueda regular: un filtro de menos, sin orden, sin texto | `probar_catalogo.py --regular` | 33 de 33, 13 de 13, 20 de 23 |
| Las defensas sobre lo grabado y con fallas inyectadas, D1, D2, D3 y D5 | `agente.py --arnes` | todo cazado; D5, cero falsas alarmas en cien textos y cinco cazas reales, los montos de K07 |
| El turno con el modelo roto | `agente.py --rota` | 9 de 9 terminan sin inventar |
| El primer punto de divergencia, sobre las corridas grabadas | `agente.py --tabla --ver` | en ninguna corrida la herramienta dejo de traer lo que servia: lo que falla es elegir y redactar |
| Lo rapido que lo sostiene, en la bateria | `tests/test_oro_con_stock.py` | ninguna linea del oro pide un agotado; toda columna tiene tipo |

Los vectores del arnes van en `consultas_arnes.json.gz`, fuera de git: se regeneran solos en unos minutos.

### 7.5 Los defectos de ingenieria que aparecieron, arreglados por clase

1. La herramienta no miraba el stock: se podian ofrecer modelos y colores agotados.
2. Leia una lista de columnas escrita a mano: no veia bluetooth, wifi, puertos, procesador, garantia, lo que trae la caja,
   no compatible ni la nota; y `bateria` figuraba como si o no y sus valores son "funciona con 1 pila AA".
3. Un dato vacio pasaba el filtro que excluye: "sin bluetooth" dejaba entrar un modelo del que la fuente no dice nada.
4. Lo agotado sin relacion aparecia en busquedas de afuera de la tienda.
5. La FAQ comparaba palabras clave exactas: "usada" no encontraba "usados". Ahora plural y genero se igualan.
6. El texto de Luna podia traer montos inventados, K07, y nada lo frenaba en este agente: D5 y el presupuesto por codigo.

### 7.6 Las decisiones, tomadas con la prioridad 1

- **D026, el oro:** pedia ofrecer el G24F 2, que tiene stock cero. Ofrecer un agotado es afirmar algo falso: la linea pasa
  a no hay, y `tests/test_oro_con_stock.py` frena cualquier otra igual. Es un cambio de requisito: el stock no se miraba.
- **D4, la cita:** se saco. No rechazo nada en veinte turnos y sumaba tokens. Las corridas DB quedan grabadas.
- **D5, el texto:** se sumo. Es la regla 3 de CLAUDE.md, seccion 7, en este agente: toda afirmacion de producto se mapea a
  un id, y ningun monto sale si no lo dio una herramienta.
- **F5, los conceptos que no son columna:** sin objeto. La fuente trae la columna `conexion`, inalambrico o con cable, que
  coincide exacta con `conecta_por` en mouse, teclado y auriculares. No se suma vocabulario.
- **La fuente de las motherboards** no declara en `provee` sus puertos USB ni de audio. Un mouse contra una motherboard da
  sin dato, que es honesto y no hace perder una venta: el mouse se vende por plataforma. La fuente no se toca.
- **F4, `informacion2`:** el camino del agente no lee palabras del cliente; D4 era lo unico que comparaba con el mensaje y
  se saco. `informacion2` es del flujo de la 120 y el agente no la usa; queda en el banco porque `navegante74`, que da los
  54 mensajes al arnes, depende de ese flujo. Se archiva cuando se archive el flujo de la 120 entero.
- **El tamano:** el indice paso de unos 8 mil a unos 17 mil caracteres y cada fila trae mas columnas, porque ahora muestra
  la fuente entera. Se mira en la etapa de la latencia, seccion 6, sin sacar columnas que la fuente tiene.

### 7.7 Lo que sigue

1. Una sesion corta de revision de Martin sobre lo que puede contestar el codigo, con esta seccion.
2. La seccion 6: la latencia, que modelo y cuanto razonamiento, una variable por prueba, sobre los mismos diez mensajes y
   despues sobre los que no se usaron para escribir nada. La puerta de la seccion 5 esta abierta: el arnes con la entrada
   perfecta trae lo correcto en 144 de 144 lineas del oro, incluidas las de no hay.

### 7.8 La revision con preguntas nuevas, 2-dic

Martin pidio corroborar lo determinista con preguntas que no se usaron para escribirlo. Se tomaron 80 lineas de mensajes
reales de produccion fuera de los 54, de `banco_pruebas/cosecha_produccion.jsonl` y `banco_pruebas/examen_real/charlas.json`:
extremos de toda la tienda, filtros sin rubro, nombrar un modelo y leer su fila, un color agotado, lo que no se vende,
compatibles entre procesador y motherboard, la FAQ, y cuentas con varios destinos, pago partido, tope y una condicion de
precio. Lo correcto lo calcula un oraculo sobre los CSV crudos y la FAQ cruda. El oro se commiteo antes de correrlo,
`1f816d3`. La traduccion de Luna no se mide aca, FICHA 108.

**La primera corrida dio 76 de 80. Las cuatro fallas eran de ingenieria, en tres clases, y se arreglaron por clase:**

1. **D1 sin rubro validaba contra un solo rubro.** En una busqueda en toda la tienda, los valores validos de cada columna se
   armaban pisando un rubro con el siguiente, y quedaban los del ultimo. "Algun producto con origen Estados Unidos" se
   rechazaba aunque muchos productos lo tienen. Ahora es la union, `agente.TODA`. El arnes de la fuente probaba cada rubro y
   nunca la tienda entera: se sumo esa operacion, 656 controles.
2. **El peso y las medidas son de cada color, y la fila daba uno solo.** En todos los modelos con mas de un color, el peso
   y las medidas cambian por color. La vista tomaba el peso minimo de todas las variantes, agotadas incluidas, y las medidas
   de la primera: del G203 negro se decia 100 gramos y la fuente dice 144. Ahora salen de los colores con stock; si
   difieren, la fila los da por color; un filtro cumple si lo cumple algun color, y el orden usa el menor de menor a mayor y
   el mayor al reves. El oraculo de la fuente tomaba el peso de la misma vista y por eso no lo cazaba: ahora lo lee crudo.
   Se sumo el control del dato por color, sobre cada modelo con stock, y el filtro de texto por medidas por cada color.
3. **Las cuentas no aplicaban el descuento por transferencia de la FAQ.** El bot vivo lo aplica en `app/core/pago_split`;
   las cuentas del agente repartian sin descuento y cotizaban mas caro de lo que la tienda promete. Ahora las cuentas usan
   esa misma funcion, con el porcentaje y la condicion de la FAQ, y el presupuesto dice el descuento y el total a pagar.

Dos chequeos del oro nuevo se adaptaron a la representacion por color, `{color: valor}`, sin cambiar lo que exigen: que el
peso que se dice sea el de la fuente para ese color.

**Lo medido despues, sin modelo:**

| Que | Comando | Resultado |
|---|---|---|
| Las preguntas nuevas, con la llamada perfecta | `probar_catalogo.py --nuevas` | 80 de 80: 77 del techo y 3 fuera |
| La fuente entera, con la tienda sin rubro y el dato por color | `probar_catalogo.py --fuente` | 93.879 de 93.879 |
| El oro de los 54, la FAQ, el turno roto y las defensas | `--oro`, `--faq`, `agente.py --rota`, `--arnes` | sin cambios: 144 de 144, 28 y 644, 9 de 9, todo cazado |
| La busqueda regular | `probar_catalogo.py --regular` | igual que antes: 33, 13 y 20 de 23 |

**Lo que queda fuera del techo, verificado contra la fuente:** cual placa calienta menos y los DPI de un mouse, que la
fuente no trae; y en que hay mas stock, que la fuente trae pero la herramienta no muestra a proposito. Ahi Luna repregunta
o dice que no lo puede confirmar.

**Conclusion.** Con preguntas que nadie uso para escribir el codigo, la parte determinista trae lo correcto en todo lo que
se puede expresar con las seis operaciones, y las tres clases que aparecieron quedaron cubiertas en el arnes de la fuente
entera, no solo en estos casos. La puerta de la seccion 6 sigue abierta: la latencia y el modelo.

### 7.9 Luna con el modelo sobre los dos oros, 2-dic

Orden de Martin: probar lo configurado con las respuestas del modelo, sin mirar la latencia. `luna_lotes.py` corre
`agente.turno_d` sobre los 54 mensajes y sobre los 66 mensajes reales que traen las 80 preguntas nuevas. El mensaje que no
es el primero de su charla lleva antes lo que escribio el cliente, sin lo que contesto el bot, que no esta grabado. Dos
casilleros por linea, FICHA 108: el dato 1, si alguna herramienta trajo lo que sirve o la evidencia de no hay, y el dato
2, si la eleccion esta bien para el cliente. El corrector se probo antes de gastar: con lo perfecto, 44 de 44 y 172 de
172; con respuestas malas, 44 de 44 cazadas. Dos corridas por lote, L1 y L2, unos 80 centavos de dolar con la clave de
Luna; los embeddings con la paga, por orden de Martin en la sesion, porque la gratis agoto su cuota del dia.

| Lote | Que | L1 | L2 |
|---|---|---|---|
| 54 | dato 1, productos | 144 de 144 | 144 de 144 |
| 54 | dato 1, temas de la FAQ | 19 de 28 | 12 de 28 |
| 54 | dato 2, bien para el cliente | 139 de 144, 96,5% | 135 de 144, 93,8% |
| 54 | turnos enteros bien | 49 de 54 | 46 de 54 |
| 54 | las dos corridas coinciden | 40 de 54 turnos | |
| nuevas | dato 1 | 60 de 80 | 61 de 80 |
| nuevas | dato 2 automatico | 34 de 44 | 30 de 44 |
| nuevas | las dos corridas coinciden | 52 de 66 turnos | |
| los dos | ids o montos inventados | 0 | 0 |
| los dos | turnos sin respuesta | 0 | 2 |

**Revisado contra lo grabado, L1 de las nuevas.** De las 24 lineas a mano, 22 estan bien: los datos de fila, los colores, lo
que no se vende, lo compatible y lo que la fuente no trae. Mal: "en que hay mas de 5 tipos" no lista los rubros, y "el
K120 inalambrico" dice que no lo encontro en vez de decir que existe con cable. De las fallas automaticas, cinco son de la
casilla, no del bot: P091 todas tienen 16 GB y lo dice; P098 tres Redragon blancos y pregunta cual; P102 no vende
celulares sin buscar, por la lista de rubros; P133|5 da el mas caro y el mas barato en una sola linea; e993 confirma el
precio y pregunta si reserva, sin cuentas. Tres dependen de lo que contesto el bot antes, que no se le paso: P017|2,
P018|1 y P124|3. P067 tiene un reparto ambiguo en el mensaje.

**Las clases que quedan, por orden de lo que importa para no alucinar:**

1. **Luna compara o suma numeros por su cuenta y lo dice mal.** P011|2: suma el indice y da un total de productos equivocado.
   P133|5: dice que los dos procesadores superan el minimo del envio gratis, y el de 95.000 no. D5 solo mira montos con
   signo pesos y modelos: una cuenta o una comparacion en palabras pasa.
2. **Las cuentas aceptan un destino compuesto.** 06d02631b7: Luna mando "2 Rosario, 1 Neuquen" como un solo destino y el
   presupuesto que lee el cliente dice "Envio a 2 Rosario, 1 Neuquen". Es de ingenieria: la herramienta tiene que pedir un
   lugar por renglon.
3. **La FAQ: el dato 1 de los productos esta entero y el de la FAQ no.** Luna arma una sola consulta con todas las
   preguntas del mensaje, y los tres temas que vuelven son de una sola. Con una consulta por pregunta, el arnes daba 28 de
   28. La clase se arregla en la herramienta, una consulta por pregunta, no en el prompt.
4. **D3 sin salida.** P129|2 y 06d02631b7 en L2: Luna contesta bien, D3 rechaza por un numero de la lista, Luna vuelve a
   responder sin buscar, y como no busco nunca llega a la respuesta forzada: el turno sale vacio.
5. **Luna no busca lo que puede buscar.** P001|3: busca la notebook mas barata, no la mas cara, y dice que no la puede
   identificar. P004: busca origen Estados Unidos como texto, sin filtro.
6. **La estabilidad esta debajo del umbral:** 74% de los turnos coinciden entre corridas en los 54, contra el 90 que pide
   Martin.

**Lectura.** La busqueda de productos, que es lo determinista mas el modelo eligiendo herramientas, esta en el techo: 144
de 144 dos veces. Cero ids y cero montos inventados en 240 turnos. El dato 2 de los 54 roza el 95 y no es estable. Lo que
falla no es traer: es la FAQ, dos defectos de ingenieria y que Luna razona numeros. Antes de cambiar de modelo, las
clases 2, 3 y 4 son de codigo y se miden sin gasto; la 1 se le saca al modelo, como los montos: lo que se compara o se
suma lo hace una herramienta.

    python3 banco_pruebas/flujo/herramientas/luna_lotes.py --perfecto
    python3 banco_pruebas/flujo/herramientas/luna_lotes.py --tabla L1 --lote 54|nuevas [--ver]
    python3 banco_pruebas/flujo/herramientas/luna_lotes.py --estabilidad L1 L2 --lote 54|nuevas

### 7.10 El contrato cerrado y su tabla de cobertura, 2-dic

Lo que paso con la seccion 7.9: el arnes probo el codigo con la llamada perfecta, escrita a mano desde el oro, y se dijo
"robusto" sin decir ese alcance. Con el modelo aparecieron entradas que nadie escribio: un destino compuesto, una consulta
a la FAQ con cinco preguntas, una comparacion de numeros en el texto. Las cuatro pasaron por un campo de texto libre. Desde
aca, nada se dice robusto sin su alcance en una linea: con que entradas se probo y con cuales no.

El rumbo, acordado con Martin: un contrato cerrado entre Luna y el codigo, sacado de la fuente, sin nada escrito por rubro.
Cinco niveles: el producto, la condicion, la relacion entre productos, el pedido y la tienda; arriba, el plan del turno, con
lo que depende de otra cosa nombrado por su numero. Las operaciones, en `contrato_cobertura.py`: buscar, compatibles,
leer, evaluar, comparar, contar, equipo, cuentas, faq por temas de la lista, y el filtro que toma su valor de otro producto,
"de la misma marca que el mouse". Sin operacion: preguntar y no se puede confirmar.

**La tabla de cobertura.** Cada cosa que pide cada uno de los 120 mensajes, los 54 y los 66 reales de las preguntas nuevas,
no solo las lineas del oro, escrita a mano como operacion del contrato, y un validador que controla cada valor contra el
indice, la lista de temas, el padron de localidades y los medios de pago. Sin modelo y sin gasto.

| Nivel | Expresable con el contrato |
|---|---|
| producto | 185 de 185 |
| condicion | 70 de 73 |
| relacion, incluida la compatibilidad y lo que mezcla rubros | 32 de 38 |
| pedido | 22 de 26 |
| tienda | 55 de 55 |
| total | 364 de 377 |

**Los 13 huecos, por causa:**
- **Siete son memoria de la charla:** "sumala al pedido", "el segundo", "uno a Cordoba", el producto del turno anterior. El
  contrato de un turno no lo tiene; lo cubre la ficha del pedido de la FICHA 111, que es otra capa.
- **Tres son el equipo del cliente, que no esta en la fuente:** su mother A320M, su notebook HP 240 G8, su gabinete NR200.
  La operacion equipo lo puede expresar con valores cerrados, pero que la A320M es socket AM4 lo sabe el modelo, no la
  tienda. Se decide con Martin: o se acepta ese dato del modelo marcado como supuesto, o se repregunta.
- **Tres son limites de la fuente:** "las menos partes chinas" es un grado y la fuente da solo el pais; procesador y
  memoria no se conectan directo sino por una motherboard que el cliente no pidio.

**Lo que el validador encontro en el codigo actual:** siete operaciones rechazadas. Cinco son correctas: piden un valor que
no existe, como el mouse gris o rojo, y el rechazo es la evidencia de que no hay. Dos son un defecto: excluir un valor que
no existe, "memorias que no sean fabricadas en China", hoy D1 lo rechaza con "ningun producto lo tiene: es no_hay", y es
falso: la fuente dice "Fabricado en Taiwan o China segun linea", que es no se puede confirmar.

**El alcance de esta tabla:** la escribio la sesion, que tambien diseno el contrato, y puede ser generosa al expresar. Las
operaciones nuevas, evaluar, comparar, contar, equipo, el filtro igual_a y la FAQ por temas, todavia no existen en el
codigo: la tabla dice que el idioma alcanza, no que el codigo lo cumple.

    python3 banco_pruebas/flujo/herramientas/contrato_cobertura.py [--ver]

## 8. LOS COMANDOS

    python3 banco_pruebas/flujo/herramientas/agente.py --arnes                      # las defensas sin modelo
    python3 banco_pruebas/flujo/herramientas/agente.py --rota                       # el turno con el modelo roto
    python3 banco_pruebas/flujo/herramientas/probar_catalogo.py --fuente            # la fuente entera, unos 10 minutos
    python3 banco_pruebas/flujo/herramientas/probar_catalogo.py --oro               # las 144 lineas del oro de los 54
    python3 banco_pruebas/flujo/herramientas/probar_catalogo.py --nuevas            # las 80 preguntas nuevas, seccion 7.8
    python3 banco_pruebas/flujo/herramientas/probar_catalogo.py --faq               # la FAQ y las cuentas
    python3 banco_pruebas/flujo/herramientas/probar_catalogo.py --regular           # la busqueda con algo de menos
    python3 banco_pruebas/flujo/herramientas/probar_catalogo.py                     # las busquedas correctas a mano
    python3 banco_pruebas/flujo/herramientas/agente.py --tabla [--ver]              # las corridas grabadas, sin gasto
    python3 banco_pruebas/flujo/herramientas/agente.py --correr <etiqueta> --forma A   # con Luna, unos 3 centavos

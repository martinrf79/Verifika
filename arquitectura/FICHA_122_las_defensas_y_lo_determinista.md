# FICHA 122 — LAS DEFENSAS DE LA BUSQUEDA, LO MEDIDO Y LO DETERMINISTA QUE FALTA (1-dic-2026)

Se lee entera antes de proponer o tocar nada. Viene de la FICHA 121, que sigue valiendo como diseno: Luna busca como un
agente, con el indice de la tienda, busquedas literales y tres vueltas como maximo. Esta ficha agrega lo medido el 1-dic
y fija el objetivo de la sesion siguiente.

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

## 7. EL INVENTARIO

Lo completa la sesion siguiente, paso 1 de la seccion 5.

## 8. LOS COMANDOS

    python3 banco_pruebas/flujo/herramientas/agente.py --arnes                      # las defensas sin modelo
    python3 banco_pruebas/flujo/herramientas/probar_catalogo.py                     # las busquedas correctas a mano
    python3 banco_pruebas/flujo/herramientas/agente.py --tabla [--ver]              # las corridas grabadas, sin gasto
    python3 banco_pruebas/flujo/herramientas/agente.py --correr <etiqueta> --forma A   # con Luna, unos 3 centavos

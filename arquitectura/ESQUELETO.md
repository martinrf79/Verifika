# ESQUELETO — EL SISTEMA ENTERO EN UNA PAGINA, PARA PROPONER MIRANDO EL TODO (4-dic-2026)

Se lee entero en cada sesion, antes de proponer. Pedido de Martin, 4-dic: cada sesion arreglaba una pieza sin ver las
demas, y quedaban cosas descolgadas que no eran errores de configuracion sino de union entre partes. Una propuesta dice
que componente toca y que uniones de la seccion 5 cambia.

**Martín, 14-dic:** lo vigente en el banco es la ficha, `app/core/formulario/ficha.py`, FICHA 134: Luna lee el mensaje en un formulario cerrado, por líneas y operaciones, y el código resuelve cada línea, el pedido, las cuentas y el cierre. Se prueba por la puerta de WhatsApp con `banco_pruebas/diagnostico_13dic/diag.py` y `tests/test_ficha_jk.py`. El arnés del formulario del 8-dic, FICHA 129, se archivó el 14-dic en `archivo/formulario_viejo_14dic/`. Producción sigue con el flujo nuevo. Lo de abajo describe la Luna con herramientas, que queda como historia hasta que este esqueleto se reescriba en el pase.

Trabaja solo sobre el bot del banco, la Luna con herramientas de `banco_pruebas/flujo/herramientas/agente.py`.
Martin, 4-dic: el bot de produccion queda fuera hasta el pase; cuando pase, este esqueleto se edita y dice que esta en
produccion. Donde esta cada archivo lo dice `MAPA.md`; el estado de cada cosa abierta, `PENDIENTE.md`. Lo cuida
`tests/test_esqueleto.py`: cada herramienta de Luna, cada campo de la memoria y cada archivo nombrado aca tienen que
existir.

## 1. EL RECORRIDO DE UN MENSAJE, FUNCION `turno_d`

1. Luna recibe el sistema con la tienda arriba, el glosario de columnas y el indice, despues las instrucciones y la
   explicacion de la memoria; y la entrada con el bloque de memoria y el mensaje al final. Lo muestra entero
   `banco_pruebas/flujo/herramientas/lo_que_recibe.py`, y su candado es `tests/test_lo_que_recibe.py`.
2. Hasta tres vueltas de busqueda; en cada una llama herramientas y el codigo valida cada llamada, D1.
3. La cuarta llamada es responder, forzada, y tambien la que sigue a dos respuestas rechazadas. El codigo controla la
   respuesta, D2, D3, D5, E1, N1 y D6, y escribe debajo lo exacto: el presupuesto, los veredictos y lo ofrecido, P2.
4. Un rechazo vuelve a Luna con el motivo y gasta una vuelta. Si no llega a una respuesta valida, el turno sale vacio,
   nunca inventado.

## 2. LA FUENTE DE LA TIENDA

`data/clientes/<tienda>/`: el catalogo, `productos.csv`, las fichas, `specs_por_modelo.csv` y `specs_por_categoria.json`,
la FAQ, `faq.json`, la compatibilidad, `compatibilidad.csv` y su vocabulario, los alias, lo que no vende, y el indice de
embeddings. No se toca sin permiso.

De la fuente sale el indice que ve Luna: cada rubro con sus columnas y los valores que existen,
`banco_pruebas/flujo/herramientas/buscador.py`. Las columnas son de cuatro clases: listas, si o no, texto y numeros.
Escrito a mano y no sacado de la fuente todavia: que columnas son numeros y su nombre, `NUMEROS` y `_NUM_DE`.
El significado y la unidad de cada columna estan en la fuente, `columnas.json`, desde el 5-dic.

## 3. LA MEMORIA

- Desde el 5-dic la Luna del banco recibe un bloque de memoria, `MEMORIA_LUNA`, explicado en el sistema; en un mensaje
  suelto va vacio. Falta llenarlo turno a turno en una charla: toda medicion de Luna sigue siendo de un turno suelto.
- Lo que hay que pasarle es lo que hoy guarda una charla en `memoria_agente`, sus campos en `MEMORIA` de
  `app/core/flujo/agente.py`: estado, pedido, mostrado, pago, tope, lead, fuente, dicho, nombre_para, vistos; y el
  historial, con tope `HISTORY_LIMIT` de `app/config.py`.
- El diseño de esa memoria: la ficha del pedido de la FICHA 111, que ningun dato se pierda entre capas; y el resumen
  cuando el historial pasa el tope.

## 4. LUNA CON HERRAMIENTAS, COMPONENTE POR COMPONENTE

La forma, tomada del arnes de Claude Code y su Agent SDK, que Martin pidio usar de guia el 4-dic: el modelo propone con
una llamada tipada, el codigo valida antes, ejecuta, y despues escribe lo que tiene que ser exacto. Cada herramienta tiene:

- **el esquema**, cerrado con valores de la fuente, que es lo unico que el modelo puede mandar;
- **el gancho de antes**, que rechaza con un motivo que dice como corregir, y el rechazo gasta una vuelta;
- **la ejecucion**, por codigo;
- **el gancho de despues**, que escribe por codigo debajo del texto lo que no puede salir mal, como el presupuesto y los
  veredictos de una comparacion.

Lo que el texto libre de Luna todavia puede afirmar sin gancho es lo abierto de cada componente.

Cada componente con lo que recibe de Luna, si es cerrado o libre, y lo medido con su alcance.

**El prompt y el indice**, `SISTEMA_D`. Secciones con etiquetas: la tienda, con el significado y la unidad de cada
columna y las frases que existen en los textos largos; las instrucciones; la memoria. Abierto: lo comun del rubro va una
vez en el indice y no en cada fila.

**buscar_catalogo**, nivel producto y condicion.
- Recibe: rubro cerrado; filtros, cada uno con columna cerrada, valor, min, max y niega; orden cerrado; texto libre.
- Libre que el codigo interpreta: el valor de un filtro de texto, aceptado si alguna fila lo contiene; el texto, que va
  a embeddings y palabras.
- Medido: busqueda de productos 144 de 144 dos veces con el modelo, sobre los dos oros, FICHA 122 seccion 7.9.

**compatibles**, nivel relacion. Recibe un id visto y un rubro cerrado. Devuelve compatibles, incompatibles con motivo y
cuantos sin dato.

**consultar_faq**, nivel tienda. Recibe temas cerrados de la FAQ de la tienda, desde el 5-dic, y devuelve la respuesta
literal de cada uno. La variante por temas dio los cuatro casos de FAQ bien en la FICHA 124 ronda 1.

**hacer_cuentas**, nivel pedido. Recibe renglones con id, cantidad y destino libre, el pago y el tope. Antes, C1. Despues,
el codigo escribe el presupuesto y si se pasa del tope.

**evaluar**, nivel condicion, 4-dic. Recibe ids vistos, una columna numerica cerrada, una comparacion cerrada y un valor.
Antes: D2 sobre los ids. Despues: el codigo escribe por cada id si cumple, o que no tiene el dato. Abierto: Luna todavia
puede comparar con palabras en su texto, y no hay gancho que lo vea sin una lista de palabras, decision de Martin.

**responder**. Recibe el texto, las lineas con su veredicto y la lista numerada de lo pedido. La numeracion que D3 tiene
que casar hace perder vueltas.

**Las defensas**, todas por codigo:
- D1: cada filtro y el orden contra el indice del rubro; un filtro sin valor se ignora. Desde el 6-dic el orden por una
  columna que el rubro no trae vuelve con el motivo, y al ordenar los productos sin el dato van al final, no se borran.
- C1, 6-dic: la cuenta no corre con un id que no vio el turno, un renglon sin cantidad o un pago que no suma 100; vuelve a
  Luna con el motivo y, si es un id mal escrito, con el visto que se le parece. Sobre las 84 cuentas grabadas marca cinco,
  todas errores reales: K20 W2, P131 W2, D009 T2 y K07 en F1 y T1, la de cantidad cero que se contaba como uno.
- D2: la respuesta solo lleva ids que trajo una herramienta del turno.
- D3: cada cosa pedida tiene su linea y cada linea su busqueda.
- D5: el texto no trae montos ni modelos que no salieron de una herramienta.
- E1, 5-dic: una linea que ofrece y cuyo pedido nombra modelos de la tienda ofrece alguno de ellos. Las palabras de
  modelo salen de la fuente, sin lista escrita. Sobre 854 respuestas grabadas marca solo la que cambio la IdeaPad 3 por
  la LOQ 15.
- D6, la revision de afirmaciones, FICHA 125: despues de D2 a D5, otra llamada al modelo, que no escribio el texto,
  llama a **verificar_afirmaciones** con campos cerrados, y el codigo juzga cada frase. Hoy una clase, E2, las
  negaciones de existencia: la busqueda cerrada no trae un producto que la respuesta no presente, en el texto o en los ids
  de sus lineas. Lo que no se puede comprobar por codigo, un rubro que la tienda no vende o un dato que la ficha no trae,
  no se juzga. Medido sobre 70 textos grabados, tres veces, en la FICHA 125 seccion 9.
- N1, 5-dic: la cuenta que va debajo lleva, de cada linea con un solo id en la cuenta, la cantidad que la linea dice.
  Si no, vuelve a Luna; en la forzada la cuenta no sale. Medido sobre 259 respuestas grabadas: marca las tres de K07 con
  cantidades cambiadas y nada mas.
- P2, 5-dic: lo que una linea ofrece se ve con su precio. Si ningun renglon del texto nombra uno de sus ids con monto,
  el codigo escribe debajo los que el texto nombra, o los dos primeros, con su precio de la fuente.
- La salida: dos respuestas rechazadas como maximo; la tercera es forzada y sale salvo D2 o D5, que la vacian. En la
  forzada, lo que D6 refuta se retira por codigo, por su cita, y el codigo escribe debajo lo que encontro.

Medido en conjunto: seis de diez turnos bien para el cliente en la ronda 0, FICHA 124.

## 5. LAS UNIONES: DONDE UNA PIEZA DEPENDE DE OTRA

Lo que se rompe entre piezas. Antes de tocar un componente, mirar sus uniones.

- Fuente e indice con condicion: una condicion solo se puede pedir si su columna existe en el rubro. Un valor que la
  fuente no tiene, D1 lo rechaza como no hay; deberia ser no se puede confirmar, FICHA 123.
- Condicion con responder: un filtro que deja cero filas lleva a un veredicto. Hoy no se distingue no hay de la fuente no
  dice: un producto sin dato en la columna no pasa ningun filtro y desaparece sin aviso, `buscador._cumple`.
- Busqueda con D3: si Luna busca dos cosas en una llamada, D3 no puede atar cada linea a su busqueda.
- FAQ con responder: las preguntas viajan como lineas de producto fuera; se pierden temas.
- Cuentas con texto: todo numero o comparacion del texto tiene que salir de una herramienta. Los montos los controla D5;
  las comparaciones van por evaluar y el tope, pero una comparacion escrita con palabras no la ve ningun gancho.
- Memoria con Luna: sin historial, un turno que dice el mismo, el otro o el de antes no se puede resolver.

## 6. LOS NIVELES DEL CONTRATO, FICHA 123, Y DONDE ESTA CADA UNO

| Nivel | Operaciones | Hoy |
|---|---|---|
| producto | buscar por rubro, filtros, orden y nombre | hecho y medido |
| condicion | es, no es, entre; evaluar un producto | es, no es y entre por min y max; evaluar por numero, 4-dic |
| relacion | compatibles; igual a otro producto; equipo; comparar; leer | compatibles; lo demas no existe |
| pedido | cuentas con destino del padron, medios de la FAQ y tope | cuentas con tope y destino libre |
| tienda | faq por temas; contar | faq por temas; contar no existe |
| el plan | lo pedido con sus dependencias | la lista numerada de responder |

## 7. CONDICION, LA PIEZA DE ESTA SESION

Lo que es una condicion: lo que el cliente pide del producto, que tenga, que no tenga, entre tanto y tanto, o lo que
pregunta de uno ya visto.

- Como la pide Luna hoy: un filtro dentro de buscar_catalogo; y desde el 4-dic, evaluar, para preguntar si un producto
  ya visto cumple un numero. Lo que no es numero, como el color o la conexion de uno visto, todavia no tiene evaluar.
- Como la cumple el codigo: `buscador._cumple`, por clase de columna. Sin dato, la fuente no dice, y el producto no pasa
  ni el filtro que pide ni el que excluye.
- Lo abierto, por union: el valor libre en columnas de texto; no hay contra no se puede confirmar; evaluar un producto;
  lo que no es columna de la fuente, que se dice que no se puede confirmar, FICHA 123 seccion 3.
- Lo medido antes, del camino viejo, no se reusa: FICHAS 109, 110 y 117. Lo vigente es el contrato de la 123 y el
  metodo de la 124.

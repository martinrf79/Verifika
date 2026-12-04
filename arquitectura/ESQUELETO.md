# ESQUELETO — EL SISTEMA ENTERO EN UNA PAGINA, PARA PROPONER MIRANDO EL TODO (4-dic-2026)

Se lee entero en cada sesion, antes de proponer. Pedido de Martin, 4-dic: cada sesion arreglaba una pieza sin ver las
demas, y quedaban cosas descolgadas que no eran errores de configuracion sino de union entre partes. Una propuesta dice
que componente toca y que uniones de la seccion 5 cambia.

Donde esta cada archivo lo dice `MAPA.md`; el estado de cada cosa abierta, `PENDIENTE.md`; las funciones de `app/` una
por una, `arquitectura/DIAGRAMA_FLUJO.md`. Esto es la vista de componentes. Lo cuida `tests/test_esqueleto.py`: cada
herramienta de Luna, cada campo de la memoria y cada archivo nombrado aca tienen que existir.

## 1. EL RECORRIDO DE UN MENSAJE

Hay dos caminos. El vivo contesta hoy en WhatsApp. El de Luna con herramientas vive en el banco y es el destino: pasa al
vivo cuando sus piezas encajen, FICHA 124.

El vivo:

1. Canal: el webhook recibe el mensaje, `app/main.py`.
2. Puerta: anti-jailbreak y reset, `app/core/orchestrator.py`.
3. Memoria, carga: el historial y `memoria_agente` de Firestore, `app/core/flujo/turno.py`.
4. Llamada 0: separa el mensaje en lineas y traduce cada una, `app/core/flujo/nuevo/llamada0.py`.
5. Cinco nexos: producto, nombrado, condicion, tema y destino, con embeddings y Jev, `app/core/flujo/nuevo/`.
6. El codigo arma la respuesta con filas reales.
7. Segunda llamada: retoca el texto y manda los comandos pedido, cotizar y cobrar, `app/core/flujo/nuevo/segunda.py`.
8. Comandos: el pedido, el presupuesto y el cobro los cumple el codigo, `app/core/flujo/agente.py`.
9. Verificador: si el texto retocado afirma algo que no esta en la fuente, sale el texto del codigo,
   `app/core/flujo/verificador.py`.
10. Memoria, guardado: historial, pedido, lo dicho, lo visto, `app/core/flujo/turno.py`.

El del banco, `banco_pruebas/flujo/herramientas/agente.py`, funcion `turno_d`:

1. Luna recibe el prompt con el indice de la tienda y el mensaje del cliente. Solo el mensaje: sin historial ni memoria.
2. Hasta tres vueltas de busqueda; en cada una llama herramientas y el codigo valida cada llamada, D1.
3. La cuarta llamada es responder, forzada. El codigo controla la respuesta, D2, D3 y D5.
4. Un rechazo vuelve a Luna con el motivo y gasta una vuelta. Si no llega a una respuesta valida, el turno sale vacio,
   nunca inventado.

## 2. LA FUENTE DE LA TIENDA

`data/clientes/<tienda>/`: el catalogo, `productos.csv`, las fichas, `specs_por_modelo.csv` y `specs_por_categoria.json`,
la FAQ, `faq.json`, la compatibilidad, `compatibilidad.csv` y su vocabulario, los alias, lo que no vende, y el indice de
embeddings. No se toca sin permiso.

De la fuente sale el indice que ve Luna: cada rubro con sus columnas y los valores que existen,
`banco_pruebas/flujo/herramientas/buscador.py`. Las columnas son de cuatro clases: listas, si o no, texto y numeros.
Escrito a mano y no sacado de la fuente todavia: que columnas son numeros y su nombre, `NUMEROS` y `_NUM_DE`.

## 3. LA MEMORIA

- El historial: los ultimos mensajes, con tope `HISTORY_LIMIT` de `app/config.py`.
- `memoria_agente`, sus campos en `MEMORIA` de `app/core/flujo/agente.py`: estado, pedido, mostrado, pago, tope, lead,
  fuente, dicho, nombre_para, vistos.
- Lo que falta: el resumen cuando el historial pasa el tope; la ficha del pedido de la FICHA 111, que ningun dato se
  pierda entre capas.
- La Luna del banco no recibe memoria. Es la union mas grande que falta: toda medicion de Luna es de un turno suelto.

## 4. LUNA CON HERRAMIENTAS, COMPONENTE POR COMPONENTE

Cada componente con lo que recibe de Luna, si es cerrado o libre, y lo medido con su alcance.

**El prompt y el indice**, `SISTEMA_D`. Lleva las reglas y el indice de la tienda. Abierto: lo comun del rubro no esta
en cada fila, y algunas columnas van sin unidad ni significado, FICHA 124 seccion 5 punto 4.

**buscar_catalogo**, nivel producto y condicion.
- Recibe: rubro cerrado; filtros, cada uno con columna cerrada, valor, min, max y niega; orden cerrado; texto libre.
- Libre que el codigo interpreta: el valor de un filtro de texto, aceptado si alguna fila lo contiene; el texto, que va
  a embeddings y palabras.
- Medido: busqueda de productos 144 de 144 dos veces con el modelo, sobre los dos oros, FICHA 122 seccion 7.9.

**compatibles**, nivel relacion. Recibe un id visto y un rubro cerrado. Devuelve compatibles, incompatibles con motivo y
cuantos sin dato.

**consultar_faq**, nivel tienda. Hoy recibe texto libre y devuelve los tres temas mas parecidos: se rompe cuando Luna
junta varias preguntas. En el banco, la variante por temas cerrados dio los cuatro casos de FAQ bien en una corrida,
FICHA 124 ronda 1; falta pasarla a `agente.py`.

**hacer_cuentas**, nivel pedido. Recibe renglones con id, cantidad y destino libre, y el pago. No recibe el tope: Luna
compara el tope en el texto, y ahi falla, FICHA 124 ronda 0.

**responder**. Recibe el texto, las lineas con su veredicto y la lista numerada de lo pedido. La numeracion que D3 tiene
que casar hace perder vueltas.

**Las defensas**, todas por codigo:
- D1: cada filtro contra el indice del rubro.
- D2: la respuesta solo lleva ids que trajo una herramienta del turno.
- D3: cada cosa pedida tiene su linea y cada linea su busqueda.
- D5: el texto no trae montos ni modelos que no salieron de una herramienta.

Medido en conjunto: seis de diez turnos bien para el cliente en la ronda 0, FICHA 124.

## 5. LAS UNIONES: DONDE UNA PIEZA DEPENDE DE OTRA

Lo que se rompe entre piezas. Antes de tocar un componente, mirar sus uniones.

- Fuente e indice con condicion: una condicion solo se puede pedir si su columna existe en el rubro. Un valor que la
  fuente no tiene, D1 lo rechaza como no hay; deberia ser no se puede confirmar, FICHA 123.
- Condicion con responder: un filtro que deja cero filas lleva a un veredicto. Hoy no se distingue no hay de la fuente no
  dice: un producto sin dato en la columna no pasa ningun filtro y desaparece sin aviso, `buscador._cumple`.
- Busqueda con D3: si Luna busca dos cosas en una llamada, D3 no puede atar cada linea a su busqueda.
- FAQ con responder: las preguntas viajan como lineas de producto fuera; se pierden temas.
- Cuentas con texto: todo numero o comparacion del texto tiene que salir de una herramienta; el tope todavia no.
- Memoria con Luna: sin historial, un turno que dice el mismo, el otro o el de antes no se puede resolver.
- Banco con vivo: lo que se arregla en la Luna del banco no cambia lo que contesta el bot hasta el pase.

## 6. LOS NIVELES DEL CONTRATO, FICHA 123, Y DONDE ESTA CADA UNO

| Nivel | Operaciones | Hoy en el banco |
|---|---|---|
| producto | buscar por rubro, filtros, orden y nombre | hecho y medido |
| condicion | es, no es, entre; evaluar un producto | es, no es y entre por min y max; evaluar no existe |
| relacion | compatibles; igual a otro producto; equipo; comparar; leer | compatibles; lo demas no existe |
| pedido | cuentas con destino del padron, medios de la FAQ y tope | cuentas sin tope y destino libre |
| tienda | faq por temas; contar | faq por texto; contar no existe |
| el plan | lo pedido con sus dependencias | la lista numerada de responder |

## 7. CONDICION, LA PIEZA DE ESTA SESION

Lo que es una condicion: lo que el cliente pide del producto, que tenga, que no tenga, entre tanto y tanto, o lo que
pregunta de uno ya visto.

- Como la pide Luna hoy: un filtro dentro de buscar_catalogo. No tiene como preguntar si un producto ya visto cumple.
- Como la cumple el codigo: `buscador._cumple`, por clase de columna. Sin dato, la fuente no dice, y el producto no pasa
  ni el filtro que pide ni el que excluye.
- Lo abierto, por union: el valor libre en columnas de texto; no hay contra no se puede confirmar; evaluar un producto;
  lo que no es columna de la fuente, que se dice que no se puede confirmar, FICHA 123 seccion 3.
- Lo medido antes, del camino viejo, no se reusa: FICHAS 109, 110 y 117. Lo vigente es el contrato de la 123 y el
  metodo de la 124.

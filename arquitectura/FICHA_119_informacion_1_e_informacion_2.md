# FICHA 119 — INFORMACION 1 E INFORMACION 2: CADA NEXO TRAE, LUNA ELIGE RAZONANDO (1-dic-2026)

Se lee antes de proponer. Viene de la FICHA 118 y de la sesion del 30-nov y 1-dic con Martin. Es el diseno acordado en
la teoria; las pruebas empiezan en la sesion siguiente. Los numeros de lo medido estan en los commits 64e0bfe, 79497c5 y
165eb57.

## 1. El lenguaje comun, de Martin

- **Fuente de verdad:** el catalogo y la FAQ de la tienda. Ninguna pieza la ve entera: ve candidatos.
- **Informacion 2:** lo que se trae de la fuente de verdad. Los candidatos de cada busqueda, por embeddings o por
  codigo, con sus datos.
- **Informacion 1:** lo que Luna elige entre esos candidatos, razonando contra lo que pidio el cliente. Es lo unico que
  sigue en el flujo de mensaje y lo que se guarda en la memoria.
- **Dato 1** es el producto; **dato 2**, las condiciones. Los dos salen de la informacion 1.
- **El razonamiento va en cada eleccion**, no en la venta. La venta comunica.
- Elige siempre Luna, lo mas sencillo. Jev queda para tareas chicas si hace falta mas adelante.

## 2. Los nexos: que trae cada uno y que elige Luna

1. **Rubro.** Informacion 2: los rubros mas parecidos por embeddings y alias, siempre mas de uno. Informacion 1: Luna
   elige el rubro o dice que ninguno sirve.
2. **Producto nombrado.** Informacion 2: los modelos del rubro por palabras, forma compacta y embeddings. Informacion 1:
   Luna elige el modelo, dice que no esta o pregunta.
3. **Condicion, el dato 2.** Informacion 2: los productos del rubro con sus columnas, y por embeddings los que mejor
   cumplen en la descripcion; cada uno con hechos que anota el codigo: precio dentro del tope, marca, columna que
   cumple o no. Informacion 1: Luna elige los que cumplen, o dice nada cumple, o no se puede confirmar.
4. **Orden, el mas barato o el mas caro.** Informacion 2: el codigo ordena todo lo que cumple, no solo los candidatos.
   Informacion 1: Luna confirma que el primero cumple todo lo pedido.
5. **Tema de la FAQ.** Informacion 2: los temas mas parecidos con su respuesta literal. Informacion 1: Luna elige el
   tema o dice que ninguno contesta.
6. **Destino.** Informacion 2: las localidades que reconoce el codigo. Informacion 1: Luna asigna cada unidad a un
   destino.
7. **La charla, "el otro", "de esos".** Informacion 2: lo que el cliente ya vio. Informacion 1: Luna elige a cual se
   refiere.
8. **Cuentas.** Solo codigo, sobre la informacion 1: subtotales, envio por destino, total y reparto del pago. No hay
   eleccion.

El codigo no decide: trae y anota. "Ninguno sirve" es una respuesta valida de Luna y dispara otra busqueda mas amplia.

## 3. El flujo de un mensaje

1. **Traduccion, Luna.** Separa en filas y deja por fila las palabras del cliente para el dato 1 y el dato 2, y de que
   fila depende. No elige nada de la tienda ni descarta: si duda del rubro, se busca en toda la tienda.
2. **Busqueda, codigo y embeddings en paralelo.** La informacion 2 de cada fila y cada nexo, amplia y anotada.
3. **Eleccion, Luna con razonamiento.** Una llamada para todas las filas: por nexo, la informacion 1 con la cita del
   cliente que justifica cada eleccion y el veredicto: sirve, no hay, no se puede confirmar o preguntar. Segunda ronda
   solo para las filas que dependen de otra o donde ningun candidato sirve, con busqueda mas amplia; si tampoco hay, se
   repregunta.
4. **Redaccion, codigo.** Con la informacion 1, las frases de datos en lenguaje natural: producto, precio, lo que
   cumple o no, las cuentas.
5. **Venta, Luna.** Ordena, da sentido y agrega los atributos de venta. No cambia ningun dato.
6. **Control, codigo.** El verificador compara el texto final contra la informacion 1: ids, montos y comparaciones sin
   respaldo.
7. **Memoria.** Se guarda la informacion 1.

Quien escribe la respuesta: los datos los escribe el codigo desde la informacion 1; la venta solo los acomoda y vende.
Asi una alucinacion de la venta se caza contra frases fijas.

## 4. Que ya existe y que cambia

- Los nexos existen desde las FICHAS 96 a 99, `app/core/flujo/nuevo/`, y en el banco `banco_pruebas/flujo/herramientas/`:
  `buscador.py`, `otras.py`, `navegante.py`, `navegante74.py`.
- Antes la eleccion la hacian Jev o el codigo sin razonar, y la traduccion descartaba antes de buscar. Lo nuevo: cada
  eleccion la hace Luna con razonamiento, con candidatos amplios y anotados.

## 5. Lo medido en la sesion, que da pie al diseno

- **El navegante, 10 mensajes dificiles:** Luna con la informacion 2 perfecta vende bien, 35 y 36 de 36 lineas, sin
  ids ni montos inventados. El techo esta.
- **El sistema en lugar del navegante, los mismos 10:** lo que sirve llega en 20 de 20 filas; con Luna vendiendo, 36
  de 36.
- **Los 54 primeros mensajes con oro, dos corridas por prueba:** traduccion de hoy, 139 y 140 de 144 lineas bien para
  el cliente, 7,8 s de mediana; sin razonamiento en la traduccion, 137 y 138, 5,7 a 5,9 s.
- **Donde fallo, en las uniones:** la traduccion descarto rubros sin ver la tienda, el mesh, la micro SD, el FC 25; el
  nexo no excluyo marcas, K17 "que no sea Genius ni Logitech", en las cuatro corridas; Luna comparo mal un precio contra
  el tope, D028, resuelto anotando el tope en cada opcion.
- **Fallas de ingenieria propias:** el validador daba falsas alarmas y pedia segundas pasadas, corregido en 64e0bfe; el
  corrector junta mal lineas agrupadas, D024, y no reconoce montos de la FAQ escritos sin signo, D013. Se arreglan
  antes de creer el proximo numero.
- **La clave gratis de embeddings** se agota en corridas largas; con la orden de Martin se uso la paga solo para
  embeddings, tres 429 seguidos.

## 6. Como se mide cada nexo

Cada nexo por separado y en dos partes:
1. **Informacion 2:** si el candidato correcto llega. Sin modelo, contra el oro.
2. **Informacion 1:** si Luna elige bien con la informacion 2 perfecta, el navegante.
Despues la cadena entera, dos corridas, con las fallas clasificadas por nexo y por parte.

## 7. Lo que queda para despues

- **La latencia:** tres llamadas en serie, unos 11 a 13 s. Martin, 1-dic: se acepta si el bot responde bien; un mensaje
  de espera y los tres puntitos de WhatsApp vienen al final, cuando lo complejo este resuelto.
- **Los turnos siguientes de las charlas,** con la memoria.
- **Lo de no repetir errores de ingenieria,** una vez que el diseno este probado.

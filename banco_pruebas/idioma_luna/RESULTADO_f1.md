# El idioma de Luna, corrida f1, 15-dic-2026

FICHA 135, sección 7. Diez preguntas complejas por la puerta de WhatsApp, cinco formas de pasarle la misma información
a Luna, una corrida por forma. Gasto: 12,7 centavos de dólar. Revisado a mano, pregunta por pregunta, con `ver.py f1`.
La redacción no llamó a Luna: el cliente leyó los bloques del código.

## Las formas

- **base:** la entrada de hoy, `ficha.entrada`.
- **ejemplos:** la de hoy, más seis lecturas de ejemplo en el sistema. Los escribió Claude, sobre otros productos, apuntando a
  las clases del inventario: por eso pueden estar sesgados a favor.
- **tabla:** la tienda, la charla, el pedido y lo mostrado en tablas.
- **json:** todo en un JSON.
- **orden:** el mensaje nuevo primero, después el pedido, lo mostrado y la charla, la tienda al final y el mensaje repetido.

## Bien por pregunta

| Pregunta | base | ejemplos | tabla | json | orden |
|---|---|---|---|---|---|
| K20, seis artículos a tres destinos | a medias | mal | a medias | mal | mejor |
| K06, dos y dos a dos destinos | mal | mal | bien | mal | bien |
| K07, seis artículos y pagos | bien | bien | bien | bien | bien |
| K04, liviano y barato, cuánto es | bien | mal | mal | mal | bien |
| C31, si pasa de 300 mil sacá el MX | bien | bien | mal | bien | mal |
| K11, para la oficina | mal | bien | mal | bien | mal |
| K12, celulares | mal | bien | a medias | bien | mal |
| J08, una silla para la espalda | bien | bien | bien | mal | mal |
| Z01 t4, si pago todo por transferencia | bien | bien | bien | bien | bien |
| C55 t2, me gusta el G305 | mal | bien | mal | mal | mal |
| **Total** | **5** | **7** | **4,5** | **5** | **5** |

K20 es contradictorio: nombra un teclado que no pidió y "los otros dos" son tres. Lo correcto era preguntar, y ninguna
forma preguntó.

## Lo que se ve

- **ejemplos** arregla el tipo de lo que pide el cliente: opina, pregunta, algo que la tienda no vende, un uso que no está en
  la lista. Pero empeora el conteo y el reparto de los mensajes largos: K20, K06 y K04.
- **orden** arregla el conteo y el reparto, K20, K06 y K04, y pierde la condición de C31 y el tipo en K11, K12 y J08.
- **tabla** y **json** no ganan nada claro.
- Las dos mejoras atacan errores distintos. La próxima prueba natural es orden y ejemplos juntos.

## Límites

Una sola corrida por forma, diez preguntas. Ninguna fila entra al registro de la FICHA 133 hasta que lo que gane se
repita dos veces más y se pruebe sobre turnos que hoy andan bien.

# Corridas f2a, f2b y f2c: orden y ejemplos juntos, 15-dic-2026

Tres corridas sobre las diez, y en la primera cinco turnos que andaban bien el 14-dic. Gasto: 9 centavos.

| Pregunta | f2a | f2b | f2c |
|---|---|---|---|
| K20 | a medias | bien | mal, pierde una memoria |
| K06 | bien | bien | mal, sin destinos |
| K07 | bien | bien | bien |
| K04 | mal, listar | bien | bien |
| C31 | bien | bien | bien |
| K11 | bien | bien | bien |
| K12 | bien | bien | bien |
| J08 | mal, compra | mal, compra | bien |
| Z01 t4 | bien | bien | bien |
| C55 t2 | mal, nada | bien | mal, nada |
| **Total** | **6,5** | **9** | **7** |

Los cinco que andaban, C50 t3, C53 t2, K10 t7, K16 t3 y Z02 t1, siguieron bien en f2a.

## Lo que queda firme

- **Estables en las tres:** K07, C31, K11, K12 y Z01. K11 y K12 estaban mal con la entrada de hoy: los arreglan los
  ejemplos del uso que no está en la lista y de lo que la tienda no vende.
- **Varían de corrida a corrida, con cualquier forma:** el reparto de los mensajes largos, K20 y K06; comprar contra listar,
  K04 y J08; y opinar sin pedir nada, C55. La misma forma da bien y mal: no lo decide la forma de la entrada sino la
  inestabilidad de Luna. Por eso la diferencia de f1 entre formas en esas preguntas es, en parte, ruido.
- Lo que varía es justo lo que la FICHA 135 sección 8 pide como herramientas: contar y repartir con el código verificando
  la suma, y el tipo compra, pregunta u opina como campo aparte.

# Herramienta 1: ejemplos a medida, corridas m1, m2 y c1, 15-dic-2026

Por mensaje, el código elige por embeddings las tres lecturas correctas más parecidas de un banco y se las da a Luna
como ejemplos. El banco son las lecturas escritas a mano de `diagnostico_13dic/lecturas_perfectas.py`, sin las
charlas que se prueban ni K21, que repite el mensaje de K20. En m2 y c1 el banco suma seis clases escritas como
lecturas, `_CLASES`: las que vara_58 no trae, como el uso que no está en la lista o lo que la tienda no vende.

| Pregunta | m1a | m1b | m1c | c1a | c1b | c1c |
|---|---|---|---|---|---|---|
| K20 | mal | mal | bien | bien | bien | a medias |
| K06 | bien | bien | bien | bien | bien | bien |
| K07 | bien | bien | bien | bien | bien | bien |
| K04 | bien | bien | bien | bien | bien | bien |
| C31 | mal | mal | bien | mal | mal | mal |
| K11 | mal | bien | mal | bien | bien | bien |
| K12 | a medias | bien | a medias | bien | bien | bien |
| J08 | bien | bien | bien | bien | bien | bien |
| Z01 t4 | bien | bien | mal | bien | bien | bien |
| C55 t2 | mal | mal | mal | mal | mal | mal |

m2, solo K11, K12 y Z01 con las clases en el banco, tres corridas: bien las nueve. Los cinco que andaban siguieron
bien en m1a y c1a.

**Lo firme:** K04, K06, K07 y J08, que variaban con todas las formas de f1 y f2, salen bien en las seis corridas. Cuando el
banco trae un ejemplo de la clase, Luna lee igual cada vez: K11, K12 y Z01 nueve de nueve con las clases.

# Herramienta 2: nada del mensaje queda sin leer, corridas c1

El código junta los números del mensaje y los lugares de la tabla de envíos, `app/core/envio.py`, y controla que cada uno
esté usado en la lectura; también la lectura vacía y las unidades sin destino cuando el mensaje dice destinos. Si falta
algo, la lectura vuelve una vez a Luna con el motivo.

- **Detecta:** contra todas las lecturas grabadas de f1, f2 y m1, marca todas las malas de K20, K06, K04, C31 y C55, y
  ninguna buena.
- **Devolverle el motivo a Luna no arregla:** C31 volvió dos veces con «300 mil» sin usar y C55 tres veces vacía, y la
  segunda lectura salió igual. En c1c la condición vino sin línea y el código no la aplicó.
- Lo que sirve es el aviso: cuando marca, el bot tiene que preguntarle al cliente, no seguir con la lectura.

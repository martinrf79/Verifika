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

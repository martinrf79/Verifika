# BITÁCORA DEL LOOP DE MEJORA — desde el 11-dic-2026

Pedido de Martín el 11-dic: un loop que prueba cambios generales sobre el arnés del banco, `banco_pruebas/formulario/`,
con pruebas reales, para que el bot venda y no alucine, y que lo arreglado sirva para preguntas parecidas. No toca
`app/` ni producción.

## Cómo se trabaja

- **Dos grupos.** Arreglar: 20 de los 30 reales, sus tres corridas de Luna RA1 a RA3, las charlas M1 a M3 y las 58
  clases de V1. Guardado: los otros 10 reales y 17 mensajes reescritos con otras palabras, `guardado.json`, claves X01
  a X17. Lo guardado no se mira para diseñar un cambio.
- **Gratis primero.** `rejugar.py --foto <etiqueta>` pasa todo lo grabado por el código de hoy en unos segundos.
  `--comparar` muestra solo los turnos que un cambio movió; se revisan a mano con los cuatro casilleros.
- **Un cambio general por vuelta.** Si un turno que salía bien sale mal, el cambio se deshace.
- **Real después.** Solo cuando un cambio toca la lectura del modelo hace falta volver a llamar a Luna.

## Topes de Martín, 11-dic

Luna hasta 1 dólar, Gemini hasta 1 dólar y solo si hace falta. Lo gastado, al precio del repo, 0,10 y 0,50 dólares por
millón de tokens de Luna:

| Corrida | Qué | Tope pedido | Gastado estimado | Acumulado Luna |
| --- | --- | --- | --- | --- |
| 48880586428 | Punto de partida del guardado: X01 a X17, 22 turnos, lectura y armado | 0,35 | 0,158 | 0,158 |

## Las vueltas

### Punto de partida, guardado, 11-dic

Luna leyó los 17 reescritos, corrida 48880586428; el armado de hoy, sin redacción de Luna y sin la condición libre
con el modelo. Revisado a mano: 8 de 17 bien, X02, X03, X07, X09, X10, X11, X15, X16. Mal o a medias: X01 garantía
genérica y "Todas vienen con extra sensor óptico"; X04 no dice que dos tablets solas ya pasan el tope; X05 ofrece las
Ti Super como si fueran la 4070 Super y no contesta la diferencia; X06 y X13 "lo demás no figura en la ficha", aunque
el origen es columna; X08 "Cumple lo que pediste: etiqueta" y la reserva no se confirma; X12 lee "los tres más baratos
y el más caro" como tres unidades del más caro; X14 ignora "silencioso" y escribe "Todas vienen con nota"; X17 el
total del turno 4 separa lo "sin anotar" aunque el cliente lo pidió.

Clases que más se repiten, en los dos grupos: texto de máquina y párrafos genéricos de la FAQ, que nacen en la
redacción del código; preferencias blandas ignoradas, que nacen en la condición libre apagada en el arnés; y modelos
parecidos ofrecidos como el mismo.

### Vuelta 1: Luna redacta sobre los bloques, FICHA 132

Cambio general: `redaccion.py`. Luna recibe el mensaje literal, la charla, el pedido y un bloque por marca, y escribe
el texto que une los bloques; el código controla que estén todos una vez y que fuera de las marcas no haya números,
pesos ni marcas de la tienda; dos reintentos con el motivo y si no, sale el armado. Apagado por defecto:
`FORMULARIO_REDACCION=luna`. En el issue 31, la palabra `redaccion` en casos lo prende, y `rejugar-FOTO-FUENTE`
redacta sobre los bloques grabados sin volver a leer, que es lo barato.


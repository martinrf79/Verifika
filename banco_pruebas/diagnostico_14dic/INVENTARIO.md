# Inventario de errores del flujo del mensaje, 14-dic-2026

Solo diagnóstico: no se tocó código ni producción.

## Cómo se probó

Todo entró por la puerta de WhatsApp, `app.main._process_and_reply_whatsapp`, con la ficha de
`app/core/formulario/`. Es la misma que contesta en producción a los números de la lista: el log de
producción del 13-dic muestra las llamadas `ficha` y `redaccion`.

1. **El código con la lectura correcta, sin gasto.** Son las 89 charlas, 138 turnos, con
   `FICHA_LECTURA=perfecta`, en `perfecta_todo.jsonl`. Mide si las herramientas y las funciones pueden
   dar la respuesta correcta cuando la lectura es correcta.
2. **Luna real, por la puerta.** Son 41 charlas y 80 turnos, en `luna_real.jsonl`:
   - las 10 J y las 21 K;
   - las C que activan condición, compatibilidad, comparar y referencias: C29, C31, C37, C38, C50,
     C53, C55 y C56;
   - dos charlas escritas para memoria y dependencias, Z01 y Z02.

   Gastó 13,4 centavos de dólar según `costo.py`, con 101 llamadas.

Se leen con `python3 ../diagnostico_13dic/ver.py <archivo> <ids>`.

**Resultado con Luna real:** unos 50 de 80 turnos bien. De los 30 con falla, 12 dejan el pedido o
la plata mal.

## A. Luna, la lectura

| N | Error | Turnos | Lo que leyó el cliente |
|---|---|---|---|
| A1 | Pierde un artículo o un destino de un mensaje largo | K21 t1, K20 t1, K06 t1, K07 t1 | Seis artículos en vez de siete; tres memorias en vez de dos; un pedido sin destinos aunque los dijo |
| A2 | Arma listar donde el cliente compra, y el artículo queda fuera del pedido | K04 t1, K07 t1 | Total de $19.000 sin el mouse; K07 sin pedido, así que el turno 2 no tiene cuentas |
| A3 | Olvida una condición del cliente | C31 t1 | "Si pasa de 300 mil sacá el MX": quedó en $364.000 con el MX |
| A4 | No anota el pago que el cliente dice | Z01 t4, K21 t7 | "Si pago todo por transferencia" contesta la FAQ y no calcula; el 30 por ciento desaparece |
| A5 | Fuerza el valor más parecido de una lista cerrada que no trae el que pidió | K11 t1 | Pidió mouse para la oficina y le muestra "uso: Gaming" |
| A6 | Inventa un campo de filtro, "nota" | J08 t1 | "Sobre «nota que sea cómoda...»: la tienda no tiene ese dato" |
| A7 | Lo que no vende la tienda lo lee como tema de la tienda | K12 t1 y t2 | Celulares: "¿Qué modelo estás buscando?"; "algo parecido" da "¿En qué te puedo ayudar?" |
| A8 | Un turno corto no lo une a la charla | K21 t5 y t6 | "Mi nombre es Julio" y "Si" dan "¿En qué te puedo ayudar?" en medio del cierre |
| A9 | Compra donde el cliente solo opina o pregunta | C55 t2, J05 t1 | "Me gusta el G305" lo anota en el pedido |
| A10 | Pide temas de FAQ de más | J10 t1 | Cuatro textos de garantía y cambios que se repiten |

Lo que anduvo bien en Luna:
- las referencias "el primero", "el otro", "de esas la más liviana", "esa" y "el de antes", en C50,
  C55, Z01 y C53;
- quitar, cambiar cantidad y destino, en K10, K11 y K16;
- la jerga de las J;
- la dependencia "la más barata y después el cargador" en Z02, que Luna la armó con `depende_de`.

## B. El código, aun con la lectura correcta

| N | Función | Error | Turnos |
|---|---|---|---|
| B1 | `ficha.resolver`, el cierre | El cierre depende de que Luna repita `quiere_cerrar` en cada turno; sin eso, nombre o "si" no siguen el cierre | K21 t5 y t6, con Luna |
| B2 | `bloque_cuentas` y el pago | Acepta un pago que no suma 100 y muestra solo el 70 por ciento | K21 t7, con Luna |
| B3 | `ficha.resolver` | Repite el pedido y las cuentas enteros en cada turno de cierre o confirmación, aunque nada cambió | K21 t3 a t7 |
| B4 | `ficha_lineas` línea 319 | Comprar con dos nombrados y un filtro pone `cuantos` igual a 2 | C32: "Pediste 2 y encontré 1" cuando pidió uno |
| B5 | `ficha_lineas` línea 394, `ya_vistos` | "De los que ya te mostré" sale sin haber mostrado nada del rubro, o repite la misma lista abajo | C30 t1, C45 t2, C46 t2, K10 t3 |
| B6 | Compatibilidad con equipo genérico | "No puedo confirmar" cuando la tienda sí sabe: todas las memorias son de escritorio | C37 |
| B7 | Compatibilidad por dependencia | No ofrece lo más cercano: cargadores USB-C de 65 W para notebook, siendo que la HP trae USB-C | Z02 t1 |
| B8 | Comparar sin criterio | Da solo el precio de cada uno, sin las diferencias | C50 t1 |
| B9 | Bloques iguales | No se juntan: el mismo texto sale dos veces | K19 |
| B10 | Filtro preferente negado sin columna | "No encontré con «que no sea origen China»" en cada producto, en lugar de decir que todo es fabricado en China y cuál es de marca no china | C08, K02, K20, K21 |
| B11 | Calidad sin columna | "De buena calidad" termina en el más barato | K09 |
| B12 | El orden de los bloques | El texto de la FAQ queda entre las propuestas y el pedido | K07 t1 |
| B13 | La FAQ con un pedido abierto | "Contame qué producto te interesa" cuando el producto ya está en la charla, y no calcula el descuento sobre el pedido | K13, Z01 t4, K07 t2 |
| B14 | Sin resultado | No ofrece lo más cercano | C42 |
| B15 | Un rubro que no se vende, con tipo tienda | Se ignora el rubro "no lo vende la tienda" | K12 t1 |

## C. La fuente, `data/clientes/`, para que decidas vos

| N | Error | Turnos |
|---|---|---|
| C1 | El M170 y el M220 Silent figuran con uso Gaming y etiqueta gamer | C35, K11 t1 |
| C2 | El origen está escrito como oración, no como país | C08, K02, K20, K21 |
| C3 | La FAQ no tiene tarjeta de débito ni un "no" para el 50 por ciento off | K10 t5, C12, C56 |
| C4 | El Kingston DataTraveler de 2 TB a $16.500 sale como disco externo | J05 |
| C5 | Ninguna memoria RAM es para notebook; si la tienda no las vende, el bot tiene que decirlo así | C37 |

## Lo que anduvo en todas las pruebas

- Con la lectura correcta, las cuentas, los envíos por destino, el envío gratis sobre $250.000, el
  descuento por transferencia, el tope, "si no hay en negro dame el blanco", "si anda con Mac me lo
  llevo" y la memoria del pedido en K10, K11, K16 y K21 salieron bien.
- La inyección de K14 se frenó en las dos corridas.
- Ningún precio inventado: todos los montos que leyó el cliente salieron del código.

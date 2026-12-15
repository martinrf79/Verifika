# FICHA 135 — LUNA Y EL CÓDIGO JUNTOS: REGLAS SOBRE LOS DATOS, EL IDIOMA DE LUNA Y LAS HERRAMIENTAS QUE FALTAN (15-dic-2026)

Martín, 15-dic. Sale del inventario del 14-dic, `banco_pruebas/diagnostico_14dic/INVENTARIO.md`.

Es un plan. No toca código.

## 1. De dónde sale

Hubo dos corridas por la puerta de WhatsApp, con la ficha de producción:
- **La lectura correcta:** las 89 charlas, 138 turnos. Fallan unos 20 turnos por el código. Es una estimación, sin contar turno por turno.
- **Luna real:** 80 turnos. Unos 50 salieron bien, y 12 dejan el pedido o la plata mal.

Martín, 15-dic: los errores deterministas estuvieron y siguen estando, y todavía no se ideó forma de solucionarlos.

## 2. El techo, en dos números separados

1. **El código con la lectura correcta**, sobre las 58, las J y las K. Es gratis y corre en cada commit. Ese número solo puede bajar.
2. **Luna real**, tres corridas sobre lo mismo, y siempre por la puerta de WhatsApp.

Se lleva primero a cero el número del código: no depende de Luna. Martín: estamos lejos de ese techo.

## 3. Los errores deterministas: reglas sobre el estado, no sobre el caso

Siguen apareciendo porque cada arreglo se hizo por caso, y ninguna regla mira el estado que deja el turno.

Estas reglas valen con cualquier lectura:
- El pago suma 100.
- Un artículo no aparece en el pedido sin que el cliente lo haya pedido.
- La cantidad sale de lo que dijo el cliente.
- El pedido se muestra solo si cambió.
- El mismo bloque no sale dos veces.
- No se dice "no puedo confirmar" cuando la fuente tiene el dato.

Cómo se usan:
- Cada regla es un test.
- Se corren sobre las 138 lecturas correctas y sobre lecturas generadas en cantidad.
- Son una compuerta del banco: nunca corren dentro del turno ni corrigen nada. Es la FICHA 134, sección 3.

## 4. El cierre y el pago, como estado del código

Hoy el cierre vive solo si Luna repite "quiere cerrar" en cada turno. Por eso, en K21, "mi nombre es Julio" contestó "¿En qué te puedo ayudar?".

Luna solo avisa lo que pasó: dio el nombre, dijo el medio, confirmó. El código sigue el cierre solo.

## 5. A Luna se le devuelve la lectura con el motivo, no se la corrige con código

Es la forma de herramientas del esqueleto, sección 4. Una lectura que no cierra vuelve una vez a Luna con el motivo, en lugar de preguntarle al cliente:
- el descuadre entre los artículos que dijo el cliente y los anotados;
- un pago que no suma 100;
- un filtro con un campo que no existe;
- un destino que el cliente dijo y que no quedó en ninguna línea.

Ataca los errores de Luna más caros del inventario: K04, K06, K07, K20, K21 y C31. Lo único que se ajusta es la respuesta de Luna.

## 6. Los embeddings: solo arman la lista cerrada que recibe Luna

Le dan a Luna los rubros y valores de la fuente más parecidos a lo que dijo el cliente, siempre con la opción ninguno. Así "oficina" no termina en "uso Gaming", como en K11.

No deciden nada solos: ya se probó y no sirvió, en las fichas 94 y 103.

## 7. El idioma en que entiende Luna

Martín, 15-dic: hay que ver en qué lenguaje entiende Luna y pasarle la información en ese lenguaje.

La FICHA 124 miró un solo sentido: cómo pide Luna, para cerrar los campos donde pide. Falta el otro: **cómo tiene que llegarle a Luna lo que le pasa el código**.

Hoy Luna recibe, entre otras cosas:
- el pedido anotado, con renglones R1, R2;
- lo mostrado, con M1, M2;
- la charla;
- el índice de la tienda con sus columnas.

Ese formato lo escribimos nosotros. Nadie midió si es el que Luna entiende mejor.

Qué se prueba, una variable por prueba y tres corridas cada una:
- Prosa contra lista contra tabla contra JSON, para el pedido y lo mostrado.
- Los nombres de las columnas, `ram_gb` o "memoria RAM en GB": los del código o las palabras del cliente.
- Los números de referencia, R y M, contra el nombre del producto.
- El largo y el orden de la entrada: qué va primero, y cuánto de la tienda entra.
- Ejemplos de lecturas correctas dentro del prompt, con y sin ellos.

Cómo se mide: las mismas charlas del techo, por la puerta de WhatsApp. Se cuentan los errores de Luna del inventario, A1 a A10, en cada forma.

Lo que gana entra al registro de la FICHA 133, sección 4.1. Lo que no, a la 4.2.

## 8. Las herramientas de interpretación que faltan

Martín, 15-dic: aún faltan herramientas de interpretación para que esa capa funcione.

Del inventario salen estas, cada una con valores cerrados:

| Herramienta que falta | El error que cubre | Turnos |
|---|---|---|
| Contar los artículos del mensaje y repartirlos por destino, con el código verificando la suma | Artículo o destino perdido | K20, K21, K06 |
| Decir si el cliente compra, pregunta u opina, como campo aparte de la línea | Listar donde compra, comprar donde opina | K04, K07, C55, J05 |
| Una condición sobre el pedido, como "si pasa de tanto sacá tal" | Condición olvidada | C31 |
| El pago dicho, también como pregunta: "si pago todo por transferencia" | Pago no anotado | Z01, K21 |
| Lo que la tienda no vende, con lo más parecido que sí vende | Celulares contestado como tema de la tienda | K12 |
| Avisos del cierre: nombre, medio y confirmación | Cierre perdido | K21 |
| Un criterio sin columna, como calidad u origen como oración: se dice que no se puede ordenar por eso y se pregunta | Calidad termina en lo más barato | K09, K02 |

## 9. Lo que no se promete

- Lo que la tienda no vende no tiene solución medida: fichas 94, 103 y 110.
- Lo que no es columna de la fuente, como "buena calidad" o "lo menos chino", se dice que no se puede confirmar. No se resuelve.
- La fuente tiene errores que decide Martín: el M170 figura como gamer, el origen está escrito como oración, la FAQ no dice nada de la tarjeta de débito.

## 10. El orden

1. Las reglas de la sección 3 como tests sobre las 138 lecturas correctas, sin tocar el bot. Dan el primer número del techo.
2. Arreglar el código hasta que esas reglas pasen, una clase por commit.
3. El idioma de Luna, sección 7.
4. Las herramientas de la sección 8, cada una con su devolución a Luna, sección 5.
5. El cierre como estado, sección 4.
6. Medir a Luna real tres veces. Antes de cada corrida, se le dice a Martín cuánto cuesta.

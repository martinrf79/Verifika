# La interpretacion por turno, criterio escrito antes de leer (29-nov-2026)

Paso 2 del curso de accion. Cada turno de las 26 charlas del banco, 75 turnos, `agente_replay._charlas()`. La entrada:
el mensaje, los mensajes y respuestas anteriores de la misma charla, tal como estan grabados, y la ficha del pedido que
devolvio este mismo paso en el turno anterior. La salida es la ficha actualizada y lo que pide este turno, atados por
esquema a la lista cerrada de `jerga/encargo.json`, con citas literales que el codigo verifica en el mensaje. Se juzga
solo la interpretacion, no la respuesta: no hay vara escrita, se lee cada salida.

BIEN si cumple todo:
1. Este turno dice que hace el cliente: pide algo nuevo, pregunta por algo, cambia o saca algo del pedido, confirma,
   pregunta a la tienda, o charla.
2. Lo que nombra por referencia esta resuelto contra la charla: "el otro" es el G203 si antes vio el G305 y el G203;
   "de esos" son los que se le mostraron; "y teclados?" sigue con lo que valia antes, como "no chinos".
3. El rubro, el modelo nombrado, la cantidad, las condiciones y el orden son los que dijo, en este turno o antes y sigue
   valiendo. Lo que descarta, "ya no importa la marca", sale.
4. Lo que vale para todo el pedido queda en el pedido: destino, pago, reparto del pago, presupuesto.
5. La ficha no pierde lo anterior que sigue valiendo ni inventa nada que el cliente no dijo.
6. Si no se puede saber a que se refiere, lo marca como duda en vez de elegir.

ERROR, por clase:
- REF, referencia mal resuelta o sin resolver cuando la charla la resuelve.
- PIERDE, la ficha pierde algo que seguia valiendo.
- INVENTA, algo que el cliente no dijo.
- ACCION, confunde lo que hace el turno: una pregunta tomada como pedido, un cambio tomado como pedido nuevo.
- DATO, rubro, cantidad, condicion u orden mal.

Grave: todos. DUDA cuando de verdad no se puede saber cuenta como bien. DUDOSO lo que el criterio no decide.

## El juicio, 29-nov, los 75 turnos leidos a mano

| Motor | Bien | Error | Dudoso | Mediana | p90 | Costo de los 75 |
|---|---|---|---|---|---|---|
| Luna, pensando bajo | 69 | 4 | 2 | 3,00 s | 4,59 s | 4,7 centavos |
| GPT 6.1 Terra, pensando bajo | 67 | 8 | 0 | 3,33 s | 4,88 s | 42,8 centavos |
| DeepSeek V4 Pro | sin saldo a los 13 turnos, 12,3 s de mediana: queda afuera | | | | | |

Ninguna cita falsa en los dos.

- Luna: K17 t1 y t2, "y teclados?" despues de "un mouse que no sea Genius ni Logitech", no lleva la condicion al
  teclado, PIERDE; K13 t2, "si te llevo dos me haces precio?" a promociones y no a mayoristas, DATO; C48, "me llevo un
  G305" con cantidad 0, DATO. Dudosos: K21 t0 reparte los destinos de un mensaje que no cierra sin marcar la duda; C55
  t1, "me gusta el G305", lo toma como charla.
- Terra: los mismos K17 y K13; las memorias de K20 y K21 a "fuera" en vez de memoria ram, DATO en K20 t0 y t1 y K21 t0;
  K12 t1, "y algo parecido?" como duda cuando la tienda acababa de ofrecer tablets, REF; K21 t3, "Sip" como duda cuando
  la tienda acababa de pedir confirmacion, REF.
- Contra el paso 1: de los 9 turnos que el bot falla por interpretar el mensaje solo, Luna con la charla resuelve 7,
  "el otro" al G203, "de esos el mas barato", "pasame otras opciones" sin la marca, "mejor 2 y mandalos a Rosario", "y
  algo parecido" a tablet, "y el mas barato". Siguen mal los dos de K17. C43 no era de interpretacion: "y ese es
  inalambrico?" es el K120, bien resuelto; el bot fallo porque no encontro el dato de la conexion.
- La memoria: K20 "el teclado era una memoria" y K21, siete turnos con cambios, nombre, reparto y "color indistinto",
  quedan bien en la ficha de Luna.

## Sonnet 5.5, 29-nov, los 75 turnos leidos a mano, orden de Martin

| Motor | Bien | Error | Dudoso | Mediana | p90 | Costo de los 75 |
|---|---|---|---|---|---|---|
| Sonnet 5.5, pensando bajo, con cache | 69 | 3 | 3 | 2,39 s | 3,61 s | 49,5 centavos |

Ninguna cita falsa.

- Errores: K17 t1, "y teclados?" sin la condicion, que si lleva en t2; K12 t1, "y algo parecido?" como duda cuando la
  tienda acababa de ofrecer tablets, igual que Terra; K21 t2 conserva "las menos partes chinas" cuando el cliente dice
  "como son chinos seria todo igual salvo el precio", que Luna si saca.
- Dudosos: K13 t2 anota dos notebooks como pedido cuando el cliente pregunta "si te llevo dos"; K20 t1 marca duda sobre
  cuantas memorias quedan; C55 t1 toma "me gusta el G305" como confirmacion.
- Mejor que Luna: marca la duda en los mensajes que no cierran, K20 y K21 t0, y en K10 t5 avisa que el HyperX Cloud II
  que nombra el cliente no es el Cloud Stinger 2 que se le mostro. Pone mayoristas en K13.
- Lectura: el modelo de primera linea no mueve el numero. Los errores que quedan son de clases que comparten los cuatro
  motores y que en parte son ambiguas para cualquiera: si una condicion dicha para un producto vale para el siguiente, si
  "algo parecido" acepta lo que ofrecio la tienda, si "si te llevo dos" es pedido o pregunta.

# El conjunto congelado de separar, criterio escrito antes de leer (29-nov-2026)

80 mensajes en `congelado.json`, escritos por otra herramienta con un pedido de Martin, sin mirar el prompt s3. No se
usan para ajustar ningun prompt. Se corre Luna con razonamiento bajo y el s3 con `separar.control`, tres corridas.
No hay vara escrita: cada salida se lee a mano y se juzga con este criterio. Martin revisa una muestra.

Una salida esta BIEN si cumple todo esto:

1. Cada producto pedido queda en su propio fragmento, con lo que el cliente dice solo de el: marca, modelo, color,
   tope de precio de ese producto, uso de ese producto.
2. Lo que vale para todo el pedido, envio, pago, cuotas, presupuesto total, urgencia, queda en su propio fragmento,
   no pegado a un producto. Si el cliente lo dice junto con sus productos como unidad, "todo junto a rosario un
   gabinete y una fuente", se acepta junto, como dice el s3.
3. Una alternativa con "o" queda en un fragmento: "i5 o i7", "samsung o lg", "el g502 o si no el g203".
4. Una pregunta de compatibilidad queda entera con el equipo del cliente: "la rtx 4060 entra en mi mother b450".
5. El pedido suelto de precio, stock, fotos o info que vale para varios productos va aparte, o con el primero si el
   mensaje tiene un solo producto. Con un solo producto, todo junto esta bien.
6. Saludo, queja o charla en su fragmento, o pegado al pedido si no lo cambia. Una queja que pide algo, "el mouse dejo
   de andar y necesito otro igual", se acepta junta.
7. Una descripcion sin nombre de producto, "algo para que no me duelan las munecas", queda entera.

ERROR, por clase:
- J, juntar: dos productos distintos en un fragmento, salvo la alternativa con "o".
- P, partir: un producto separado de lo que el cliente dice de el, una alternativa partida, o una compatibilidad
  partida.
- G, global pegado: lo que vale para todo quedo pegado a un solo producto cuando hay mas de uno.
- C, cayo: el control fallo dos veces y salio el mensaje entero; es error solo si el mensaje tenia mas de una cosa.

DUDOSO: lo que el criterio no decide; se anota y lo decide Martin, no se cuenta como bien.

## El juicio, 29-nov, leidas las 240 salidas

Luna, razonamiento bajo, s3 con control, tres corridas: 238 de 240 bien, 1 error y 1 dudoso. El control paso las 240
al primer pedido, ninguna cayo. Mediana 1,67 s, p90 2,53 s, maximo 5,26 s, 2,36 centavos las 240.

- Error P, Z080 corrida 1: "estoy re perdido con las placas de video | q me recomiendan para 1080p", el uso quedo
  separado de su producto. Las otras dos corridas lo dejan junto.
- Dudoso, Z002 corrida 3: "para la compu de la oficina" aparte de los auris; si vale para los dos productos esta bien,
  si es de los auris es P. Lo decide Martin.
- Aceptado por el punto 2, se anota: Z046 corridas 2 y 3 y Z048 corrida 3 dejan el destino junto con dos productos,
  "y envio a caba un par de auris y una webcam". Si eso no se quiere, son 3 J.
- Sin error pero visto: fragmentos sin contenido como "tenes", "y tmb", "quiero"; y la duda separada de su
  alternativa, "teclado redragon o keychron | no se cual agarro x plata". La alternativa queda junta.

Lo que este conjunto no prueba: los mensajes salieron mas limpios de lo pedido, pocos errores de tipeo y ninguno largo
de verdad; las reales siguen siendo la prueba dura.

## Los 40 largos, criterio agregado antes de leer (29-nov)

`largos40.json`, 40 mensajes de 46 a 110 palabras, escritos por Claude a pedido de Martin, que conoce el s3: no son
congelado limpio. Valen los puntos de arriba, y ademas:

8. Cantidades, colores y variantes de un producto quedan con el: "3 mouse m170 2 negros y uno gris".
9. Una correccion o una referencia queda con su producto: "el de 27 no el de 24 el otro".
10. Una pregunta sobre un producto ya nombrado, "cual es la diferencia", "si entra en mi gabinete", "si le puedo
    agregar ram", puede ir en su propio fragmento si el producto se nombro antes; es error P solo si el producto y lo
    que se pide de el quedan cortados en medio de una frase.
11. El equipo del cliente que se describe para contexto, "tengo una mother a320 y un ryzen 2600", puede ir aparte.
12. Un producto con su destinatario o su uso, "para mi novia", "el de mi jefa inalambrico", queda junto.

## El juicio de los 40 largos, 29-nov, leidas las 120 salidas

Luna, razonamiento bajo, s3 con control, tres corridas: 99 de 120 bien, 18 errores y 3 dudosos. 29 de los 40 mensajes
salen bien en las tres. El control paso las 120 al primer pedido: no se perdio ni se invento nada. Mediana 2,85 s, p90
3,81 s, maximo 5,89 s, 2,47 centavos.

Los errores, por clase:
- P, la variante o la referencia cortada de su producto, 7: D002 en las tres, "pero el de mi jefa que sea
  inalambrico" sin "teclados"; D020 en las tres, "y otro para la casa de mi vieja" sin "routers"; D018 corrida 3,
  "y el de 1tb" sin "ssd". El fragmento queda sin el nombre del producto. Es sistematico, no variacion.
- P, el tope de precio de cada producto cortado, 2: D005 corridas 2 y 3, "el tiene como 60 lucas", "los mios hasta 40".
- P, los atributos cortados, 2: D016 corridas 1 y 2, "inalambricos que funcionen con un solo receptor" sin "teclado y
  mouse".
- P, la alternativa partida, 3: D028 corrida 2, "o un mousepad grande con luces | o un headset"; D039 corridas 1 y 3,
  "me prestan o alquilan una placa | o me venden una usada barata".
- P, la compatibilidad partida, 1: D011 corrida 1, "el mio es un cooler master nr200" aparte de la pregunta.
- G, 3: D033 en las tres, "y mouse cada una", el "cada una" de monitor, teclado y mouse pegado al mouse.
- J, juntar: ninguno.

Dudosos: D007 corridas 1 y 3, "necesito urgente para hoy si se puede retirar por el local" pegado al cargador, cuando
vale para el cargador y el pendrive; D023 corrida 1, "algo que no se rompa facil | y que tenga control parental".

Lectura: en mensajes largos el s3 no junta productos, pero corta de mas, y la clase que pesa es la referencia, "otro",
"el de mi jefa", "el de 1tb": un corte literal no puede llevarle el nombre del producto. Con los 80 cortos daba 238 de
240; con los largos, 99 de 120.

Correccion del juicio del s3 en los largos, por coherencia con el punto 9: D025 en las tres corridas deja "y otra para
adentro que pueda mover con el celular" sin "camara", igual que D020; son 3 P mas. El s3 queda en 96 de 120, 21 errores.

## Dos formas de arreglar la referencia, medidas sobre los 40 largos, 29-nov

- g1, agrupar: cada grupo junta pedazos literales de cualquier parte del mensaje. Arregla las referencias, D002, D005,
  D020, D024, D026, pero junta productos distintos en un grupo, la notebook con la memoria en D015 en las tres, el
  microfono con su brazo, y deja palabras afuera: 14 segundos pedidos y 3 caidas. Unos 91 de 120, mediana 3,6 s, p90
  6,35 s.
- s4, el s3 con "de": cada fragmento dice de cual anterior es parte y el codigo los une. Los ejemplos del prompt no
  salen de ningun conjunto: la primera corrida tenia ejemplos de estos mismos 40 y se borro sin leerla. Arregla las
  referencias, pero une accesorios y productos vecinos: el teclado con los switches y las keycaps, el monitor con su
  soporte, la impresora con la tinta, el mouse con el pad, los tres productos del colegio. Unos 30 errores de juntar,
  peor que el s3. Mediana 3,75 s, p90 5,24 s.

Lectura: lo que el s3 hace mal, la referencia sin el nombre, no se arregla en la separacion sin que aparezca el error
de juntar, que es peor porque mezcla dos productos. El s3 queda: no junta, no pierde, no inventa. La referencia pasa a
la traduccion, que recibe cada fragmento con el mensaje entero, y se mide ahi.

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

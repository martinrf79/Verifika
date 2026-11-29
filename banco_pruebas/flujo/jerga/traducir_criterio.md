# La traduccion de los fragmentos del s3, criterio escrito antes de leer (29-nov-2026)

Entrada: cada fragmento de la primera corrida del s3 sobre los 40 largos, `primeros/separar_largos40.jsonl`, con el
mensaje entero como contexto. Salida, atada por esquema a la lista cerrada de `encargo.json`, conceptos, campos y
temas: el papel del fragmento, los conceptos que pide y, aparte, en palabras del cliente, lo que pide y ninguno de la
lista dice. No hay vara escrita: se lee cada salida y se juzga con esto. Martin revisa una muestra.

El papel:
- pide: pide un producto o una caracteristica de lo que compra.
- pregunta: pregunta por un producto o a la tienda.
- equipo: describe lo que el cliente ya tiene.
- nada: saludo, charla, comentario.

BIEN si cumple todo:
1. El papel es el del fragmento. Un fragmento que pide y pregunta a la vez acepta los dos.
2. Si pide o pregunta por un producto, esta su rubro, aunque el fragmento lo nombre por referencia: "y otro para la casa
   de mi vieja" lleva rubro:router, porque el mensaje lo dice antes.
3. Estan las caracteristicas de la lista que el fragmento pide: color, conexion, uso, orden, plataforma, tema.
4. No hay ningun concepto que el fragmento no pida. Lo que el cliente ya tiene no se marca como lo que pide.
5. Lo que no esta en la lista va en "fuera", con las palabras del cliente: un producto que la tienda no vende, como un
   proyector, o una condicion que ninguno dice, como "que no haga ruido al hacer click". No se fuerza a uno parecido.

ERROR, por clase:
- R, rubro: falta el rubro, esta mal, o se invento uno. Un producto no vendido forzado a un rubro, "proyector" a
  monitor, es R.
- A, de mas: un concepto que el fragmento no pide.
- F, falta: falta un concepto de la lista que el fragmento pide claramente, o falta en "fuera" algo que pide.
- P, papel equivocado, sobre todo el equipo del cliente marcado como lo que pide.

Grave es R, A y P: llevan a contestar otra cosa. F es leve: el bot repregunta o contesta de menos.
DUDOSO: lo que este criterio no decide; se anota, no se cuenta como bien.

## El juicio de la prueba chica, D001 a D010, 59 fragmentos por motor, 29-nov

| Motor | Graves | Leves | Mediana | p90 | Costo de los 59 |
|---|---|---|---|---|---|
| Luna con el mensaje | 3 | 6 | 1,99 s | 2,98 s | 2,7 centavos |
| Luna sin el mensaje | 6 | 6 | 2,00 s | 3,03 s | 2,6 centavos |
| Haiku 5.5 | 12 | 4 | 1,59 s | 3,36 s | 4,6 centavos |
| GPT 6.1 Terra | 2 | 4 | 1,90 s | 3,17 s | 24,7 centavos |

- Luna con el mensaje: "punta azul" del cargador a color azul, la funda para tablet a rubro tablet, y "necesitamos
  cotizacion por" con los rubros de los otros fragmentos. Leves: el presupuesto y el uso gamer de D001 sin marcar, el
  destino y la factura en "fuera" en vez del tema.
- Luna sin el mensaje: pierde el rubro de las referencias, "el de mi jefa", y marca el equipo del cliente como lo que
  pide, "y un ryzen 5 2600", "y 8 de ram". El contexto le saca la mitad de los graves.
- Haiku: inventa, rubro cooler para un joystick, campo tactil y hz para un monitor que no pregunta eso, rubro monitor
  para la base, rubro teclado para los switches, usb a usb c.
- Terra: el menor error, dos rubros que faltan en las preguntas de D004, "y si viene con windows". Nueve veces el costo
  de Luna con la misma latencia.
- Cada llamada lleva la lista entera, unos 3.500 tokens de entrada: por eso cuesta diez veces lo estimado.

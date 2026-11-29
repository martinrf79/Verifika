# FICHA 115 — EL ARNES ANTES QUE EL MODELO: COMO SE CONFIGURA Y SE PRUEBA CADA PROCESO (29-nov-2026)

Se lee entera antes de tocar nada. Viene de la FICHA 114, que se sigue leyendo para lo medido. Esta ficha cambia el
orden del trabajo y la forma de probar. Martin, 29-nov: el arnes, la ingenieria alrededor del modelo, importa mas que el
modelo; se prueba primero el arnes con respuestas del modelo puestas a mano, y recien despues el modelo.

## 1. Lo que quedo decidido el 29-nov

1. **No se separa el mensaje en oraciones ni en fragmentos.** Una sola llamada interpreta el turno con todo el contexto:
   el mensaje, la charla anterior y la ficha del pedido. Devuelve la ficha armada; la lista de productos de la ficha es
   la separacion. Medido: el corte literal, el s3, no da mas en mensajes largos, y agrupar o encadenar fragmentos junta
   productos distintos, `banco_pruebas/flujo/primeros/congelado_criterio.md`.
2. **El modelo no es el cuello de botella.** La interpretacion por turno, `banco_pruebas/flujo/ficha/interpretar.py`,
   sobre los 75 turnos de las 26 charlas, leidos a mano, `ficha/interpretar_criterio.md`:

| Motor | Bien | Error | Dudoso | Mediana | Costo de los 75 |
|---|---|---|---|---|---|
| Luna | 69 | 4 | 2 | 3,0 s | 4,7 centavos |
| Sonnet 5.5 | 69 | 3 | 3 | 2,4 s | 49,5 centavos |
| GPT 6.1 Terra | 67 | 8 | 0 | 3,3 s | 42,8 centavos |

   Los errores que quedan son de las mismas clases en todos: si una condicion dicha para un producto vale para el
   siguiente, "un mouse que no sea Genius ni Logitech" y despues "y teclados?"; si "y algo parecido?" acepta lo que la
   tienda acaba de ofrecer; si "si te llevo dos me haces precio?" es pedido o pregunta. Se queda Luna.
3. **Repreguntar tiene dos lados.** Vale acertar o repreguntar, pero en la practica el bot ya repregunto en consultas
   comunes, como el M170. La duda no la decide solo el modelo: el codigo la controla contra la tienda y la charla, seccion
   4, paso D.
4. **Lo que Sonnet hace mejor y se copia en el prompt de Luna, si se mide que sirve:** marca la duda cuando las cuentas
  del mensaje no cierran, K21, seis articulos repartidos en siete, y avisa cuando el modelo que nombra el cliente no es el
  que se le mostro, K10.

## 2. El metodo: cada proceso se configura y se prueba asi

Vale para cada capa del turno y para cualquier proceso nuevo. Se escribe en la ficha de la sesion antes de correr nada.

**Paso 1, los componentes.** Se enumeran todos, en una tabla:
- la entrada: que recibe, de quien, con que forma exacta;
- la salida: que entrega, a quien, con que forma exacta; el contrato es el esquema;
- lo que decide el modelo y lo que decide el codigo;
- la fuente de datos que lee: catalogo, FAQ, jerga, memoria;
- la configuracion: modelo, razonamiento, prompt, timeout, umbrales;
- lo que guarda y donde: `memoria_agente`, el grabado del banco, los logs con `trace_id`.

**Paso 2, como se conjugan.** Se escribe el camino de un turno de punta a punta, pieza por pieza, y para cada union:
que dato pasa, quien lo escribe y quien lo lee. Ninguna pieza vuelve a interpretar el texto del cliente: lo lee de la
ficha.

**Paso 3, que puede salir mal.** Para cada pieza y cada union, la lista, contestada por escrito:
- falta un dato que la pieza siguiente necesita;
- el dato llega con otra forma, otro nombre o vacio;
- el cliente se refiere a algo de antes, "el otro", "de esos", "mejor 2";
- el cliente cambia de opinion o saca algo;
- varios productos, varias cantidades, varios destinos, un reparto del pago;
- las cuentas del mensaje no cierran;
- lo que pide la tienda no lo vende, o hay uno solo, o hay muchos parecidos;
- la consulta es comun y no hay que preguntar nada, como el M170;
- el modelo tarda, se cae, devuelve un JSON roto o una cita que no esta en el mensaje;
- la memoria se pasa del largo de la ventana;
- lo que cuesta cada turno y lo que tarda cada pieza.

**Paso 4, el arnes sin modelo.** Se prueba el resto del sistema con la salida del modelo escrita a mano, en cuatro
versiones por caso, grabadas como archivos del banco:
- **perfecta:** lo que tendria que devolver el modelo. El sistema tiene que contestar bien.
- **regular:** le falta algo o trae una duda. El sistema tiene que contestar lo que sabe y preguntar lo que falta, en una
  linea, sin inventar.
- **mala:** un rubro equivocado, un id que no existe, una cita que no esta en el mensaje, una cantidad que no cierra. El
  codigo tiene que detectarla y no dejar pasar nada falso.
- **rota:** vacia, JSON cortado, timeout. El cliente no queda sin respuesta ni con una inventada.
  Asi se mide el arnes solo: si con la perfecta no contesta bien, el error es del arnes y no del modelo. El banco ya hace
  algo parecido con el texto final, `banco_pruebas/alucinaciones.py`, que inyecta alucinaciones y mide el verificador; aca
  se hace con la ficha, la salida de la capa 1, y se mira todo lo que pasa abajo.

**Paso 5, el modelo.** Recien con el arnes pasando las cuatro versiones, se corre el modelo real, grabado, y se juzga a
mano con el criterio escrito antes de leer. Una variable por prueba, dos o tres corridas, latencia y costo de cada pieza.

**Paso 6, la cadena entera.** La vara de las 26 charlas, `tests/test_flujo_nuevo.py` sin modelo y `segunda.py --correr`
con el modelo, y despues charlas nuevas que no se usaron para escribir ningun prompt.

## 3. El turno con la ficha: los componentes, para el paso 1 de la proxima sesion

Se completa la tabla del paso 1 para cada uno; esta es la lista de partida.

1. **La interpretacion**, `ficha/interpretar.py` en el banco: mensaje, charla y ficha anterior a ficha nueva.
2. **El control de la ficha**, codigo nuevo: citas en el mensaje, ya hecho; rubro de la lista; ids estables que existen;
   cuentas que cierran; un producto nuevo no pisa uno que estaba.
3. **La busqueda**, los nexos de `app/core/flujo/nuevo/`: con la ficha, el codigo filtra el catalogo por campos, rubro,
   color, conexion, y ordena por precio; los embeddings solo para un nombre mal escrito y para una condicion en palabras.
   Medido en la FICHA 107: con embeddings primero, el mas barato no estaba entre los candidatos en 13 de 19 errores.
4. **La duda**, codigo nuevo, seccion 4 paso D.
5. **El texto del codigo**, `contrato.redactar`, con las filas reales.
6. **La segunda llamada**, `nuevo/segunda.py`: retoca el texto; los comandos del pedido pasan a ser cambios sobre la ficha.
7. **El verificador**, el de produccion, sobre el texto final.
8. **La memoria**, `memoria_agente`: la ficha guardada entera cada turno.
9. **La plata**, `calculadora.py` y `pago_split.py`: el envio agrupado por el destino de cada producto de la ficha.

## 4. El orden de lo que sigue

- **A, el inventario.** La tabla del paso 1 y el camino del paso 2 para los nueve componentes, escritos en esta ficha o
  en la siguiente, con lo que hoy hace cada archivo leido entero. Sin codigo nuevo.
- **B, las fichas perfectas.** A mano, la ficha correcta de los 75 turnos de las 26 charlas, con el criterio de
  `ficha/interpretar_criterio.md`. Martin revisa una muestra. Es la vara de la capa 1 y la entrada perfecta del resto.
- **C, el arnes con las cuatro versiones.** Para los 75 turnos, la perfecta, una regular, una mala y una rota, por la
  busqueda, el texto, la segunda y el verificador, sin modelo. Se anota que contesta el sistema en cada una.
- **D, la duda bien puesta.** El modelo marca duda; el codigo la confirma o la descarta: si lo que el cliente nombra lleva
  a un solo producto de la tienda o de lo que se le mostro, como el M170, no se pregunta; si lleva a varios, o las
  cuentas no cierran, se pregunta en una linea. Se prueba con consultas comunes que no tienen que preguntar nada y con las
  ambiguas que si.
- **E, cablear en el bot.** La interpretacion en lugar de la llamada 0, `app/core/flujo/nuevo/llamada0.py` y
  `nuevo/turno.py`, con el control y la ficha en `memoria_agente`. Antes de tocar `app/`, se le dice a Martin que archivos
  cambian, que se rompe y como se vuelve con git; el push deploya.
- **F, medir de punta a punta.** La vara de las 26 charlas, sin y con modelo, y despues charlas nuevas de produccion,
  `banco_pruebas/produccion.py`.

## 5. Lo que no se vuelve a probar

- Separar el mensaje en oraciones o fragmentos con otro prompt, agrupar o encadenar fragmentos: medido el 29-nov.
- Cambiar de modelo para interpretar: Luna, Sonnet 5.5 y Terra dan lo mismo; Haiku 5.5 inventa; DeepSeek V4 Pro tarda 12 s.
- El agente de la FICHA 83: Martin, 27-nov, no se vuelve a el.

## 6. Los comandos

    python3 banco_pruebas/flujo/ficha/interpretar.py luna --correr [C44 ...]   # la interpretacion, grabada turno a turno
    python3 banco_pruebas/flujo/ficha/interpretar.py --ver [C44 ...]           # cada turno con lo de cada motor
    python3 banco_pruebas/flujo/segunda.py s2                                 # la vara del bot, sin modelo
    python3 banco_pruebas/alucinaciones.py                                    # el verificador contra lo inyectado

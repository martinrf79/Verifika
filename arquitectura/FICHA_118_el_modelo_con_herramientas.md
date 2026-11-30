# FICHA 118 — EL MODELO CON HERRAMIENTAS: EL SISTEMA LE PASA LA INFORMACION, EL CODIGO NO RAZONA (30-nov-2026)

Se lee antes de proponer. Resume la sesion larga del 30-nov con Martin, que cambio el rumbo. Los numeros estan en los
commits de ese dia y en los archivos que se nombran; aca va el porque y el orden de lo que sigue.

## 1. Por que se cambio el rumbo

La validacion fuera de lo mirado, FICHA 117 seccion 10: con D011 a D040, que no se habian leido, el dato 2 bien para el
cliente cayo de 43 y 44 de 44 a 24, 21 y 23 de 29. Cada clase cerrada en los 44 se volvio a abrir con mensajes nuevos.
La causa no era una clase mas: era la arquitectura. Al modelo se le daba solo traducir, y el razonamiento sobre las
condiciones lo hacia el codigo con un lexico; cada forma nueva de decir algo, "wifi 6", "red", "blanco y negro", pedia
una regla nueva. Martin, 30-nov: es el mismo callejon de siempre, y achicar lo que el bot contesta no es una opcion.

Lo que ya estaba medido en el repo y se habia dejado de lado: los embeddings traen el producto correcto entre los
candidatos casi siempre, 40 de 40 en la FICHA 105 y 70 de 70 en la 107. El problema nunca fue traer la informacion, fue
elegir y ordenar, y en la 107 el orden se calculaba solo entre los candidatos y el mas barato de la tienda no estaba.

## 2. La clasificacion de los mensajes, `banco_pruebas/flujo/clasificacion/`

Los 684 mensajes del banco, sin repetir, etiquetados a mano en dos ejes; `clasificar.py` controla que esten todos y saca
las tablas, `--ver CODIGO` muestra los de un codigo.

- **Eje 1, que pide cada parte:** modelo nombrado, condiciones que la tienda trae como columna, condiciones que no trae,
  rubro solo, producto descrito sin su nombre, orden, comparar, compatibilidad, dato de un producto, asesorar, lo que no
  se vende, tema de la FAQ, cuentas, cambiar el pedido, dato del cliente, regateo, posventa, confirmacion, ruido.
- **Eje 2, como dependen las partes:** una sola, independientes, una parte que se refiere a otra, restriccion
  compartida, condicional o alternativa, la charla anterior, algo del cliente, el mensaje que se contradice.
- **Lo que mostro:** tres de cada cuatro mensajes piden una sola cosa; el 27 por ciento tiene una parte que depende de
  afuera de si misma. De los 52 reales de produccion, solo 7 dependen; los dificiles salen de los que escribimos.
  Comparar, compatibilidad, asesorar y cambiar el pedido casi siempre dependen de afuera.
- **Aviso:** la clasificacion es de una sola pasada, de Claude. Martin no la reviso todavia.

## 3. El diseno acordado en la teoria

- **El plan del mensaje como un mapa de pasos con dependencias.** Patron publicado, LLMCompiler, 2023: el modelo escribe
  los pasos y de que paso depende cada uno; el codigo ejecuta juntos los independientes; una llamada junta y redacta.
  Ejemplos: D002, el teclado "de la misma marca que el mouse" depende de buscar el mouse; K07, las seis busquedas van
  juntas, la cuenta por destino depende de las seis y el pago partido de la cuenta; D019, "si no hay zurdo" depende de
  la primera busqueda.
- **Como encaja con la idea de Martin del arbol y los rotativos:** el eje 1 son las clases de paso, cada una con su
  herramienta; el eje 2 son las flechas; los rotativos son que cualquier paso se combina con cualquiera segun el mensaje.
- **La memoria es el mismo mecanismo:** la ficha del pedido es el plan que sigue vivo entre turnos. "Y teclados?" o "el
  mas barato de esos" son flechas a pasos de turnos anteriores; "tengo una mac" es un dato del cliente guardado.
- **Lo investigado en 2026:** planear una vez es mas barato y rapido, ir paso a paso se adapta mejor; planear falla en
  las restricciones compartidas, asi que el total, el destino comun y el pago partido los cierra el codigo; un ejecutor
  especifico por tipo de paso rinde mas que mezclar plan y bucle de forma generica. Para traer informacion no hay nada
  que reemplace a las cinco formas: embeddings, palabras, filtros exactos sobre columnas, que el modelo mismo use la
  busqueda y vuelva a buscar, o todo el catalogo en el contexto. Lo actual es la cuarta. Fuentes en la seccion 8.
- **Lo que se le marco a Martin:** se parece al agente archivado de la FICHA 83 y la 91, que usaba herramientas y dio 80
  de 113 turnos con charlas reales. La FICHA 91 ubico donde fallaba: en la busqueda, por palabras exactas y un corte de
  25 filas ordenado por rubro, no en el razonamiento. La diferencia ahora es la herramienta de busqueda y el plan.

## 4. Las herramientas, `banco_pruebas/flujo/herramientas/`

- **`buscador.py`, el catalogo.** El modelo pasa texto, rubro, filtros exactos sobre columnas de la tienda, orden y
  cuantos; el codigo no interpreta nada. Filtra literal; un orden ordena todo lo filtrado; si no hay orden, junta palabras
  y embeddings del indice del bot vivo con fusion por rango reciproco. El modelo escrito junto, "wh1000xm5", calza por la
  forma compacta. Un valor escrito como campo, {"wifi": true}, se toma como atajo de su columna, como lo escribio Luna.
  El vocabulario de columnas y valores sale de la fuente, no de una lista escrita: sirve para otra tienda.
- **`otras.py`:** la FAQ, los tres temas mas parecidos con su respuesta tal cual; y las cuentas, con precios de la
  fuente, la zona de `app/core/envio.clasificar_zona` y la tarifa de la FAQ de costo de envio, y el reparto del pago.
- **`probar_catalogo.py`, el arnes antes que el modelo, FICHA 115:** diez mensajes dificiles, 21 busquedas escritas a
  mano como las haria un agente correcto. Lo que sirve sale primero en las 21. Asi un error de configuracion no se
  cuenta como error del metodo.
- **`agente.py`, Luna con herramientas:** busca, mira las filas, vuelve a buscar, y termina con responder: el texto y,
  por cada cosa pedida, rubro, ids y veredicto: ofrece, no hay, pregunta o no se puede confirmar. Va por la interfaz
  responses de OpenAI, porque la de chat no deja usar herramientas con razonamiento en este modelo. El control,
  `--control`, le pone delante la informacion correcta armada por codigo desde el oro. El corrector juzga por linea del
  oro con `ficha/medir.acierta`, y cuenta los ids y los montos del texto que no salieron de una herramienta.

## 5. Lo medido, 30-nov

Diez mensajes, 36 lineas del oro: D002, D011, D015, D017, D019, D020, D028, D033, D035 y K07, todos de un solo turno.

| | acierta | bien para el cliente | mensajes enteros bien | mediana | maximo |
|---|---|---|---|---|---|
| Luna con herramientas, corrida 1 | 32 | 36 | 9 de 10 | 11 s | 15 s |
| Luna con herramientas, corrida 2 | 32 | 35 | 8 de 10 | 13 s | 30 s |
| Control, la informacion puesta | 29 | 34 | 8 de 10 | 5 s | 7 s |

- Ningun producto inventado en ninguna corrida. Costo, unos 0,2 centavos por mensaje con herramientas.
- Con herramientas igual o mejor que con la informacion puesta: buscar no es el cuello de botella.
- Resolvio solos los casos que fallaban en la validacion: "wh1000xm5", la TUF F15 "con la RTX 4050", el mesh, la
  laser, el teclado de la misma marca que el mouse.
- **El error que queda, la plata, K07 en las dos corridas:** reparte mal los destinos al pedir las cuentas y calcula
  subtotales por su cuenta en el texto, uno mal. El control de montos del corrector lo marca.
- **Limites del corrector, no errores de Luna:** cuando Luna junta en una linea tres mouse de colores distintos, D002, o
  dos alternativas de rubros distintos, D028, el texto esta bien y la linea se cuenta mal.
- **Fallas de la prueba, arregladas:** la primera corrida 2 se descarto porque dos corridas a la vez rompieron el archivo
  de vectores, `consultas.json.gz`, que ahora se escribe con renombre atomico; el grabado roto quedo fuera del repo.

## 6. Lo que sigue, en este orden

1. **Las cuentas por destino.** Que `hacer_cuentas` reciba el reparto de cada renglon por destino y lo controle contra
   las cantidades, y que el texto no lleve ningun monto que no salga de una herramienta: el control de montos pasa al
   verificador. Medir otra vez K07 y los que tienen pago partido o varios destinos.
2. **Mas muestra, sin elegir a mano.** Los 74 mensajes con oro, `ficha/oro.ORO` y `ORO_VAL`, con dos corridas y el
   control. Antes, escribir para cada uno las busquedas correctas en `probar_catalogo.py`, para separar herramienta de
   modelo. El corrector de lineas agrupadas, si sigue dando falsos errores, se arregla antes de creer el numero.
3. **La memoria.** Las charlas de varios turnos, con la ficha del pedido como plan vivo: lo que el cliente ya vio, lo
   anotado, los datos del cliente. Es lo que la prueba todavia no mide.
4. **La latencia.** 11 a 13 segundos de mediana es mas lento que hoy. Medir con mensajes largos y probar pedir varias
   busquedas en paralelo en una sola vuelta.
5. **Recien despues, cablear.** En `app/core/flujo/`, reemplazando el camino de la llamada 0 y los nexos, no al lado.

Martin revisa la clasificacion de la seccion 2 cuando quiera; no bloquea lo anterior.

## 7. Como se corre

    python3 banco_pruebas/flujo/herramientas/probar_catalogo.py                  # la herramienta sin modelo
    python3 banco_pruebas/flujo/herramientas/agente.py --correr 3                 # una corrida con Luna, grabada
    python3 banco_pruebas/flujo/herramientas/agente.py --correr C2 --control      # el control
    python3 banco_pruebas/flujo/herramientas/agente.py --tabla --ver              # sin gasto, sobre lo grabado
    python3 banco_pruebas/flujo/clasificacion/clasificar.py [--ver CMP]

Luna va con OPENAI_API_KEY; los embeddings, con la gratis. No correr dos corridas a la vez si una tiene que pedir
vectores nuevos.

## 8. Fuentes

- LLMCompiler, An LLM Compiler for Parallel Function Calling: https://arxiv.org/abs/2312.04511
- Plan y ejecucion contra paso a paso, 2026: https://github.com/TheDivyanshShukla/plan-once-ground-locally y
  https://www.nature.com/articles/s41598-026-72720-7
- Do LLM Agents Execute the Plans They Declare?: https://arxiv.org/html/2609.38108v1
- Retail Product Search at Target: https://arxiv.org/pdf/2609.31498
- La herramienta de catalogo con filtros: https://arxiv.org/pdf/2606.30863
- Busqueda hibrida para productos: https://github.com/hlee1400/product-search

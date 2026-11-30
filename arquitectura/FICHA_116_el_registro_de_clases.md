# FICHA 116 — EL REGISTRO DE CLASES Y LAS REGLAS QUE NO SE PISAN (30-nov-2026)

Se lee antes de arreglar cualquier error de la interpretacion o del dato 2. Viene de la FICHA 115 y de lo medido el
30-nov en `banco_pruebas/flujo/ficha/medir_criterio.md`. Martin, 30-nov: de a poco pero bien; lo que se hace queda, los
errores nuevos se suman a lo que ya hay y cada vez son menos los tipos de pregunta que fallan, sin volver atras.

## 1. Lo que cambia

Un error no se arregla: se arregla su clase. Cada clase entra a este registro con un ejemplo, la capa, como se cubre y el
candado que impide que vuelva. Un error nuevo se clasifica primero: si es de una clase cerrada, el arreglo de esa clase
estaba incompleto y se amplia ahi; si no es de ninguna, se abre una clase nueva. No se escribe un arreglo para un caso.

## 2. El ciclo de cada arreglo

1. La clase, con todos sus casos medidos, no solo el que la mostro.
2. Donde vive la causa: el esquema, el prompt, el lexico o el codigo de una capa. Un solo lugar.
3. El arreglo escrito para la clase. La prueba de CLAUDE.md, seccion 1: si manana llega lo mismo dicho de otra forma,
   queda cubierto sin tocar nada.
4. La medicion antes y despues con `ficha/medir.py`, sin modelo primero, `--oro`, y con Luna despues, dos corridas. Se
   compara todo lo que mide la capa, no solo la clase: si algo baja, se explica o no entra.
5. El candado: un test que falla si la clase vuelve.
6. La fila de este registro, cerrada, con el commit.

La muestra que no se mira: de `primeros/largos40.json`, D011 a D040 no se leen ni se usan para escribir nada hasta la
validacion final, para saber si lo arreglado sirve fuera de lo que se miro.

## 3. Las reglas que no se pisan

Hasta el 30-nov, cuando dos reglas del lexico tocaban el mismo texto ganaba la primera de la lista, sin que nadie lo
decidiera. La politica, como en las tablas de decision del estandar DMN, esta escrita junto al lexico en
`primeros/condicion.resolver_solapes`:

1. Una expresion tiene un solo significado.
2. Dos reglas que se solapan y se pueden cumplir a la vez en el catalogo valen las dos.
3. Si se contradicen, gana la que toma mas texto; un solape parcial que se contradice se decide por escrito en
   `condicion.SOLAPES_DECIDIDOS`.

`tests/test_reglas_sin_choques.py` la sostiene para toda regla nueva: ninguna expresion con dos significados, cada
expresion leida sola da el suyo, ningun solape que se contradiga sin decidir, y el piso del dato 2 con la ficha perfecta
y de los casos escritos. Una regla nueva que pisa a otra no entra: el test lo dice antes de medir nada.

## 4. El registro

Estado: ABIERTA, CERRADA, o ESPERA A MARTIN si es una decision de conducta.

| Clase | Capa | Ejemplo | Estado | Como se cubre | Candado |
|---|---|---|---|---|---|
| R1. Una expresion con dos significados | dato 2, lexico | "bluetooth" era bluetooth y tambien cualquier inalambrico | ABIERTA otra vez 30-nov, por la validacion | bluetooth tiene su regla y sale de inalambrico; falta "red", que no es rojo, "blanco y negro", que no son colores, y "wifi 6", que se lee a medias como wifi | `test_un_significado`; por cerrar `test_red_y_blanco_y_negro_no_son_colores`, `test_wifi_6_no_se_lee_a_medias` |
| R2. Una regla tapa a otra que toca el mismo texto | dato 2, lexico | "la play 5" quedaba PS4 o PS5; "por usb c" perdia el USB C | CERRADA 30-nov | la politica de la seccion 3 | `test_leida_sola`, `test_solapes_decididos` |
| F1. El destino escrito como frase | interpretacion, esquema | "uno a Rosario y uno a Rio Cuarto" | CERRADA 30-nov | esquema B: una linea por destino | `medir.py B` |
| F2. El pago como texto libre | interpretacion, esquema | "70/30", "50% transferencia" | CERRADA 30-nov | esquema B: partes con medio de la lista | `medir.py B` |
| F3. El orden del turno, no de la linea | interpretacion, esquema | "los mas baratos" se pierde al turno siguiente | CERRADA 30-nov | esquema B: orden por linea | `medir.py B` |
| I1. El mensaje que no cierra | interpretacion | K20 y K21: seis articulos, un teclado de mas, "los otros dos" cuando quedan tres | CERRADA 30-nov en el banco | `medir.validar`, prueba H, FICHA 117, seccion 9: rubro y destino suben, ninguna oferta que no sirve | `test_el_validador_de_la_cuenta` |
| I2. La duda marcada de mas | interpretacion, prompt | "factura a", si entra la placa en el gabinete | ABIERTA | la duda es solo de interpretacion; lo demas es tema | por escribir |
| I3. El tema que no se reconoce | interpretacion, prompt | factura A, mayoristas | ABIERTA | prueba F, la FAQ entera en la lista: los temas apenas mejoran y rubro y destino se caen, no entra, FICHA 117, seccion 6; falta probar el tema por codigo con las palabras de la FAQ | por escribir |
| I4. La condicion que pasa al producto siguiente | interpretacion | K17, "un mouse que no sea Genius" y despues "y teclados?" | CERRADA 30-nov sin decidir | las dos lecturas en el catalogo, FICHA 117, seccion 7: si dan distinto se muestran las dos | `test_dos_lecturas_cuando_el_catalogo_las_separa` |
| I8. El orden preguntado que no se anota | interpretacion | K17|2, "cual es el mas barato de esos teclados?" | CERRADA 30-nov | el codigo lee el orden del mensaje para las lineas del turno, FICHA 117, seccion 7 | `test_el_orden_del_mensaje_que_la_ficha_no_anoto` |
| I9. El rubro vecino | interpretacion | D020 los routers mesh como fuera; D025 la micro SD como almacenamiento externo, donde se ofreceria un pendrive | ABIERTA 30-nov, por la validacion | por estudiar | por escribir |
| D5. El nombrado que no es solo un modelo | dato 2, codigo | D035 "wh1000xm5" escrito junto da no hay; D015 "con la RTX 4050" deja sin la TUF F15; D019 "ergonomico partido" y D033 "laser" se pierden y se ofrece cualquiera | ABIERTA 30-nov, por la validacion | lo no leido del nombrado queda sin leer, como las condiciones; el vocabulario es el del rubro | `test_el_modelo_escrito_junto_se_encuentra`, `test_el_nombrado_se_lee_con_el_vocabulario_del_rubro`, `test_lo_que_el_nombrado_dice_y_no_es_modelo_queda_sin_leer`, xfail |
| D6. El equipo donde va el producto | dato 2 | D017 "auriculares con cable comunes" para una tablet: con la ficha perfecta sale el Zeus X, USB | ABIERTA 30-nov, por la validacion | por estudiar | `test_el_producto_entra_en_el_equipo_donde_va`, xfail |
| I5. Un producto que se pierde o sobra en un mensaje largo | interpretacion | P617 sin los auriculares; un gabinete que el cliente ya tiene | ABIERTA | por estudiar | por escribir |
| D1. El numero sin modo | dato 2, codigo | "mejor si son 2 de 8" exige las dos; "no el de 24" exige 24 | CERRADA 30-nov | `condicion._numero`: el valor exacto toma el modo; "mejor si" no se decide: nada cumple da lo mas cercano con lo que no cumple, FICHA 117, seccion 7 | `test_el_numero_con_su_modo`, casos de `condicion.py` |
| D2. La condicion en palabras sin regla | dato 2, lexico | "que no haga ruido", "usb" en auriculares, "pendrive de 64", "hasta 40" | ABIERTA | por estudiar si sale de la fuente o del lexico | por escribir |
| D3. La pregunta por una caracteristica que filtra | dato 2, codigo | "y ese tiene bluetooth?" sobre el G305 deja nada cumple | ABIERTA | lo que se pregunta no filtra, se contesta | por escribir |
| D0. Lo no entendido se ofrece como si cumpliera | dato 2, codigo | "que no haga ruido" ofrece el G Pro X | CERRADA 30-nov en el codigo | sin leer: cada condicion leida sola y el campo que el rubro no trae, FICHA 117, secciones 4 y 5 | `test_lo_no_leido.py` |
| I6. Una condicion que no es del producto | interpretacion, prompt | "necesito YA", "mejorame el precio", "urgente para hoy" | CERRADA 30-nov, queda la referencia | prueba D: de 7 y 11 a 1 y 2 por corrida; lo que queda es "la misma marca que el mouse" sin resolver | `medir.py D`, la union |
| I7. El tope de un producto en el presupuesto del total | interpretacion, prompt | D005: "como 60 lucas" y "hasta 40" en el presupuesto | CERRADA 30-nov, Martin adopta H, que incluye E; ABIERTA otra vez por la validacion: D028, "hasta 80 lucas" dicho para un mouse o un headset queda solo en el mouse | prueba E, FICHA 117, secciones 6 y 7: corrige D005; con las lecturas en el codigo, dato 2 seguro 97,7 a 100 contra 93,2 a 97,7 de D; coincide menos en temas y estado | `medir.py E` |
| D4. El modelo nombrado que la tienda no trae | dato 2, codigo | "Kumara Pro" ofrece otro teclado inalambrico | CERRADA 30-nov | `medir.por_modelo`: las palabras de modelo del nombrado, del vocabulario de la fuente, todas en el modelo ofrecido | `test_el_modelo_que_calza_a_medias_no_se_cambia_por_otro` |

D3 aparecio al cerrar R1: el caso de `--examen` andaba por dos errores que se tapaban, bluetooth como cualquier
inalambrico y la pregunta tomada como filtro. Baja `--examen` de 114 a 113, y queda a la vista.

## 5. El orden de lo que sigue

1. El 30-nov quedaron cerradas D0, D1 y D4 en el codigo e I6 en el prompt, FICHA 117, secciones 5 y 6; la prueba D es
   la base. D3, la pregunta que filtra, es del camino de la rueda: en el contrato de la 117 lo preguntado va en campos y
   no en condiciones, y se mira cuando se cablee. Esperan a Martin I7, la prueba E, y "mejor si" de D1.
2. I3 y I2, en el prompt, con Luna, dos corridas cada una.
3. I1, el validador que devuelve el error a Luna.
4. I4 cuando Martin decida la regla.
5. D2 e I5 despues de estudiarlas.
6. La validacion con D011 a D040, hecha el 30-nov, FICHA 117, seccion 10: el dato 2 bien para el cliente baja de 43 a
   44 de 44 a 21 a 24 de 29. Lo arreglado no generaliza entero. El orden de aca en adelante va por el peso de cada clase
   en la validacion: D5 en el codigo, la mitad de los turnos mal; R1 ampliada en el lexico; I9 e I3 en la
   interpretacion; I7 ampliada e I5. Despues de cada una se vuelve a correr la validacion, que ya no es muestra sin
   mirar: la proxima validacion necesita mensajes nuevos.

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
| R1. Una expresion con dos significados | dato 2, lexico | "bluetooth" era bluetooth y tambien cualquier inalambrico | CERRADA 30-nov | bluetooth tiene su regla y sale de inalambrico | `test_un_significado` |
| R2. Una regla tapa a otra que toca el mismo texto | dato 2, lexico | "la play 5" quedaba PS4 o PS5; "por usb c" perdia el USB C | CERRADA 30-nov | la politica de la seccion 3 | `test_leida_sola`, `test_solapes_decididos` |
| F1. El destino escrito como frase | interpretacion, esquema | "uno a Rosario y uno a Rio Cuarto" | CERRADA 30-nov | esquema B: una linea por destino | `medir.py B` |
| F2. El pago como texto libre | interpretacion, esquema | "70/30", "50% transferencia" | CERRADA 30-nov | esquema B: partes con medio de la lista | `medir.py B` |
| F3. El orden del turno, no de la linea | interpretacion, esquema | "los mas baratos" se pierde al turno siguiente | CERRADA 30-nov | esquema B: orden por linea | `medir.py B` |
| I1. El mensaje que no cierra | interpretacion | K20 y K21: seis articulos, un teclado de mas, "los otros dos" cuando quedan tres | ABIERTA | el codigo cuenta unidades por destino contra lo dicho y le devuelve a Luna el error concreto una vez | por escribir |
| I2. La duda marcada de mas | interpretacion, prompt | "factura a", si entra la placa en el gabinete | ABIERTA | la duda es solo de interpretacion; lo demas es tema | por escribir |
| I3. El tema que no se reconoce | interpretacion, prompt | factura A, mayoristas | ABIERTA | cada tema con su significado en la lista, como los conceptos | por escribir |
| I4. La condicion que pasa al producto siguiente | interpretacion | K17, "un mouse que no sea Genius" y despues "y teclados?" | ESPERA A MARTIN | la regla de la tienda la decide Martin; la aplica el codigo | por escribir |
| I5. Un producto que se pierde o sobra en un mensaje largo | interpretacion | P617 sin los auriculares; un gabinete que el cliente ya tiene | ABIERTA | por estudiar | por escribir |
| D1. El numero sin modo | dato 2, codigo | "mejor si son 2 de 8" exige las dos; "no el de 24" exige 24 | ABIERTA | la negacion, la preferencia y la alternativa tambien en los numeros | por escribir |
| D2. La condicion en palabras sin regla | dato 2, lexico | "que no haga ruido", "usb" en auriculares, "pendrive de 64", "hasta 40" | ABIERTA | por estudiar si sale de la fuente o del lexico | por escribir |
| D3. La pregunta por una caracteristica que filtra | dato 2, codigo | "y ese tiene bluetooth?" sobre el G305 deja nada cumple | ABIERTA | lo que se pregunta no filtra, se contesta | por escribir |
| D0. Lo no entendido se ofrece como si cumpliera | dato 2, codigo | "que no haga ruido" ofrece el G Pro X | CERRADA 30-nov en el codigo | sin leer: cada condicion leida sola y el campo que el rubro no trae, FICHA 117, secciones 4 y 5 | `test_lo_no_leido.py` |
| I6. Una condicion que no es del producto | interpretacion, prompt | "necesito YA", "mejorame el precio", "urgente para hoy" | ABIERTA | el contrato de la FICHA 117, seccion 4, en el prompt B | por escribir |
| D4. El modelo nombrado que la tienda no trae | dato 2, codigo | "Kumara Pro" ofrece otro teclado inalambrico | ABIERTA | un nombre que calza a medias con un modelo es no hay o duda | por escribir |

D3 aparecio al cerrar R1: el caso de `--examen` andaba por dos errores que se tapaban, bluetooth como cualquier
inalambrico y la pregunta tomada como filtro. Baja `--examen` de 114 a 113, y queda a la vista.

## 5. El orden de lo que sigue

1. D0 quedo cerrada en el codigo el 30-nov, FICHA 117. Sigue I6, el contrato en el prompt B, con Luna, dos corridas.
   Despues las clases del dato 2 en codigo, D1, D3 y D4, sin modelo, una por vez con el ciclo de la seccion 2.
2. I3 y I2, en el prompt, con Luna, dos corridas cada una.
3. I1, el validador que devuelve el error a Luna.
4. I4 cuando Martin decida la regla.
5. D2 e I5 despues de estudiarlas.
6. La validacion con D011 a D040, que no se miraron.

# LA PRUEBA DEL FORMULARIO — 6-dic-2026

Es la primera versión del paso 2, la lectura, del diseño de `arquitectura/ARNES.md`.

Una prueba de método, aparte de todo lo demás. No es la FICHA 126 ni la Luna con herramientas, y no toca el bot de
producción. Si no gana, se borra esta carpeta y el test `tests/test_formulario_vara.py`, y no queda nada colgado.

## Qué se prueba

Que la interpretación salga en UNA sola llamada, sin separar oraciones y sin buscar: el modelo lee el mensaje entero y
devuelve el pedido completo como un formulario cerrado. Cada línea trae rubro, cantidad, condiciones sobre columnas
del índice, destino y de qué otra línea depende. Además van las preguntas a la tienda por tema, el tope, el pago y las
dudas. Es la única decisión del modelo; buscar, cuentas y texto quedan para el código que ya existe.

La idea viene de los sistemas de diálogo con seguimiento de estado, como Rasa CALM: el modelo entiende y llena el
estado, el código ejecuta. Es la arquitectura del formulario que Martín pidió el 6-sep.

## Los archivos

| Archivo | Qué hace |
| --- | --- |
| `formulario.py` | el esquema cerrado, lo que recibe el modelo y la corrida sobre los 30 mensajes |
| `oro.json` | lo correcto de cada uno de los 30, casillero por casillero, escrito contra el índice de la tienda |
| `vara.py` | califica por código: bien, repregunta o mal, y cuántos salen bien en todas las corridas |
| `linea_base.py` | lo que ya grabó la Luna con herramientas en W1 a W3 y T1 a T3, pasado al mismo formulario, sin gastar |
| `generador.py` | paso 1 del arnés: arma pedidos al azar desde la fuente con su oro exacto, y un modelo los escribe como cliente |
| `casos/G1.json` | 300 casos generados, con semilla fija; el oro es el pedido que eligió el código |
| `lectura.py` | paso 2, la lectura 2: grupos en orden, el envío como reglas por referencia, y el código reparte y anota lo que no cierra |
| `respuesta.py` | pasos 4 a 7: la respuesta armada por el código en bloques contra la fuente, las cuentas, la FAQ con sus valores, una sola pregunta, y la memoria como estado; `turno` es un turno entero |
| `charlas.py` | las charlas de varios turnos, para medir la memoria con el modelo |
| `RESPUESTAS_RA1.md`, `RESPUESTAS_RA2.md` | las 30 respuestas enteras, para revisar a mano |
| `consenso.py` | paso 3: la mayoría casilla por casilla entre tres lecturas |
| `REVISION_7DIC.md` | los 30 reales revisados a mano, con el tipo de cada error |
| `recorrido.py`, `recorrido/` | los 100 mensajes más complejos con tres lecturas cada uno, 300 procesos, y la revisión a mano de la tanda 1 |
| `reglas.py` | FICHA 129: once reglas contra la fuente sobre todo lo grabado, sin oros; `--piloto`, `--todo`, `--codigo <commit>` |
| `grabado/` | las corridas: `L1` a `L3` es la línea de base, `F1` en adelante las del formulario, `G1L1` en adelante la lectura 2 sobre los casos |

Los 30 mensajes son los de la FICHA 126 sección 6: W1, diez, y T1, veinte.

## Cómo se corre

Con cualquier modelo, un turno por dentro, desde el issue 31: `/arnes casos=K07|0`, Gemini por defecto, o
`proveedor=openai` para Luna. Lo corre `sonda_arnes.py`; lo medido con Gemini el 11-dic, en
`banco_pruebas/INFORME_ARNES_GEMINI_11DIC.md`.

Lo de cada día, sin modelo: `python3 banco_pruebas/formulario/reglas.py --todo` y `python3 -m pytest -q tests/test_recorrido.py`.
Lo que sigue está en la sección 5 de `arquitectura/FICHA_129_las_reglas_que_se_controlan_solas.md`.

Necesita `OPENAI_API_KEY`, la misma de la Luna del banco, o `OPENROUTER_API_KEY`. La paga de Gemini no se usa. No usa
embeddings. Cada corrida cuesta unos dos centavos y corta sola a los 25.

    python3 banco_pruebas/formulario/formulario.py --correr F1
    python3 banco_pruebas/formulario/formulario.py --correr F2
    python3 banco_pruebas/formulario/formulario.py --correr F3
    python3 banco_pruebas/formulario/vara.py L1 L2 L3
    python3 banco_pruebas/formulario/vara.py F1 F2 F3
    python3 banco_pruebas/formulario/vara.py F1 --ver

## La corrida que sigue, 7-dic noche: la memoria en charlas de varios turnos, unos 20 centavos

Los seis mensajes reales con charla anterior se vuelven a jugar turno por turno, 40 turnos en total, con tres lecturas
por turno y la memoria como estado. Con la clave de Luna:

    python3 banco_pruebas/formulario/charlas.py --correr M1

Las respuestas de un turno suelto ya se arman sin modelo sobre lo grabado:

    python3 banco_pruebas/formulario/respuesta.py RA1

## La línea de base, medida el 6-dic sin gastar

La Luna con herramientas, lo que entrega al código en sus respuestas grabadas: bien 20, 18 y 20 de 30; mal 6, 11 y 5.
Bien en las tres corridas, 16 de 30. Ninguna mal en las tres, 19 de 30. Las fallas que se repiten: destinos y
cantidades repartidas mal, K07 y 06d; el destino o el tope que no llegan al código cuando no hubo cuentas, P129, D012,
D013 y D001; el orden del más caro que falta, P133|5; K20 sin la duda.

Alcance: la línea de base mira solo lo estructurado. Lo que Luna dijo en su texto y no en una casilla no cuenta, porque el
código no lo puede usar.

## Qué decide

Gana el formulario si en tres corridas saca más mensajes bien en las tres que la línea de base, 16, y no más mensajes mal.
Si gana, lo que sigue es conectar el formulario a las herramientas que ya existen: la búsqueda por columnas del índice,
la identidad, las cuentas y la FAQ, y que el código escriba la respuesta. Si no gana, se borra la carpeta.

## Lo que no se hizo y por qué

- El oro lo escribió la sesión del 6-dic. Martín controla una muestra; si encuentra un error, se revisa entero.
- Las 30 son pocas y ya se usaron para escribir el oro. Si gana, la confirmación va sobre mensajes que no se usaron.
- No se corrió con el modelo: la sesión que lo armó no tenía la clave.

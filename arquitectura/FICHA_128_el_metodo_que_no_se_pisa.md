# FICHA 128 — EL MÉTODO QUE NO SE PISA, Y EL LOOP SOBRE LOS 30 (7-dic-2026, noche)

Se lee antes de proponer, después de la FICHA 127. Viene de la sesión del 7-dic noche con Martín: Claude hizo de
inspector a mano sobre lo grabado y acordaron el método para que los arreglos no se pisen aunque el modelo no lea
siempre igual.

## 1. Lo medido a mano, con el código de hoy sobre las lecturas grabadas

142 turnos: los 40 de M3, los 50 de las K, los 10 de las J y 42 de las C, rearmados con `respuesta.armar` sobre el
formulario grabado. Bien 77, repregunta justificada 1, mal 58, repregunta innecesaria 4, dudosos 2. Turno por turno, con
la causa, en `banco_pruebas/formulario/INSPECCION_7DIC.md`. Es más estricto que `REVISION_V1.md`: cuenta como mal el
texto que se contradice, como la FAQ pegada después de contestar.

Las 62 fallas, por de dónde se arreglan:

- **Unas 30, solo código, se miden sin gastar:**
  - la propuesta: un "sí" con la lectura vacía no la anota; si el turno siguiente no la nombra, se borra,
    `respuesta.py` línea 610; una corrección como "lo demás está bien" pierde el resto. K21, K20, K16, P131 t8 y t9.
  - regresión del cambio de P133: "sumame todo" y "cuánto es todo" quedan en propuesta y sin cuentas, K03 y K04; y el
    "Total del pedido" suma lo propuesto sin confirmar, P131 t3 y t7.
  - la FAQ pegada con el dato a mano: el stock está en la fila, C19, C44, C49; el envío ya cotizado y después "pasame tu
    provincia", C26, K11 t6; el cierre "contame qué producto te interesa" con productos en la charla.
  - "el más barato" sin "de esos" va a la tienda, no a lo recién mostrado, K18 t2; "lo más cercano" que no le sirve,
    C37; "la ficha no lo dice" sobre lo que dice el nombre del modelo, C38.
- **Unas 13, necesitan la elección o el vector de la frase:** las vagas con columna, "grandecito", "no un fierro",
  "buena imagen", "calienta menos", "buena calidad", "menos chinas"; los temas por "otra", "revender" y "descuento por
  cantidad" a mayoristas, el descuento que no existe se niega. Pasos 2 y 3 de la FICHA 127.
- **Unas 10, necesitan lectura nueva:** el destino suelto, K10 t8 y C48 t2; las vigentes, C45 y C46; "los 3 más
  baratos" como tres modelos, K05; el medio de pago atado a la lista de la FAQ.
- **Unas 5, la fuente o Martín:** ver la sección 4.

## 2. El método

El modelo no lee siempre igual. Por eso no se arregla contra una respuesta del modelo, sino contra todas las grabadas, y
el código no crece por caso.

1. **Un lenguaje cerrado de respuestas.** Toda respuesta sale de unas ocho operaciones: buscar, filtrar, ordenar,
   elegir, cuentas, tema, anotar, preguntar. El modelo solo traduce a ellas; el código las ejecuta. Un arreglo toca una
   operación o un dato de la fuente, nunca suma una función para un caso. Primer trabajo: el inventario de lo que hace
   hoy `respuesta.py`, 860 líneas, en esas operaciones, y su techo de líneas, que solo baja.
2. **El inspector como verificador**, el papel que cumple Lean en la matemática: las seis reglas de la FICHA 127
   sección 3, por código, sobre cada respuesta. Lo que no pasa no sale: se pregunta o se dice que no hay dato.
3. **Contra la variación del modelo:** el código tiene que salir bien, o preguntar, con cualquiera de las corridas
   grabadas del mismo mensaje: RA1 a RA3, G1L1 a G1L3, L1 a L3, M1 a M3 donde coinciden. Sin gastar.
4. **Lo aprobado no retrocede:** los turnos bien de la inspección se congelan en `tests/test_charla_memoria.py` antes de
   tocar código; cada arreglo los deja verdes, y la batería entera, 585 el 7-dic.
5. **Lo infinito se cubre con lo generado:** `generador.py` arma pedidos desde la fuente con su oro calculado por código.

## 3. El orden

1. Congelar los turnos bien de la inspección.
2. El inventario de operaciones y el techo de `respuesta.py`.
3. El inspector por código sobre lo grabado.
4. **El loop sobre los 30 de código**: de a una causa entera, cada arreglo dentro de una operación, medido con el
   rearmado de V1 y M3 y con las otras corridas grabadas. Sigue hasta resolverlos o hasta mostrar que uno no se puede.
5. Con clave de Luna o desde Claude Code: una corrida nueva de lectura y el mismo loop sobre los 23 que dependen del
   modelo.

Cómo rearmar lo grabado con el código de hoy: `python3 banco_pruebas/formulario/charlas.py --rearmar V1`.

## 4. Espera a Martín

- Envío gratis al pasar 250 mil: por compra o por destino. K08, K20.
- "Que no sea Genius" en mouse, ¿vale al pasar a teclados? K17.
- La FAQ de factura A pide el CUIT; CLAUDE.md dice que el bot no lo pide. K11, C19.
- Fuente, con el ok de Martín del 7-dic para corregirla: todas las notebooks dicen uso "Trabajo y estudio", aun las
  gamer; todos los mouse dicen "Gaming", aun M170 y DX-110; en almacenamiento externo hay pendrives que salen como
  "disco externo". Lo corregido se sube por `/admin/upload-catalog` para que llegue a producción.

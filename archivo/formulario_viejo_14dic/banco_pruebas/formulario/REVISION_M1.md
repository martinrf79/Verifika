# REVISIÓN A MANO DE M1, LAS SEIS CHARLAS DE VARIOS TURNOS — 7-dic-2026

40 turnos reales jugados uno por uno con `charlas.py`: tres lecturas por turno, la memoria como estado y la respuesta
armada por el código. Revisado contra el mensaje y la tienda con los cuatro casilleros de `arquitectura/ARNES.md`.

## Resultado

- Bien: 19 de 40.
- Repregunta innecesaria: 2. P131 turno 10, el 2TB sale ambiguo; P133/7 turno 3, pregunta cuántas notebooks y a dónde.
- Mal: 19.

Los pedidos de un solo turno andan; lo que falla es la charla. Casi todo cae en siete clases, y cada una tiene arreglo
sin agrandar el sistema.

## Las siete clases, con sus turnos

| Clase | Turnos | Dónde vive | Arreglo |
| --- | --- | --- | --- |
| Preguntas por el catálogo: qué tenés, cuántos tipos, seis categorías, más variedad | P123 t1 y t2, P133/7 t2 a t5, P133/5 t2 a t5, P136 t6 | lectura y respuesta | un campo listar en el grupo; sin rubro, el código lista los rubros que hay; con rubro, cuántos modelos y cuáles |
| El total o el resumen del pedido: cuánto llevo, total actualizado, te pedí algo más | P131 t5, t8 y t9 | lectura y respuesta | un campo resumen; el código muestra el pedido de la memoria con su cuenta |
| Respuesta vacía | P123 t5, P131 t8 y t9, P136 t3 | respuesta | si no hay nada que decir, una línea de atención por código |
| Lo ya ofrecido: de las que mencionaste la más económica, uno intermedio | P123 t4, P133/7 t7 | lectura y memoria | un campo de_lo_ofrecido y el orden medio; el código elige entre lo ofrecido; la memoria guarda lo último que miró |
| El mismo producto sumado dos veces | P131 t4 | memoria | si el id ya está en el pedido, se reemplaza, no se duplica |
| Nombre y dirección sin anotar | P123 t5 | lectura y memoria | datos del cliente en el formulario; la localidad pasa a destino del pedido |
| Valores literales que no matchean: partes de aluminio, 980 2TB contra 980 PRO | P133/7 t8, P131 t10 | respuesta | el valor se reduce a su palabra clave; la capacidad no cuenta como palabra del modelo |

## Lo que salió bien

Agregar productos turno a turno, el G203 negro, el K380, el SSD y las memorias; la garantía del G203 con el dato de la
ficha; el iPhone con Android, que no se vende, con la alternativa; el medio de pago que no figura; la derivación a una
persona; el origen por la FAQ.

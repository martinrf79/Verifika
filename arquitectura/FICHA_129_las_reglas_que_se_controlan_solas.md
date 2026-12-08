# FICHA 129 — LAS REGLAS QUE SE CONTROLAN SOLAS, SOBRE TODO LO GRABADO (8-dic-2026)

Ok de Martín, 8-dic. Sigue a la FICHA 128 y al recorrido de `banco_pruebas/formulario/recorrido/`.

## 0. De dónde sale

La lectura de Luna está casi cubierta: en la inspección del 7-dic, de 62 fallas unas 10 necesitaban lectura nueva; en la
tanda 1 del recorrido, 3 de 13. Lo que falla es lo que hace el código después de la lectura, `respuesta.py`. Revisar a
mano mensaje por mensaje no escala y cada arreglo se mide contra un caso. Esta ficha pasa a medir cada arreglo contra
todo lo grabado, sin modelo, y deja a mano solo lo gris.

Decisión de Martín, 8-dic: el bot de producción de hoy y sus configuraciones se van a usar muy poco; el modelo de
producción pasa de Gemini a Luna. Lo que pasa a producción es el arnés del formulario, `arquitectura/ARNES.md`.

## 1. Los cinco pasos

1. **Las reglas.** Controles que toda respuesta cumple, contra la fuente, sin oros escritos antes: todo producto
   nombrado existe; todo precio es el de la fila; las cuentas cierran recalculadas; nada ofrecido choca en
   compatibilidad, `app/core/compatibilidad.evaluar_par`; no se anota un medio que la FAQ no toma; la respuesta no se
   contradice; no se repregunta lo que ya se contestó. Se reusa `app/core/flujo/verificador.verificar`, que caza el
   99,3% de las alucinaciones inyectadas, y se le suma solo lo que no mira.
2. **Sobre todo lo grabado.** Las reglas corren sobre las unas 2.300 lecturas de `banco_pruebas/formulario/grabado/`.
   Cada cambio de código se mide en segundos. A mano, solo lo que las reglas marcan como gris.
3. **Las tres lecturas convergen.** Las lecturas del mismo mensaje tienen que dar la misma respuesta, o la misma
   pregunta. Donde no, el código depende de cómo leyó Luna, y se arregla en la operación. Además, cada lectura se
   perturba a propósito, un sinónimo, un campo vacío, un orden cambiado, para probar que el código aguanta.
4. **Charlas generadas.** `generador.py` pasa de pedidos sueltos a charlas de varios turnos: agregar, cambiar, quitar,
   destino, pago, confirmar, con el estado correcto de cada turno calculado por código. Necesita una corrida de Luna,
   unos 20 centavos, que corre Martín con Claude Code.
5. **El pase.** El arnés reemplaza el camino vivo, sin dos caminos al lado; se vuelve con git. Antes del deploy, una
   corrida con Luna confirma, y Martín da el ok.

## 2. El orden: piloto primero

1. Piloto: las reglas sobre los 9 mensajes de la tanda 1, que ya están revisados a mano. Se corren sobre el código de
   antes de los arreglos, commit `97f8996`, y tienen que marcar las 13 mal que se encontraron a mano; y sobre el de
   ahora, y no marcar las que quedaron bien. Si no las cazan, se corrigen las reglas antes de seguir.
2. Los 100 del recorrido, los 300 procesos.
3. Las 2.300 lecturas grabadas.
4. Las tres lecturas convergen, y las perturbadas.
5. Las charlas generadas, con la corrida de Luna.
6. El pase.

Si el piloto no caza lo que se encontró a mano, no se sigue: se vuelve a la revisión a mano del recorrido.

## 3. Dónde vive

- Las reglas: `banco_pruebas/formulario/reglas.py`, sobre las salidas de `recorrido.py`.
- Lo arreglado queda congelado en `tests/test_recorrido.py`, sobre las tres lecturas de cada mensaje.
- El número de cada corrida va al commit, no a un documento.

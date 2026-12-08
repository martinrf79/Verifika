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

## 4. Dónde quedó, cierre del 8-dic

Hecho, cada cosa en su commit de `git log`:

- Piloto: `reglas.py --piloto` caza sobre el commit 97f8996 las 15 fallas que la revisión a mano encontró en la
  tanda 1, más una que se le escapó.
- Paso 2: `reglas.py --todo` corre once reglas sobre las 2.298 lecturas grabadas, sueltas y charlas: 0 mal.
  Congelado en `tests/test_recorrido.py::test_las_reglas_sobre_todo_lo_grabado_no_marcan_nada`.
- Paso 3, a medias: las tres lecturas de cada G dan la misma respuesta en 241 de 300, antes 181. En los 30 reales,
  9 de 30. Medido con el guion de la sección 5.
- La fuente: el material vaciado, estaba puesto por rubro. Subido y cargado en producción por Martín el 8-dic.
- Martín, 8-dic: juegos y gamer son gaming en el uso; aparte de, además de, excepto, salvo sacan rubros de la lista.

Ojo: que las reglas den 0 no quiere decir que todo esté bien. Solo controlan las clases que ya se vieron. Las clases
nuevas salen de mirar a mano las respuestas que no convergen.

## 5. Los pasos para la sesión nueva, en orden

Antes de nada: `git pull`, leer el bloque 0 de `CLAUDE.md`, esta ficha y `PENDIENTE.md`. Instalar con
`pip install -r requirements.txt`. Todo corre sin modelo y sin embeddings, salvo el paso D.

**A. Confirmar el punto de partida, dos minutos.**

    python3 -m pytest -q tests/test_recorrido.py
    python3 banco_pruebas/formulario/reglas.py --todo

Tienen que dar 14 pasan y 2.298 procesos con 0 mal. Si no, algo cambió: se mira `git log` antes de seguir.

**B. Terminar el paso 3: lo que no converge.** Medir con este guion, desde `banco_pruebas/formulario/`:

    python3 - <<'X'
    import sys, json; sys.path.insert(0, '.')
    import respuesta as R, recorrido as RC
    for grupo in (("RA1", "RA2", "RA3"), ("G1L1", "G1L2", "G1L3")):
        L = [{d["clave"]: d["formulario"] for d in RC._grabado(c)} for c in grupo]
        for k in L[0]:
            ts = [R.armar(l[k])["texto"] if l.get(k) else "" for l in L]
            if len(set(ts)) > 1:
                print(grupo[0], k)
    X

Por cada mensaje que sale, se comparan los bloques de las tres respuestas, partidos por renglón en blanco, y lo que
leyó Luna en cada una, con `recorrido.py --ver`. Se separa en dos:

1. Luna leyó lo mismo con otras palabras, y el código respondió distinto: es del código. Se arregla en la operación
   donde vive, se congela en `tests/test_recorrido.py` con las tres lecturas, y si la clase puede volver, se suma
   una regla a `reglas.py` que la cace. Ejemplos ya hechos: la garantía por línea o por tema, la marca dicha como
   condición o como nombrado.
2. Luna leyó distinto, un destino que falta, un tope que cambia: es del modelo. Se anota la clase en esta ficha,
   sin tocar código.

Después de cada arreglo: `reglas.py --todo` en 0, la batería entera con `python3 -m pytest -q`, y el número de
convergencia al commit.

**C. Lo que sigue abierto de la FICHA 128**, mismo método: K16 y K21, las correcciones parciales del pedido; C52 t2,
"y ese cuánto" nombra lo que no mostró; P129 t3 y C18, la localidad dicha que no cotiza; C50 t1, comparar dos.

**D. Paso 4, las charlas generadas.** `generador.py` arma hoy pedidos sueltos con su oro calculado por código. Se le
suma un modo de charla: de un pedido generado, de tres a cinco turnos que agregan, cambian una cantidad, quitan,
dan destino, pagan y confirman, cada turno con el estado correcto del pedido calculado por código desde la fuente. Se
generan unas 50 charlas con semilla fija, a `casos/C1.json`. Luna las lee con la clave del banco, unos 20 centavos;
la corrida la hace Martín con Claude Code, con un comando que se le pasa por escrito. Después, sin modelo, se arma
cada turno con `respuesta.armar` y se compara el estado contra el calculado: el pedido, las cantidades, los destinos
y el pago. Las fallas van por el mismo método de B.

**E. El pase**, solo con el ok de Martín: el arnés reemplaza el camino vivo, y se vuelve con git. Antes, una corrida
con Luna confirma.

Reglas que no se olvidan: un arreglo por clase, nunca por caso; sumar una palabra a una lista o cambiar un umbral se
consulta con Martín; un push que toca `data/` o `app/` deploya y lo sube Martín desde su Cloud Shell, en `~/verifika`.

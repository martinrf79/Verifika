# FICHA 130 — EL ARTÍCULO AL TECHO, EL CONTROL DE LA LECTURA Y LA LISTA CERRADA (9-dic-2026)

Sigue a la FICHA 129. Es el plan de la sesión que viene. Se lee entera antes de tocar código.

## 1. Dónde quedó, 9-dic

Todo sin modelo, sobre lo grabado, con el código de `main`:

| Control | Comando | Número |
| --- | --- | --- |
| Tests del recorrido | `python3 -m pytest -q tests/test_recorrido.py` | 20 pasan |
| Batería entera | `python3 -m pytest -q` | 605 pasan, 15 xfail |
| Las once reglas | `python3 banco_pruebas/formulario/reglas.py --todo` | 0 mal en 2.298 |
| El artículo, todas las líneas | `python3 banco_pruebas/formulario/articulo.py G1L1 G1L2 G1L3` | 562, 561 y 563 de 571 |
| El techo del código, con la lectura de Luna bien | `python3 banco_pruebas/formulario/articulo.py --techo G1L1 G1L2 G1L3` | 542 de 543, 547 de 547, 546 de 547 |
| Convergencia de las tres lecturas | el guion de la sección 6 | 245 de 300 G, 9 de 30 reales |
| Recorrido a mano, mensajes 10 a 19 | `recorrido/REVISION.md` y esta ficha | 26 de 30 procesos bien |

La prueba del contexto ideal, `banco_pruebas/formulario/contexto_ideal.py`, corridas CI1 a CI3: con toda la fuente de sus
rubros en una llamada, Luna contesta bien 14 de 18. Razona bien recomendación y compatibilidad; falla en las cuentas.
Conclusión que se usa: Luna elige, el código cuenta.

Lo que queda mal en los reales es una sola clase: condiciones que no son columna. Mouse que no haga ruido, alternativa con
cancelación de ruido, micrófono que no tome el teclado, placa y fuente para una PC dada. Va a la lista cerrada, paso A.

## 2. Las estaciones y su dueño. Un arreglo vive solo en la estación de su clase

| Estación | Qué hace | Dónde vive | Quién decide |
| --- | --- | --- | --- |
| E1 Lectura | el mensaje a grupos con su pedazo, rubro, cantidad, condiciones, destinos | `formulario.py`, esquema en `lectura.py` | Luna |
| E2 Control de la lectura | tope o mínimo ajeno se saca y se pregunta; capacidad dicha se recupera del pedazo | `lectura.control_de_lectura` | código |
| E3 Reparto | unidades a destinos, dudas de reparto | `lectura.resolver` | código |
| E4 Condiciones | condición a filtro de columna, o aparte si no es columna | `respuesta.filtros_de`, `_valor_de_la_tienda`, `_raiz` | código |
| E5 Artículo, dato 2 | quién es lo nombrado y qué fila se elige | `respuesta.identidad`, `resolver_linea`, `_capacidades_dichas` | código |
| E5b Lista cerrada, nueva | elegir entre candidatos cuando la condición no es columna | `banco_pruebas/formulario/eleccion.py`, a crear | Luna, de una lista que arma el código |
| E6 Armado | bloques de texto, lo que la ficha dice y no dice | `respuesta.armar`, `_ya_dicho` | código |
| E7 Cuentas | subtotales, envío por provincia, descuento, total | `respuesta._bloque_cuentas`, `_envio` | código, siempre |
| E8 Pregunta | una sola, al final | `respuesta._pregunta` | código |

## 3. Reglas para que los arreglos no se pisen

1. Un arreglo por clase de error, nunca por mensaje, y en la estación dueña de la tabla de arriba.
2. Antes de cada commit, los cinco controles de la sección 1. Ninguno baja: si baja, el arreglo no queda.
3. Cada arreglo queda congelado en `tests/test_recorrido.py`, sobre las tres lecturas del mensaje.
4. Los pisos de los tests se suben cuando el número sube; nunca se bajan.
5. Lo grabado no se reescribe. Lo que cambia la lectura se mide releyendo en memoria, como `articulo._formulario`.
6. Sumar una palabra a una lista, un sinónimo o cambiar un umbral se consulta con Martín.
7. Un módulo nuevo lleva un nombre que no exista en el repo: `dato2.py` chocó con `banco_pruebas/flujo/primeros/dato2.py`.
8. E5b se llama solo desde `resolver_linea` y solo cuando la línea tiene aparte sin columna. Lo que elige vuelve como
   `elegidos`, igual que E5, y desde ahí todo sigue por el mismo camino: E6, E7, E8 no cambian.
9. Las cuentas nunca las escribe el modelo.

## 4. El orden de trabajo

**A. La lista cerrada, E5b.**

1. `eleccion.py`: por cada línea con aparte sin columna, los candidatos son todas las filas del rubro que cumplen los
   filtros de columna, con stock, con nombre, tags, descripción, características y fichas.
2. Una llamada a Luna por línea, con esquema estricto armado en cada llamada: un enum con las claves de los candidatos
   más `ninguno_lo_asegura`. Devuelve de una a tres claves y un renglón de por qué. No puede nombrar otra cosa.
3. Lo que elige se graba en `grabado/E1.jsonl`, clave del mensaje, lectura y línea, para que los tests corran sin modelo.
4. `resolver_linea` usa lo grabado si existe; si no hay grabado, sigue como hoy.
5. Corrida sobre los 30 reales por sus tres lecturas. Costo esperado: centavos. Medir a mano D004, D035, D012, D006, D017.
6. Meta del paso: los 30 reales a 27 o más bien, con cero inventos.

**B. El banco grande de primeras respuestas.** `banco_pruebas/flujo/primeros/`: `examen.json` 300, `reales.json` 52,
`largos40.json` 40. Una corrida de lectura de Luna con el arnés de tres lecturas sobre los 392, a `grabado/P1.jsonl`,
unos 40 centavos. Se adapta `formulario.mensajes` para que lea esos archivos, sin copiar los mensajes.

**C. El loop por tandas sobre los 392.** Cada vuelta: reglas y convergencia automáticas; a mano solo lo que las reglas
marcan y lo que no converge; arreglo por clase en su estación; los cinco controles; push; el número al commit. Corte:
techo del código arriba de 99 por ciento y reales arriba de 90. Si dos vueltas seguidas no suben, se frena y se avisa.

**D. Repregunta por fuente.** Cuando la ficha no tiene el dato, se dice y se ofrece lo más cercano, una sola pregunta. Lo
que falta en la fuente se anota en `papeles/` como lista para Martín: el patrón del micrófono, la poca luz, los dpi.

**E. Memoria.** Las charlas de varios turnos, FICHA 129 paso D, recién con C cumplido.

**F. El pase**, con el ok de Martín.

## 5. Cómo se sube a main desde el chat

1. Se trabaja en una copia de `origin/main`: `git worktree add /tmp/wt origin/main`, se copian los archivos, se commitea.
2. `git format-patch -1 --stdout` y se sube con el conector de GitHub a `archivo/parches/<nombre>.patch` en `main`.
3. El workflow `aplicar_parche.yml` lo aplica con `git am`, lo saca y dispara el deploy al final, aunque el cambio sea solo
   de banco: el bot queda igual.
4. Unos 80 segundos después se confirma con `git fetch` y `diff` que los archivos de `main` son los probados.
5. Los `.md` se suben directo, no deployan.

## 6. Guion de la convergencia, desde `banco_pruebas/formulario/`

    python3 - <<'X'
    import sys; sys.path.insert(0, '.')
    import respuesta as R, recorrido as RC
    for grupo in (("RA1", "RA2", "RA3"), ("G1L1", "G1L2", "G1L3")):
        L = [{d["clave"]: d["formulario"] for d in RC._grabado(c)} for c in grupo]
        no = [k for k in L[0] if len(set(R.armar(l[k])["texto"] if l.get(k) else "" for l in L)) > 1]
        print(grupo[0], "convergen", len(L[0]) - len(no), "de", len(L[0]))
    X

## 7. Dos caminos que se pueden sumar a este

**Camino 1, la capa semántica de la tienda.** El modelo no busca ni escribe consultas: elige métricas y dimensiones de un
vocabulario cerrado, y un motor arma la consulta de forma determinista. En el benchmark de dbt de 2026 llega a 98 y
100 por ciento donde la capa cubre la pregunta. Para Verifika: una pasada única con un modelo enriquece cada producto con
etiquetas verificables, silencioso, para streaming, para poca luz, compatible con, que pasan a ser columnas. En tiempo
de respuesta todo vuelve a ser E4 y E5 por código, rápido y sin llamada extra. Sirve para cualquier tienda: es un paso
de la carga de la fuente.

**Camino 2, generar y verificar, LLM-Modulo.** El modelo propone la respuesta entera con el paquete completo, como en el
contexto ideal, y un conjunto de verificadores por código la controla: existencia, precio, stock, cuentas, compatibilidad,
lo prometido. Si un verificador marca, se le devuelve la crítica al modelo y propone de nuevo, hasta un tope de vueltas;
si no pasa, sale la respuesta del código. El verificador de hoy caza el 99,3 por ciento de las alucinaciones
inyectadas: es la base. Es el camino donde el sistema razona: recomendación, comparación y compatibilidad las hace el
modelo y la garantía la pone el código.

Los dos se combinan con el plan: el camino 1 achica lo que llega a la lista cerrada y el camino 2 envuelve la respuesta
final.

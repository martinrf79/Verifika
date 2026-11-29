# FICHA 114 — LA INTERPRETACION POR TURNO CON LA CHARLA Y LA FICHA DEL PEDIDO (29-nov-2026)

Se lee entera antes de tocar nada. Viene de la FICHA 113. Lo hecho, en `git log` del 29-nov. El objetivo de esta
etapa, de Martin: que el sistema interprete lo que pide el cliente, como capa 1, antes de pensar en la respuesta.

## 1. Lo que se midio el 29-nov y que decidio el camino

1. **La separacion literal, el s3, no da mas.** Sobre 80 mensajes cortos congelados, 238 de 240 corridas bien. Sobre
   40 mensajes largos escritos para ser dificiles, 96 de 120: no junta productos ni pierde nada, pero corta "y otro para
   la casa de mi vieja" sin la palabra router. Agrupar, el g1, y el s3 con a que fragmento pertenece cada uno, el s4,
   arreglan eso pero juntan productos distintos: peor. Todo en `banco_pruebas/flujo/primeros/congelado_criterio.md`.
2. **Traducir un fragmento suelto pierde la referencia.** Con la lista cerrada entera, Luna con el mensaje completo
   hace la mitad de los errores graves que sin el. Haiku 5.5 inventa conceptos; Terra acierta un poco mas que Luna a
   nueve veces el costo. `banco_pruebas/flujo/jerga/traducir_criterio.md`.
3. **El diagnostico de las 26 charlas, la vara del bot:** 57 de 75 turnos bien. De los 18 que fallan, 9 fallan porque
   la llamada 0 del bot interpreta el mensaje solo, sin la charla: "el G305 no me convence, el otro tiene stock?" queda
   "el otro". 6 son de memoria y cambios de opinion, K20 y K21. Uno es tema, uno orden y uno redaccion. C43 parecia de
   interpretacion y es del dato: "y ese es inalambrico?" es el K120, y el bot no encontro la conexion.
4. **La interpretacion por turno**, `banco_pruebas/flujo/ficha/interpretar.py`: una sola llamada recibe el mensaje, la
   charla anterior y la ficha del pedido que devolvio ella misma el turno anterior, y devuelve la ficha actualizada,
   atada por esquema a `jerga/encargo.json`, con citas literales que el codigo verifica. Leidos a mano los 75 turnos,
   `ficha/interpretar_criterio.md`:

| Motor | Bien | Error | Dudoso | Mediana | p90 | Costo de los 75 |
|---|---|---|---|---|---|---|
| Luna, pensando bajo | 69 | 4 | 2 | 3,00 s | 4,59 s | 4,7 centavos |
| GPT 6.1 Terra, pensando bajo | 67 | 8 | 0 | 3,33 s | 4,88 s | 42,8 centavos |

   Ninguna cita falsa. De los 9 turnos que el bot falla por interpretar sin la charla, Luna resuelve 7. K20 y K21, con
   sus cambios de opinion, quedan bien en la ficha. Lo que sigue mal: "y teclados?" despues de "un mouse que no sea
   Genius ni Logitech" no lleva la condicion al teclado, dos turnos de K17, igual en Terra; "si te llevo dos me haces
   precio?" a promociones en vez de mayoristas; "me llevo un G305" con cantidad 0.

## 2. La pieza: que es y que no es

- **Es la capa 1:** que quiere el cliente, con la charla. Devuelve la ficha del pedido, los productos con id estable,
  rubro, modelo nombrado, cantidad, destino, conceptos, condiciones en sus palabras y estado, pedido o consultado o
  descartado; lo que vale para todo el pedido; y lo que hace este turno, con a que productos se refiere, orden, temas,
  campos, duda y citas.
- **No busca en la tienda, no pone precios ni redacta.** Eso sigue siendo del codigo y de los nexos.
- **La ficha es la memoria del pedido.** Cada turno la recibe y la devuelve entera. El codigo verifica las citas y que
  cada id exista; un cambio de opinion es un producto que pasa a descartado y otro que entra.

## 3. Lo que sigue, en orden

1. **El paso 3: cablearla en el bot en lugar de la llamada 0.** Archivos: `app/core/flujo/nuevo/llamada0.py`, que hoy
   pide el v7 sobre el mensaje solo, y `nuevo/turno.py`, que arma las lineas para los nexos. La ficha del turno
   reemplaza a las lineas: cada producto pedido o consultado con su rubro, nombrado y condiciones pasa a los nexos; el
   orden, los temas y los campos del turno tambien. La ficha se guarda en `memoria_agente`. Antes de tocar `app/`, se le
   dice a Martin que archivos cambian, que se rompe y como se vuelve con git; el push deploya.
2. **Medir con la vara:** `tests/test_flujo_nuevo.py` sin modelo con la ficha grabada, y `segunda.py --correr` con el
   modelo. Se espera subir de 57 a unos 64 turnos: los 7 de interpretacion. Si no sube, se lee turno por turno cual capa
   de abajo no usa lo que trae la ficha.
3. **La clase que queda:** la condicion que el cliente dijo para un producto y que sigue valiendo para el siguiente,
   K17. Se corrige en el prompt para la clase, no para el caso, y se mide sobre los 75.
4. **La confirmacion solo con duda:** cuando la ficha trae duda, el bot pregunta en una linea antes de buscar.
5. **Sobre charlas nuevas, no las 26:** las de produccion, `banco_pruebas/produccion.py`, y las de la FICHA 91. Las 26
   ya se usaron para escribir el prompt.

## 4. Lo que no se vuelve a probar

- Separar con otro prompt literal, agrupar o encadenar fragmentos: medido el 29-nov.
- Haiku 5.5 para interpretar: inventa. DeepSeek V4 Pro: 12 s de mediana y sin saldo.
- Terra en lugar de Luna: no interpreta mejor y cuesta nueve veces mas.
- El agente de la FICHA 83: Martin, 27-nov, no se vuelve a el.

## 5. Los comandos

    python3 banco_pruebas/flujo/ficha/interpretar.py luna --correr [C44 ...]   # la interpretacion, grabada
    python3 banco_pruebas/flujo/ficha/interpretar.py --ver [C44 ...]           # cada turno con lo de cada motor
    python3 banco_pruebas/flujo/segunda.py s2                                 # la vara del bot, sin modelo
    python3 banco_pruebas/flujo/primeros/separar_congelado.py largos40.json   # la separacion de los 40 largos

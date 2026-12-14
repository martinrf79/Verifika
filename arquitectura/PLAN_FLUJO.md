# Plan del flujo entero de Verifika

14-dic-2026. Es un documento, no toca código ni producción.

Sale de leer enteras las fichas 30 a 133 que están en el repo, más ESTADO_FICHA, PLAN_CAPAS, DIAGRAMA_FLUJO y RESULTADO_PRUEBAS_14DIC. Cada afirmación cita su ficha y su número. Donde dice "sin medir", no hay número que la respalde.

Tipos de número:
- **reales:** charlas o mensajes reales de WhatsApp o de producción.
- **escritas:** charlas escritas por ustedes o por un modelo.

## 1. Lo que dicen meses de fichas, en cinco hechos

1. **Ninguna arquitectura se comparó contra otra con la misma vara de charlas reales.** Pasó así:
   - El agente con herramientas dio 74 de 75 en escritas y 80 de 113 turnos, el 71 por ciento, en las 42 charlas reales. Fichas 83, 87 y 91.
   - La ficha 126 dice que la arquitectura cambió casi cada semana desde el 25-oct sin un número comparable.
   - La ficha actual nunca se corrió sobre esas 42 reales. Solo se corrió sobre las 9 charlas fijas, con 6 de 9 bien. RESULTADO_PRUEBAS_14DIC.
2. **Lo escrito siempre da mejor que lo real.** Fichas 75, 101, 110, 111 y 126. Por ejemplo, la reserva escrita dio 24 de 24 y siete charlas reales dieron 9 de 21. Ficha 75.
3. **Donde el dato lo pone el código, no hay errores.**
   - Cero montos o ids inventados en 240 turnos. Ficha 122.
   - Cero errores donde el código puso el dato. Ficha 132.
   - Todos los errores nacieron en algo que Luna decidió o escribió como dato. Fichas 132 y 133.
4. **El código que lee palabras del cliente no generaliza.** Lo mismo con léxicos, listas de frases y guardas por palabras. Fichas 49, 55, 56, 116, 117, 118 y 133. Las listas de frases fracasaron tres veces: con 4, con 18 y con 46 nodos. Ficha 49.
5. **El pedido se pierde cuando Luna lo reescribe entero en cada turno.**
   - Fichas 82 a 89 y 131.
   - Hoy: el mismo primer mensaje salió bien 2 de 5 veces, y K20 termina con 3 memorias. RESULTADO_PRUEBAS_14DIC.
   - Cuando Luna manda operaciones y el código las aplica, la memoria dio 36 de 38 turnos, contra 13 de 38 del arnés. Ficha 131, sobre 8 charlas nuevas, sin decir si son reales.

## 2. El orden fijo del turno

Cada etapa tiene un dueño, una entrada y una salida. Ninguna etapa escribe el dato de otra.

| Etapa | Dueño | Recibe | Devuelve | Respaldo |
|---|---|---|---|---|
| 1. Canal y puerta | código | mensaje de WhatsApp | mensaje limpio | existe hoy |
| 2. Cargar memoria | código | Firestore | estado del pedido como datos y lista numerada de lo mostrado | fichas 69, 71, 111 |
| 3. Interpretar | Luna, una llamada | mensaje, charla y estado | operaciones cerradas contra el estado | fichas 114, 124, 131 |
| 4. Aplicar | código | operaciones | estado nuevo, o una repregunta | fichas 86, 111, 131 |
| 5. Buscar y elegir | código con herramientas | lo pedido | filas de la tienda, orden y "no hay" | fichas 109, 122 |
| 6. Cuentas | código | estado y filas | montos, envíos, pago | fichas 60, 69, 132 |
| 7. Redactar | Luna escribe, el código llena | bloques del código | texto con huecos llenos | fichas 132, 133 |
| 8. Guardar memoria | código | estado y lo mostrado | Firestore | ficha 111 |

### Las reglas de cada etapa, con su respaldo

**Etapa 3, interpretar.**
- **Una llamada con la charla, no fragmentos sueltos.** Separar el mensaje pierde la referencia. Con la charla, la llamada dio 69 de 75, en escritas. Fichas 114 y 115.
- **Salida en operaciones con valores cerrados en el esquema, no en el prompt.**
  - Donde la herramienta tiene valores cerrados, Luna acierta; donde escribe libre, se rompe. Ficha 124.
  - La lista cerrada por rubro existe desde el commit 7e65118. Hoy deja afuera el origen, y por eso las 9 charlas dicen "no encontré que no sea China". RESULTADO_PRUEBAS_14DIC.
- **Toda lista cerrada lleva una salida "otro" o "ninguno".** Sin ella, Luna fuerza lo más parecido. Fichas 76, 78 y 83.
- **Ante la duda, repregunta.** Repreguntar vale como acertar. Fichas 89 y 117.
- **Sin guardas por palabras en el código.** Hoy las guardas pelean contra cambios correctos. Ficha 133.

**Etapa 4, aplicar.**
- **Luna nunca reescribe el pedido entero.** El código aplica cada operación y ninguna función saca un tramo sin anotarlo. Con la ficha por tramos se perdieron 0 de 109 datos reales, contra 9 sin ficha. Ficha 111.
- **El reparto de un producto entre destinos, "el resto" y el total cuando cambia el pedido son del código.** Ningún modelo lo hizo con ningún formato. Fichas 67 y 70.

**Etapa 5, buscar.**
- **El orden se calcula sobre todo el rubro, no sobre los candidatos.** Las ofertas equivocadas bajaron de 16 a 4. Ficha 109.
- **Un vacío del buscador nunca se dice como "no tenemos".** Fichas 60, 65 y 66.
- **Problema abierto: lo que la tienda no vende.** Cae en el rubro más parecido, y es cerca de la mitad de lo falso. Ficha 110. Los embeddings no lo separan y ningún umbral sirve. Fichas 94 y 103. **No hay solución medida.**

**Etapa 7, redactar.**
- **Luna escribe la frase y el código pone los datos.** Medido en la ficha 132.
- **El control no puede ser todo o nada.** Hoy tira respuestas buenas. Ficha 133. Cómo hacerlo parcial: **sin medir**.

**Los nexos entre etapas.** Cada unión se prueba aparte, con entradas grabadas, antes de probar el modelo, porque la falla de D004 vivía entre dos piezas. Fichas 115 y 117.

## 3. Cómo se mide, siempre igual

1. **Una vara única: las 42 charlas reales de banco_pruebas/examen_real**, 113 turnos.
   - Cada corrida pasa por el flujo entero, como un mensaje de WhatsApp.
   - Se corre tres veces, porque la variación de Luna pesa tanto como cualquier cambio. Fichas 117 y 122.
2. **Dos números por corrida:** turnos bien, y turnos que dicen algo falso. Ficha 110.
3. **Una reserva de charlas reales que nadie mira.** Cada muestra se gasta al mirarla. Ficha 106.
4. **Una variable por corrida.** Cambiar dos cosas a la vez impidió saber qué movió el número. Fichas 63, 64, 70 y 82.
5. **Un cambio entra solo si no rompe un turno que andaba.** Fichas 63 y 91.
6. **Si dos arreglos seguidos de una etapa no mueven la vara, ese camino se para y se dice "no se podrá".** Ficha 58.

## 4. El orden de trabajo

Cada paso que toca código necesita tu ok, y nada va a producción sin tu ok.

1. **Arreglar la sonda.**
   - sonda_turno no importa, porque busca app.core.numeros, que ya no existe.
   - flujo_entero solo corre sus 9 charlas fijas; tiene que poder correr las 42 reales.
   - Es código de la sonda, no del bot.
2. **Medir la ficha actual sobre las 42 reales, tres veces.** Esa es la base. Se compara con el 80 de 113 del agente del 3-nov.
3. **Etapas 2, 4 y 8: memoria por operaciones.** Es donde más se pierde hoy: 2 de 5, y en la ficha 131 las corridas coincidieron en el pedido en 21 de 40 vueltas reales.
4. **Etapa 3: el origen y lo que falte en las listas cerradas, con la salida "ninguno".**
5. **Etapa 7: redacción con bloques y control parcial.**
6. **Etapa 5: lo que la tienda no vende.** Va último, porque no tiene camino medido.

## 5. Lo que este plan no promete

- **Ningún camino pasó del 71 por ciento por turno en charlas reales.** Ficha 91. Con 70 por ciento por turno, una charla de cuatro mensajes sale entera bien una de cada cuatro. Ficha 108.
- **Luna no es estable entre corridas.** Fue estable el 74 por ciento de las veces. Ficha 122. Las tres lecturas convergen en 9 de 30 reales. Ficha 130.
- **Las condiciones que no son columna de la tienda siguen abiertas.** Ficha 130. La condición libre dio 19 de 20 en frases nuevas. Ficha 131.
- **No se sabe todavía si la ficha actual le gana al agente.** Lo dice el paso 2.

## 6. Ya descartado, no volver a proponer

Cada punto con la ficha donde se descartó.

- **Traducir todo antes de buscar:** 65 y 87.
- **Listas de frases o léxico en el código:** 49, 56 y 116 a 118.
- **Jev en todos los mensajes:** 75 y 93.
- **Umbral de embeddings para lo no vendido:** 94 y 103.
- **Separar el mensaje por código:** 104.
- **Cambiar a un modelo más grande para interpretar:** 74, 115 y 125.
- **Voto entre lecturas:** 131.
- **Vara automática con oro:** 132 y 133.
- **Taxonomía de Shopify:** 95.
- **Verificador por paráfrasis:** 82.
- **Producto por id:** 84.

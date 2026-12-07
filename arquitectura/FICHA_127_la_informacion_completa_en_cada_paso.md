# FICHA 127 — LA INFORMACIÓN COMPLETA EN CADA PASO, CON EL INSPECTOR (7-dic-2026)

Se lee antes de proponer. Viene de la sesión del 7-dic con Martín: revisión a mano de M1, M2, M3 y V1, las 58, J y K,
por el arnés del banco, `banco_pruebas/formulario/`. Retoma el diseño de la FICHA 119 y la regla de la FICHA 124.

## 1. Lo que se sabe y no se discute

- El objetivo no cambia: que el bot venda y no alucine. Puede repreguntar o decir que no tiene el dato.
- El modelo no es el límite. FICHA 115: Luna, Sonnet 5.5 y Terra dieron lo mismo. FICHA 121: con la información
  perfecta, Luna acierta 35 o 36 de 36. Lo que falta es información correcta en cada paso.
- FICHA 124: donde el modelo elige entre valores cerrados de la tienda, acierta; donde escribe libre, se rompe.
- La atadura es por la API: salida estricta con esquema. Desde el 7-dic, en las columnas de valores cerrados la lectura
  solo puede escribir un valor de la tienda: "para viciar" sale Gaming. Con Gemini falta confirmar que la respete.
- Martín, 7-dic: Luna puede ir a producción. Más adelante se puede medir un modelo más rápido por OpenRouter.
- Medido el 7-dic, a mano: charlas reales unos 35 de 40; las 58, J y K unos 108 de 138, y con el código de ese día sobre
  las mismas lecturas unos 122. Detalle en `banco_pruebas/formulario/REVISION_V1.md`.

## 2. El turno, paso por paso

1. **Lectura**, como hoy: tres Luna en paralelo, razonamiento bajo, 5,6 segundos de promedio en RA3.
2. **Información 2**, solo código, menos de medio segundo. Por cada pedido del cliente:
   - candidatos por filtro literal: precio, marca, color, "que no sea";
   - embeddings solo para lo que no es columna: "menos partes chinas", "algo parecido"; los vectores de los productos
     ya están, falta el de la frase, una llamada para todas;
   - compatibilidad con `buscador.compatibles`, que usa la función del bot vivo;
   - de cada candidato, la ficha con las columnas que importan, su significado y unidad, de `columnas.json`, y lo que el
     código ya sabe: cumple, no cumple, la ficha no dice.
3. **Elección**, Luna con razonamiento medio o alto, solo si el código la dispara: ambiguo, no encontrado,
   compatibilidad, condición, preferencia libre, referencia a la charla, lecturas en desacuerdo. Devuelve, atado:
   el dato 1, ids solo entre los candidatos; el dato 2, cada condición con veredicto y columna; la duda si no alcanza.
   El código verifica cada cita contra la fila.
4. **Redacción**, código: los datos en frases fijas desde el dato 1 y el dato 2, como `respuesta.armar`.
5. **Venta**, Luna: ordena y vende sin cambiar ningún dato. Es la que hace vender. El verificador la controla; si marca,
   sale la del código.
6. **Memoria**: el pedido, lo ofrecido, lo último mostrado, lo propuesto, las condiciones vigentes, lo que preguntó el
   cliente, sus datos y, nuevo, su equipo: "mi PC tiene DDR5".

## 3. El inspector

Corre después de cada turno, en el banco primero. Reglas fijas, sin modelo:

- cada cosa pedida tiene producto o un motivo dicho;
- cada condición se aplicó, se informó o se dijo que no hay dato;
- cantidades y destinos suman lo que dijo el cliente;
- cada número del texto sale de una fila de la tienda o de las cuentas;
- ningún producto, medio de pago ni dato existe si no está en la tienda;
- el pedido cambió solo por lo que eligió el cliente.

Cada falla con su clase: faltó información, entendió mal, olvidó, inventó. Claude revisa a mano solo lo marcado.
Ejemplo, K20 turno 1: "menos partes chinas" quedó suelto aunque existe la columna origen; la lectura inventó el medio de
pago "presupuesto"; dos destinos quedaron sin unidades.

## 4. Lo que no retrocede

Cada turno revisado a mano y aprobado se congela con su grabación en `tests/test_charla_memoria.py` y se vuelve a jugar
gratis en cada cambio. Si un cambio rompe uno, no entra. No es oro escrito antes: son respuestas reales aprobadas.

## 5. El orden

1. El inspector sobre lo grabado: M3 y V1.
2. La información 2, solo código, probada con lo grabado.
3. La elección en el banco; corrida de V y M con la elección prendida y apagada.
4. La venta con el verificador sobre la redacción del código.
5. Conectar al camino vivo con Luna y una corrida antes del pase.

El diagrama del flujo y la auditoría del código quedan para después.

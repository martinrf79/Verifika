# REVISIÓN A MANO DE V1 Y M3 — 7-dic-2026

V1: las 58 clases, las J y las K de `banco_pruebas/vara_58.json` por el arnés, 89 charlas y 138 turnos. M3: las seis
charlas reales, 40 turnos, con la lectura nueva. Cada turno revisado contra la tienda y lo que dijo el cliente.

## Resultado

- V1: unos 108 de 138 bien o con repregunta justificada; unos 30 mal.
- M3: unos 35 de 40 bien, contra 19 de M1 y 32 de M2.
- La jerga, las J, sale bien: "para viciar", "para el fifa", "para la facu", "videollamadas" y "sin cables" se traducen
  al valor de la tienda.

## Lo que estaba mal, por clase, y qué se hizo

| Clase | Turnos | Arreglo |
| --- | --- | --- |
| Una condición hacía saltar a otro modelo | C28 | primero quién es, sin las condiciones; lo que no cumple se dice |
| Una marca tomada como modelo: "de Logitech tengo más de uno" | C33, C35, C45, C52, J05 | lo nombrado sin número ni palabra de un modelo pasa a filtro |
| El envío no se cotizaba con el lugar dicho | C10, C18, C34, C47, C48, K10 | tarifa exacta por provincia, la del bot vivo; el destino dicho sin productos va al pedido |
| "Los dos más caros" salía de lo recién mostrado | K01 | lo ofrecido es lo de turnos anteriores |
| "El otro" elegía de nuevo lo mismo | C55 | si lo ofrecido no lo nombra, se busca por nombre |
| Sacar uno sacaba el rubro entero | C31 | se saca lo nombrado |
| "Cuál es el más caro" entraba al pedido | M3 P133 | lo que elige el código se propone, con la cuenta |
| El pago dicho después no repartía | K07 | la cuenta sigue sobre lo cotizado |
| La misma frase en dos columnas se perdía | M3 P131 t7, la capacidad | el consenso la junta por lo que dijo el cliente |
| Condiciones de un turno anterior | C45, C46, K17 | la memoria guarda las vigentes por rubro y la lectura las recibe |
| Texto con jerga interna: "ram_gb min 64", "24.0" | C42, C58 | dicho para personas |

Con el código nuevo, sobre las mismas lecturas grabadas, se arreglan unos 14 turnos de V1. Los de la lectura,
destino suelto, vigentes y referencias, los confirma la corrida siguiente.

## Lo que el arnés todavía no cubre

- Saber general, C14: "qué conviene, DDR4 o DDR5" sale con la FAQ de asesoramiento.
- La compra con condición, C56 y K13: "si sale menos de 10 mil llevo dos", "si llevo dos me hacés precio".
- "Algo parecido" a lo que no se vende, K12 t2.
- Correcciones largas de un pedido real, K20 y K21: reparte bien una parte y pregunta el resto.

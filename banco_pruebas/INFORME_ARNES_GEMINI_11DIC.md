# EL ARNÉS CON GEMINI, TURNO POR TURNO — 11-dic-2026

Pedido de Martín el 11-dic: meterse en el flujo con Gemini, la clave de producción, y dejar el arnés con el modelo
enchufable. Se corrió el arnés del banco, `banco_pruebas/formulario/`, que es el plan según CLAUDE.md, con
`gemini-3.1-flash-lite`, razonamiento bajo, tres lecturas por turno y la memoria como estado.

La sonda vieja, `/sonda`, no sirve hoy: `sonda_turno.py` importa `app/core/respuesta.py` y `app/core/numeros.py`, que ya
no existen, así que se rompe antes de llamar al modelo. Por eso se sumó `/arnes` al mismo workflow.

## Cómo se corre

    /arnes casos=K07|0,P129|2                  en el issue 31, Gemini por defecto
    /arnes proveedor=openai casos=K07|0        la Luna, si el secreto OPENAI_API_KEY está en el repo
    /arnes hola tenes mouse inalambrico        un mensaje libre
    /arnes                                     la lista de los 30 casos, sin gastar

La salida entera queda en `banco_pruebas/salidas/arnes_<corrida>.txt` y `.json`: la memoria que entra, las tres lecturas,
lo que armó el código con cada una, la mayoría, los bloques contra la tienda, lo que lee el cliente y la memoria que sale.
En los casos de un turno, al lado va lo que leyó Luna en RA1, armado con el código de hoy, sin gastar.

Corridas: `arnes_48863167775`, `arnes_48863508170` y `arnes_48863934339`. Gasto estimado: 37 centavos de dólar por 13
turnos, unos 3 centavos por turno.

## Lo que pasó, turno por turno

Casilleros de CLAUDE.md, contra la tienda y contra lo que dijo el cliente.

| Caso | Casillero | Dónde se rompió | Qué leyó el cliente |
| --- | --- | --- | --- |
| P128 | mal, entendió mal | lectura, y el texto del código | la pregunta "tiene 12 meses, no?" quedó como filtro: dice "lo demás no figura en la ficha" y después "24 meses" |
| K07 | bien | | seis artículos, tres destinos, cuentas y pagos correctos |
| P067 | mal, entendió mal | lectura y consenso | de los otros cinco, manda cuatro a Villa María y uno a Toledo, en vez de dos y tres; las tres lecturas no coincidieron y el reparto en duda igual entró a las cuentas |
| 06d | bien | | tope, pago mitad y mitad y reparto correctos |
| D017 | bien | | tablet, auricular con cable y "funda no la vendemos"; el aviso de lo que no figura es genérico |
| D035 | mal, entendió mal | cruce, identidad | el XM4 no existe en la tienda y se lo ofrece como ambiguo, con el XM5 entre las opciones |
| K17 | bien | | lista los mouse sin Genius ni Logitech |
| P103 | mal leve, olvidó | texto del código | anota la reserva pero no le dice que la reservó; Luna en RA1 da lo mismo, es del código |
| D013 | mal, olvidó | unión lectura a código | no le dice que la ficha no dice si aguanta 120 kilos ni si es ancha; "si lo arman" queda con la FAQ genérica |
| P120 | repregunta justificada | | los dos rubros que no son de China, y pregunta cuál |
| P129 t1 | bien | | garantía de 24 meses |
| P129 t2 | repregunta innecesaria | armado de la pregunta | la duda que escribió el modelo llega tal cual: "La tienda no comercializa celulares ni el modelo solicitado. ¿Me lo confirmás?" |
| P129 t3 | mal, olvidó | consenso | no dice cuánto tarda a Rosario: una lectura lo vio y la mayoría lo tiró |

Bien o repregunta justificada: 7 de 13. Mal: 6, uno leve. En los diez de un turno, Luna en RA1 armada con el mismo código
saca bien P067, D013 y D035, donde Gemini falla.

## Las tres causas

1. **Gemini no acepta el contrato cerrado.** Rechaza el esquema de la lectura con "too many states", por el tamaño de los
   enums y de las condiciones, así que lee en JSON libre con el esquema escrito. Sin contrato cerrado omite campos, como el
   `dicho`; reescribe nombres, "xm4" pasa a "Sony WH-1000XM4" y eso dispara el ambiguo de D035; pone condiciones en
   `sin_cubrir` en vez de en `otra`; y las tres lecturas coinciden menos. Es la unión U2 de ARNES.md, abierta con este modelo.
2. **El consenso por mayoría pierde y deja pasar.** Tira una pregunta a la tienda que vio una sola lectura, P129 t3, y
   cuando las lecturas no coinciden en el reparto marca la duda pero igual cotiza con una, P067. La regla de ARNES.md dice
   que lo que no cierra pasa a duda, nunca a dato.
3. **El código no dice todo lo que sabe y deja pasar texto que no es suyo.** Lo que queda en `sin_cubrir` no siempre se le
   dice al cliente, D013; la duda del modelo sale escrita como pregunta, P129 t2; la reserva anotada no se confirma, P103;
   y aparece jerga interna, "Cumple lo que pediste: etiqueta g203".

Aparte, del gasto: la cobertura marca números que no son del pedido, "78 años", "120 kilos", "1.40 por 1.20", y pide una
relectura en las tres lecturas. Ese turno cuesta el doble sin cambiar nada.

## Lo que no se midió

- La memoria se vio en una sola charla de tres turnos. No se rompió, pero es poco.
- Una sola corrida por caso, y CLAUDE.md pide tres por cambio. Esto es diagnóstico, no la vara de un cambio.
- Luna no se corrió: la comparación es contra lo grabado en RA1.

## La causa 2, arreglada el 11-dic

El consenso ya no anota como dato lo que no tiene mayoría. Si las lecturas no coinciden en cuántos van o a dónde, ese
rubro queda como consulta, sin destino ni cuenta, y el cliente ve los productos y una sola pregunta antes del total. El
tope y el pago sin mayoría tampoco se anotan; si dos lecturas dicen la misma proporción, sigue la proporción y se pregunta
el medio de cada parte. Una pregunta a la tienda que vio una sola lectura ahora se contesta, salvo que su frase ya la
contesta un tema de la mayoría o que otra lectura le puso otro tema a la misma frase.

Medido sin gastar, sobre lo grabado: las 13 lecturas de Gemini de arriba y las tres corridas de Luna, RA1 a RA3, con los
30 mensajes, 103 turnos en total, con la misma semilla antes y después.

- Gemini: P067 pasa de cotizar un reparto adivinado a preguntarlo, y P129 t3 contesta el plazo a Rosario. Quedan 9 de 13
  bien o con repregunta, y 4 mal por las causas 1 y 3.
- Luna: ningún total ni pedido cambia. Seis respuestas contestan una pregunta que antes se perdía: el stock en D015 y D013,
  el envío gratis en P133, la reventa en P136, el estuche en D035 y el stock en P129. En cinco, D006, D010 dos veces, D035
  y D015, se suma un párrafo general de la FAQ que vuelve a preguntar qué producto mira. No inventa ni pierde nada, pero
  alarga: es la causa 3, el texto fijo de stock, compatibilidad y asesoramiento cuando no hay un producto que mirar.
- Los tests del formulario, la memoria, el recorrido, la vara, el esqueleto, la charla y el libre pasan: 71.

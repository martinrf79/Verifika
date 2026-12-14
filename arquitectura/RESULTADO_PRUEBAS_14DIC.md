# Resultado de las pruebas del 14 de diciembre de 2026

Este documento no es un plan. Es lo que dieron las pruebas de la madrugada del 14 de diciembre y la causa de cada error, leída turno por turno en las salidas grabadas.

## Qué se corrió

1. Sonda de un solo mensaje, `banco_pruebas/sonda_turno.py`. Corrida 49209606288, salida en `banco_pruebas/salidas/sonda_49209606288.txt`. No llegó a Luna, no gastó.
2. Sonda del flujo entero, `banco_pruebas/flujo_entero.py`, con la ficha completa y proveedor openai, modelo gpt-6-luna. Corrida 49209943589, salidas en `banco_pruebas/salidas/sonda_49209943589.txt` y `.json`. Gastó unos 7 centavos de dólar.

Las charlas son las 9 fijas de `flujo_entero.py`: R01, R02, F03, F04, F05, M01, F06, K20 y K21. Solo K20 y K21 son charlas reales; el resto las escribimos nosotros. Casi todas son pedidos de varios productos con varios destinos.

## Resultado

6 de 9 charlas bien, según la vara de la propia sonda: F03, F04, F05, F06, R01 y K21.

3 de 9 mal: R02, M01 y K20.

En las 9, después de la lectura, el código hizo bien el armado del pedido, las cuentas, los envíos por destino y el reparto del pago. Los 3 errores nacen en la lectura de Luna.

## El hallazgo principal: el mismo mensaje se lee distinto cada vez

R01, R02, M01, K20 y K21 empiezan con el mismo primer mensaje, palabra por palabra:

> Dame precio de dos auriculares, dos mouse y dos memorias. ... Un auricular y un mouse será envío a Córdoba capital. Un teclado y un mouse será envío a Concordia. Los otros dos artículos serán con envío a posadas. Divide el presupuesto en setenta treinta ...

Lo que leyó Luna en el primer turno de cada una:

| Charla | Lectura del primer turno | Bien |
|---|---|---|
| R01 | 2 auriculares, Córdoba y Posadas; 2 mouse, Córdoba y Concordia; 2 memorias, Posadas; teclado, Concordia | sí |
| K21 | igual que R01 | sí |
| R02 | perdió el segundo auricular; quedaron 6 artículos | no |
| M01 | perdió el teclado | no |
| K20 | el segundo auricular quedó sin destino; las 2 memorias a Posadas | no |

El mismo mensaje, con la misma ficha y el mismo modelo, salió bien 2 de 5 veces. Cada vez falló en un lugar distinto. No es una regla que falta: es que la lectura de Luna no es estable con este mensaje.

El mensaje es difícil a propósito: el cliente pide 6 artículos y después reparte 7, porque nombra un teclado que no estaba en la lista. Pero la inestabilidad es el problema, porque un mismo cliente puede recibir una respuesta buena o una mala según la vez.

## Causa de cada error

### R02

- Turno 1: Luna armó una sola línea de auricular, con destino Córdoba. Se perdió el auricular que iba a Posadas.
- Turno 2, el cliente dice que son 7 artículos y que el teclado va a Concordia. El bot detectó bien que le dijeron 7 y anotó 6, y preguntó cuál falta. La defensa funcionó, pero no recuperó el artículo solo.
- Causa: lectura del turno 1.

### M01

- Turno 1: Luna no armó la línea del teclado. El bot terminó preguntando si revisaba el teclado para Concordia.
- Turno 2, el cliente dice "ordená los 6 artículos más el teclado, envío a Posadas". Luna cambió el destino de todas las líneas a Posadas. La sonda esperaba que solo el teclado fuera a Posadas y el resto quedara como estaba.
- Además, el pedido final muestra dos líneas iguales del mismo auricular y dos del mismo mouse en vez de juntarlas.
- Causa: lectura del turno 1, y en el turno 2 la frase "envío a Posadas" se aplicó a todo. La frase es ambigua; la lectura esperada por la sonda es la más razonable, pero se puede discutir.

### K20

- Turno 1: Luna dejó el segundo auricular sin destino y mandó las 2 memorias a Posadas. Lo correcto era que "los otros dos artículos" fueran el auricular y una memoria a Posadas. El bot preguntó a dónde iba el artículo sin destino, que es la conducta correcta cuando falta un dato.
- Turno 2, el cliente aclara "el teclado era una memoria". Luna convirtió el teclado de Concordia en memoria, pero las 2 memorias de Posadas siguieron. Quedaron 3 memorias cuando el cliente pidió 2.
- Causa: lectura del turno 1, que se arrastró al turno 2.
- Corrección a lo informado la noche del 14: se dijo que K20 era defendible por haber preguntado. Mirando el pedido final, no lo es: termina con una memoria de más.

## Error que se repite en las 9 y la sonda no cuenta

En todas las charlas el bot dice, producto por producto: "No encontré con «que no sea origen China»: te paso lo más cercano".

- El cliente no pidió que no fuera chino; pidió "las menos partes chinas posibles". El bot lo convirtió en un filtro estricto.
- En `app/core/formulario/lectura.py`, líneas 43 y 45, el origen queda fuera de la lista cerrada de valores. En el catálogo el origen está escrito como oración, no como país, así que no se puede filtrar por él.
- Resultado: la respuesta repite la misma frase en cada producto, y le dice al cliente que no hay algo que en realidad no buscó bien.
- La sonda no lo marca como error porque solo compara qué productos quedaron en qué destino.

## La sonda de un solo mensaje está rota

`banco_pruebas/sonda_turno.py` importa `app.core.tipos` y `app.core.numeros`, que ya no existen en `app/core`. Corta antes de llegar a Luna. Mientras siga así, no se puede probar un mensaje suelto real por el issue 31; solo las charlas fijas del flujo entero.

La misma corrida tampoco pudo leer la configuración de Cloud Run desde GitHub, así que las pruebas corren con la configuración por defecto del banco, no necesariamente la de producción.

## Lo que estas pruebas no dicen

- Son 9 charlas, 5 con el mismo primer mensaje. No representan todo lo que pregunta un cliente.
- Cada charla se corrió una sola vez. Para saber cuánto varía la lectura hace falta repetir las mismas charlas varias veces.
- No se probó con las 42 charlas reales de `banco_pruebas/examen_real`, que es la vara con la que se midió el agente con herramientas en noviembre, 80 de 113 turnos. Sin esa misma vara no se puede comparar la ficha con el agente.

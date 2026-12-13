# Estado de la ficha completa — 12-dic-2026, 22 hs

Para retomar en una sesion nueva. Lo que se lee aca vale hasta que un mensaje real por WhatsApp diga otra cosa.

## Que contesta hoy el bot

- Cada mensaje de WhatsApp lo contesta `app/core/formulario/ficha.py`, con la llave `FORMULARIO_MOTOR=ficha`, que es el valor por defecto en `app/config.py`. Con `viejo` vuelve la lectura de antes.
- Si la ficha falla en un turno, contesta el formulario viejo.
- Una sola llamada a Luna por turno con la charla entera, hasta 40 turnos, y el pedido entero rehecho. Si las unidades no cierran con lo que pidio el cliente, una sola revision.
- El codigo controla productos, destinos y cuentas. El modelo escribe la frase de entrada con los huecos PEDIDO y CUENTAS; los numeros los pone el codigo.

## Lo que se arreglo despues de la primera prueba por WhatsApp

1. El total de articulos cuenta solo si el cliente lo escribio, como 6 articulos.
2. Un rubro que el cliente no nombra queda igual; lo que no tenia destino sigue sin destino. Solo "los otros", "el resto" o "lo demas" le dan destino.
3. Un articulo nuevo se anota avisando, sin preguntar si lo quiere.
4. La frase de entrada no queda cortada en "y:".
5. Total por renglon con mas de una unidad, linea Por producto con el precio de cada par, y Total del pedido con envios.

Desplegado el 12-dic a las 22:06. Todavia no probado por WhatsApp.

## Lo que falta

- Probar por WhatsApp los mismos mensajes de la charla del 12-dic a las 21:25 y leerlos con `/logs sev=INFO fresh=1h limit=300` en el issue 31.
- Con un articulo sin destino, Total del pedido con envios suma ese articulo sin envio. Corregir la frase.
- Latencia: un turno con revision tardo 23 segundos; sin revision, 5.

## Como se trabaja

- Pruebas de punta a punta: `/sonda FLUJO_ENTERO 1 FICHA proveedor=openai` en el issue 31.
- Logs y charlas reales: `/logs sev=INFO fresh=1h limit=300` en el issue 31.
- Cambios a main con deploy: un `.patch` de `git format-patch` en `archivo/parches/`.

## Siguiente trabajo, pedido por Martin el 12-dic a las 22:46: sin llaves y sin codigo viejo

Que quede un solo camino, sencillo, y bajen las lineas. Pasos, en este orden:

1. Sacar las llaves FORMULARIO_MOTOR y FORMULARIO_USUARIOS de `app/config.py`. `flujo/turno.py` llama siempre a la ficha, con el cerrojo por cliente.
2. Sin respaldo viejo: si la ficha falla en un turno, el bot contesta una frase fija pidiendo que repita el mensaje y deja el error en los logs. Nada del flujo nuevo ni del formulario viejo contesta.
3. Pasar a `ficha.py` lo poco que usa de afuera: `_envio` de `formulario/respuesta.py` y `_valores` de `formulario/otras.py`.
4. Correr `python3 banco_pruebas/diagrama.py` y borrar todo lo que quede sin alcance desde los webhooks: el formulario viejo, lectura, consenso, redaccion, respuesta, linea, libre, y el flujo nuevo con agente, ejecutor, normal, borrador y lo que arrastre. Repetir hasta que no quede nada sin alcance.
5. Borrar los tests de lo que se borro, bajar `tests/lineas_techo.json` a lo que mida `app/` despues, y regenerar `arquitectura/DIAGRAMA_FLUJO.md`.
6. Probar por el flujo entero con `/sonda FLUJO_ENTERO 1 FICHA proveedor=openai`, desplegar con el ok de Martin y verificar por WhatsApp con `/logs`.

Si al sacar algo se rompe un webhook o la carga del catalogo, eso se queda. Lo que no se pueda sacar sin romper, decirlo.

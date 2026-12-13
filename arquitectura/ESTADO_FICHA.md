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

## Lo que falta

- Probar por WhatsApp los mismos mensajes de la charla del 12-dic a las 21:25 y leerlos con `/logs sev=INFO fresh=1h limit=300` en el issue 31.
- Con un articulo sin destino, Total del pedido con envios suma ese articulo sin envio. Corregir la frase.
- Sacar la lectura y el armado viejos del formulario cuando la ficha ande, para bajar el techo de lineas: hoy esta en 12.868, justo en el limite.
- Latencia: un turno con revision tardo 23 segundos; sin revision, 5.

## Como se trabaja

- Pruebas de punta a punta: `/sonda FLUJO_ENTERO 1 FICHA proveedor=openai` en el issue 31.
- Cambios a main con deploy: un `.patch` de `git format-patch` en `archivo/parches/`.

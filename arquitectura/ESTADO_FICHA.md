# Estado de la ficha completa — 12-dic-2026, 23:40 hs

Para retomar en una sesion nueva. Lo que se lee aca vale hasta que un mensaje real por WhatsApp diga otra cosa.

## FRENADO: no borrar codigo

El plan anterior de esta pagina, borrar todo lo que quede sin alcance, estaba mal escrito: dejaba el bot en unas 2.900 lineas y se llevaba cosas que el bot necesita, como la faq, el cierre y el cobro. Martin lo freno el 12-dic a las 23:33. No se borra ningun archivo de `app/` sin una lista medida, archivo por archivo, con lo que hace cada uno, y el ok de Martin sobre esa lista.

## Que contesta hoy el bot

- Cada mensaje de WhatsApp lo contesta `app/core/formulario/ficha.py`, con la llave `FORMULARIO_MOTOR=ficha`, que es el valor por defecto en `app/config.py`.
- Si la ficha falla en un turno, contesta el formulario viejo.
- Una sola llamada a Luna por turno con la charla entera, hasta 40 turnos, y el pedido entero rehecho.
- El codigo controla productos, destinos y cuentas. El modelo escribe la frase de entrada con los huecos PEDIDO y CUENTAS; los numeros los pone el codigo.

## Lo que se arreglo despues de la primera prueba por WhatsApp

1. El total de articulos cuenta solo si el cliente lo escribio.
2. Un rubro que el cliente no nombra queda igual; lo que no tenia destino sigue sin destino.
3. Un articulo nuevo se anota avisando, sin preguntar si lo quiere.
4. La frase de entrada no queda cortada en "y:".
5. Precio por par, total por renglon y Total del pedido con envios.

Desplegado el 12-dic a las 22:06. Todavia no probado por WhatsApp.

## Lo que falta

- Probar por WhatsApp los mismos mensajes de la charla del 12-dic a las 21:25 y leerlos con `/logs sev=INFO fresh=1h limit=300` en el issue 31.
- Con un articulo sin destino, Total del pedido con envios suma ese articulo sin envio. Corregir la frase.
- Sacar la llave FORMULARIO_MOTOR: solo eso, sin borrar otros archivos.
- Bajar lineas: primero una lista medida de lo que reemplaza la ficha, para que Martin decida.

## Como se trabaja

- Pruebas de punta a punta: `/sonda FLUJO_ENTERO 1 FICHA proveedor=openai` en el issue 31.
- Logs y charlas reales: `/logs sev=INFO fresh=1h limit=300` en el issue 31.
- Cambios a main con deploy: un `.patch` de `git format-patch` en `archivo/parches/`.

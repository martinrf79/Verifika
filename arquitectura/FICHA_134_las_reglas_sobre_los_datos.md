# FICHA 134 — LAS REGLAS SOBRE LOS DATOS, Y LOS CINCO DEFECTOS DEL CÓDIGO (14-dic-2026)

Martín, 14-dic. Es el plan de la sesión que sigue. Luna queda para después: primero el código determinista tiene que
andar con una lectura correcta, y cada arreglo tiene que quedar controlado para que no se rompa en la etapa siguiente.

## 1. De dónde sale

La corrida c1 del 14-dic: Claude hizo de Luna en la lectura, viendo solo lo que recibiría ella y sin mirar las casillas,
en las 10 J y las 21 K, 60 turnos, por `_process_and_reply_whatsapp`, sin gasto. La redacción salió con los bloques
juntos, así que no se midió. Se corre con `FICHA_LECTURA=claude python3 diag.py c1 <ids>` en
`banco_pruebas/diagnostico_13dic/`; las lecturas están en `lecturas_claude.json` y lo que leyó el cliente en
`diag_c1.jsonl`.

Resultado: 49 de 60 turnos bien, 11 mal. Ocho de los once son del código, uno es de la FAQ y dos de la lectura. La
memoria del pedido anduvo: K10 ocho turnos, K11 seis, K21 siete; K16 recuperó desde la charla un artículo que el
cliente había sacado.

## 2. Los cinco defectos del código, con la lectura correcta

| N | Defecto | Dónde se vio | Lo que leyó el cliente |
| --- | --- | --- | --- |
| 1 | Una línea de comprar que trae `aclarar` se descarta entera, en vez de quedar en el pedido con la pregunta | K20 t1 | Cotización sin las dos memorias |
| 2 | Comprar con orden y `cuantos` mayor a uno da un solo producto | K01 t1 | Dos artículos de cuatro |
| 3 | Los destinos no se unifican por mayúsculas ni acentos | K21 t2 a t7 | Concordia y concordia, el envío cobrado dos veces |
| 4 | Listar sin orden pone primero lo no mostrado, aunque el cliente pregunte por lo ya mostrado | K10 t4 | Otros auriculares más caros, sin contestar por los que vio |
| 5 | El cierre confirma con una parte del pago sin medio | K21 t5 | Pedido confirmado con el 30 por ciento a definir |

Aparte, de la fuente: la FAQ no tiene tarjeta de débito y el bot no dice que no tiene el dato, K10 t5; la FAQ contesta
"contame qué producto te interesa" con el producto ya en la charla, K01, K10 y K13; la de factura pide el CUIT, que el
bot no pide; y el origen escrito como oración hace que salga "no encontré que no sea origen China" en cada producto.
Estos se anotan y se consultan con Martín, porque tocan `data/clientes/`.

De la lectura: "buena calidad" no tiene columna y quedó el más barato, K09; el destino copiado en minúscula disparó el
defecto 3.

## 3. Lo que ya se probó con invariantes, y por qué esto es distinto

Las invariantes estuvieron en el bot en vivo y reescribían el mensaje: trece piezas encadenadas sobre el mismo texto
trajeron los dos errores de plata de agosto, `papeles/DECISIONES.md` decisión 5 y FICHA 30. La FICHA 48 las sacó del
vivo y las dejó como termómetro en `banco_pruebas/invariantes.py`, que mira el texto con patrones: se rompe cuando
cambia el formato, y la mitad de sus reglas no la despierta ninguna charla.

Lo de esta ficha no repite eso:

1. Las reglas miran los datos, no el texto: la lectura, el pedido, las líneas, los destinos y el pago que deja el turno.
2. Corren solo en el banco, como compuerta antes de aceptar un cambio de código. Nunca dentro del turno, nunca corrigen
   nada: dicen sí o no.
3. Se prueban con lecturas generadas en cantidad, además de las fijas, para despertar las reglas que las charlas no
   despiertan.

## 3 BIS. Todas las pruebas, desde adentro del flujo del mensaje

Martín, 14-dic: toda prueba de código, de procesos o de funciones se hace desde adentro del flujo del mensaje, no
llamando a una pieza suelta desde afuera. Es como se hizo la corrida c1, y es lo que deja ver las fallas como pasan.

1. **La puerta es la de WhatsApp.** Cada mensaje entra por `app.main._process_and_reply_whatsapp`, con el estado de la
   charla guardado entre turnos, como uno real. Nunca se llama a `ficha.resolver`, a `Turno` ni a una herramienta
   suelta para dar algo por probado.
2. **Lo único que se reemplaza es el modelo.** En el lugar de la llamada a Luna, `ficha._llamar`, entra la lectura:
   la escrita por Claude, la generada o la grabada de Luna. Todo lo demás corre igual que en el bot: el código que
   resuelve las líneas, el pedido, las cuentas, el envío, el pago, el cierre y lo que se manda al cliente. Se hace con
   el modo de `banco_pruebas/diagnostico_13dic/diag.py`, que ya graba por turno lo que recibió Luna, lo que devolvió,
   lo que hizo el código y lo que leyó el cliente.
3. **Las reglas leen lo que el flujo grabó.** La lectura, el pedido antes y después, los resultados por línea, los
   bloques y el texto que salió, de cada turno. No recalculan nada por su cuenta.
4. **Las charlas son de varios turnos.** Las lecturas generadas se arman como charlas enteras, para que la memoria del
   pedido, los cambios y el cierre se prueben pasando de un turno al otro.
5. **Lo que no se puede reemplazar se dice.** La red de WhatsApp y la Firestore no se tocan: la configuración de la
   tienda va simulada, como en c1, y el informe de cada corrida lo aclara.

Una pieza se puede probar sola para encontrar dónde nace una falla, pero un arreglo se da por bueno solo con la
corrida por el flujo entero.

## 4. Los pasos, en orden

1. **Las reglas, escritas antes de tocar el código.** Un archivo nuevo en el banco, `banco_pruebas/reglas_datos.py`,
   con una función por regla que recibe la lectura, el estado anterior y el resultado del turno, y devuelve la lista
   de violaciones. Las cinco del punto 2, dichas como propiedad:
   1. Cada unidad de una línea de comprar termina en el pedido o en una pregunta pendiente del turno.
   2. Comprar con orden y `cuantos` N da N productos distintos, o dice cuántos hay si son menos.
   3. Dos destinos que difieren solo en mayúsculas, acentos o espacios son uno y llevan un solo envío.
   4. Una línea con `mostrados` contesta sobre esos productos.
   5. No sale el bloque de cierre si una parte del pago no tiene medio.
   Y las que ya cuida el código y no deben romperse: el total es la suma de los bloques, cada porcentaje del pago se
   calcula sobre el total, nada se saca del pedido sin una operación quitar o cambiar.
2. **Las reglas contra lo que hay.** Correr las reglas sobre `diag_c1.jsonl` y sobre las corridas grabadas de Luna,
   `diag_d1.jsonl` y `diag_p3.jsonl`. Tienen que marcar los cinco defectos donde se vieron y nada en los turnos que
   están bien. Si marcan un turno bueno, la regla está mal escrita y se corrige la regla, no el código.
3. **El generador.** `banco_pruebas/generar_lecturas.py`: arma lecturas al azar con el esquema de `ficha.ESQUEMA` y la
   tienda real. Varía cantidades, rubros, destinos con otra escritura, repreguntas, `cuantos`, mostrados, quitar,
   cambiar y volver a poner, y pagos con y sin medio, en charlas de varios turnos. Con semilla fija, para repetir una
   falla. Cada charla generada entra por la puerta de WhatsApp, con la lectura en el lugar de Luna, como dice la
   sección 3 bis, y las reglas se aplican a lo que grabó el flujo. Sin modelo y sin gasto.
4. **La compuerta.** Un test, `tests/test_reglas_datos.py`, que corre por el flujo entero el generador con un número
   fijo de charlas y las lecturas grabadas. Los cinco defectos entran como `xfail(strict=True)` con motivo `PLAN:`, cada uno con la lectura
   generada más chica que lo rompe.
5. **Los cinco arreglos, uno por commit.** Cada uno en la causa, en `app/core/formulario/`. Un arreglo entra solo si
   su xfail pasa y ninguna otra regla se rompe con todas las lecturas, generadas y grabadas.
6. **La corrida c2.** Las mismas 60 lecturas de `lecturas_claude.json` por WhatsApp, con el código arreglado, revisada
   turno por turno con los cuatro casilleros. Se compara contra c1.
7. **Recién ahí, Luna.** Lo decide Martín.

## 5. Lo que no se hace en esta ficha

- No se toca la redacción, ni la memoria larga: el resumen de las charlas que pasan los veinte turnos queda para
  después, como pidió Martín.
- No se cambia la FAQ ni el catálogo sin permiso.
- No se pone ninguna regla dentro del turno.
- No se suma ninguna librería: si el generador pidiera una, se consulta antes por `requirements.txt`.

## 6. Cómo se vuelve atrás

Las reglas, el generador y el test son archivos nuevos del banco y de `tests/`: se borran sin tocar el bot. Cada
arreglo es un commit propio en `app/core/formulario/` y se revierte con git. Nada de esto deploya hasta que Martín dé
el ok del push, porque la ficha no está en el camino de producción.

## 7. Lo hecho el 14-dic: los cinco arreglos y la corrida c2

Cada arreglo está en la causa, en `app/core/formulario/`, y cubre la clase, no el caso:

1. Una compra con su rubro y sus unidades dichas entra al pedido, propuesta, aunque traiga algo para aclarar; la pregunta
   va igual. Sin unidades, "¿lo sumo?", o con un producto nombrado, "¿cuál de los dos?", se pregunta y no se anota.
2. Cada producto que elige una compra entra al pedido con el reparto entero: los dos más baratos son dos renglones, y lo
   nombrado o tomado de lo mostrado entra entero. Si hay menos de los pedidos, lo dice.
3. Al final de cada turno, `unificar_destinos` junta los destinos que difieren en mayúsculas, acentos o espacios, y los
   renglones iguales: entre por comprar o por la operación destino, el envío se cobra una vez. Reemplaza al juntado
   que hacía comprar.
4. Un listar con un criterio nuevo sobre un rubro ya mostrado nombra primero cuáles de los ya vistos lo cumplen, y
   después lista los que no vio.
5. `pago_incompleto`: con una parte del pago sin medio, o partes que no suman el total, no se cierra y se pregunta.

La corrida c2, por `_process_and_reply_whatsapp`, las mismas 31 charlas J y K: 60 turnos, cambiaron 12, ninguno pasó
de bien a mal, y los ocho turnos de los defectos quedaron bien. K21 ya no cierra: pregunta el destino de una memoria que
la lectura del turno 1 dejó sin destino. Cuatro lecturas se rehicieron porque el pedido que recibe Luna cambió: K20 t2,
K21 t2, t3 y t4 a t7 aceptadas sin cambio.

Lo que queda controlado, `tests/test_ficha_jk.py`, sin modelo y en segundos: las 31 charlas por WhatsApp con sus
lecturas fijas, y una charla corta por defecto, con las cinco propiedades sobre cada turno. Con el código de antes, la
misma prueba marca los cinco defectos. Cada lectura vale solo para la entrada contra la que se escribió,
`entradas_claude.json`: si un cambio del código cambia lo que recibe Luna, la prueba para en ese turno, y se revisa con
`ver_cambio.py` y `aceptar.py`; la corrida entera la sigue `seguir_c2.sh`.

Espera a Martín: el techo de líneas de `app/`. Tenía 2 de margen y los arreglos suman 37 netas; sin subirlo o borrar
código viejo, la batería no pasa.

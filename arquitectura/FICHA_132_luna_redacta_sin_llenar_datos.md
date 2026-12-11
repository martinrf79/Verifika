# FICHA 132 — LUNA REDACTA SIN LLENAR DATOS (11-dic-2026)

Sigue a la FICHA 131 y la cierra: la parte A, la memoria por operaciones, y la parte B, la respuesta, quedan en un solo
cambio. Esta ficha dice cómo se mide, lo que se vio el 11-dic dentro de los turnos, el diseño y lo que falta probar.

**Todo es sobre el bot del banco, no sobre el de WhatsApp.** Martín, 11-dic: el bot de producción comete demasiados
errores y no se sabe qué quedará de él. La base es la configuración del banco, que tiene las mejoras: el formulario,
`banco_pruebas/formulario/`, con la lectura de Luna, `armar`, `redactar` y `turno`, y las herramientas de
`banco_pruebas/flujo/herramientas/`. Nada de esta ficha toca `app/` ni toma de ahí su diseño.

## 1. Cómo se mide — Martín, 11-dic, no se cambia

La experiencia del repo dice que la vara automática y el oro no sirvieron para decidir: daban números que no
coincidían con lo que leía el cliente. El 11-dic, las once reglas dieron cero errores sobre todo lo grabado y, en los
mismos turnos, había respuestas vacías y totales incompletos. Desde ahora se mide así:

1. **Dos fuentes de verdad:** la tienda, que es el catálogo y la FAQ, y lo que dijo el cliente en la charla.
2. **La prioridad 1:** un bot de ventas que venda y no alucine. Primero la plata y los datos bien, después conciso y sin
   repetir, después la memoria de la charla.
3. **Qué es una respuesta bien:** contesta todo lo que coincide entre las dos fuentes, y sobre lo que no coincide lo
   dice, ofrece lo más cercano o pregunta una sola vez. Repreguntar cuando hace falta está bien. Decir "no tengo ese
   dato" cuando la tienda no lo tiene está bien.
4. **Cuatro casilleros por turno:** bien, repregunta justificada, repregunta innecesaria y mal. Mal se separa en
   entendió mal, olvidó o inventó.
5. **Cómo se revisa:** turno por turno, dentro del flujo, mirando qué recibió Luna, qué devolvió, qué hizo el código,
   cómo quedó el pedido y qué leyó el cliente. Cada error se anota en el punto donde nace. No hay oro escrito de
   antemano ni umbral automático que decida.
6. **La variación cuenta:** cada cambio se corre tres veces. Un turno que sale bien en una corrida y mal en otra está mal.

Los tests de la batería siguen como candado de lo que ya anda, pero no deciden si un cambio entra.

## 2. Lo que se vio el 11-dic dentro de los turnos

Siete corridas de Luna sobre diez charlas: las seis reales P123, P131, P133 dos veces, P136, P129, y K10, K11, K21 y
C49. 65 turnos por corrida. Todo, con el código de cada corrida y lo que salió turno por turno, en
`banco_pruebas/experimento_redaccion/`. El repo no se tocó para correrlas.

| Corrida | Qué tenía Luna | Archivo |
| --- | --- | --- |
| Diagnóstico | 30 turnos grabados por el armado de hoy, sin modelo | `diag.py`, `diag7.txt` |
| 1 | Prompt libre y herramientas, la charla sólo si la pedía | `luna_libre.py` |
| 2 | La charla siempre adelante, montos como marca | `luna_marcas.py` |
| 3 | Más una herramienta para anotar el pedido | `luna_marcas2.py` |
| 4 | Las cuentas sobre el pedido anotado | `luna_marcas3.py` |
| 5 | Rótulos de cuenta escritos por el código | `luna_rotulos.py` |
| R1 a R3 | Lo mismo tres veces, con freno al duplicado | `luna_final.py`, `guardian.py` |

Lo que salió:

- **La redacción de Luna contesta la pregunta mucho mejor que el armado por bloques.** El armado de hoy dejó respuestas
  vacías a "total actualizado" y a "pero te pedí algo más", totales sin un producto y texto pegado de máquina. Luna, con
  la charla adelante, contestó esas mismas preguntas.
- **Donde el dato lo puso el código, cero errores** en las tres corridas finales: precios, cuentas por destino, el
  reparto con descuento, ningún pedido duplicado.
- **Todos los errores nacieron en algo que Luna decidió o escribió como dato:**
  - el envío gratis: en la pregunta del más caro y el más barato, 4 de 6 respuestas mal, porque Luna comparó contra el
    mínimo de la FAQ de cabeza;
  - el stock: "está disponible" sin que la fuente traiga el dato, en 2 de 3 corridas;
  - el pedido: un destino dicho y no anotado, el nombre del cliente metido en la dirección, un reparto mal armado y
    corregido tres turnos después sin avisar;
  - los rótulos sueltos: "Total de productos: Total de productos", y un monto con el rótulo de otro;
  - sumas y cuentas de modelos hechas de cabeza, alguna mal.
- **La variación es real:** el mismo turno sale distinto entre corridas, con la memoria anotada en una y preguntada en
  otra, y el reparto de K21 bien en dos de tres.

Conclusión: el experimento libre confirma el diseño original. Luna redacta, el código pone todos los datos y toma
todas las decisiones de plata, stock y pedido.

## 3. El diseño

### 3.1 Qué hace cada uno

| Paso | Quién | Qué |
| --- | --- | --- |
| Lectura | Luna | Llena el formulario cerrado, como hoy, y manda las operaciones del pedido: nueva, cambiar o quitar, con el número de línea y el pedazo literal, FICHA 131 parte A |
| Datos | Código | Aplica las operaciones, busca, cuenta y arma un bloque por cada línea de la pregunta |
| Redacción | Luna | Escribe el texto que une los bloques y pone cada bloque con su marca |
| Control | Código | Revisa el texto; si no pasa, se lo devuelve a Luna con el motivo, hasta dos veces; si sigue sin pasar, sale el texto del armado de hoy |
| Memoria | Código | Guarda el pedido, lo ofrecido, la pregunta pendiente y el texto que leyó el cliente |

### 3.2 Cómo se le pasa la información a Luna para redactar

Luna recibe cuatro cosas, siempre, sin tener que pedirlas:

1. **El mensaje del cliente tal cual lo escribió.** Sin esto no puede contestar lo que se preguntó: es la pieza que
   faltaba en el armado de hoy.
2. **La charla:** los últimos turnos, cliente y bot, literales. Cuando pasa el largo, un resumen que escribe el código
   con el pedido y lo pendiente.
3. **El pedido anotado,** escrito por el código, con número de renglón, cantidad, producto y destino.
4. **La ficha del turno:** una línea por cada cosa que preguntó o pidió el cliente, con el pedazo literal de su mensaje
   y el bloque que armó el código para esa línea. Un bloque es texto completo, ya escrito: las filas con sus datos, la
   cuenta entera en un solo bloque, el veredicto del envío gratis, lo más cercano cuando no hay, "no tengo ese dato"
   cuando la tienda no lo trae, la respuesta literal de la FAQ, o la pregunta que hace falta.

Forma, por ejemplo:

```
L1 · el cliente dijo: "procesadores cual es el mas caro y el mas barato"
     B1: <el más barato y el más caro, con precio, escrito por el código>
L2 · el cliente dijo: "con envio gratis"
     B2: <el veredicto de envío gratis de cada uno, calculado por el código>
```

### 3.3 Qué devuelve Luna

El texto de la respuesta, con una marca por bloque: `{{B1}}`, `{{B2}}`. Su texto propio sólo une, ordena, saluda y
cierra. No lleva ningún número, ningún signo de pesos, ningún nombre de producto o marca del catálogo y ninguna
conclusión sobre plata, stock, envío o compatibilidad: esas ya están en el bloque.

### 3.4 El control del código

1. Cada bloque aparece una vez. Ninguno se pierde: es lo que asegura que no se olvide nada de la pregunta.
2. No hay marcas de bloques que no existen.
3. Fuera de las marcas no hay dígitos, signos de pesos, ni nombres de producto o marca de la tienda.
4. Si falla, vuelve a Luna con el motivo. Tope, dos vueltas. Después sale el texto del armado de hoy, `redactar`.

### 3.5 Lo que el código tiene que dar y hoy no da

Salió del 11-dic, cada uno es una falla vista:

1. El veredicto del envío gratis para cualquier conjunto que se cotice, no sólo para el pedido.
2. El stock: si la fuente no lo trae, el bloque dice que no está el dato, y nada lo afirma.
3. La cuenta en un solo bloque escrito entero, sin rótulos sueltos.
4. El nombre y la dirección del cliente en su lugar, separados del destino del pedido.
5. El pedido por operaciones, con el control que avisa cuando el cliente cambió algo y no se anotó, o cuando se anotó
   algo que el cliente no pidió.

### 3.6 Dónde se cablea

En `banco_pruebas/formulario/respuesta.py`, dentro de `turno`: la lectura, después `armar`, después la redacción de
Luna sobre los bloques, el control, la salida y la memoria. Es la misma cadena con un paso más. `charlas.py --correr`
la recorre entera turno por turno. No hay camino al lado: si la redacción no pasa el control, la salida es la de hoy.

## 4. ¿Está robusto? Todavía no

Lo probado el 11-dic fue Luna libre con marcas de valor, no Luna redactando sobre bloques del formulario. El diseño de
la sección 3 sale de esas pruebas, pero no se corrió. Lo que falta saber:

1. Si Luna pone todos los bloques sin cortarlos ni repetirlos.
2. Si el texto queda natural cuando todo el dato viene armado en bloques.
3. Si Luna escribe conclusiones con palabras, como "los dos califican", sin números. El control de la sección 3.4 no
   lo ve: se mide en la revisión. Si aparece, se cambia la forma de la entrada antes de seguir.
4. Si la lectura con operaciones sostiene el pedido en charlas que la sesión no escribió.

## 5. La sesión que sigue

1. Cablear la sección 3 en `turno`, con lo de la 3.5 que haga falta para las diez charlas.
2. Correr tres veces las diez charlas del 11-dic, RA1 y RA2, y las vueltas reales grabadas que no se usaron para
   escribir nada.
3. Revisar turno por turno con los cuatro casilleros, contra la tienda y lo que dijo el cliente.
4. **Prueba de muerte:** en las tres corridas, cero datos fuera de la fuente, ningún bloque perdido, ningún pedido
   cambiado sin que lo pida el cliente, y no peor en los casilleros que el texto del armado de hoy en los mismos turnos.
   Si no pasa, se dice qué falló, se cambia la forma de pasarle la información y se vuelve a probar. Si sigue sin pasar,
   se borra y queda escrito por qué.
5. Antes de correr con el modelo, se le dice a Martín cuánto cuesta. Las siete corridas del 11-dic costaron unos
   setenta centavos en total.

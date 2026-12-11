# FICHA 131 — EL FLUJO EN DIRECTO: LA MEMORIA POR OPERACIONES Y LA RESPUESTA CON MARCAS (11-dic-2026)

Sigue a la FICHA 130. Martín, 10-dic: no más fichas que no se cumplen. Esta ficha no es un plan a futuro: dice cómo se
trabaja, lo que ya entró medido y los dos cambios que siguen, cada uno con su prueba de muerte.

## 1. Cómo se trabaja

1. Todo lo grabado de Luna pasa por el código de hoy: las lecturas G1L1 a G1L3, RK1 a RK3, las charlas M1 a M3.
   Se miran los errores en el punto donde nacen y se agrupan por clase.
2. Se toma la clase más grande y se cambia el código donde vive.
3. Se mide sobre todo lo grabado y, si hace falta modelo, con Luna en vivo sobre frases nuevas dichas de otra forma.
4. Entra si mejora la mayoría y la batería sigue verde. Se congela con un test que recorre todo lo grabado y falla con
   el código anterior. Si no mejora, se borra y queda una línea en el commit.

Sin listas de palabras: lo que es lenguaje lo entiende el modelo; el código controla con pruebas que no dependen de
cómo habló el cliente, como el pedazo literal o la cita literal de la ficha.

## 2. Lo que ya entró: la condición libre, commit e356301

`banco_pruebas/formulario/libre.py`. Lo que no es columna lo decide Luna leyendo las fichas del rubro; cada producto
entra con la cita de su ficha y el código la controla. 19 de 20 frases nuevas bien, 0 inventados; D004 elige el M220
Silent. Test: `tests/test_libre.py`.

## 3. Lo que sigue A: la memoria por operaciones

Lo medido el 10-dic, prototipo en el banco de la sesión, 8 charlas nuevas con cambios de decisión, 38 turnos:

| Camino | Turnos sin error |
| --- | --- |
| Arnés de hoy, la propuesta que se pisa cada turno | 13 de 38 |
| Ficha por operaciones, tres lecturas | 36 de 38, y 4 de ellos con repregunta |

El arnés de hoy pierde lo propuesto cuando el cliente cambia algo antes de confirmar: "mejor dos mouse" borra el
teclado. Sobre las 40 vueltas reales grabadas, las tres corridas coinciden en el pedido en 21 de 40.

El cambio:

1. La ficha vive toda la charla: líneas con número fijo, rubro, cantidad, estado pedido o consulta, condiciones,
   destinos por unidad, pago y tope.
2. Luna no reescribe la ficha: manda operaciones, nueva, cambiar o quitar, con el número de la línea y el pedazo
   literal. El código las aplica y guarda el historial.
3. Tres lecturas. Si dan la misma ficha por efecto, se toma; si no, se repregunta lo que difiere. No se vota: en D001
   la mayoría se equivocó. Comparar por efecto y no por forma bajó las repreguntas de 11 a 3 en 16 reales.
4. Lo propuesto y no confirmado queda en la ficha como consulta: no se borra porque el cliente cambie otra cosa.

Prueba de muerte: pasar las 40 vueltas reales y unas 30 charlas nuevas que no escriba la sesión. Umbral del repo:
95 por casillero y 90 de coincidencia entre corridas; el 10-dic la coincidencia dio 87.

## 4. Lo que sigue B: la respuesta con marcas

Luna escribe la respuesta entera, con su criterio, pero no puede escribir un dato: precio, stock, nombre de producto,
cuenta o característica van como una marca que apunta a la tienda, y el código la llena o la rechaza.

- El código no entiende lenguaje: resuelve marcas contra filas, hace las cuentas que piden las marcas y revisa que en
  el texto libre no quede un dígito ni un nombre del catálogo fuera de una marca.
- Una negación también es marca: "ningún mouse silencioso" es una búsqueda que el código corre.
- Si algo se rechaza, vuelve a Luna con el motivo, con tope de vueltas; si no pasa, sale la respuesta del código.

Qué es distinto de lo probado: en la FICHA 125 otra llamada revisaba el texto ya escrito; en la 126 el código escribía
y por eso se rompía con frases nuevas. Acá el texto es de Luna y el dato nace atado.

Prueba de muerte: las respuestas de RA1 y RA2 rehechas con marcas, contadas por las once reglas de `reglas.py` y el
guardián; tiene que dar 0 datos fuera de la fuente y no peor en concisión que el código. Va después de A, porque
redacta sobre la ficha.

## 5. Lo que no se resuelve acá

- Condiciones que la tienda no informa, como poca luz o aguante de peso: la respuesta honesta es que la ficha no lo
  dice; mejorarla es cargar el dato en la fuente.
- La frase "la ficha no lo dice" con lo que falta nombrado sube el techo de `test_recorrido.py`, 140: lo decide Martín.

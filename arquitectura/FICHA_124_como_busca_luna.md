# FICHA 124 — COMO BUSCA LUNA: LAS HERRAMIENTAS SE ACOMODAN A LA FORMA EN QUE PIDE EL MODELO (3-dic-2026)

Se lee entera antes de proponer. Reemplaza como guia al curso de accion de la FICHA 123, seccion 6: el contrato de la 123
sigue siendo el destino, pero se llega observando al modelo, no auditando lo grabado.

## 1. LAS DECISIONES DE MARTIN, 2 Y 3-DIC

- **No se auditan las llamadas grabadas.** `luna_54_*`, `luna_nuevas_*` y `agente_*` salieron con prompts, fichas y
  herramientas distintas: medirlas es medir configuraciones que ya no existen.
- **Sin oro escrito antes.** Gasta contexto y tokens. Se corre la Luna actual y se analiza a mano contra la fuente.
- **El foco es el prompt, la ficha y las herramientas que recibe Luna,** para que pida en el idioma que el codigo contesta.
  Sin una configuracion buena del modelo, toda medicion sale de una configuracion ineficaz.
- **El metodo:** observar como pide el modelo y acomodar a esa forma las funciones deterministas. No se le ensena al modelo
  el idioma del codigo: se cierra el campo donde el modelo pide.
- **El objetivo de esta etapa:** una idea firme de como busca Luna, que sirva si despues se cambia de modelo.
- **El mapa del turno entero queda para despues,** cuando las piezas encajen. La latencia y la memoria entre charlas,
  tambien.

## 2. LA REGLA QUE SALIO DE LO MEDIDO

Donde la herramienta tiene valores cerrados sacados de la fuente, Luna acierta. Donde Luna escribe algo libre que el codigo
despues interpreta, se rompe. Por eso, por cada lugar donde el modelo le pasa algo al codigo:

1. se observa como lo pide;
2. se cierra ese campo con valores de la fuente, en el esquema de la herramienta, no en el prompt;
3. lo que no se puede cerrar, el codigo no lo consume: queda como texto para el cliente, controlado por el verificador.

## 3. EL METODO DE UNA RONDA

- Diez mensajes complejos que cubran producto, condicion, relacion entre productos, pedido y tienda.
- La Luna actual, `calibrar.py`, una variable cambiada por ronda: prompt, ficha o esquema de una herramienta.
- Cada llamada leida a mano con `calibrar_ver.py`, contra la fuente. Cada falla anotada con palabras libres y despues
  agrupada en clases, sin lista previa. Es el analisis de errores de Hamel Husain y Shreya Shankar.
- Dos corridas por cambio, para ver la estabilidad. Umbral de Martin: 95 por casillero y 90 de coincidencia.
- Se para cuando dos rondas seguidas no muestran una clase nueva; recien ahi, pruebas mas extensas.
- Alcance de cada numero: diez mensajes y la ronda que lo dio. Nada se dice robusto con esto.

## 4. RONDA 0 Y RONDA 1, 2-DIC

Los diez: K07, D009, D006, D040, D013, D010 de los 54, y 06d02631b7, P110, P133|5 y P103 de los reales. Unos once centavos
de dolar con la clave de Luna; los embeddings con la paga, autorizada por Martin en la sesion.

**Ronda 0, la Luna actual, `calibrar_C0.jsonl`: seis de diez turnos bien para el cliente.**

- Bien en los diez: la busqueda de productos con rubro, filtros y orden cerrados; cero ids inventados; lo que la tienda no
  vende, como proyectores, joysticks y escritorios.
- La FAQ: Luna junta todas las preguntas en una consulta de texto y vuelven tres temas de una sola. Dijo que no sabia el
  horario, P103; el plazo a San Isidro, D009; ni si la silla viene armada, D013. La tienda tiene los tres.
- Numeros comparados por Luna: P133|5 dice que los dos procesadores tienen envio gratis y el mas barato no llega al minimo.
- El texto libre contradice lo encontrado: D013 dice que la silla no se vende mientras la ofrece.
- La ficha: D013, lo comun a todo el rubro, la caja desarmada, esta en el indice y Luna no lo lee; el peso va sin unidad.
- La estructura de la respuesta: Luna pone las preguntas como lineas de producto fuera, y numera la lista distinto de las
  lineas; D3 rechaza y se pierden vueltas, P110 con tres rechazos.

**Ronda 1, una variable: la FAQ por temas, `calibrar_F1.jsonl`.** `consultar_faq` recibe una lista de temas de la FAQ de
la tienda, en enum, con sus palabras clave, y devuelve la respuesta literal de cada uno. Los cuatro casos de la FAQ salieron
bien, con el dato de la fuente: horario, plazo, caja desarmada y la politica de defectuoso en D040. Ninguno empeoro en la
FAQ. Siguen: P133|5, igual de mal; 06d02631b7 dice que queda dentro del tope sin que lo calcule una herramienta; K07
repartio mal los destinos en esta corrida y bien en la otra, y el texto describe un reparto distinto del presupuesto.

## 5. LO QUE SIGUE, UNA VARIABLE POR RONDA

1. **Pasar la FAQ por temas a `agente.py`,** con su prueba de entrada rota, y repetir la ronda 1 para la segunda corrida.
2. **Los numeros:** `hacer_cuentas` recibe el tope y dice por codigo si se pasa y si hay envio gratis por destino; el texto
   no compara ni suma, y D5 lo controla.
3. **El reparto:** el texto no repite lo que muestra el presupuesto; se mide si el error de razonamiento del reparto sigue.
4. **La ficha del indice:** cada columna con su unidad y su significado; lo comun del rubro dentro de cada fila.
5. **La respuesta:** productos y preguntas en campos separados, la pregunta con su tema de la FAQ, sin numeracion que D3
   tenga que casar.
6. **Diez mensajes al azar nuevos** cuando dos rondas no muestren clases nuevas.

## 5 BIS. LA RONDA DE CONDICION, 4-DIC

Diez mensajes con condiciones que no se usaron antes: D004, D001, D037, D035, K17, P107, P120, P116, P128 y e993ae644d.
Unos tres centavos por corrida. Alcance: diez mensajes, tres corridas.

**N0, la Luna actual:** siete de diez bien. Las exclusiones y los rangos con filtros cerrados, bien en todas. Fallas:
D001 dice que la RX 7600 sola supera los 900 mil, y sale 572 mil; "2 de 8" se volvio un filtro inventado y se ofrecio un
modulo de 16; P120 no filtro por origen y repregunto. D004 dice que viene con Windows, y esta bien: la nota de la notebook
lo dice; se anoto como falla por error el 4-dic y se corrigio el 5-dic.

**N1 y N2, una variable: las comparaciones por herramienta.** `evaluar` compara un numero de productos vistos y
`hacer_cuentas` recibe el tope; el veredicto lo escribe el codigo debajo del texto, la forma de herramientas y ganchos del
esqueleto, seccion 4. `agente.py --rota`: 12 de 12. Resultado: ninguna comparacion falsa en las dos corridas; e993 llamo a
evaluar las dos veces y D001 cerro con el tope por codigo en N1. Siguen: "2 de 8" en las dos, que es cantidad y no
condicion; P120 bien en N2 y engañosa en N1, que es estabilidad; y Luna todavia repite la
comparacion con palabras en su texto, correcta porque la trajo evaluar, sin gancho que la vea.

## 5 TER. LO QUE RECIBE LUNA, COMPLETO, 5-DIC

Las causas de N1 y N2 estaban en lo que recibe Luna, no en su razonamiento: la columna extra de cuatro rubros traia
pegado el valor del primer producto del rubro, "16GB, 8GB" en una memoria de 16; el origen se mostraba como texto libre
sin sus valores; ninguna columna tenia significado ni unidad. Arreglado con las reglas de
`arquitectura/REFERENCIAS_ANTHROPIC.md`: la fuente corregida en 393 filas, el significado de cada columna en
`columnas.json`, el sistema en secciones con la tienda arriba, las herramientas descriptas con ejemplos, la FAQ por temas
en `agente.py` y el bloque de memoria. Lo controla `lo_que_recibe.py`: 74 problemas antes, 0 despues, y caza cada falla
inyectada. Alcance: controla que la informacion llegue; no mide todavia como contesta el modelo con ella.

## 6. LAS FUENTES, VERIFICADAS EL 3-DIC

- Anthropic, Building effective agents: un flujo fijo para tareas bien definidas antes que un agente que decide solo.
- What We Learned from a Year of Building with LLMs: salida estructurada para integrar con lo de abajo.
- Hamel Husain y Shreya Shankar: el analisis de errores, de trazas reales a menos de diez clases, hasta la saturacion.
- Instructor y PydanticAI: una sola definicion por nexo, de la que salen el esquema del modelo, la validacion y las
  pruebas. No hace falta la libreria: se puede hacer con lo que hay.

    python3 banco_pruebas/flujo/herramientas/calibrar.py <etiqueta> [K07|0,P103|0]
    python3 banco_pruebas/flujo/herramientas/calibrar_ver.py banco_pruebas/flujo/herramientas/calibrar_<etiqueta>.jsonl

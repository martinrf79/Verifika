# FICHA 121 — LUNA BUSCA COMO UN AGENTE: EL INDICE DE LA TIENDA, BUSQUEDAS LITERALES Y VUELTAS ACOTADAS (1-dic-2026)

Se lee antes de proponer. Viene de la FICHA 120 y de la charla del 1-dic con Martin. Es el diseno para la sesion
siguiente; no hay nada medido todavia.

## 1. El problema, en palabras de Martin

No sabemos como traer de la fuente de verdad la parte que hace falta para interpretar y responder un multipregunta.
Separar el mensaje en filas rompe lo que esta ligado, y las mediciones del repo lo muestran: con todo el contexto se
responde bien. Sin separar, lo unico que traia informacion eran los embeddings, y no traen lo que pide razonamiento.
Traer el rubro entero o la FAQ entera no escala a tiendas grandes, por tokens y latencia. Y cubrir el castellano del
cliente con funciones de codigo ya se probo: se pisan y no terminan nunca.

## 2. Lo que se aprendio y no se discute mas

- **El codigo nunca lee las palabras del cliente.** Lee solo lo que escribe Luna, con el vocabulario cerrado de la
  fuente. Si una funcion necesita conocer una palabra del cliente, esta mal ubicada y va a Luna. Lo que hizo la FICHA 120
  y rompe esta regla, el lector de cifras sobre las condiciones, las marcas negadas por frase, "un par" y la nota de lo
  no atado, se saca del flujo en esta ficha.
- **El navegante no es un metodo:** armaba los candidatos desde el oro. Su 35 y 36 de 36 es el techo de Luna con la
  informacion perfecta, no algo replicable.
- **Los embeddings miden parecido de tema.** No razonan "que no sea", "el mas barato" ni "con jack para la tablet". Lo
  confirman las fuentes de la seccion 7: las exclusiones y los topes van como filtro literal, no al embedding.
- **El dato que la fuente no trae es no resuelto, no "no cumple".** Hecho en la 120, `informacion2.SIN_DATO`.
- **Las cuentas son del codigo** y se escriben como frase debajo de la venta, `otras.redactar`.

## 3. El diseno: Luna busca como busca Claude en un repo

Claude no usa embeddings para encontrar codigo: mira el indice de carpetas, busca literal con un patron, lee lo que
encontro, y si no sirve cambia la busqueda. Decide el modelo que buscar; la herramienta ejecuta literal. Adaptado:

**Las herramientas de Luna:**
1. **ver_tienda:** los rubros, y por rubro sus columnas con los valores que existen y cuantos productos tiene. Es el
   indice, como mirar las carpetas. Crece con las columnas, no con los productos. Puede ir fijo en el prompt, en cache.
2. **buscar:** texto, rubro, filtros literales sobre columnas, exclusiones con `_no`, orden y cuantos. El codigo filtra
   literal, ordena, y si hay texto rankea por palabras y embeddings dentro de lo filtrado. Devuelve filas compactas con
   lo que cumple, no cumple o la fuente no dice. Es `buscador.buscar` con las anotaciones de `informacion2.anotar`.
3. **ver_producto:** la ficha entera de un id.
4. **faq:** los temas mas parecidos con su respuesta literal, y el costo de envio.
5. **responder:** el texto, y por cosa pedida los ids, la cantidad, el destino y el veredicto. El codigo agrega el
   presupuesto y verifica.

**El flujo:**
1. Luna lee el mensaje entero, sin separar, con el indice a la vista.
2. Primera vuelta: todas las busquedas que necesita, juntas, en paralelo.
3. Mira las filas. Si algo no sirve o depende de otra cosa, "de la misma marca que el mouse", busca otra vez con lo que
   ya eligio. **Tres vueltas como maximo**; despues responde con lo que tiene y pregunta lo que falta.
4. Responde. El codigo hace las cuentas, agrega el presupuesto y verifica ids y montos contra lo que trajeron las
   herramientas.

**Por que escala:** Luna nunca ve el catalogo; ve el indice de rubros y columnas, chico, y solo las filas que pide. El
costo depende de cuantas cosas pide el cliente, no de cuantos productos tiene la tienda.

**Lo que ya existe:** la FICHA 118 probo el agente con herramientas, `herramientas/agente.py`, y dio 36 y 35 de 36
lineas en diez mensajes dificiles; el problema fue la latencia por las vueltas, no la calidad. Lo nuevo es el indice,
para que la primera vuelta ya busque bien, las busquedas en paralelo, el tope de vueltas y las anotaciones de la 120.

## 4. Los riesgos

- **La latencia:** cada vuelta es una llamada. Con indice y busquedas en paralelo se espera una o dos vueltas; se mide.
- **Luna puede no buscar algo que el cliente pidio.** Lo ve el corrector por linea del oro, "sin linea". Si pasa
  seguido, se le agrega a responder una lista de lo pedido que el codigo cruza con las lineas.
- **Filtros mal escritos por Luna,** una columna o un valor que no existe: la herramienta devuelve el error con los
  valores validos, y cuenta como vuelta.

## 5. Como se mide, en orden, antes de proponer otra cosa

1. **Sacar del flujo del banco** lo que lee palabras del cliente, seccion 2. La bateria y `informacion2.py` sin esos
   casos siguen pasando.
2. **El arnes sin modelo:** por cada linea del oro de los 54 mensajes, la busqueda que haria un agente correcto,
   escrita a mano como en `probar_catalogo.py`, tiene que traer lo que sirve. Si no lo trae, la herramienta se arregla
   antes de probar a Luna.
3. **Luna con las herramientas, los 54 mensajes, dos corridas.** Las mismas cuentas de `navegante74.py --tabla`:
   lineas, bien para el cliente, texto bien, inventados, y ademas vueltas y latencia por mensaje.
4. **Cada falla al primer paso donde se aparta del oro:** no busco lo pedido, la busqueda no trajo, eligio mal entre lo
   traido, o redacto mal. Solo se arregla la clase, nunca el caso.

La vara para comparar es la cadena A de la FICHA 120: 120 y 124 lineas de 144, 49 y 50 mensajes enteros y con texto
bien, p90 de 11 s.

## 6. Lo que espera a Martin

- **D018:** la fuente lista el NV2 solo para PC y notebook; el oro lo da por bueno para PS5. ¿Gana la fuente o el oro?
- **El envio gratis,** por compra o por destino: la decision de K20.

## 7. Las fuentes de lo investigado el 1-dic

- REAlign, alineacion de requisitos y evidencia en consultas compuestas de comercio: separar lo exigido de lo
  preferido y tratar el dato ausente como no resuelto. https://arxiv.org/pdf/2608.02500 , con fecha de 2026, sin
  verificar.
- Hint-Augmented Re-ranking, IJCNLP-AACL 2025: el modelo parte la consulta en pistas para buscar y filtrar; reordenar
  todo con el modelo es lento. https://aclanthology.org/2025.ijcnlp-short.19/
- El techo de recuperacion de reordenar con el modelo: mejora mucho lo que pide razonamiento y nada lo semantico simple.
  https://arxiv.org/pdf/2609.27953
- Los embeddings no ven la negacion; se resuelve como filtro antes de buscar.
  https://towardsdatascience.com/embeddings-arent-magic-the-predictable-failure-modes-of-rag-retrieval-enterprise-document-intelligence-vol-1-2/
  y https://infersense-labs.ai/blog/why-embeddings-dont-work/
- No se encontro un estudio controlado de busqueda con vueltas contra una sola pasada en consultas con negacion: lo
  decide la medicion de la seccion 5.

# CLAUDE.md — lo primero que lee toda sesión

Este archivo se inyecta en cada sesión. **Si algo de otro archivo lo contradice, gana este.** La versión
anterior, con las historias de cada regla, está en `archivo/documentacion/CLAUDE_hasta_16oct.md`.

---

## 0. LA PUERTA

1. **Se trabaja SOLO en `main`.** Nada de ramas, ni de prueba ni de respaldo, ni pull requests. Si el arnés
   asigna una rama, se ignora: el hook hace el `checkout main`.
2. **Pushear a `main` deploya**, salvo que el cambio toque solo lo que está en `paths-ignore` de `deploy.yml`.
   **El push se consulta siempre con Martín**, una vez, al final, diciendo qué toca y qué se rompería.
3. **El estado no está en ningún resumen.** Lo abierto está en `PENDIENTE.md`, lo hecho en `git log`, los
   números en el código. Un `.md` que contradice al código está mal.
4. **Producción se lee sin issue:** `python3 banco_pruebas/produccion.py --desde 6h` da los logs y la charla
   literal; `--usuario <numero>` una sola. El entorno trae la cuenta de solo lectura. Sin `gcloud`, comentando
   `/logs` en el issue 31.
5. **Dónde está cada parte del camino vivo lo dice `MAPA.md`, y sólo ése.** El camino es `orchestrator` →
   `app/core/flujo/turno.procesar_turno` → `nuevo/turno.responder`: la llamada 0 separa y traduce, los cinco nexos
   con Jev buscan, el código pone los datos y la segunda llamada retoca y manda los comandos del pedido. `arquitectura/MAPA_CABLEADO.md` y las fichas hasta la 82 describen caminos ya borrados.
6. **El sistema entero lo dice `arquitectura/ESQUELETO.md`, y se lee entero antes de proponer.** Martín, 4-dic: una
   propuesta dice qué componente toca y qué uniones cambia, para que nada quede descolgado. Lo cuida
   `tests/test_esqueleto.py`.

---

## 1. EL OBJETIVO Y EL PLAN — lo único que se trabaja hasta que esté hecho

**El objetivo:** que el bot venda y no alucine. En orden: que responda bien, con la plata bien; que sea
conciso, sin repetir; que la memoria de la charla no se pierda.

**Martín, 8-dic:** el bot de producción de hoy y sus configuraciones se van a usar muy poco, y el modelo de producción
pasa de Gemini a Luna. Lo que pasa a producción es el arnés del formulario, `banco_pruebas/formulario/`, con el plan de la
FICHA 129, `arquitectura/FICHA_129_las_reglas_que_se_controlan_solas.md`. Donde este archivo habla de Gemini o del camino
vivo, vale hasta ese pase.

**Qué es correcto, Martín, 6-dic:** hay dos fuentes de verdad, la tienda y lo que dijo el cliente. Una respuesta es
correcta cuando contesta todo lo que coincide entre las dos, y sobre lo que no coincide lo dice, ofrece lo más cercano
o pregunta una sola vez. Se revisa con cuatro casilleros: bien, repregunta justificada, repregunta innecesaria y mal;
mal se separa en entendió mal, olvidó o inventó. El diseño del arnés que lo cumple, para Verifika y para otros
proyectos, está en `arquitectura/ARNES.md`. Martín le dio el ok el 6-dic: es el plan, y lo de abajo queda como historia hasta que el
arnés pase a producción.

**Cómo se mide y qué se trabaja, Martín, 11-dic. Gana sobre todo lo de abajo que diga otra cosa.** La vara automática y
el oro no deciden si un cambio entra: no sirvieron. Se mide contra las dos fuentes de verdad, con la prioridad 1 y los
cuatro casilleros de arriba; repreguntar cuando hace falta y decir "no tengo ese dato" están bien. Se revisa turno por
turno dentro del flujo, qué recibió Luna, qué devolvió, qué hizo el código y qué leyó el cliente, con tres corridas por
cambio. Se trabaja sobre el bot del banco, `banco_pruebas/formulario/`, no sobre el de WhatsApp. El plan es la FICHA 132,
`arquitectura/FICHA_132_luna_redacta_sin_llenar_datos.md`: Luna redacta y no llena ningún dato; el código pone los datos
y decide la plata, el stock y el pedido. Los tests de la batería quedan como candado de lo que ya anda.

**El plan desde el 13-dic, Martín: el sistema robusto por etapas y el registro de lo que funciona.** Producción queda
como estaba. En el banco se rearma el sistema etapa por etapa: traducción, interpretación, subpreguntas, razonamiento y
orden, y redacción, que es la FICHA 132. Se empieza por la traducción y la interpretación. Lo que mejor funciona en
cada etapa, medido con tres corridas, se sube al registro de la sección 4 de la FICHA 133,
`arquitectura/FICHA_133_el_sistema_robusto_por_etapas.md`; lo descartado también, para no volver a proponerlo. Las
propuestas de afuera no se descartan a la primera: se prueban.

### El flujo de un mensaje, desde el 17-nov

Por orden de Martín, el turno lo contesta el flujo nuevo de dos llamadas, `app/core/flujo/nuevo/`, FICHA 101. El agente
de la FICHA 83 quedó archivado: se vuelve a él con git revert.

1. **La llamada 0** separa el mensaje en líneas y traduce cada una a una búsqueda, con el modelo de `FLUJO_MODELO`.
2. **Los cinco nexos** buscan en la tienda: producto, nombrado, condición, tema y destino, con los embeddings de lo que
   escribió la llamada 0 contra el índice de la tienda, y Jev en lo dudoso. El código arma la respuesta con filas reales.
3. **La segunda llamada** retoca ese texto y manda los comandos del pedido, la cotización y el cobro, que aplica el
   código: el ejecutor pone montos, envíos y reparto. El verificador controla el texto; si marca, sale el del código.
4. **La memoria** es el historial y `memoria_agente`: el pedido anotado, lo cotizado, el pago, el tope, lo que dijo el
   cliente y lo que ya vio.

### Lo medido

- **La vara sin modelo:** `tests/test_flujo_nuevo.py`, las 26 charlas pasan por el webhook vivo con las piezas grabadas
  del banco, `banco_pruebas/flujo/segunda.py`: 58 de 75 turnos el 17-nov. Lo que falta, por causa, en
  `PENDIENTE.md`. El 72 de 75 del agente archivado de la FICHA 83 no vale como referencia: era sobre las 26 charlas
  escritas por nosotros, y con charlas reales dio 80 de 113 turnos el 3-nov, FICHA 91; Martín, 27-nov, no se vuelve a él. Vale acertar o repreguntar, lo que importa es no errar.
- **Con el modelo**, `segunda.py --correr <etiqueta>`: un centavo por corrida.
- **Las alucinaciones:** `banco_pruebas/alucinaciones.py` inyecta cada clase en las respuestas grabadas, compatibilidad
  incluida: el verificador caza el 99,3%, con 0 falsas alarmas. Lo que sigue marcado después de corregir no sale.
- **Lo que falla, por causa**, en `PENDIENTE.md`, SIGUE 1.

### Lo que sigue

**El pase se hizo el 17-nov.** Desde entonces, en el banco, el rumbo pasó a Luna con herramientas: el contrato
cerrado entre Luna y el código, FICHA 123, `arquitectura/FICHA_123_el_contrato_cerrado.md`, al que se llega observando
cómo pide el modelo, FICHA 124, `arquitectura/FICHA_124_como_busca_luna.md`. Las dos se leen antes de proponer, junto
con el esqueleto, `arquitectura/ESQUELETO.md`. Desde el 6-dic el plan es la FICHA 126, `arquitectura/FICHA_126_la_vara_fija_y_la_respuesta_escrita_por_el_codigo.md`: la vara fija y automatica primero, y despues la respuesta escrita por el codigo sobre lo que entrega Luna. Las fichas 100 a 122, y la 125, quedan como historia: cada una dice de dónde viene,
y `git log` cuenta el orden. Nada se informa como robusto sin decir con qué entradas se probó y con cuáles no. Se sigue
el orden de `PENDIENTE.md`, y el bot sigue con la FICHA 102. Cada arreglo queda en producción.

El resto está en `PENDIENTE.md`. Desde el 11-dic, el plan de la FICHA 126 y la vara de este apartado quedan como
historia: manda la FICHA 132 y la forma de medir de arriba.

### Qué es parche, y cómo no se cae en eso

- **Un arreglo corrige la causa donde vive, y cubre la clase entera.** La prueba: si mañana llega la misma
  falla dicha de otra forma, ¿queda cubierta sin tocar nada?
- **Se mide, no se cree.** Un cambio que mueve sólo el caso que lo motivó es parche y no entra. Lo decide la revisión
  turno por turno con los cuatro casilleros, en tres corridas y con charlas que la sesión no escribió, no la impresión
  de la sesión.
- **No se suma un campo, una pregunta o una capa nueva por cada falla.** Ese es el patrón que trajo la
  maraña. Lo que falla seguido, se le achica al modelo.
- **Si para que pase un caso hay que cambiar un test, sumar una palabra a una lista o poner un umbral, se para
  y se consulta a Martín.**

---

## 2. CÓMO SE TRABAJA UNA SESIÓN

- **Una ficha, una sesión.** Se hace, se mide, se pushea con el ok de Martín, se cierra.
- **Al arrancar**, el hook `scripts/setup_test_env.sh` imprime los últimos commits y `PENDIENTE.md`.
- **Lo que queda pendiente se escribe como un test que falla**, `xfail(strict=True)`, con motivo que empieza
  con `A MEDIAS:` o `PLAN:`. Los techos de `tests/*_techo.json` sólo bajan.
- **Un umbral se cambia en su propio commit, antes del trabajo que lo hace pasar**, con las cuentas escritas.
- **El que implementa no reescribe la vara.** Un test se edita sólo si el requisito cambió, y el commit lo dice.
- **Al arrancar, se sigue el primer ítem SIGUE de `PENDIENTE.md`**, sin volver a preguntarlo.
- **Al cerrar** se reescribe en `PENDIENTE.md` el ítem DONDE VA, se reordenan los SIGUE y se borra lo hecho u
  obsoleto: máximo veinte ítems, con candado en `tests/test_pendiente.py`. Lo hecho no se escribe en ningún
  otro lado: lo cuenta `git log`, así que los commits se escriben para entenderse solos.
- **Una sesión no termina con trabajo sin mergear.** O está en `main`, o está descartado por escrito.
- **Un parche no puede tocar `.github/workflows/`:** un cambio de workflow va en su propio commit por la
  integración de GitHub.
- **Ninguna propuesta sin la evidencia del caso**, 30-oct, Martín: antes de proponer, se muestra lo grabado del caso, qué
  recibió el modelo, qué hizo y qué contestó. Si no se muestra, la propuesta no vale.
- **Se revisa la prueba antes de creer el número.** Cada falla se clasifica contra lo grabado: faltó el dato, la
  herramienta confundió, el modelo se equivocó, la casilla está mal, o la prueba está rota. Solo se arregla lo del bot.
  El 30-oct, K20 y K21 sueltos fallaban por el pedido roto que les daba el banco, no por el modelo.

---

## 3. LAS REGLAS QUE MANDAN

1. **La orden directa de Martín se ejecuta.** Se marca el riesgo en una línea, se ejecuta, y si sale mal se
   vuelve con git.
2. **No se abren ventanas de opciones sobre los pasos.** La duda técnica se resuelve decidiendo. Sólo se
   pregunta, corto, cuando falta un dato que no está en el repo.
3. **Cero cosas sueltas.** Un repo, un servicio, un camino vivo. Por cada cosa nueva, se borra una vieja.
4. **Nada de flags apagadas** ni caminos nuevos al lado del viejo. Lo acordado se hace vivo; si falla, git.
   Lo único configurable es config operativa: secretos, ids de tienda, modelos, timeouts y umbrales.

---

## 4. LA CLAVE

- **La gratis es el default para probar**, y se prueba. Ante 429 se reintenta; si se agota la cuota del día,
  se sigue al día siguiente. No se cambia a la paga.
- **OpenRouter con un modelo gratis**, su clave ya está en el entorno, es para medir el código y lo que recibe el modelo:
  1.000 pedidos por día. Antes de deployar, una corrida con Gemini, que es el modelo de producción, confirma.
- **La paga sólo si Martín la pide en esa sesión.** El hook `scripts/guard_clave.sh` la frena salvo que el
  comando lleve `MARTIN_AUTORIZO_LA_PAGA=<fecha>`. Nunca `GEMINI_API_KEY=$GEMINI_API_KEY_PROD`.
- **Tope diario de la paga** para todas las corridas, en `banco_pruebas/libro_paga.py`. Lo gastado:
  `python3 -m banco_pruebas.libro_paga`. Antes de una tanda con la paga, se le dice a Martín cuánto cuesta.
- **Producción va con la paga, y eso no se toca.**

---

## 5. LO QUE NO SE ESCRIBE NI SE PIDE

- **El modelo no se escribe en ningún documento.** Lo define `app/config.py`. Lo barato es el default; pasar a
  uno más caro se consulta.
- **Mercado Pago y el CBU no se piden.** El cobro cae al link de demo, `DEMO_LINK_PAGO`, y es una decisión
  tomada, no un defecto. Cuando Martín quiera el link real, lo dice él.
- **El bot pide el nombre y nada más.** Ni DNI, ni CUIT, ni tarjeta, ni CBU.
- **Los números de la fuente** —cuántos productos, temas o categorías— no se copian a un documento. Están en
  `papeles/INVENTARIO_FUENTE.md`, que tiene candado.

---

## 6. INFRAESTRUCTURA Y FUENTE

- **Servicio vivo: `agente-bot`.** Es el único que se deploya. `video-engine` queda apagado y no se borra.
- **Deploy sólo por push a `main` o `./deploy.sh`.** Después de cada deploy, se verifica el verde en GitHub.
- **La config vive en `config.py`.** El servicio lleva sólo secretos y `TIENDA_ID`, en Secret Manager.
- Región `southamerica-east1`, proyecto `memory-engine-v1`, Firestore, FastAPI, Python 3.11 o más.
- **Catálogo y FAQ viven en `data/clientes/<tienda>/`** y se suben por `/admin/upload-catalog` y
  `/admin/upload-faq`. No se tocan sin permiso, ni se regeneran, ni se crean otros.

---

## 7. REGLAS TÉCNICAS

0. **El modelo nunca inventa identidad.** La decide una función determinista con tres veredictos: `exists`,
   `ambiguous`, `not_found`. Ante `ambiguous`, se pregunta. Toda herramienta comercial usa un id certificado.
   Compatibilidad es otro eje y no se mezcla.
1. **Multi-tenant:** toda función que toca datos recibe o resuelve `tienda_id`. La tienda nunca la decide el
   modelo.
2. **Anti-alucinación en dos lados:** el prompt y el código. El código siempre puede invalidar al modelo.
3. **Toda afirmación sobre un producto se mapea a un id.** Si no, se descarta.
4. **Cada paso loguea con `trace_id`.**
5. **Un test dice sobre cuántos casos pasó**, no sólo que pasó.

---

## 8. CÓMO SE COMPORTA CLAUDE CODE

- Se trabaja en la raíz del proyecto. Se lee el archivo entero antes de editarlo.
- No se toca `requirements.txt` sin decir qué se suma y por qué. No se corre nada de producción sin permiso.
- Antes de un cambio grande: qué archivos toca, qué se rompería, y cómo se vuelve con git.
- **Respuestas concisas, sin corchetes ni paréntesis innecesarios:** Martín usa lector de voz.
- **Español argentino, voseo.**

```bash
python3 -m pytest -q                       # la batería offline, sin modelo
python3 -m pytest tests/test_flujo_nuevo.py -s  # la vara: las 26 charlas por el flujo nuevo, sin modelo
python3 banco_pruebas/flujo/segunda.py s2 --ver  # lo mismo, con lo que lee el cliente
python3 banco_pruebas/flujo/segunda.py --correr <etiqueta> [K21]   # con el modelo, cada llamada grabada
uvicorn app.main:app --reload --port 8080  # correr local
```

Desde Windows: `.venv\Scripts\python -m pip install -r requirements.txt pytest`; si `pydantic-core` no compila,
se instala sin el pin, sin tocar `requirements.txt`. **En PowerShell no se usa `>`:** escribe UTF-16 y rompe
los archivos de configuración.

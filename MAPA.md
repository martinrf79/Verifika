# MAPA — qué querés tocar, a qué archivo ir

Una sola página. No cuenta el estado ni las reglas: eso es el bloque 0 de
`CLAUDE.md` y `PENDIENTE.md`. Esto dice DÓNDE ESTÁ CADA COSA.

## Con qué arranca una sesión nueva — cinco archivos y ninguno más

1. El bloque 0 de `CLAUDE.md`, que son las reglas.
2. Esta página.
3. `arquitectura/ESQUELETO.md`: el sistema entero, sus componentes y las uniones entre ellos.
4. `arquitectura/REFERENCIAS_ANTHROPIC.md`: de qué página de Anthropic sale cada configuración del modelo.
5. `PENDIENTE.md`: dónde va el trabajo y la ficha abierta. Sólo ahí se nombra. El plan está en `CLAUDE.md`.

**Arranque corto:**

1. El camino vivo es `orchestrator` → `flujo.turno.procesar_turno` → `flujo.nuevo.turno.responder`: la llamada 0, los cinco nexos con Jev, la segunda llamada; ejecutor y verificador.
   El motor busca. Lo viejo está en `archivo/` y NO se reenchufa.
2. Se lee entera la ficha abierta que nombra `PENDIENTE.md` antes de tocar una mejora.
3. No se crea una función sin mirar si ya existe. La identidad la certifica
   `motor.lo_nombra`; la plata, `calculadora`.
4. No se cambia el diseño sin preguntarle a Martín.
5. Cada falla real de WhatsApp entra como caso en `tests/test_flujo_nuevo.py`
   ANTES de arreglarla.

## El bot que corre — `app/`

| Qué querés tocar | Archivo |
| --- | --- |
| Entrada de WhatsApp y Telegram, webhooks | `app/main.py` |
| Despacho, anti-jailbreak, reset | `app/core/orchestrator.py` |
| El turno entero: la charla, el flujo nuevo, guardar el historial y su memoria | `app/core/flujo/turno.py` |
| El flujo nuevo de dos llamadas, FICHA 101: el turno, con sus piezas en vivo y lo que hace si una cae | `app/core/flujo/nuevo/turno.py` |
| La llamada 0: separa el mensaje en lineas con producto, condiciones y destino, el prompt v7; "?" si no sabe el producto | `app/core/flujo/nuevo/llamada0.py` |
| Los cinco nexos: rubro y producto, tema, nombrado, condicion; destino y el contrato | `app/core/flujo/nuevo/rubro.py`, `tema.py`, `nombrado.py`, `condicion.py`, `contrato.py` |
| Los embeddings en vivo contra el indice de la tienda, y Jev en lo dudoso | `app/core/flujo/nuevo/vectores.py`, `jev.py` |
| El indice de embeddings de la tienda | `data/clientes/<tienda>/indice_embeddings.json.gz` |
| La segunda llamada chica: retoca el texto del codigo y manda los comandos del pedido | `app/core/flujo/nuevo/segunda.py` |
| Lo que quedo del agente archivado: el pedido, el presupuesto, el cobro con el lead, la calculadora y la memoria | `app/core/flujo/agente.py` |
| El verificador: cada afirmacion de la respuesta contra la fuente | `app/core/flujo/verificador.py` |
| La ficha de un producto en texto y los numeros de lo mostrado | `app/core/flujo/interprete.py` |
| Lo que dijo el cliente, las lecturas que cierran y lo supuesto hasta que acepta | `app/core/flujo/borrador.py` |
| La agenda: el menu de acciones que cumple el ejecutor | `app/core/flujo/agenda.py` |
| Lo que el codigo reconoce en un texto: modelos, rubros, temas, montos; la respuesta corta contra lo que espera la pregunta | `app/core/flujo/marcador.py` |
| Lo que dijo el modelo, llevado a la forma que cumple el ejecutor: la forma normal | `app/core/flujo/normal.py` |
| Cada pregunta de la agenda, cumplida con las herramientas, y el candado | `app/core/flujo/ejecutor.py` |
| Identidad de un producto y búsqueda por condiciones | `app/core/flujo/catalogo.py` |
| El catálogo como tabla y la ficha de un producto | `app/core/flujo/tabla.py` |
| La respuesta al cliente, escrita por el código | `app/core/flujo/redaccion.py` |
| El estado único de la charla | `app/core/flujo/estado.py` |
| Índice de la tienda, rubro, cuenta, envío, compatibilidad | `app/core/agente.py` |
| El motor: buscar, identidad, filtros, cuenta | `app/core/motor.py` |
| La puerta vieja al modelo, sin uso en app/: el banco anota el gasto ahi | `app/core/llm_reintento.py` |
| Campos y filtros del catálogo | `app/core/filtros_catalogo.py` |
| Cuenta, precios, envío | `app/core/calculadora.py`, `app/core/envio.py` |
| Textos del cobro | `app/core/pago.py` |
| Aviso de lead | `app/core/leads.py` |
| Prosa fija de la casa | `app/core/guia_venta_prosa.py` |
| Leer y escribir Firestore | `app/storage/firestore_client.py` |
| Configuración y secretos | `app/config.py` |

## La fuente de verdad — `data/`

Catálogos y FAQ por tienda, bajo `data/clientes/<tienda>/`. En producción el
catálogo se lee de Firestore; esto es la carga y el respaldo. No se toca sin
permiso.

## El flujo nuevo — `banco_pruebas/flujo/`

El camino que reemplaza al agente, FICHA 100. Vive solo en el banco y pasa a `app/` todo junto cuando supere al agente
en las mismas charlas. Un archivo por paso; todo se califica sin gasto desde `grabado/`.

| Qué querés tocar o medir | Archivo |
| --- | --- |
| Las rutas y el código de producción sin red ni modelo, que comparten todos los pasos | `banco_pruebas/flujo/entorno.py` |
| El flujo de punta a punta, contrato de la FICHA 96, y el nexo de destino | `banco_pruebas/flujo/flujo_nuevo.py` |
| La llamada 0: prompts, modelos y su vara; la elegida es `MODELOS["luna"]` con el prompt v7, FICHA 102 | `banco_pruebas/flujo/llamada0_modelos.py`, `llamada0_vara.py`, `engranaje0.py` |
| Los embeddings: la receta, la única función que pide vectores, el registro de cada nexo y el índice de la tienda | `banco_pruebas/flujo/embeddings.py`, `vectores/` |
| Cuántos candidatos hacen falta | `banco_pruebas/flujo/embeddings_candidatos.py` |
| Nexo de rubro y producto; la regla de la v2, hasta el 18-nov | `banco_pruebas/flujo/nexo_rubro.py` |
| Nexo de tema de la FAQ | `banco_pruebas/flujo/nexo_tema.py` |
| Nexo de producto nombrado | `banco_pruebas/flujo/nexo_nombrado.py` |
| Nexo de condición y su vara | `banco_pruebas/flujo/nexo_condicion.py`, `nexo_condicion_vara.py` |
| Nexo de destino, su vara sobre lo grabado | `banco_pruebas/flujo/nexo_destino.py` |
| Jev, que elige de listas cerradas lo dudoso | `banco_pruebas/flujo/jev.py` |
| Los 40 reales y las 365 | `banco_pruebas/flujo/reales.py`, `bancos/las365.json` |
| Las 140: las 70, las otras 70 y los nombrados | `banco_pruebas/flujo/bancos/`, `momento0_b.py` |
| Lo que devolvieron los modelos, los puntajes y Jev | `banco_pruebas/flujo/grabado/` |
| Pruebas ya decididas fuera del camino: la suma de fragmentos y Shopify | `banco_pruebas/flujo/antecedentes/` |

## Medición — `banco_pruebas/`

| Qué querés medir | Archivo |
| --- | --- |
| Producción: charlas reales, invariantes, `agente_turno` | `banco_pruebas/produccion.py` |
| El diseño del arnés: las dos fuentes de verdad, qué es correcto, los siete pasos de un mensaje y el orden de construcción | `arquitectura/ARNES.md` |
| La ficha que contesta WhatsApp con `FORMULARIO_MOTOR=ficha`, rehecha el 13-dic con el contrato de la FICHA 123: la lectura por líneas y operaciones y la redacción por bloques, el código que resuelve cada línea y lo común | `app/core/formulario/ficha.py`, `ficha_lineas.py`, `ficha_base.py` |
| El diagnóstico de punta a punta por la puerta de WhatsApp, turno por turno | `banco_pruebas/diagnostico_13dic/diag.py` y `ver.py` |
| La prueba del formulario, 6-dic, aparte de todo: una sola llamada llena el pedido entero, con su oro, su vara y la línea de base de Luna; se lee su README | `banco_pruebas/formulario/` |
| Las 26 charlas por el flujo nuevo con las piezas grabadas, sin modelo: la vara del bot | `banco_pruebas/flujo/segunda.py`, `tests/test_flujo_nuevo.py` |
| El candado: las charlas reales grabadas con SQL, sin modelo, los turnos que andaban no cambian | `banco_pruebas/examen_real/candado.py`, `tests/test_candado_examen.py` |
| El diagrama del flujo: las funciones de `app/` en cajas numeradas, el cableado real entre cajas y la memoria; lo genera el código y un test lo cuida | `banco_pruebas/diagrama.py`, `arquitectura/DIAGRAMA_FLUJO.md`, `tests/test_diagrama.py` |
| En qué caja del flujo se rompe un turno, sin modelo: la traza por cajas y una regla por frontera | `banco_pruebas/traza_cajas.py`, `tests/test_cableado_cajas.py` |
| Qué funciones de `app/` se ejecutan de verdad en las charlas, y las candidatas a archivar | `banco_pruebas/funciones_ejecutadas.py`, `banco_pruebas/funciones_nunca_ejecutadas.json` |
| Las 58 por el flujo nuevo, sin modelo: el instrumento del cableado | `banco_pruebas/cableado58.py` |
| La multipregunta de los siete artículos miles de veces, con el cliente y el modelo simulados | `banco_pruebas/simulador.py` |
| Lo que devuelve el intérprete en cada turno de las 58 y las K, escrito a mano como agenda | `banco_pruebas/agendas58.py` |
| Cada compleja dicha de muchas formas, con el modelo real: la vara para cambiar la consigna | `banco_pruebas/variantes.py` |
| El camino fijo con la traduccion perfecta: las 58, las J y las K por el webhook, sin modelo, FICHA 92 | `banco_pruebas/camino_fijo.py` |
| La llamada 1 que separa y traduce, con la gratis, y su vara; FICHA 93 | `banco_pruebas/separar_charlas.py` |
| Las traducciones grabadas de seis modelos, turno por turno por el camino fijo, contra la agenda a mano, sin modelo | `banco_pruebas/camino_grabadas.py` |
| Jev, el índice en niveles y las dos vueltas; los siete casos de producción charla entera, FICHA 75 | `banco_pruebas/jev/` |
| Las 16 charlas de razonamiento con memoria y lo correcto de cada turno; Python con menú, FICHA 76 | `banco_pruebas/pregunta_razonada/` |
| La ficha nativa: el paso libre, la ficha, su vara y cuánto ata el código, FICHA 76 | `banco_pruebas/pedido_documento/` |
| El pedido que queda en el bot por la vara de la ficha: la ficha viva o las grabadas, por el ejecutor | `banco_pruebas/pedido_documento/medir_pedido.py` |
| Los siete casos de producción, charla entera por el camino vivo, con su piso | `banco_pruebas/pedido_documento/prod7_ficha.py` |
| Qué toca de la tienda cada parte: rubros y temas, productos y campos, por palabras y por significado, FICHA 77 | `banco_pruebas/cobertura.py`, `banco_pruebas/cobertura_capas.py` |
| El acto de cada parte sobre las 48, con la consigna unida y las reglas del código, FICHA 77 | `banco_pruebas/actos.py` |
| Los seis candidatos por significado sobre la primera traducción, en las 48 y las 58, FICHA 78 | `banco_pruebas/candidatos.py` |
| La respuesta de la tienda que pide cada parte: las tres listas, la información A, las pistas y las dos llamadas, FICHA 78 | `banco_pruebas/respuestas.py` |
| La traducción sola, la atadura y la salida, con las cien difíciles y el examen, FICHA 78 | `banco_pruebas/traduccion_sola.py`, `traduccion_dificil.py`, `traduccion_tercera.py` |
| El laboratorio del informe: lo que el codigo sabe de cada parte antes de la segunda llamada —la tienda, el renglon del pedido con sus razones, los casos y las premisas—, sobre la traduccion grabada, FICHA 78 | `banco_pruebas/lab_informe.py` |
| La lectura de los dos ejes contra la ficha nativa: sueltos, cadena, repeticiones y la segunda vuelta, FICHA 81 | `banco_pruebas/primera_ejes.py` |
| La vara por dato y las entrevistas de los datos del pedido, FICHA 81 | `banco_pruebas/vara_dato.py`, `banco_pruebas/entrevista_datos.py` |
| La plantilla de venta: las clases de pregunta de una tienda, un caso resuelto por clase, el llenado con la fuente validado por el ejecutor, y lo que devuelve cada motor del modelo, la traducción y la etiqueta, FICHA 80 | `banco_pruebas/plantilla_venta/` |
| El motor de casos de la FICHA 78, hasta que la búsqueda se rehaga sobre la plantilla de venta | `banco_pruebas/casos_plantilla.py`, `banco_pruebas/motor_casos.py` |
| Las entrevistas al modelo sobre cómo traduce y por qué falla, FICHA 78 | `banco_pruebas/entrevista_traduccion.py` |
| El acto armado por el código y la segunda vuelta con candidatos, descartados, FICHA 78 | `banco_pruebas/modos.py`, `banco_pruebas/etiqueta.py` |
| El puente del código desde las líneas, medido en las 200 sintéticas por agenda y por respuesta, FICHA 83 | `banco_pruebas/lineas_agenda.py`, `banco_pruebas/responder_lineas.py` |
| El buscador de la tienda: el modelo vende con buscar, presupuesto y un candado de datos, y su entrevista, FICHA 83 | `banco_pruebas/buscador_agente.py`, `banco_pruebas/entrevista_buscador.py` |
| El verificador de afirmaciones del buscador y su banco de alucinaciones inyectadas, FICHA 83 | `banco_pruebas/verificador.py`, `banco_pruebas/alucinaciones.py` |
| Lo que ya contestó el modelo, sin volver a pagarlo | `banco_pruebas/libro_paga.py`, `respuestas_modelo.jsonl` |
| Una mejora contra la base, charla por charla: el instrumento oficial | `banco_pruebas/puerta.py` |
| El cableado sin modelo: las charlas grabadas, el codigo de antes contra el de ahora | `banco_pruebas/grabadas.py` |
| La vara de las 58 | `banco_pruebas/vara_58.py` |
| Un turno por dentro | `banco_pruebas/sonda_turno.py` |
| El censo del cableado | `banco_pruebas/censo_cableado.py` |

Esta carpeta NO deploya y no entra a la imagen de Cloud Run.

## Batería offline — `tests/`

Corre sola en cada push a main, antes del deploy. Sin modelo y sin credenciales.

## Automático — `.github/workflows/`

| Workflow | Qué hace |
| --- | --- |
| `deploy.yml` | batería offline y deploy a Cloud Run |
| `sonda.yml` | atiende `/sonda` y `/vara` en un issue |
| `puente_cowork.yml` | atiende `/logs`: logs de producción e invariantes |

## Papeles — `papeles/` y `arquitectura/`

`arquitectura/` guarda las fichas de diseño, de la 59 en adelante; cuál está
abierta lo dice `PENDIENTE.md`. `MAPA_CABLEADO.md` es histórico. Las fichas cerradas (30 a 58) y los planes viejos están en
`archivo/fichas_cerradas/`. `papeles/` guarda decisiones, objetivo, deploy y
el inventario de la fuente.

## Apagado — `archivo/` y `reserva/`

Lo que no corre. `archivo/` es lo apagado; `reserva/` es lo reenchufable.
Ninguna de las dos deploya. Si algo de ahí hace falta, se mueve de vuelta a
mano y en su propio commit.

## Cómo se pide una medición

Se comenta en el issue 31, o desde una sesión de nube con `GCP_SA_KEY_B64`:

    python3 banco_pruebas/produccion.py --desde 6h
    /logs sev=INFO fresh=6h limit=300

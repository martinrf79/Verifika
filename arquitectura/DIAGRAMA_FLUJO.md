# DIAGRAMA DEL FLUJO — GENERADO, NO SE EDITA

Lo escribe `python3 banco_pruebas/diagrama.py` leyendo `app/`. `tests/test_diagrama.py` falla si una funcion queda sin caja o si este archivo no es el de hoy. Las cajas y sus reglas estan en `CAJAS` y `REGLAS`, en el script.

Limites: analisis estatico. Una referencia es un nombre que aparece en el codigo, no una llamada probada. Lo que se llama por `getattr`, o por texto, no se ve. Columna ALCANCE: `si` = alguna entrada la alcanza; `?` = ninguna la alcanza pero su nombre aparece escrito en otra parte de `app/`, hay que mirarla; `-` = ninguna la alcanza y su nombre no aparece en ningun otro lado de `app/`. Un `-` no prueba que sobre: puede usarla un script o un test.

Funciones y clases de nivel superior: 712. Entradas: `process_message`, `_declarar_config_efectiva`, `_precalentar_cache`, `health`, `health_tienda`, `root`, `telegram_webhook`, `upload_catalog`, `upload_faq`, `whatsapp_verify`, `whatsapp_webhook`

## Nivel 1 — el turno

```mermaid
flowchart LR
  C1["1 CANAL<br/>17 funciones"]
  C2["2 PUERTA<br/>3 funciones"]
  C3["3 MEMORIA<br/>43 funciones"]
  C4["4 CONTEXTO<br/>41 funciones"]
  C5["5 DOS LLAMADAS<br/>76 funciones"]
  C6["6 BUSCAR<br/>241 funciones"]
  C7["7 PEDIDO Y CUENTA<br/>156 funciones"]
  C8["8 COBRO<br/>20 funciones"]
  C9["9 RESPUESTA Y CONTROL<br/>79 funciones"]
  C10["10 TEXTOS Y GUARDAS<br/>17 funciones"]
  C1 --> C2 --> C3 --> C4 --> C5
  C5 --> C6
  C5 --> C7
  C5 --> C8
  C5 --> C9
  C9 --> C10
  C10 --> C3
```

Orden del turno: 1 CANAL, 2 PUERTA, 3 MEMORIA, 4 CONTEXTO, 5 BUCLE (el modelo llama 6 BUSCAR, 7 PEDIDO Y CUENTA y 8 COBRO), 9 RESPUESTA Y CONTROL, 10 TEXTOS Y GUARDAS, y vuelve a 3 para guardar.

- **1 CANAL**: el mensaje entra y la respuesta sale: webhooks de WhatsApp y Telegram, conectores, audio.
- **2 PUERTA**: antes del turno: anti-jailbreak y la palabra de reset.
- **3 MEMORIA**: cargar y guardar la charla: historial, memoria del agente, estado del pedido, Firestore.
- **4 CONTEXTO**: lo que ve el modelo: reglas, mapa de la tabla, lo que el cliente dijo, lo que la tienda no vende.
- **5 DOS LLAMADAS**: la llamada 0 que separa y traduce, la segunda que retoca y manda los comandos, y el turno.
- **6 BUSCAR**: los cinco nexos con sus embeddings y Jev; el catalogo, la FAQ, el motor, los filtros y la compatibilidad.
- **7 PEDIDO Y CUENTA**: el pedido que vive en el codigo, la cuenta, el envio, el reparto del pago y el ejecutor heredado.
- **8 COBRO**: el link de pago, los datos de transferencia, el lead y el aviso al dueno.
- **9 RESPUESTA Y CONTROL**: la respuesta atada, el verificador y los controles de lo que el modelo omitio.
- **10 TEXTOS Y GUARDAS**: la prosa fija de la casa y las guardas de salida.

### El cableado real entre cajas

Cada celda cuenta cuantas funciones de la caja de la fila nombran a una funcion de la caja de la columna. Es lo que hace el codigo, no lo que dice el orden de arriba. Una celda debajo de la diagonal es una vuelta hacia atras.

| de \ a | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **0** INFRA | · |  |  | 11 |  |  | 2 |  | 2 |  | 1 |
| **1** CANAL |  | · | 2 | 3 |  |  |  |  |  |  | 2 |
| **2** PUERTA |  |  | · | 2 |  |  |  |  | 1 |  | 1 |
| **3** MEMORIA | 2 |  |  | · |  | 2 | 3 | 1 |  | 1 | 3 |
| **4** CONTEXTO | 2 |  |  | 9 | · |  | 19 | 10 |  |  | 3 |
| **5** DOS LLAMADAS | 6 |  |  |  | 2 | · | 18 | 5 | 1 | 5 |  |
| **6** BUSCAR | 2 |  |  | 22 | 6 |  | · | 8 |  |  | 6 |
| **7** PEDIDO Y CUENTA | 1 |  |  | 18 | 6 |  | 145 | · |  | 1 | 3 |
| **8** COBRO | 2 |  |  | 6 |  |  |  | 4 | · |  | 3 |
| **9** RESPUESTA Y CONTROL | 1 |  |  |  | 4 | 25 | 80 | 8 |  | · |  |
| **10** TEXTOS Y GUARDAS |  |  |  | 2 |  |  |  |  |  |  | · |

## Nivel 2 — cada caja

### 1 CANAL

El mensaje entra y la respuesta sale: webhooks de whatsapp y telegram, conectores, audio. 17 funciones, 449 lineas.

| modulo | funcion | lineas | nombrada desde las cajas | alcance |
|---|---|---|---|---|
| connectors.base | `partir_respuesta` | 18 | · | si |
| connectors.base | `enviar_respuesta` | 14 | · | si |
| connectors.base | `BaseConnector` (clase) | 12 | · | si |
| connectors.telegram | `TelegramConnector` (clase) | 64 | · | si |
| connectors.telegram | `get_telegram_connector` | 5 | · | si |
| connectors.whatsapp | `WhatsAppMetaConnector` (clase) | 63 | · | si |
| connectors.whatsapp | `get_whatsapp_connector_for_tienda` | 4 | · | si |
| connectors.whatsapp | `estados_de_whatsapp` | 15 | · | si |
| connectors.whatsapp | `parse_whatsapp_payload` | 33 | · | si |
| core.transcriber | `transcribir_audio` | 28 | · | si |
| main | `_prosa` | 6 | · | si |
| main | `_sobrecarga` | 6 | · | si |
| main | `_process_and_reply_telegram` | 41 | · | si |
| main | `telegram_webhook` | 25 | · | si |
| main | `_process_and_reply_whatsapp` | 47 | · | si |
| main | `whatsapp_verify` | 24 | · | si |
| main | `whatsapp_webhook` | 44 | · | si |

### 2 PUERTA

Antes del turno: anti-jailbreak y la palabra de reset. 3 funciones, 66 lineas.

| modulo | funcion | lineas | nombrada desde las cajas | alcance |
|---|---|---|---|---|
| core.antijailbreak | `_normalizar` | 5 | · | si |
| core.antijailbreak | `evaluar_mensaje` | 17 | · | si |
| core.orchestrator | `process_message` | 44 | 1 | si |

### 3 MEMORIA

Cargar y guardar la charla: historial, memoria del agente, estado del pedido, firestore. 43 funciones, 454 lineas.

| modulo | funcion | lineas | nombrada desde las cajas | alcance |
|---|---|---|---|---|
| core.contexto_turno | `set_current_tienda` | 3 | · | si |
| core.contexto_turno | `get_current_tienda` | 6 | 4,7,10 | si |
| core.contexto_turno | `tienda_por_defecto` | 17 | 6 | si |
| core.estado_venta | `set_current_estado` | 7 | · | - |
| core.estado_venta | `set_envio_localidad` | 9 | 7 | si |
| core.estado_venta | `get_envio_localidades` | 3 | 7 | si |
| core.estado_venta | `get_ids_certificados` | 3 | 7 | si |
| core.estado_venta | `get_current_estado` | 4 | 7 | si |
| core.flujo.agente | `memoria_de` | 3 | · | si |
| core.flujo.agente | `estado_de` | 15 | 4,7 | si |
| core.flujo.estado | `leer` | 6 | 7 | si |
| core.flujo.estado | `_de_antes` | 8 | · | si |
| core.flujo.estado | `mostrar` | 7 | 7 | si |
| core.flujo.formulario_turno | `activo_para` | 3 | · | si |
| core.flujo.formulario_turno | `cerrojo` | 11 | · | si |
| core.flujo.formulario_turno | `_charla` | 2 | · | si |
| core.flujo.formulario_turno | `responder` | 14 | · | si |
| core.flujo.formulario_turno | `_con_ficha` | 10 | · | si |
| core.flujo.formulario_turno | `_charla_entera` | 2 | · | si |
| core.flujo.formulario_turno | `guardar` | 6 | · | si |
| core.flujo.turno | `procesar_turno` | 6 | 2 | si |
| core.flujo.turno | `_turno` | 23 | · | si |
| core.flujo.turno | `_con_historia` | 7 | · | si |
| storage.firestore_client | `_get_db` | 5 | · | si |
| storage.firestore_client | `_tienda_ref` | 4 | 8 | si |
| storage.firestore_client | `get_tienda_by_phone_id` | 24 | 1 | si |
| storage.firestore_client | `register_tienda` | 13 | · | - |
| storage.firestore_client | `get_all_products` | 35 | 0,6 | si |
| storage.firestore_client | `get_product_by_id` | 6 | 6,7 | si |
| storage.firestore_client | `get_categories` | 3 | 4 | si |
| storage.firestore_client | `upsert_product` | 4 | 0 | si |
| storage.firestore_client | `upsert_products_batch` | 31 | · | - |
| storage.firestore_client | `delete_all_products` | 18 | 0 | si |
| storage.firestore_client | `delete_all_faq` | 20 | 0 | si |
| storage.firestore_client | `invalidate_cache` | 15 | 0 | si |
| storage.firestore_client | `get_all_faq` | 22 | 0,4,6,7 | si |
| storage.firestore_client | `upsert_faq` | 5 | 0 | si |
| storage.firestore_client | `get_conversation` | 6 | · | si |
| storage.firestore_client | `save_conversation` | 33 | · | si |
| storage.firestore_client | `reset_conversation` | 13 | 2 | si |
| storage.firestore_client | `already_processed` | 15 | 1 | si |
| storage.firestore_client | `get_config` | 5 | 4,7,8,10 | si |
| storage.firestore_client | `set_config` | 2 | · | - |

### 4 CONTEXTO

Lo que ve el modelo: reglas, mapa de la tabla, lo que el cliente dijo, lo que la tienda no vende. 41 funciones, 584 lineas.

| modulo | funcion | lineas | nombrada desde las cajas | alcance |
|---|---|---|---|---|
| core.flujo.agente | `charla` | 8 | 5 | si |
| core.flujo.agente | `memoria_texto` | 9 | 5 | si |
| core.flujo.marcador | `_numero` | 2 | · | si |
| core.flujo.marcador | `_modelo` | 2 | · | si |
| core.flujo.marcador | `_palabras` | 3 | · | si |
| core.flujo.marcador | `_propias` | 2 | · | si |
| core.flujo.marcador | `_productos` | 40 | 9 | si |
| core.flujo.marcador | `_rubros` | 18 | 9 | si |
| core.flujo.marcador | `_temas` | 28 | · | si |
| core.flujo.marcador | `marcar` | 22 | 7 | si |
| core.flujo.marcador | `vocabulario_respuestas` | 10 | 7 | si |
| core.flujo.marcador | `_sacar` | 8 | · | si |
| core.flujo.marcador | `_mismo` | 3 | · | si |
| core.flujo.marcador | `respuesta` | 37 | 7 | si |
| core.fuente | `_norm` | 3 | · | si |
| core.fuente | `temas_consultables` | 8 | · | si |
| core.fuente | `_fichas` | 12 | · | si |
| core.fuente | `_senas_por_tema` | 16 | · | si |
| core.fuente | `certificar_tema` | 39 | · | si |
| core.fuente | `certificar_temas` | 21 | · | si |
| core.fuente | `_campos_prosa` | 3 | · | si |
| core.fuente | `_ficha_corta` | 44 | 6 | si |
| core.fuente | `_texto_del_tema` | 8 | · | si |
| core.fuente | `_criterio_del_tema` | 14 | · | si |
| core.fuente | `_de_la_casa` | 24 | · | si |
| core.fuente | `criterio_de` | 13 | 6 | si |
| core.fuente | `politicas_de` | 12 | 6,7 | si |
| core.fuente | `inventario` | 8 | · | ? |
| core.fuente | `_cotizar` | 11 | 6 | si |
| core.fuente | `_destino_legible` | 6 | · | si |
| core.fuente | `_destino_estable` | 7 | · | si |
| core.fuente | `_plazo_de` | 9 | · | si |
| core.fuente | `_umbral_de` | 5 | · | si |
| core.fuente | `_tabla_interior` | 12 | · | si |
| core.fuente | `_tarifas` | 14 | · | si |
| core.fuente | `_fila_de` | 11 | · | si |
| core.fuente | `cotizar_destinos` | 42 | 6 | si |
| core.guia_compra | `_norm` | 3 | · | si |
| core.guia_compra | `_singular` | 2 | · | si |
| core.guia_compra | `_no_vendidas` | 21 | · | si |
| core.guia_compra | `categoria_no_vendida` | 24 | 6 | si |

### 5 DOS LLAMADAS

La llamada 0 que separa y traduce, la segunda que retoca y manda los comandos, y el turno. 76 funciones, 1128 lineas.

| modulo | funcion | lineas | nombrada desde las cajas | alcance |
|---|---|---|---|---|
| core.flujo.nuevo.llamada0 | `busqueda` | 8 | · | si |
| core.flujo.nuevo.llamada0 | `valida` | 3 | · | si |
| core.flujo.nuevo.llamada0 | `leer` | 8 | · | si |
| core.flujo.nuevo.llamada0 | `pedir` | 14 | · | si |
| core.flujo.nuevo.segunda | `herramienta` | 8 | · | si |
| core.flujo.nuevo.segunda | `vistos_texto` | 9 | · | si |
| core.flujo.nuevo.segunda | `entrada` | 8 | · | si |
| core.flujo.nuevo.segunda | `llamar` | 16 | · | si |
| core.flujo.nuevo.turno | `Vivo` (clase) | 78 | · | si |
| core.flujo.nuevo.turno | `responder` | 71 | 3 | si |
| core.formulario.consenso | `_n` | 4 | · | si |
| core.formulario.consenso | `_raiz` | 2 | · | si |
| core.formulario.consenso | `_cond_clave` | 4 | · | si |
| core.formulario.consenso | `_reparto` | 7 | · | si |
| core.formulario.consenso | `_tiene_columna` | 3 | · | si |
| core.formulario.consenso | `_misma_frase` | 4 | · | si |
| core.formulario.consenso | `_mayoria` | 5 | · | si |
| core.formulario.consenso | `_votar` | 40 | · | si |
| core.formulario.consenso | `unir_casilla` | 103 | · | si |
| core.formulario.ficha | `_nul` | 2 | · | si |
| core.formulario.ficha | `_llamar` | 12 | · | si |
| core.formulario.ficha | `_renglon_texto` | 5 | · | si |
| core.formulario.ficha | `entrada` | 16 | · | si |
| core.formulario.ficha | `_total_dicho` | 4 | · | si |
| core.formulario.ficha | `descuadre` | 7 | · | si |
| core.formulario.ficha | `entrada_redaccion` | 5 | · | si |
| core.formulario.ficha | `armado` | 2 | · | si |
| core.formulario.ficha | `redactar` | 20 | · | si |
| core.formulario.ficha | `resolver` | 39 | · | si |
| core.formulario.ficha | `turno` | 14 | 3 | si |
| core.formulario.ficha_base | `n` | 3 | 9 | si |
| core.formulario.ficha_base | `_pesos` | 2 | 9 | si |
| core.formulario.ficha_base | `_k` | 2 | 9 | si |
| core.formulario.ficha_base | `existe` | 3 | · | ? |
| core.formulario.ficha_base | `_nombre` | 3 | 9 | si |
| core.formulario.ficha_base | `_precio` | 2 | 9 | si |
| core.formulario.ficha_base | `_temas` | 3 | · | si |
| core.formulario.ficha_base | `_legible` | 2 | 9 | si |
| core.formulario.ficha_base | `vocabulario_texto` | 13 | · | ? |
| core.formulario.formulario | `entrada` | 2 | · | si |
| core.formulario.formulario | `_llamar` | 32 | · | si |
| core.formulario.formulario | `_llamar_gemini` | 27 | · | si |
| core.formulario.formulario | `leer_completo` | 33 | 9 | si |
| core.formulario.lectura | `_paises` | 8 | · | si |
| core.formulario.lectura | `_cond` | 8 | · | si |
| core.formulario.lectura | `entrada` | 11 | · | si |
| core.formulario.lectura | `F_n` | 4 | · | si |
| core.formulario.lectura | `actual` | 3 | · | si |
| core.formulario.lectura | `respaldada` | 28 | · | si |
| core.formulario.lectura | `_numero_dicho` | 10 | · | si |
| core.formulario.lectura | `control_de_lectura` | 35 | · | si |
| core.formulario.lectura | `es_preferencia` | 3 | 9 | si |
| core.formulario.lectura | `resolver` | 106 | · | si |
| core.formulario.lectura | `_valor` | 12 | · | si |
| core.formulario.lectura | `cobertura` | 46 | · | si |
| core.formulario.lectura | `revisar` | 6 | · | si |
| core.formulario.redaccion | `_n` | 3 | · | si |
| core.formulario.redaccion | `_marcas_de_la_tienda` | 3 | · | si |
| core.formulario.redaccion | `piezas` | 19 | · | si |
| core.formulario.redaccion | `ficha` | 13 | · | si |
| core.formulario.redaccion | `control` | 37 | · | si |
| core.formulario.redaccion | `usadas_set` | 2 | · | si |
| core.formulario.redaccion | `_palabras` | 3 | · | si |
| core.formulario.redaccion | `llenar` | 5 | · | si |
| core.formulario.redaccion | `_llamar` | 11 | · | si |
| core.formulario.redaccion | `activa` | 2 | 9 | si |
| core.formulario.redaccion | `redactar` | 23 | 9 | si |
| core.llm_reintento | `anotar_llamada_negada` | 4 | · | ? |
| core.llm_reintento | `sin_cupo` | 3 | · | - |
| core.llm_reintento | `reiniciar_cupo` | 2 | · | - |
| core.llm_reintento | `es_transitorio` | 5 | · | ? |
| core.llm_reintento | `espera_sugerida` | 9 | · | ? |
| core.llm_reintento | `llamar_con_reintento` | 34 | · | - |
| core.llm_reintento | `_settings` | 3 | · | ? |
| core.llm_reintento | `_cliente` | 14 | · | - |
| core.llm_reintento | `_modelo` | 5 | · | ? |

### 6 BUSCAR

Los cinco nexos con sus embeddings y jev; el catalogo, la faq, el motor, los filtros y la compatibilidad. 241 funciones, 4243 lineas.

| modulo | funcion | lineas | nombrada desde las cajas | alcance |
|---|---|---|---|---|
| core.agente | `_trace` | 2 | · | si |
| core.agente | `_n` | 3 | · | si |
| core.agente | `_tokens` | 3 | · | si |
| core.agente | `_alias` | 10 | 4,7 | si |
| core.agente | `indice` | 29 | 4,7 | si |
| core.agente | `ubicar` | 12 | · | si |
| core.agente | `_rubro` | 10 | · | si |
| core.agente | `_motor` | 3 | · | si |
| core.agente | `h_envio` | 4 | · | si |
| core.agente | `h_compatibilidad` | 3 | · | si |
| core.agente | `h_cuenta` | 12 | · | si |
| core.agente | `ejecutar` | 9 | 7 | si |
| core.coherencia_datos | `_ruta` | 4 | · | si |
| core.coherencia_datos | `_filas` | 6 | · | si |
| core.coherencia_datos | `_clave` | 3 | · | si |
| core.coherencia_datos | `_choca` | 11 | · | si |
| core.coherencia_datos | `valores_del_nombre` | 2 | · | si |
| core.coherencia_datos | `modelo_contra_planilla` | 15 | · | si |
| core.coherencia_datos | `prosa_despues_de_ingerir` | 15 | · | si |
| core.coherencia_datos | `compat_fuera_de_vocabulario` | 19 | · | si |
| core.coherencia_datos | `compat_contra_specs` | 22 | · | si |
| core.coherencia_datos | `_modelos_del_catalogo` | 2 | · | si |
| core.coherencia_datos | `filas_huerfanas` | 12 | · | si |
| core.coherencia_datos | `columnas_no_declaradas` | 12 | · | si |
| core.coherencia_datos | `revisar_todo` | 4 | 0 | si |
| core.compatibilidad | `_ruta` | 14 | · | si |
| core.compatibilidad | `vocabulario` | 44 | · | si |
| core.compatibilidad | `tabla` | 43 | · | si |
| core.compatibilidad | `va_adentro` | 6 | 7 | si |
| core.compatibilidad | `compat_de` | 10 | · | si |
| core.compatibilidad | `plataformas_del_mensaje` | 17 | 7,9 | si |
| core.compatibilidad | `conectores_del_mensaje` | 9 | 7 | si |
| core.compatibilidad | `por_conector` | 18 | · | si |
| core.compatibilidad | `choca_con_lo_dicho` | 16 | · | si |
| core.compatibilidad | `etiqueta_plataforma` | 3 | 7,9 | si |
| core.compatibilidad | `etiqueta_conector` | 3 | · | si |
| core.compatibilidad | `evaluar` | 22 | 9 | si |
| core.compatibilidad | `evaluar_par` | 58 | 9 | si |
| core.curadas | `_fmt_valor` | 22 | · | si |
| core.curadas | `estampar_valores` | 21 | 4,9 | si |
| core.filtros_catalogo | `_norm` | 3 | 7 | si |
| core.filtros_catalogo | `_derivado` | 7 | · | si |
| core.filtros_catalogo | `_valor_crudo` | 7 | 7 | si |
| core.filtros_catalogo | `_si_no` | 6 | · | si |
| core.filtros_catalogo | `recorrida` | 91 | 4 | si |
| core.filtros_catalogo | `_sumar_valor` | 12 | · | si |
| core.filtros_catalogo | `vocabulario` | 26 | · | si |
| core.filtros_catalogo | `condicion_sin_vocabulario` | 16 | · | si |
| core.filtros_catalogo | `campos_filtrables` | 4 | 7 | si |
| core.filtros_catalogo | `limpiar_cache` | 11 | 3 | si |
| core.filtros_catalogo | `_a_numero` | 7 | · | si |
| core.filtros_catalogo | `_raices` | 4 | · | si |
| core.filtros_catalogo | `_texto_contiene` | 10 | · | si |
| core.filtros_catalogo | `evaluar` | 29 | · | si |
| core.filtros_catalogo | `_pega_por_raiz` | 6 | · | si |
| core.filtros_catalogo | `_preferencia_numerica` | 21 | · | si |
| core.filtros_catalogo | `_ordenar_por_preferencia` | 12 | · | si |
| core.filtros_catalogo | `campos_con_el_valor` | 10 | · | si |
| core.filtros_catalogo | `_donde_si_vive` | 9 | · | si |
| core.filtros_catalogo | `aplicar` | 110 | · | si |
| core.filtros_catalogo | `_texto_del_producto` | 14 | · | si |
| core.filtros_catalogo | `relevancia` | 15 | · | si |
| core.filtros_catalogo | `_frase_corta` | 12 | · | si |
| core.filtros_catalogo | `palabras_utiles` | 9 | · | si |
| core.filtros_catalogo | `palabras_de_identidad` | 15 | · | si |
| core.filtros_catalogo | `pesos_por_rareza` | 18 | · | si |
| core.filtros_catalogo | `lo_nombra` | 13 | · | si |
| core.filtros_catalogo | `alguno_lo_nombra` | 3 | · | si |
| core.filtros_catalogo | `los_que_lo_nombran_entero` | 15 | · | si |
| core.filtros_catalogo | `clave_de_orden` | 12 | · | si |
| core.filtros_catalogo | `orden_tiene_sentido` | 9 | · | si |
| core.filtros_catalogo | `ordenar` | 14 | · | si |
| core.filtros_catalogo | `cuantos_cumple` | 13 | · | si |
| core.filtros_catalogo | `rankear_por_cercania` | 14 | · | si |
| core.filtros_catalogo | `dato_que_falla` | 24 | · | si |
| core.flujo.agente | `_agenda` | 2 | 7 | si |
| core.flujo.agente | `_lugares` | 3 | 7,9 | si |
| core.flujo.catalogo | `n` | 3 | 4,5,7,9 | si |
| core.flujo.catalogo | `productos` | 2 | 4,7,9 | si |
| core.flujo.catalogo | `rubro` | 3 | 7 | si |
| core.flujo.catalogo | `solo_rubro` | 6 | 7 | si |
| core.flujo.catalogo | `con_stock` | 2 | 7,9 | si |
| core.flujo.catalogo | `entero` | 6 | 3,4,5,7 | si |
| core.flujo.catalogo | `_colores_de` | 4 | 4,7,9 | si |
| core.flujo.catalogo | `identificar` | 15 | 4,7,9 | si |
| core.flujo.catalogo | `_identificar` | 34 | · | si |
| core.flujo.catalogo | `por_id` | 2 | 7 | si |
| core.flujo.catalogo | `_valores` | 8 | · | si |
| core.flujo.catalogo | `_pistas_derivadas` | 8 | · | si |
| core.flujo.catalogo | `_si_no_nombrado` | 10 | · | si |
| core.flujo.catalogo | `_contiene` | 5 | · | si |
| core.flujo.catalogo | `_monto` | 8 | 4 | si |
| core.flujo.catalogo | `atar` | 39 | 7,9 | si |
| core.flujo.catalogo | `cumple` | 14 | 7,9 | si |
| core.flujo.catalogo | `buscar` | 30 | 7 | si |
| core.flujo.nuevo.condicion | `_catalogo` | 3 | · | si |
| core.flujo.nuevo.condicion | `variantes` | 6 | · | si |
| core.flujo.nuevo.condicion | `Fuente` (clase) | 55 | · | si |
| core.flujo.nuevo.condicion | `_palabra_producto` | 2 | · | si |
| core.flujo.nuevo.condicion | `_unidad` | 10 | · | si |
| core.flujo.nuevo.condicion | `_hallar` | 11 | · | si |
| core.flujo.nuevo.condicion | `_si_no_por_clave` | 7 | · | si |
| core.flujo.nuevo.condicion | `_niega` | 12 | · | si |
| core.flujo.nuevo.condicion | `seguro` | 137 | 5 | si |
| core.flujo.nuevo.condicion | `etiqueta` | 2 | · | si |
| core.flujo.nuevo.condicion | `docs_campo` | 5 | · | si |
| core.flujo.nuevo.condicion | `docs_valor` | 5 | · | si |
| core.flujo.nuevo.condicion | `Puntajes` (clase) | 17 | · | si |
| core.flujo.nuevo.condicion | `opciones` | 18 | · | si |
| core.flujo.nuevo.condicion | `de_jev` | 15 | · | si |
| core.flujo.nuevo.condicion | `Nexo` (clase) | 60 | · | si |
| core.flujo.nuevo.condicion | `_filtro` | 4 | · | si |
| core.flujo.nuevo.condicion | `_cumple` | 5 | · | si |
| core.flujo.nuevo.condicion | `rubro_de` | 11 | 5 | si |
| core.flujo.nuevo.condicion | `fuente` | 3 | · | si |
| core.flujo.nuevo.contrato | `Resultado` (clase) | 7 | · | si |
| core.flujo.nuevo.contrato | `Linea` (clase) | 9 | 5 | si |
| core.flujo.nuevo.contrato | `pendiente` | 2 | · | si |
| core.flujo.nuevo.contrato | `Indice` (clase) | 11 | 5 | si |
| core.flujo.nuevo.contrato | `ruteo` | 14 | · | si |
| core.flujo.nuevo.contrato | `nexo_producto` | 15 | · | si |
| core.flujo.nuevo.contrato | `nexo_tema` | 9 | · | si |
| core.flujo.nuevo.contrato | `nexo_nombrado` | 16 | · | si |
| core.flujo.nuevo.contrato | `nexo_condicion` | 29 | · | si |
| core.flujo.nuevo.contrato | `nexo_destino` | 13 | · | si |
| core.flujo.nuevo.contrato | `nexos` | 19 | · | si |
| core.flujo.nuevo.contrato | `filtro` | 12 | · | si |
| core.flujo.nuevo.contrato | `redactar` | 57 | · | si |
| core.flujo.nuevo.contrato | `memoria` | 4 | · | si |
| core.flujo.nuevo.contrato | `flujo` | 5 | 5 | si |
| core.flujo.nuevo.jev | `llamar` | 15 | 5 | si |
| core.flujo.nuevo.jev | `preguntas_mensaje` | 23 | 5 | si |
| core.flujo.nuevo.jev | `preguntas_condicion` | 10 | 5 | si |
| core.flujo.nuevo.nombrado | `_codigo` | 2 | · | si |
| core.flujo.nuevo.nombrado | `Nexo` (clase) | 200 | · | si |
| core.flujo.nuevo.rubro | `n` | 4 | · | si |
| core.flujo.nuevo.rubro | `fuente` | 8 | · | si |
| core.flujo.nuevo.rubro | `doc_rubro` | 2 | · | si |
| core.flujo.nuevo.rubro | `indice_rubros` | 4 | · | si |
| core.flujo.nuevo.rubro | `etiquetas` | 2 | · | si |
| core.flujo.nuevo.rubro | `doc_producto` | 4 | · | si |
| core.flujo.nuevo.rubro | `Nexo` (clase) | 52 | · | si |
| core.flujo.nuevo.tema | `fuente` | 4 | · | si |
| core.flujo.nuevo.tema | `docs` | 3 | · | si |
| core.flujo.nuevo.tema | `_una_letra` | 7 | · | si |
| core.flujo.nuevo.tema | `Nexo` (clase) | 60 | · | si |
| core.flujo.nuevo.tema | `_desc` | 2 | · | si |
| core.flujo.nuevo.vectores | `ruta_indice` | 2 | · | si |
| core.flujo.nuevo.vectores | `indice` | 8 | · | si |
| core.flujo.nuevo.vectores | `consultas` | 19 | · | si |
| core.flujo.nuevo.vectores | `_punto` | 4 | · | si |
| core.flujo.nuevo.vectores | `puntajes` | 22 | 5 | si |
| core.flujo.nuevo.vectores | `puntajes_condicion` | 10 | 5 | si |
| core.flujo.tabla | `_columnas` | 20 | · | si |
| core.flujo.tabla | `tabla` | 14 | · | si |
| core.flujo.tabla | `ficha` | 5 | 5 | si |
| core.formulario.buscador | `n` | 3 | 5,9 | si |
| core.formulario.buscador | `ident` | 2 | 9 | si |
| core.formulario.buscador | `_columnas` | 18 | · | si |
| core.formulario.buscador | `_vista` | 26 | · | si |
| core.formulario.buscador | `vocabulario` | 5 | 5,9 | si |
| core.formulario.buscador | `tiene_dato` | 2 | 5,9 | si |
| core.formulario.buscador | `_contiene` | 2 | 9 | si |
| core.formulario.buscador | `_cumple` | 34 | · | si |
| core.formulario.buscador | `cumple` | 5 | 9 | si |
| core.formulario.buscador | `_atajo` | 8 | · | si |
| core.formulario.buscador | `normalizar` | 3 | 9 | si |
| core.formulario.buscador | `filtrar` | 7 | 9 | si |
| core.formulario.buscador | `_tokens` | 2 | · | si |
| core.formulario.buscador | `por_palabras` | 16 | 9 | si |
| core.formulario.buscador | `consultas` | 15 | · | si |
| core.formulario.buscador | `_vector` | 3 | · | si |
| core.formulario.buscador | `precargar` | 16 | · | si |
| core.formulario.buscador | `_guardar` | 9 | · | si |
| core.formulario.buscador | `_coseno` | 4 | · | si |
| core.formulario.buscador | `por_embeddings` | 3 | · | si |
| core.formulario.buscador | `nombra` | 9 | 9 | si |
| core.formulario.buscador | `_rangos` | 2 | · | si |
| core.formulario.buscador | `fila` | 14 | 9 | si |
| core.formulario.buscador | `_ordenar` | 18 | 9 | si |
| core.formulario.buscador | `_nombre_filtro` | 6 | · | si |
| core.formulario.buscador | `buscar` | 41 | 9 | si |
| core.formulario.buscador | `_prod` | 2 | 9 | si |
| core.formulario.fuente | `nrm` | 3 | · | ? |
| core.formulario.fuente | `_leer` | 9 | 5 | si |
| core.formulario.fuente | `_gb` | 7 | · | si |
| core.formulario.fuente | `_num` | 3 | · | si |
| core.formulario.fuente | `_lista` | 2 | · | si |
| core.formulario.fuente | `vista` | 35 | · | si |
| core.formulario.indice | `_indice` | 21 | · | si |
| core.formulario.indice | `_listable` | 4 | · | si |
| core.formulario.indice | `_num` | 2 | · | si |
| core.formulario.indice | `indice_texto` | 21 | · | si |
| core.formulario.indice | `_frases` | 15 | · | si |
| core.formulario.indice | `glosario` | 16 | · | si |
| core.formulario.libre | `n` | 2 | · | si |
| core.formulario.libre | `ficha_de` | 5 | · | ? |
| core.formulario.libre | `texto_csv` | 3 | · | - |
| core.formulario.libre | `del_rubro` | 2 | · | ? |
| core.formulario.libre | `texto` | 2 | · | ? |
| core.formulario.libre | `decidir` | 22 | · | ? |
| core.formulario.libre | `decidir3` | 22 | · | ? |
| core.formulario.libre | `resolver` | 15 | 9 | ? |
| core.formulario.otras | `_valores` | 4 | 9 | si |
| core.formulario.otras | `_envio_faq` | 2 | 9 | si |
| core.formulario.otras | `cuentas` | 52 | 9 | si |
| core.fuente_producto | `_norm` | 3 | · | si |
| core.fuente_producto | `_patron_clave` | 7 | · | si |
| core.fuente_producto | `_ruta_config` | 15 | · | si |
| core.fuente_producto | `specs_config` | 60 | · | si |
| core.fuente_producto | `_ruta_dato` | 14 | · | si |
| core.fuente_producto | `specs_por_categoria` | 22 | · | si |
| core.fuente_producto | `specs_por_modelo` | 23 | · | si |
| core.fuente_producto | `aplica` | 5 | · | si |
| core.fuente_producto | `campos_ficha` | 6 | 4 | si |
| core.fuente_producto | `_tokens` | 2 | · | si |
| core.fuente_producto | `depurar_ficha` | 21 | · | si |
| core.fuente_producto | `_valores_de` | 15 | · | si |
| core.fuente_producto | `purgar_prosa_contradicha` | 59 | · | si |
| core.fuente_producto | `extraer_specs` | 29 | · | si |
| core.fuente_producto | `_completar_capas` | 28 | · | si |
| core.fuente_producto | `valor_numerico` | 12 | · | si |
| core.fuente_producto | `derivar_tags` | 10 | · | si |
| core.fuente_producto | `normalizar_producto` | 24 | 0 | si |
| core.fuente_producto | `_compat_de` | 8 | · | si |
| core.fuente_producto | `enriquecer` | 32 | 3 | si |
| core.huecos | `anotar` | 7 | · | si |
| core.motor | `_Cond` (clase) | 9 | · | si |
| core.motor | `_equipos` | 12 | · | si |
| core.motor | `_universo` | 10 | · | si |
| core.motor | `_por_ids` | 6 | · | si |
| core.motor | `_con_la_cuenta` | 29 | · | si |
| core.motor | `_la_cuenta` | 92 | · | si |
| core.motor | `_certificar_id` | 36 | · | si |
| core.motor | `_no_vendemos` | 20 | · | si |
| core.motor | `_una` | 248 | · | si |
| core.motor | `_salida` | 19 | · | si |
| core.motor | `_una_afirmacion` | 67 | · | si |
| core.motor | `_un_compat` | 64 | · | si |
| core.motor | `_evaluar` | 42 | · | si |
| core.motor | `buscar` | 189 | · | si |

### 7 PEDIDO Y CUENTA

El pedido que vive en el codigo, la cuenta, el envio, el reparto del pago y el ejecutor heredado. 156 funciones, 3412 lineas.

| modulo | funcion | lineas | nombrada desde las cajas | alcance |
|---|---|---|---|---|
| core.calc_defensiva | `normalizar_inputs` | 48 | · | si |
| core.calculadora | `_efecto_porcentaje` | 14 | · | si |
| core.calculadora | `_money` | 6 | 3,4,6 | si |
| core.calculadora | `_label_extra` | 33 | · | si |
| core.calculadora | `_render_presentacion` | 17 | · | si |
| core.calculadora | `_subtotales_por_grupo` | 39 | · | si |
| core.calculadora | `calculate_total` | 451 | 6 | si |
| core.calculadora | `_umbral_envio_gratis` | 13 | 4 | si |
| core.calculadora | `cotizar_envio` | 163 | 4,6 | si |
| core.envio | `_norm` | 7 | · | si |
| core.envio | `_cp_solo` | 7 | · | si |
| core.envio | `_zona_por_4digitos` | 9 | · | si |
| core.envio | `_zona_por_provincia` | 12 | · | si |
| core.envio | `_zona_por_nombre` | 41 | · | si |
| core.envio | `_provincia_por_cp4` | 8 | · | si |
| core.envio | `clasificar_provincia` | 52 | 9 | si |
| core.envio | `clasificar_zona` | 61 | 6,9 | si |
| core.flujo.agenda | `palabras` | 3 | · | si |
| core.flujo.agenda | `preguntas` | 3 | · | si |
| core.flujo.agente | `_visto` | 6 | · | si |
| core.flujo.agente | `menciones` | 32 | 9 | si |
| core.flujo.agente | `medios_de_la_tienda` | 12 | 9 | si |
| core.flujo.agente | `no_lo_toma` | 4 | 9 | si |
| core.flujo.agente | `de_la_oferta` | 18 | 5 | si |
| core.flujo.agente | `_reparto` | 25 | 8 | si |
| core.flujo.agente | `medios_rechazados` | 3 | 8 | si |
| core.flujo.agente | `procedencia` | 29 | · | si |
| core.flujo.agente | `por_lo_mostrado` | 11 | · | si |
| core.flujo.agente | `pedido` | 58 | 5,8 | si |
| core.flujo.agente | `_con_descuento` | 5 | · | si |
| core.flujo.agente | `presupuesto` | 106 | 5,8 | si |
| core.flujo.agente | `calcular` | 10 | · | ? |
| core.flujo.agente | `_id_de` | 2 | 5 | si |
| core.flujo.borrador | `leer` | 3 | 4 | si |
| core.flujo.borrador | `_destino` | 7 | · | si |
| core.flujo.borrador | `_mismo_destino` | 4 | · | si |
| core.flujo.borrador | `_cantidad` | 2 | · | si |
| core.flujo.borrador | `_por_L` | 2 | · | si |
| core.flujo.borrador | `anotar_busqueda` | 4 | · | si |
| core.flujo.borrador | `aplicar` | 76 | · | si |
| core.flujo.borrador | `_art` | 3 | · | si |
| core.flujo.borrador | `resolver` | 14 | 4 | si |
| core.flujo.borrador | `_resolver` | 102 | · | si |
| core.flujo.borrador | `base` | 5 | · | si |
| core.flujo.borrador | `_ejes` | 18 | · | si |
| core.flujo.borrador | `_leer` | 14 | · | si |
| core.flujo.borrador | `en_palabras` | 10 | · | si |
| core.flujo.borrador | `_y` | 2 | · | si |
| core.flujo.borrador | `todas` | 18 | · | si |
| core.flujo.borrador | `_cierra` | 8 | · | si |
| core.flujo.borrador | `_proponer` | 42 | · | si |
| core.flujo.borrador | `_combo` | 3 | · | si |
| core.flujo.borrador | `elegir` | 6 | · | si |
| core.flujo.borrador | `aceptar` | 7 | · | si |
| core.flujo.borrador | `faltantes` | 20 | 4 | si |
| core.flujo.borrador | `pago_listo` | 6 | · | si |
| core.flujo.borrador | `articulos` | 11 | · | si |
| core.flujo.borrador | `huella` | 3 | · | si |
| core.flujo.borrador | `etapa` | 9 | · | si |
| core.flujo.borrador | `_que` | 4 | · | si |
| core.flujo.borrador | `preguntas` | 2 | · | si |
| core.flujo.borrador | `_pregunta` | 36 | · | si |
| core.flujo.borrador | `esperas` | 19 | · | si |
| core.flujo.borrador | `libreta` | 27 | 4 | si |
| core.flujo.ejecutor | `_lista` | 2 | · | si |
| core.flujo.ejecutor | `_si` | 2 | · | si |
| core.flujo.ejecutor | `_modelo` | 5 | · | si |
| core.flujo.ejecutor | `_modelo_de` | 2 | · | si |
| core.flujo.ejecutor | `_no_achica` | 4 | · | si |
| core.flujo.ejecutor | `Turno` (clase) | 249 | · | si |
| core.flujo.ejecutor | `_valor_de` | 6 | · | si |
| core.flujo.ejecutor | `_campo_de` | 22 | · | si |
| core.flujo.ejecutor | `_frases_de_campos` | 9 | · | si |
| core.flujo.ejecutor | `_oracion` | 8 | · | si |
| core.flujo.ejecutor | `_perdidos` | 8 | · | si |
| core.flujo.ejecutor | `_nombres` | 15 | · | si |
| core.flujo.ejecutor | `_uno` | 10 | · | si |
| core.flujo.ejecutor | `_sin_n` | 2 | · | si |
| core.flujo.ejecutor | `_producto` | 10 | · | si |
| core.flujo.ejecutor | `_buscar` | 2 | · | si |
| core.flujo.ejecutor | `_compatibilidad` | 42 | · | si |
| core.flujo.ejecutor | `_veredicto` | 5 | · | si |
| core.flujo.ejecutor | `_politica` | 12 | · | si |
| core.flujo.ejecutor | `_reparto` | 11 | · | si |
| core.flujo.ejecutor | `_supuestos` | 2 | · | si |
| core.flujo.ejecutor | `_acepta` | 11 | · | si |
| core.flujo.ejecutor | `_cambia` | 2 | · | si |
| core.flujo.ejecutor | `_solo_si` | 9 | · | si |
| core.flujo.ejecutor | `_el_que_cumple` | 24 | · | si |
| core.flujo.ejecutor | `_comprar` | 34 | · | si |
| core.flujo.ejecutor | `_cuenta` | 44 | · | si |
| core.flujo.ejecutor | `_envio` | 3 | · | si |
| core.flujo.ejecutor | `_explicar` | 2 | · | si |
| core.flujo.ejecutor | `_otro` | 8 | · | si |
| core.flujo.ejecutor | `_cumplir` | 20 | · | si |
| core.flujo.ejecutor | `ejecutar` | 80 | · | si |
| core.flujo.ejecutor | `_palabras_de` | 3 | · | si |
| core.flujo.ejecutor | `atar_esperas` | 17 | · | si |
| core.flujo.ejecutor | `_llenar` | 7 | · | si |
| core.flujo.ejecutor | `_atar_respuesta` | 29 | · | si |
| core.flujo.ejecutor | `_atar_equipo` | 42 | · | si |
| core.flujo.ejecutor | `_derivar` | 26 | · | si |
| core.flujo.interprete | `datos` | 10 | · | ? |
| core.flujo.interprete | `numeros` | 16 | · | si |
| core.flujo.normal | `_lista` | 2 | · | si |
| core.flujo.normal | `_es` | 2 | · | si |
| core.flujo.normal | `lugares` | 29 | 6 | si |
| core.flujo.normal | `_Ctx` (clase) | 21 | · | si |
| core.flujo.normal | `si_sin_efecto` | 18 | · | si |
| core.flujo.normal | `precio_con_envio` | 9 | · | si |
| core.flujo.normal | `politica_de_envio_con_lugar` | 22 | · | si |
| core.flujo.normal | `envio_a_varios` | 14 | · | si |
| core.flujo.normal | `un_destino_para_el_pedido` | 22 | · | si |
| core.flujo.normal | `cuenta_de_lo_buscado` | 19 | · | si |
| core.flujo.normal | `cuenta_de_lo_nombrado` | 18 | · | si |
| core.flujo.normal | `lista_con_dato` | 33 | · | si |
| core.flujo.normal | `rubro_inventado` | 11 | · | si |
| core.flujo.normal | `dato_del_producto` | 18 | · | si |
| core.flujo.normal | `_campo` | 4 | · | si |
| core.flujo.normal | `referencias_cruzadas` | 36 | · | si |
| core.flujo.normal | `el_pedido_sin_pedido` | 9 | · | si |
| core.flujo.normal | `color_ajeno` | 26 | · | si |
| core.flujo.normal | `compatibilidad_de_un_rubro` | 18 | · | si |
| core.flujo.normal | `un_medio_es_todo` | 9 | · | si |
| core.flujo.normal | `_casi` | 12 | · | si |
| core.flujo.normal | `_frase_en` | 9 | · | si |
| core.flujo.normal | `orden_que_no_dijo` | 25 | · | si |
| core.flujo.normal | `lo_corregido` | 13 | · | si |
| core.flujo.normal | `rubro_con_marca` | 24 | · | si |
| core.flujo.normal | `alternativa_compatible` | 18 | · | si |
| core.flujo.normal | `producto_del_envio` | 26 | · | si |
| core.flujo.normal | `compra_si_sale` | 23 | · | si |
| core.flujo.normal | `_numerar` | 8 | · | si |
| core.flujo.normal | `normalizar` | 12 | · | si |
| core.flujo.redaccion | `_otros_colores` | 6 | · | si |
| core.flujo.redaccion | `_fila` | 2 | · | si |
| core.flujo.redaccion | `_etiqueta` | 6 | · | si |
| core.flujo.redaccion | `_producto` | 12 | · | si |
| core.flujo.redaccion | `_lista` | 19 | · | si |
| core.flujo.redaccion | `_cuenta` | 5 | · | si |
| core.flujo.redaccion | `_envio` | 7 | · | si |
| core.flujo.redaccion | `pedir_nombre` | 3 | 5 | si |
| core.flujo.redaccion | `texto` | 15 | · | si |
| core.geo_cp | `_norm` | 5 | · | si |
| core.geo_cp | `_cargar` | 26 | · | si |
| core.geo_cp | `_provincia_en_texto` | 17 | · | si |
| core.geo_cp | `_localidades_en_texto` | 20 | · | si |
| core.geo_cp | `_por_prefijo` | 22 | · | si |
| core.geo_cp | `es_lugar_conocido` | 9 | · | si |
| core.geo_cp | `resolver` | 34 | · | si |
| core.pago_split | `_palabras` | 2 | · | si |
| core.pago_split | `lleva_descuento` | 3 | · | si |
| core.pago_split | `_money` | 2 | · | si |
| core.pago_split | `descuento_de` | 13 | · | si |
| core.pago_split | `calcular_split` | 48 | 6,9 | si |
| core.pago_split | `render_split` | 16 | · | si |

### 8 COBRO

El link de pago, los datos de transferencia, el lead y el aviso al dueno. 20 funciones, 387 lineas.

| modulo | funcion | lineas | nombrada desde las cajas | alcance |
|---|---|---|---|---|
| core.flujo.agente | `cobrar` | 43 | 5 | si |
| core.leads | `_pregunta_cierre` | 4 | · | si |
| core.leads | `_normalizar_modo` | 4 | · | si |
| core.leads | `modo_cierre` | 12 | 0 | si |
| core.leads | `descartar_leads_activos` | 24 | 2 | si |
| core.leads | `crear_lead` | 28 | · | si |
| core.leads | `actualizar_lead` | 3 | · | si |
| core.notificador | `notificar_lead` | 90 | · | si |
| core.pago | `_pago_parcial` | 4 | · | si |
| core.pago | `montos_por_medio` | 13 | · | si |
| core.pago | `monto_a_cobrar` | 12 | · | si |
| core.pago | `extraer_total_verificado` | 15 | · | si |
| core.pago | `_token` | 8 | · | si |
| core.pago | `crear_link_pago` | 32 | · | si |
| core.pago | `link_pago_para_lead` | 18 | · | si |
| core.pago | `_money` | 6 | · | si |
| core.pago | `elegir_medio_pago` | 13 | · | si |
| core.pago | `datos_transferencia` | 17 | · | si |
| core.pago | `mensaje_transferencia` | 22 | · | si |
| core.pago | `instruccion_cobro` | 19 | · | si |

### 9 RESPUESTA Y CONTROL

La respuesta atada, el verificador y los controles de lo que el modelo omitio. 79 funciones, 2518 lineas.

| modulo | funcion | lineas | nombrada desde las cajas | alcance |
|---|---|---|---|---|
| core.flujo.agente | `destinos_dichos` | 6 | 7 | si |
| core.flujo.verificador | `_montos` | 2 | · | si |
| core.flujo.verificador | `_medidas` | 3 | · | si |
| core.flujo.verificador | `_pagos` | 4 | · | si |
| core.flujo.verificador | `inventados` | 9 | · | si |
| core.flujo.verificador | `_productos` | 13 | · | si |
| core.flujo.verificador | `_en_fuente` | 2 | · | si |
| core.flujo.verificador | `_primero` | 8 | · | si |
| core.flujo.verificador | `_compatibilidad` | 12 | · | si |
| core.flujo.verificador | `_reglas` | 21 | · | si |
| core.flujo.verificador | `_hechos` | 5 | · | si |
| core.flujo.verificador | `_existencia` | 19 | · | si |
| core.flujo.verificador | `_compat_general` | 15 | · | si |
| core.flujo.verificador | `_medios` | 18 | · | si |
| core.flujo.verificador | `_de_todos` | 12 | · | si |
| core.flujo.verificador | `verificar` | 62 | 5 | si |
| core.formulario.ficha_lineas | `_cuantos` | 2 | · | si |
| core.formulario.ficha_lineas | `_singular` | 3 | · | si |
| core.formulario.ficha_lineas | `_ubicar` | 11 | · | si |
| core.formulario.ficha_lineas | `_acomodar` | 13 | · | si |
| core.formulario.ficha_lineas | `_filtros_validos` | 26 | · | si |
| core.formulario.ficha_lineas | `_a_dict` | 27 | · | si |
| core.formulario.ficha_lineas | `_evaluar` | 10 | · | si |
| core.formulario.ficha_lineas | `_resolver_nombre` | 23 | · | si |
| core.formulario.ficha_lineas | `_filtrar` | 2 | · | si |
| core.formulario.ficha_lineas | `_ordenar` | 2 | · | si |
| core.formulario.ficha_lineas | `_colores` | 8 | · | si |
| core.formulario.ficha_lineas | `_valor_texto` | 20 | · | si |
| core.formulario.ficha_lineas | `_fila_texto` | 12 | · | si |
| core.formulario.ficha_lineas | `_nombre_filtro` | 13 | · | si |
| core.formulario.ficha_lineas | `_evaluacion_texto` | 8 | · | si |
| core.formulario.ficha_lineas | `Turno` (clase) | 452 | 5 | si |
| core.formulario.ficha_lineas | `_pregunta_valida` | 4 | · | si |
| core.formulario.ficha_lineas | `bloque_pedido` | 19 | 5 | si |
| core.formulario.ficha_lineas | `bloque_cuentas` | 46 | 5 | si |
| core.formulario.linea | `_rotulo` | 2 | · | ? |
| core.formulario.linea | `_con_unidad` | 8 | · | ? |
| core.formulario.linea | `_frase_dato` | 6 | · | ? |
| core.formulario.linea | `_frase_todas` | 11 | · | ? |
| core.formulario.linea | `_en_nombre` | 7 | · | ? |
| core.formulario.linea | `_valor_legible` | 9 | · | ? |
| core.formulario.linea | `_legible` | 7 | · | ? |
| core.formulario.linea | `_pesos` | 2 | · | ? |
| core.formulario.linea | `estado_vacio` | 5 | · | ? |
| core.formulario.linea | `_completar` | 5 | · | ? |
| core.formulario.linea | `_columnas_del_rubro` | 5 | · | ? |
| core.formulario.linea | `filtros_de` | 71 | · | ? |
| core.formulario.linea | `_ya_dicho` | 6 | · | ? |
| core.formulario.linea | `_lo_dice_la_ficha` | 20 | · | ? |
| core.formulario.linea | `_valor_de_la_tienda` | 32 | · | ? |
| core.formulario.linea | `_raiz` | 6 | · | ? |
| core.formulario.linea | `_orden` | 3 | · | ? |
| core.formulario.linea | `_clave` | 2 | · | ? |
| core.formulario.linea | `_es_listar` | 9 | · | ? |
| core.formulario.linea | `catalogo` | 41 | · | ? |
| core.formulario.linea | `de_lo_ofrecido` | 63 | · | ? |
| core.formulario.linea | `lo_tiene` | 14 | · | ? |
| core.formulario.linea | `identidad` | 102 | · | ? |
| core.formulario.linea | `_capacidades_dichas` | 16 | · | ? |
| core.formulario.linea | `nombrado_real` | 22 | · | ? |
| core.formulario.linea | `_choca` | 15 | · | ? |
| core.formulario.linea | `_libre` | 23 | · | ? |
| core.formulario.linea | `_libre_texto` | 22 | · | ? |
| core.formulario.linea | `resolver_linea` | 167 | · | ? |
| core.formulario.linea | `_no_se_cumple` | 31 | · | ? |
| core.formulario.linea | `_fila` | 2 | · | ? |
| core.formulario.linea | `_dato` | 6 | · | ? |
| core.formulario.linea | `_alternativa` | 6 | · | ? |
| core.formulario.linea | `_mayuscula` | 4 | · | ? |
| core.formulario.respuesta | `armar` | 664 | · | si |
| core.formulario.respuesta | `redactar` | 16 | 5 | si |
| core.formulario.respuesta | `_bloque_cuentas` | 42 | · | si |
| core.formulario.respuesta | `_envio` | 19 | · | si |
| core.formulario.respuesta | `resumen` | 26 | · | si |
| core.formulario.respuesta | `faq_texto` | 7 | · | si |
| core.formulario.respuesta | `_pregunta` | 28 | · | si |
| core.formulario.respuesta | `estado_para_lectura` | 19 | · | si |
| core.formulario.respuesta | `pedido_legible` | 11 | · | si |
| core.formulario.respuesta | `turno` | 24 | 3 | si |

### 10 TEXTOS Y GUARDAS

La prosa fija de la casa y las guardas de salida. 17 funciones, 208 lineas.

| modulo | funcion | lineas | nombrada desde las cajas | alcance |
|---|---|---|---|---|
| core.guardas_salida | `_norm` | 3 | · | ? |
| core.guardas_salida | `business_name` | 16 | 3 | si |
| core.guardas_salida | `con_saludo_inicial` | 13 | 3 | si |
| core.guardas_salida | `linea_saludo` | 6 | · | si |
| core.guia_venta_prosa | `temas` | 3 | 4 | si |
| core.guia_venta_prosa | `disparadores_de` | 4 | 4 | si |
| core.guia_venta_prosa | `identidad` | 6 | · | ? |
| core.guia_venta_prosa | `mensaje` | 12 | 0,1,2,3,6,7,8 | si |
| core.guia_venta_prosa | `_resultado` | 9 | · | si |
| core.guia_venta_prosa | `consultar_guia_venta` | 22 | 4 | si |
| core.guia_venta_prosa | `texto_de` | 4 | · | - |
| core.guia_venta_prosa | `_sin_digitos` | 5 | · | si |
| core.guia_venta_prosa | `_corpus_vacio` | 6 | · | si |
| core.guia_venta_prosa | `_construir_corpus` | 58 | · | si |
| core.guia_venta_prosa | `_corpus_de` | 13 | · | si |
| core.guia_venta_prosa | `_tienda_actual` | 4 | · | si |
| core.guia_venta_prosa | `_cargar_base_conocimiento` | 24 | · | si |

### 0 INFRA

Configuracion, logs, administracion de la tienda y arranque. 19 funciones, 542 lineas.

| modulo | funcion | lineas | nombrada desde las cajas | alcance |
|---|---|---|---|---|
| config | `_mensaje_de_la_fuente` | 7 | · | si |
| config | `Settings` (clase) | 158 | · | si |
| config | `get_settings` | 2 | 3,4,5,6,8,9 | si |
| logger | `_gcp_fields` | 10 | · | si |
| logger | `setup_logging` | 16 | · | si |
| logger | `get_logger` | 2 | 7 | si |
| main | `_declarar_config_efectiva` | 13 | · | si |
| main | `_precalentar_cache` | 15 | · | si |
| main | `root` | 2 | · | si |
| main | `health` | 18 | · | si |
| main | `_modo_cierre_efectivo` | 7 | · | si |
| main | `_inventario_fuente` | 10 | · | si |
| main | `_rechazo_admin` | 14 | · | si |
| main | `health_tienda` | 17 | · | si |
| main | `_csv_to_dicts` | 28 | · | si |
| main | `_validate_producto_row` | 31 | · | si |
| main | `_validate_faq_row` | 14 | · | si |
| main | `upload_catalog` | 98 | · | si |
| main | `upload_faq` | 80 | · | si |

## Nivel 3 — la memoria del agente

Los campos de la variable `memoria` que tocan las funciones de `app/`, leidos del codigo. Es lo que viaja de un turno al siguiente, ademas del historial. Solo ve el nombre `memoria`: lo que otras partes guarden en otras variables no esta aca.

| campo | lo lee | lo escribe |
|---|---|---|
| `_cmds` | - | agente.pedido, turno.responder |
| `_ultimo` | agente.cobrar, agente.estado_de, agente.pedido, agente.presupuesto | agente.pedido, agente.presupuesto, turno.responder |
| `dicho` | segunda.entrada, turno.responder | turno.responder |
| `estado` | agente.estado_de, agente.memoria_texto | - |
| `lead` | agente.cobrar, turno.responder | agente.cobrar |
| `mostrado` | agente.estado_de, agente.presupuesto | - |
| `nombre_para` | turno.responder | turno.responder |
| `pago` | agente.cobrar, agente.presupuesto | agente.cobrar |
| `pedido` | agente.cobrar, agente.estado_de, agente.memoria_texto, agente.presupuesto, turno.responder | - |
| `tope` | agente.presupuesto | - |
| `vistos` | segunda.vistos_texto, turno.responder | turno.responder |

## Sin alcance desde las entradas: 63 (10 con `-`, 53 con `?`)

Ningun codigo alcanzable desde los webhooks o el orquestador las nombra. Se revisan una por una antes de borrar.

| alcance | caja | modulo | funcion | lineas |
|---|---|---|---|---|
| - | 3 | core.estado_venta | `set_current_estado` | 7 |
| ? | 7 | core.flujo.agente | `calcular` | 10 |
| ? | 7 | core.flujo.interprete | `datos` | 10 |
| ? | 5 | core.formulario.ficha_base | `existe` | 3 |
| ? | 5 | core.formulario.ficha_base | `vocabulario_texto` | 13 |
| ? | 6 | core.formulario.fuente | `nrm` | 3 |
| ? | 6 | core.formulario.libre | `ficha_de` | 5 |
| - | 6 | core.formulario.libre | `texto_csv` | 3 |
| ? | 6 | core.formulario.libre | `del_rubro` | 2 |
| ? | 6 | core.formulario.libre | `texto` | 2 |
| ? | 6 | core.formulario.libre | `decidir` | 22 |
| ? | 6 | core.formulario.libre | `decidir3` | 22 |
| ? | 6 | core.formulario.libre | `resolver` | 15 |
| ? | 9 | core.formulario.linea | `_rotulo` | 2 |
| ? | 9 | core.formulario.linea | `_con_unidad` | 8 |
| ? | 9 | core.formulario.linea | `_frase_dato` | 6 |
| ? | 9 | core.formulario.linea | `_frase_todas` | 11 |
| ? | 9 | core.formulario.linea | `_en_nombre` | 7 |
| ? | 9 | core.formulario.linea | `_valor_legible` | 9 |
| ? | 9 | core.formulario.linea | `_legible` | 7 |
| ? | 9 | core.formulario.linea | `_pesos` | 2 |
| ? | 9 | core.formulario.linea | `estado_vacio` | 5 |
| ? | 9 | core.formulario.linea | `_completar` | 5 |
| ? | 9 | core.formulario.linea | `_columnas_del_rubro` | 5 |
| ? | 9 | core.formulario.linea | `filtros_de` | 71 |
| ? | 9 | core.formulario.linea | `_ya_dicho` | 6 |
| ? | 9 | core.formulario.linea | `_lo_dice_la_ficha` | 20 |
| ? | 9 | core.formulario.linea | `_valor_de_la_tienda` | 32 |
| ? | 9 | core.formulario.linea | `_raiz` | 6 |
| ? | 9 | core.formulario.linea | `_orden` | 3 |
| ? | 9 | core.formulario.linea | `_clave` | 2 |
| ? | 9 | core.formulario.linea | `_es_listar` | 9 |
| ? | 9 | core.formulario.linea | `catalogo` | 41 |
| ? | 9 | core.formulario.linea | `de_lo_ofrecido` | 63 |
| ? | 9 | core.formulario.linea | `lo_tiene` | 14 |
| ? | 9 | core.formulario.linea | `identidad` | 102 |
| ? | 9 | core.formulario.linea | `_capacidades_dichas` | 16 |
| ? | 9 | core.formulario.linea | `nombrado_real` | 22 |
| ? | 9 | core.formulario.linea | `_choca` | 15 |
| ? | 9 | core.formulario.linea | `_libre` | 23 |
| ? | 9 | core.formulario.linea | `_libre_texto` | 22 |
| ? | 9 | core.formulario.linea | `resolver_linea` | 167 |
| ? | 9 | core.formulario.linea | `_no_se_cumple` | 31 |
| ? | 9 | core.formulario.linea | `_fila` | 2 |
| ? | 9 | core.formulario.linea | `_dato` | 6 |
| ? | 9 | core.formulario.linea | `_alternativa` | 6 |
| ? | 9 | core.formulario.linea | `_mayuscula` | 4 |
| ? | 4 | core.fuente | `inventario` | 8 |
| ? | 10 | core.guardas_salida | `_norm` | 3 |
| ? | 10 | core.guia_venta_prosa | `identidad` | 6 |
| - | 10 | core.guia_venta_prosa | `texto_de` | 4 |
| ? | 5 | core.llm_reintento | `anotar_llamada_negada` | 4 |
| - | 5 | core.llm_reintento | `sin_cupo` | 3 |
| - | 5 | core.llm_reintento | `reiniciar_cupo` | 2 |
| ? | 5 | core.llm_reintento | `es_transitorio` | 5 |
| ? | 5 | core.llm_reintento | `espera_sugerida` | 9 |
| - | 5 | core.llm_reintento | `llamar_con_reintento` | 34 |
| ? | 5 | core.llm_reintento | `_settings` | 3 |
| - | 5 | core.llm_reintento | `_cliente` | 14 |
| ? | 5 | core.llm_reintento | `_modelo` | 5 |
| - | 3 | storage.firestore_client | `register_tienda` | 13 |
| - | 3 | storage.firestore_client | `upsert_products_batch` | 31 |
| - | 3 | storage.firestore_client | `set_config` | 2 |

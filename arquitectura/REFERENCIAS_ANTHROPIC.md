# REFERENCIAS DE ANTHROPIC — DE DONDE SALE CADA CONFIGURACION DE LUNA (5-dic-2026)

Pedido de Martin, 4 y 5-dic: la documentacion publicada de Anthropic es la fuente de verdad para la forma de configurar
el modelo, porque describe lo que usan en produccion. Cada regla de abajo dice de que pagina sale, a que componente del
`arquitectura/ESQUELETO.md` toca y como esta en el banco. Las paginas se leyeron enteras el 5-dic.

Lo que estas paginas NO tienen, y no se busca ahi: el significado de los datos de cada tienda. Eso sale de la fuente,
`data/clientes/<tienda>/`, y donde la fuente no lo dice, de Martin. Y estan escritas para modelos Claude: los principios
valen para cualquier modelo, los resultados se miden aca.

## Las paginas

- A1 Effective context engineering for AI agents, 29-sep-2025:
  https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- A2 Writing effective tools for AI agents, 11-sep-2025: https://www.anthropic.com/engineering/writing-tools-for-agents
- A3 Building effective agents, 19-dic-2024, que avisa que parte de las herramientas cambio:
  https://www.anthropic.com/engineering/building-effective-agents
- A4 Demystifying evals for AI agents, 9-ene-2026: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
- A5 Define tools: https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools
- A6 Reduce hallucinations: https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations
- A7 Memory tool: https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool
- A8 Prompting best practices, seccion de contexto largo:
  https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/long-context-tips

## Las reglas, por componente

| Componente | Regla | Pagina | En el banco |
|---|---|---|---|
| prompt | Secciones con etiquetas XML: los datos, las instrucciones, la guia de herramientas | A1, A8 | 5-dic |
| prompt | Los datos arriba, la pregunta al final | A8 | 5-dic |
| prompt | Lo justo y de alta señal; ni reglas si-entonces quebradizas ni consignas vagas | A1 | revisar por ronda |
| indice | Cada campo explicado como a un empleado nuevo: que significa, en que unidad, que no dice | A2, A5 | 5-dic, `columnas.json` de la tienda |
| indice | Lo que se puede pedir, a la vista: valores o frases que existen | A2 | 5-dic |
| herramientas | Descripcion de tres o cuatro oraciones o mas: que hace, cuando no usarla, que no devuelve | A5 | 5-dic |
| herramientas | Ejemplos de entrada validos contra el esquema | A5 | 5-dic, dentro de la descripcion |
| herramientas | Esquema estricto, valores cerrados en enum | A5, A2 | buscar, compatibles, evaluar, faq |
| herramientas | Pocas herramientas, sin superponerse; si una persona duda cual usar, el modelo tambien | A1, A2 | 6 herramientas |
| herramientas | Errores que dicen como corregir, no codigos | A2 | D1 a D5 |
| herramientas | Hacer dificil el error, poka-yoke: cambiar la herramienta antes que el prompt | A3 | evaluar y tope, 4-dic |
| respuestas | Solo lo de alta señal, con nombres legibles y el id para la llamada siguiente | A2 | `buscador.fila` |
| memoria | El estado en JSON con esquema, leido al empezar cada turno | A7, A8 | 5-dic, bloque de memoria |
| memoria | Resumir cuando se alarga: primero no perder nada, despues sacar lo que sobra | A1 | pendiente |
| alucinacion | Permitir decir que no se sabe | A6 | veredicto no_se_puede_confirmar |
| alucinacion | Solo lo que dieron las herramientas; cada afirmacion con su respaldo o se retira | A6 | D2 y D5 |
| alucinacion | Lo que tiene que ser exacto lo escribe el codigo | A3, A6 | presupuesto y evaluar |
| pruebas | De 20 a 50 casos de fallas reales, con casos donde algo debe pasar y donde no | A4 | rondas de diez |
| pruebas | Leer las transcripciones | A4 | `calibrar_ver.py` |
| pruebas | Medir que acierte todas las veces, pass^k, no una sola | A4 | dos corridas por cambio |
| pruebas | Lo que ya pasa queda como prueba de regresion | A4 | candados en `tests/` |
| pruebas | Un caso que falla siempre suele ser un caso mal escrito | A4 | se revisa la prueba antes del numero |

## Como se usa

Una propuesta de configuracion nombra la fila de esta tabla que aplica. Si no hay fila, se dice, y se busca en la
documentacion antes de inventar. Lo que recibe el modelo se mira con `banco_pruebas/flujo/herramientas/lo_que_recibe.py`
y lo cuida `tests/test_lo_que_recibe.py`.

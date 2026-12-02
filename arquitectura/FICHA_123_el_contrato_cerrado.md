# FICHA 123 — EL CONTRATO CERRADO ENTRE LUNA Y EL CODIGO (2-dic-2026)

Se lee entera antes de proponer. Lo medido que la origina esta en la FICHA 122, secciones 7.9 y 7.10.

## 1. POR QUE

Dos sesiones dijeron que lo que contesta el codigo estaba robusto, y con el modelo aparecieron errores de codigo. La causa:
el arnes probo el codigo con la llamada perfecta escrita a mano desde el oro, y se informo "robusto" sin ese alcance. Las
entradas que rompieron, un destino "2 Rosario, 1 Neuquen", una consulta a la FAQ con cinco preguntas, una suma escrita en
el texto, pasaron todas por campos de texto libre que el codigo tenia que interpretar. Lo que es cerrado, rubro y columnas
del indice, dio 144 de 144 dos veces.

Las preguntas de los clientes son infinitas; lo que Luna le puede pedir al codigo no tiene por que serlo. Si cada campo es
cerrado, una pregunta nueva no puede traer una falla nueva de comunicacion: solo errores de razonamiento de Luna, que se
miden aparte.

## 2. LA REGLA DEL ALCANCE

Nada se informa como robusto sin una linea que diga con que entradas se probo y con cuales no. "Probado con la llamada
perfecta" no es "probado con lo que el modelo puede mandar". Robusto, sin mas, lo dice una corrida con el modelo que no
encuentra errores de codigo.

## 3. EL CONTRATO

Sacado de la fuente de cada tienda, nada escrito por rubro. Cinco niveles y el plan del turno arriba.

| Nivel | Operaciones | Campos cerrados |
|---|---|---|
| producto | buscar(rubro, filtros, orden, nombre) | rubro, columna y valor del indice; nombre solo para un modelo nombrado |
| condicion | filtro es, no_es, entre; evaluar(sobre, campo, comparacion, valor): el codigo dice si o no | comparaciones de una lista fija |
| relacion | compatibles(ref, rubro); filtro igual_a(ref, campo), "de la misma marca que el mouse"; equipo(rubro, valores); comparar(refs, campo); leer(ref, campos) | valores de conecta_por y plataformas |
| pedido | cuentas(renglones, pago, tope) | un producto, una cantidad y un destino del padron por renglon; medios de la FAQ; porcentajes que suman cien |
| tienda | faq(temas); contar(rubro, agrupar) | temas de la lista de la FAQ |

- **El plan:** Luna lista lo que pide el cliente, y por cada cosa que operacion la contesta y de cual depende, "el teclado
  depende del mouse". El codigo resuelve en orden y controla que cada cosa tenga resultado. Si falta, se devuelve una vez; si
  sigue faltando, esa parte sale como repregunta: el turno nunca sale vacio.
- **Sin operacion:** preguntar, si es ambiguo, y no se puede confirmar, si no es columna de la fuente.
- **Ningun numero ni comparacion en el texto de Luna** que no haya calculado una herramienta, como ya pasa con los montos.

## 4. LAS DECISIONES DE MARTIN, 2-DIC

- **El equipo del cliente fuera de la fuente,** su mother, su notebook, su gabinete: el bot dice que no lo puede confirmar,
  no afirma un dato que podria ser falso. Martin: no es demasiado importante, y es mejor no decir un dato incorrecto.
- **La memoria de la charla** queda fuera del contrato de un turno: la cubre la ficha del pedido, FICHA 111.

## 5. LA TABLA DE COBERTURA, HECHA

`banco_pruebas/flujo/herramientas/contrato_cobertura.py`: 364 de 377 pedidos de 120 mensajes se expresan con el contrato.
Producto 185 de 185, condicion 70 de 73, relacion 32 de 38, pedido 22 de 26, tienda 55 de 55. Los 13 huecos: siete de
memoria de la charla, tres del equipo del cliente, ya decididos, y tres limites de la fuente. Alcance: la tabla la escribio
la sesion que diseno el contrato, y dice que el idioma alcanza, no que el codigo lo cumpla.

## 6. EL CURSO DE ACCION, EN ESTE ORDEN

Todo en el banco. Cada paso con su numero y su commit.

1. **El auditor de las llamadas grabadas.** Todas las llamadas de Luna de `luna_54_*.jsonl`, `luna_nuevas_*.jsonl` y
   `agente_*.jsonl`, campo por campo contra el contrato: que valores mando, cuales se aceptaron que no debian. Sin gasto.
2. **Cerrar el contrato en el codigo,** por clase:
   - el destino validado contra el padron, uno por renglon;
   - la FAQ por temas de la lista;
   - evaluar, comparar, contar, igual_a y equipo;
   - el plan con dependencias y D3 con salida;
   - D5 sobre cualquier numero y comparacion del texto;
   - D1: excluir un valor que no existe no es no hay, es no se puede confirmar.
3. **Las pruebas generadas desde la fuente, no desde preguntas.** Cada rubro por cada columna y cada comparacion, cada par
   de compatibilidad, cada referencia entre rubros, y entradas rotas en cada campo, que se rechazan con su motivo. La tabla
   de cobertura se ejecuta entera contra el codigo.
4. **Las 240 llamadas grabadas, reproducidas** contra el contrato nuevo, sin gasto.
5. **Una corrida con el modelo,** los dos lotes, dos veces, con `luna_lotes.py`. Umbral de Martin: 95 por casillero y 90
   de coincidencia entre corridas. Recien ahi, la latencia y el modelo, FICHA 122 seccion 6.

## 7. OTRAS TIENDAS Y OTROS NICHOS

El contrato no tiene nada por rubro: rubros, columnas, valores, temas y medios salen de la fuente de la tienda. Lo que hoy
esta escrito en el codigo y habria que sacar de la fuente: la lista de columnas numericas y su nombre, `buscador.NUMEROS` y
`_NUM_DE`, y las columnas de compatibilidad. Es el SIGUE de generalidad de `PENDIENTE.md`. El costo real de una tienda nueva
es su fuente en el formato de `data/clientes/<tienda>/`: el catalogo con sus columnas y la FAQ con sus temas. La
compatibilidad es opcional: un nicho sin piezas que encajan no la necesita.

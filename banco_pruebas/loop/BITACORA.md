# BITÁCORA DEL LOOP DE MEJORA — desde el 11-dic-2026

Pedido de Martín el 11-dic: un loop que prueba cambios generales sobre el arnés del banco, `banco_pruebas/formulario/`,
con pruebas reales, para que el bot venda y no alucine, y que lo arreglado sirva para preguntas parecidas. No toca
`app/` ni producción.

## Cómo se trabaja

- **Dos grupos.** Arreglar: 20 de los 30 reales, sus tres corridas de Luna RA1 a RA3, las charlas M1 a M3 y las 58
  clases de V1. Guardado: los otros 10 reales y 17 mensajes reescritos con otras palabras, `guardado.json`, claves X01
  a X17. Lo guardado no se mira para diseñar un cambio.
- **Gratis primero.** `rejugar.py --foto <etiqueta>` pasa todo lo grabado por el código de hoy en unos segundos.
  `--comparar` muestra solo los turnos que un cambio movió; se revisan a mano con los cuatro casilleros.
- **Un cambio general por vuelta.** Si un turno que salía bien sale mal, el cambio se deshace.
- **Real después.** Solo cuando un cambio toca la lectura del modelo hace falta volver a llamar a Luna.

## Topes de Martín, 11-dic

Luna hasta 1 dólar, Gemini hasta 1 dólar y solo si hace falta. Lo gastado, al precio del repo, 0,10 y 0,50 dólares por
millón de tokens de Luna:

| Corrida | Qué | Tope pedido | Gastado estimado | Acumulado Luna |
| --- | --- | --- | --- | --- |

## Las vueltas


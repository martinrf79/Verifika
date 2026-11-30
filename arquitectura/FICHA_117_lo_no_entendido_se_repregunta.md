# FICHA 117 — LO NO ENTENDIDO SE REPREGUNTA (30-nov-2026, para la sesion siguiente)

Se lee con la FICHA 116, de la que es la clase primera del orden. Martin, 30-nov.

## 1. El defecto, medido

Cuando el codigo del dato 2 no tiene regla para una condicion del cliente, la deja como sin dato, no filtra, y ofrece
igual como si cumpliera. En la prueba 0 de `banco_pruebas/flujo/ficha/medir.py`, D004: "un mouse inalambrico chiquito que
no haga ruido al hacer click" ofrece el G Pro X Superlight; existe el M220 Silent. Es el error que va a dar toda pregunta
nueva, porque ninguna regla la preve, y parece una respuesta correcta.

## 2. La regla, de clase

Nada de lo que dijo el cliente desaparece. Lo que ninguna regla toma:

1. Si cambia que producto corresponde, se repregunta en una linea: "con que no haga ruido, ¿buscas un mouse silencioso?".
2. Si la tienda no trae ese dato en ningun producto del rubro, repreguntar no ayuda: se dice que eso no se puede
   confirmar y se ofrece lo que cumple todo lo demas.
3. Nunca se ofrece algo como si cumpliera lo que no se leyo.
4. Lo comun no se pregunta: si todo lo dicho se leyo, como el M170, se contesta.

## 3. Como se mide antes de cablear

En `medir.py`, un veredicto nuevo del codigo, repregunta o no se puede confirmar, y el oro acepta cualquiera de los dos
donde la condicion no tiene regla. Se mide sin modelo, `--oro`, y sobre las corridas B grabadas. Lo que no puede pasar:
que una linea con algo sin leer salga ofrecida como si cumpliera. Lo que hay que vigilar: que no se repregunte de mas en
lo que si se leyo. El candado, en `tests/test_reglas_sin_choques.py` o en uno propio, con el registro de la 116.

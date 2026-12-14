# EL FORMULARIO VIEJO, ARCHIVADO EL 14-DIC-2026

Martín, 14-dic: las líneas de código de `app/` pasaban el techo, y había cuatro arquitecturas que se pisaban. Se archivó,
sin borrar, el formulario de la FICHA 129, que ya no contestaba a nadie: en producción contesta el flujo nuevo, y en el
banco, la ficha, `app/core/formulario/ficha.py`.

Lo que hay acá, con las mismas rutas que tenían:

- `app/core/formulario/`: respuesta, linea, lectura, libre, formulario y consenso, y la redacción entera de antes.
  De la redacción, el control y el llenado de las marcas siguen en `app/`; de respuesta, el envío y el texto de la FAQ
  pasaron a `app/core/formulario/otras.py`, como `envio` y `faq_texto`.
- `banco_pruebas/formulario/`, `experimento_redaccion/` y `loop/`: el banco de ese formulario.
- `tests/`: sus pruebas, 88 funciones de prueba.

Para volver: `git log --follow` sobre cualquiera de estos archivos da el commit que los movió, y `git revert` lo
deshace. El modo ARNES de la sonda, `.github/workflows/sonda.yml`, que corria este banco, desde el 14-dic corre la
ficha con Luna por `banco_pruebas/diagnostico_13dic/diag.py`.

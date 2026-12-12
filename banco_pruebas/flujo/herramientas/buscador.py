"""BUSCADOR: vive en `app/core/formulario/buscador.py` desde el 12-dic-2026. Ver `banco_pruebas/enlace_app.py`."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import enlace_app  # noqa: E402

_M = enlace_app.modulo("buscador")
if __name__ == "__main__":
    _M._cli()
else:
    sys.modules[__name__] = _M

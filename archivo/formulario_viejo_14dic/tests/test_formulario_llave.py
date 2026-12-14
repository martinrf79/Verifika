"""LA LLAVE DEL FORMULARIO Y EL CERROJO POR CLIENTE, 12-dic-2026, pedido de Martin.

  apagada    con `FORMULARIO_USUARIOS` vacio el turno va por el flujo nuevo, el de siempre.
  prendida   para un cliente de la lista contesta el formulario y su estado vuelve en el turno siguiente.
  respaldo   si el formulario falla, el cliente recibe la respuesta del flujo nuevo.
  firestore  los productos de Firestore cargados desde el repo son las mismas filas que lee el banco.
  cerrojo    dos mensajes del mismo cliente casi juntos van uno detras del otro: el segundo lee lo que guardo el primero.
"""
import asyncio
import json
import time

import pytest

from app.config import get_settings
from app.core.flujo import formulario_turno as FT
from app.core.flujo import turno as T


@pytest.fixture
def mundo(monkeypatch):
    docs, llamados = {}, []

    def get_conversation(user_id, tienda_id=None):
        return dict(docs.get(user_id) or {})

    def save_conversation(user_id, history, summary, tienda_id=None, **campos):
        docs[user_id] = {**docs.get(user_id, {}), "history": history,
                         **{k: v for k, v in campos.items() if v is not None}}

    async def responder(raw, history, memoria, user_id, canal, tienda_id, trace_id):
        llamados.append(raw)
        return {"respuesta": "del flujo nuevo"}
    monkeypatch.setattr(T.fc, "get_conversation", get_conversation)
    monkeypatch.setattr(T.fc, "save_conversation", save_conversation)
    monkeypatch.setattr(FT.fc, "save_conversation", save_conversation)
    monkeypatch.setattr(T.flujo, "responder", responder)
    monkeypatch.setattr(T.gs, "con_saludo_inicial", lambda texto, nombre: texto)
    monkeypatch.setattr(get_settings(), "FORMULARIO_MOTOR", "viejo")  # estas pruebas son del formulario de antes
    return docs, llamados


def _turno(user, msg):
    return T.procesar_turno(user, msg, "tienda_test", "telegram", "t1")


def test_apagada_va_por_el_flujo_nuevo(mundo, monkeypatch):
    from app.core.formulario import respuesta as R
    monkeypatch.setattr(get_settings(), "FORMULARIO_USUARIOS", "")
    monkeypatch.setattr(R, "turno", lambda *a: pytest.fail("con la llave apagada el formulario no contesta"))
    assert asyncio.run(_turno("u1", "hola")) == "del flujo nuevo"
    assert "formulario_estado" not in mundo[0]["u1"]


def test_prendida_contesta_el_formulario_y_guarda_su_estado(mundo, monkeypatch):
    from app.core.formulario import respuesta as R
    monkeypatch.setattr(get_settings(), "FORMULARIO_USUARIOS", "u1")
    vistos = []

    def turno(mensaje, estado, leer, charla):
        vistos.append(estado)
        return {"texto": "del formulario", "estado": {**(estado or {}), "pedido": ["x"] * (len(vistos))}}
    monkeypatch.setattr(R, "turno", turno)
    assert asyncio.run(_turno("u1", "hola")) == "del formulario"
    asyncio.run(_turno("u1", "y algo mas"))
    assert vistos[0] is None and vistos[1] == {"pedido": ["x"]}
    assert mundo[1] == [] and asyncio.run(_turno("u2", "hola")) == "del flujo nuevo"


def test_si_el_formulario_falla_contesta_el_respaldo(mundo, monkeypatch):
    from app.core.formulario import respuesta as R
    monkeypatch.setattr(get_settings(), "FORMULARIO_USUARIOS", "*")

    def turno(*a):
        raise RuntimeError("sin red")
    monkeypatch.setattr(R, "turno", turno)
    assert asyncio.run(_turno("u1", "hola")) == "del flujo nuevo"


def test_el_cerrojo_pone_en_fila_los_mensajes_del_mismo_cliente(mundo, monkeypatch):
    from app.core.formulario import respuesta as R
    monkeypatch.setattr(get_settings(), "FORMULARIO_USUARIOS", "u1")

    def turno(mensaje, estado, leer, charla):
        time.sleep(0.2)  # el modelo tardando: sin cerrojo el segundo leeria el estado de antes del primero
        return {"texto": mensaje, "estado": {"pedido": list((estado or {}).get("pedido") or []) + [mensaje]}}
    monkeypatch.setattr(R, "turno", turno)

    async def dos():
        await asyncio.gather(_turno("u1", "uno"), _turno("u1", "dos"))
    asyncio.run(dos())
    assert json.loads(mundo[0]["u1"]["formulario_estado"])["pedido"] == ["uno", "dos"]
    assert FT._CERROJOS == {}


def test_con_la_ficha_la_charla_entera_queda_en_el_estado(mundo, monkeypatch):
    from app.core.formulario import ficha as FI
    monkeypatch.setattr(get_settings(), "FORMULARIO_USUARIOS", "*")
    monkeypatch.setattr(get_settings(), "FORMULARIO_MOTOR", "ficha")
    vistos = []

    def turno(mensaje, estado):
        vistos.append(estado)
        charla = estado["charla"] + [["Cliente", mensaje], ["Tienda", "de la ficha"]]
        return {"texto": "de la ficha", "estado": {"charla": charla, "ficha": {"lineas": []}}, "ficha": {"lineas": []}}
    monkeypatch.setattr(FI, "turno", turno)
    assert asyncio.run(_turno("u1", "hola")) == "de la ficha"
    asyncio.run(_turno("u1", "y algo mas"))
    assert vistos[0]["charla"] == [] and vistos[1]["charla"][:2] == [["Cliente", "hola"], ["Tienda", "de la ficha"]]


def test_firestore_con_la_carga_del_repo_da_la_misma_tienda_que_el_banco(monkeypatch):
    """Si Firestore tiene lo que carga `/admin/upload-catalog` desde el csv del repo, el formulario de produccion ve
    exactamente las mismas filas que el banco."""
    import csv
    import os
    from app.core.formulario import fuente as FU
    from app.core.fuente_producto import normalizar_producto
    from app.storage import firestore_client as fc
    ruta = os.path.join(FU.D, "productos.csv")
    cargados = [{**normalizar_producto(dict(r), FU.TIENDA), "id": r["id"]}
                for r in csv.DictReader(open(ruta, encoding="utf-8"))]
    monkeypatch.setattr(fc, "get_all_products", lambda tienda_id=None, **k: cargados[::-1])
    banco = FU._leer("productos.csv")
    monkeypatch.setattr(FU, "DE_FIRESTORE", True)
    assert FU._leer("productos.csv") == banco and len(banco) == len(cargados)

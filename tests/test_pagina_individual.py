# tests/test_pagina_individual.py
"""Testes da tela individual."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture
def app() -> AppTest:
    return AppTest.from_file(APP, default_timeout=30).run()


def _enviar(app: AppTest, **campos: str) -> None:
    for chave, valor in campos.items():
        app.text_input(key=chave).input(valor)
    app.button[0].click().run()
    assert not app.exception


def test_gera_folder_com_dois_downloads(app: AppTest) -> None:
    _enviar(app, nome="Ração", preco_de="189,90", preco_por="149,90")

    assert len(app.get("download_button")) == 2
    assert not app.error and not app.warning


def test_preco_maior_avisa_e_gera(app: AppTest) -> None:
    _enviar(app, preco_de="189,90", preco_por="199,90")

    assert len(app.warning) == 1
    assert r"R\$ 199,90" in app.warning[0].value
    assert len(app.get("download_button")) == 2


def test_formulario_vazio(app: AppTest) -> None:
    _enviar(app)

    assert len(app.error) == 1
    assert not app.get("download_button")


def test_preco_invalido(app: AppTest) -> None:
    _enviar(app, nome="Ração", preco_por="149,90")
    _enviar(app, preco_por="abc")

    assert '"abc"' in app.error[0].value
    assert not app.get("download_button")


def test_trocar_modelo_mantem_a_oferta(app: AppTest) -> None:
    _enviar(app, nome="Ração", preco_por="149,90")

    app.selectbox(key="modelo_id").set_value("azul").run()

    assert not app.exception
    assert app.session_state["produto"].nome == "Ração"
    assert len(app.get("download_button")) == 2

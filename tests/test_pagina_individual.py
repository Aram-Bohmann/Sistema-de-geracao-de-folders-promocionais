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

    app.selectbox(key="modelo_id").set_value("oferta_verde").run()

    assert not app.exception
    assert app.session_state["produto"].nome == "Ração"
    assert len(app.get("download_button")) == 2


def _foto(cor: tuple[int, int, int, int]) -> bytes:
    from io import BytesIO

    from PIL import Image

    saida = BytesIO()
    Image.new("RGBA", (40, 40), cor).save(saida, "PNG")
    return saida.getvalue()


def _enviar_com_foto(original: bytes, resultado: bytes, remover: bool) -> tuple:
    """Simula o envio da foto, que o AppTest não faz sozinho."""
    from types import SimpleNamespace
    from unittest.mock import patch

    arquivo = SimpleNamespace(getvalue=lambda: original)

    def uploader(rotulo, *args, key=None, **kwargs):
        return arquivo if key == "foto" else None

    with patch("streamlit.file_uploader", side_effect=uploader), patch(
        "src.exportacao.massa.remover_fundo", return_value=resultado
    ) as recorte:
        app = AppTest.from_file(APP, default_timeout=60).run()
        app.checkbox(key="remover_fundo").set_value(remover)
        _enviar(app, nome="Peça", preco_por="10,00")
    return app, recorte


def test_foto_ganha_fundo_transparente() -> None:
    original, recortada = _foto((255, 255, 255, 255)), _foto((0, 0, 0, 0))

    app, recorte = _enviar_com_foto(original, recortada, remover=True)

    assert recorte.call_count == 1
    assert app.session_state["produto"].foto == recortada
    assert not app.warning


def test_falha_no_recorte_avisa_e_usa_a_original() -> None:
    original = _foto((255, 255, 255, 255))

    app, _ = _enviar_com_foto(original, original, remover=True)

    assert app.session_state["produto"].foto == original
    assert "Não foi possível remover o fundo" in app.warning[0].value
    assert len(app.get("download_button")) == 2  # o folder sai mesmo assim


def test_sem_marcar_a_opcao_a_foto_nao_e_tocada() -> None:
    original = _foto((255, 255, 255, 255))

    app, recorte = _enviar_com_foto(original, _foto((0, 0, 0, 0)), remover=False)

    recorte.assert_not_called()
    assert app.session_state["produto"].foto == original

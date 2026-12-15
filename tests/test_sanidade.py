# tests/test_sanidade.py
"""Garante que o ambiente e a aplicacao minima funcionam."""

import importlib
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("modulo", ["PIL", "openpyxl", "streamlit"])
def test_dependencia_importa(modulo: str) -> None:
    assert importlib.import_module(modulo)


def test_app_abre_com_titulo() -> None:
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=30).run()

    assert not app.exception
    assert app.title[0].value == "Sistema de Geração de Folders Promocionais"

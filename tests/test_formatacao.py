# tests/test_formatacao.py
"""Testes da formatação de preços."""

from decimal import Decimal

import pytest

from src.dados.formatacao import dividir_preco, formatar_brl


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("0.5", "R$ 0,50"),
        ("0", "R$ 0,00"),
        ("999", "R$ 999,00"),
        ("1299.9", "R$ 1.299,90"),
        ("1234567.8", "R$ 1.234.567,80"),
        ("2.675", "R$ 2,68"),
        ("999.995", "R$ 1.000,00"),
    ],
)
def test_formatar_brl(valor: str, esperado: str) -> None:
    assert formatar_brl(Decimal(valor)) == esperado


def test_dividir_preco() -> None:
    assert dividir_preco(Decimal("1299.90")) == ("1.299", "90")
    assert dividir_preco(Decimal("5.05")) == ("5", "05")

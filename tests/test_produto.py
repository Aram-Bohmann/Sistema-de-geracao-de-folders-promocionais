# tests/test_produto.py
"""Testes do modelo Produto e da conversão de preços."""

from decimal import Decimal

import pytest

from src.dados.produto import Produto, converter_preco


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("189,90", "189.90"),
        ("R$ 1.299,90", "1299.90"),
        ("r$\xa01.299,90", "1299.90"),
        ("1299.9", "1299.90"),
        ("1.299", "1299.00"),
        ("1.299.000", "1299000.00"),
        ("189", "189.00"),
        (",90", "0.90"),
        ("2,675", "2.68"),
        (189.9, "189.90"),
        (2.675, "2.68"),
        (1.299, "1.30"),
        (189, "189.00"),
        (Decimal("10.005"), "10.01"),
        (-0.0, "0.00"),
    ],
)
def test_converte_preco(entrada: str | int | float | Decimal, esperado: str) -> None:
    resultado = converter_preco(entrada)

    assert isinstance(resultado, Decimal)
    # Compara o texto para conferir também as 2 casas.
    assert str(resultado) == esperado


@pytest.mark.parametrize("entrada", [None, "", "   ", "R$ "])
def test_preco_vazio_retorna_none(entrada: str | None) -> None:
    assert converter_preco(entrada) is None


@pytest.mark.parametrize(
    "entrada",
    [
        "abc",
        "1,299.90",
        "1,2,3",
        "1.29,90",
        "12.34.56",
        "1299.901",
        "189,",
        "1e3",
        "NaN",
        "-5",
        "9" * 40,
        -5,
        float("nan"),
        float("inf"),
        True,
    ],
)
def test_preco_invalido_cita_o_valor(entrada: object) -> None:
    with pytest.raises(ValueError) as erro:
        converter_preco(entrada)

    assert f'"{entrada}"' in str(erro.value)


def test_remove_espacos_extras() -> None:
    produto = Produto(nome="  Ração   Premium  15kg ", descricao_01=" Sem \n corantes ")

    assert produto.nome == "Ração Premium 15kg"
    assert produto.descricao_01 == "Sem corantes"


def test_descricoes_ignora_vazias() -> None:
    assert Produto(descricao_02=" Sem corantes ").descricoes == ["Sem corantes"]


def test_descricoes_mantem_a_ordem() -> None:
    produto = Produto(descricao_01="C", descricao_02="   ", descricao_03="A")

    assert produto.descricoes == ["C", "A"]


@pytest.mark.parametrize(
    ("produto", "esperado"),
    [
        (Produto(), True),
        (Produto(nome="   ", descricao_01="Sem corantes", foto=b"x"), True),
        (Produto(nome="Ração"), False),
        (Produto(preco_de=Decimal("1.00")), False),
        (Produto(preco_por=Decimal("0.00")), False),
        (Produto(preco_cnpj=Decimal("1.00")), False),
    ],
)
def test_vazio(produto: Produto, esperado: bool) -> None:
    assert produto.vazio is esperado

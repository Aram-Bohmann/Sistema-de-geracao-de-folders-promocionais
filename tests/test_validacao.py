# tests/test_validacao.py
"""Testes das validações da oferta."""

from decimal import Decimal
from io import BytesIO

import pytest
from PIL import Image

from src.dados.produto import Produto
from src.dados.validacao import Aviso, tem_erro, validar_produto


def _imagem(formato: str) -> bytes:
    buffer = BytesIO()
    Image.effect_noise((300, 300), 60).convert("RGB").save(buffer, formato)
    return buffer.getvalue()


def _resumo(avisos: list[Aviso]) -> list[tuple[str, str]]:
    return [(aviso.campo, aviso.nivel) for aviso in avisos]


def test_promocao_maior_que_original() -> None:
    avisos = validar_produto(
        Produto(preco_de=Decimal("189.90"), preco_por=Decimal("199.90"))
    )

    assert _resumo(avisos) == [("preco_por", "aviso")]
    assert avisos[0].mensagem == (
        "O preço da promoção (R$ 199,90) está maior que "
        "o preço original (R$ 189,90)."
    )
    assert not tem_erro(avisos)


def test_promocao_igual_ao_original() -> None:
    avisos = validar_produto(
        Produto(preco_de=Decimal("10"), preco_por=Decimal("10"))
    )

    assert _resumo(avisos) == [("preco_por", "aviso")]
    assert "igual" in avisos[0].mensagem


def test_cnpj_maior_que_promocao() -> None:
    avisos = validar_produto(
        Produto(preco_por=Decimal("149.90"), preco_cnpj=Decimal("160.00"))
    )

    assert _resumo(avisos) == [("preco_cnpj", "aviso")]


def test_cnpj_igual_a_promocao_nao_avisa() -> None:
    produto = Produto(preco_por=Decimal("10"), preco_cnpj=Decimal("10"))

    assert validar_produto(produto) == []


def test_produto_vazio() -> None:
    avisos = validar_produto(Produto())

    assert _resumo(avisos) == [("geral", "erro")]
    assert tem_erro(avisos)


def test_produto_so_com_nome() -> None:
    assert validar_produto(Produto(nome="Ração")) == []


@pytest.mark.parametrize("campo", ["preco_de", "preco_por", "preco_cnpj"])
@pytest.mark.parametrize("valor", ["0", "-1"])
def test_preco_zero_ou_negativo(campo: str, valor: str) -> None:
    avisos = validar_produto(Produto(**{campo: Decimal(valor)}))

    assert _resumo(avisos) == [(campo, "erro")]


def test_preco_original_zerado_nao_gera_comparacao() -> None:
    avisos = validar_produto(
        Produto(preco_de=Decimal("0"), preco_por=Decimal("10"))
    )

    assert _resumo(avisos) == [("preco_de", "erro")]


def test_limite_da_descricao() -> None:
    produto = Produto(nome="X", descricao_01="a" * 60, descricao_02="a" * 61)

    assert _resumo(validar_produto(produto)) == [("descricao_02", "aviso")]


@pytest.mark.parametrize("formato", ["PNG", "JPEG", "WEBP"])
def test_foto_valida(formato: str) -> None:
    assert validar_produto(Produto(nome="X", foto=_imagem(formato))) == []


@pytest.mark.parametrize(
    "foto",
    [
        b"",
        b"\x8f\x02bytes aleatorios\x00\xff",
        _imagem("PNG")[:2000],
        _imagem("JPEG")[:2000],
    ],
    ids=["vazia", "aleatoria", "png_cortado", "jpeg_cortado"],
)
def test_foto_invalida(foto: bytes) -> None:
    avisos = validar_produto(Produto(nome="X", foto=foto))

    assert _resumo(avisos) == [("foto", "erro")]


def test_foto_grande_demais(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 100)

    avisos = validar_produto(Produto(nome="X", foto=_imagem("PNG")))

    assert _resumo(avisos) == [("foto", "erro")]
    assert "grande demais" in avisos[0].mensagem

# tests/test_arquivos.py
"""Testes da exportação."""

from io import BytesIO

import pytest
from PIL import Image

from src.dados.produto import Produto
from src.exportacao.arquivos import imagem_para_bytes, nome_arquivo, slug


def _transparente() -> Image.Image:
    return Image.new("RGBA", (300, 150), (255, 0, 0, 0))


def test_jpg_compoe_sobre_branco() -> None:
    dados = imagem_para_bytes(_transparente(), "JPG")

    imagem = Image.open(BytesIO(dados))
    assert dados.startswith(b"\xff\xd8")
    assert imagem.mode == "RGB"
    assert imagem.getpixel((10, 10)) == (255, 255, 255)


def test_png_preserva_transparencia() -> None:
    imagem = Image.open(BytesIO(imagem_para_bytes(_transparente(), "PNG")))

    assert imagem.mode == "RGBA"
    assert imagem.getpixel((10, 10))[3] == 0


def test_pdf_usa_o_dpi_no_tamanho_da_pagina() -> None:
    dados = imagem_para_bytes(_transparente(), "PDF", dpi=150)

    assert dados.startswith(b"%PDF")
    # 300 x 150 px a 150 dpi = 2 x 1 polegadas = 144 x 72 pontos.
    assert b"/MediaBox [ 0 0 144" in dados


def test_formato_invalido() -> None:
    with pytest.raises(ValueError, match="GIF"):
        imagem_para_bytes(_transparente(), "GIF")


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("Ração Premium 15kg", "racao-premium-15kg"),
        ("Café & Leite 500g!", "cafe-leite-500g"),
        ("  AÇÚCAR -- União  ", "acucar-uniao"),
        ("!!!", ""),
    ],
)
def test_slug(texto: str, esperado: str) -> None:
    assert slug(texto) == esperado


def test_nome_arquivo() -> None:
    produto = Produto("Ração Premium 15kg")

    assert nome_arquivo(produto, "classico", "post", "png") == (
        "racao-premium-15kg_classico_post.png"
    )
    assert nome_arquivo(Produto(), "classico", "post", ".JPG") == (
        "oferta_classico_post.jpg"
    )
    assert len(nome_arquivo(Produto("a" * 500), "classico", "post", "png")) < 110

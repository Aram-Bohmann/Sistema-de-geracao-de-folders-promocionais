# tests/test_fundo.py
"""Testes da remoção de fundo."""

from io import BytesIO
from unittest.mock import patch

import pytest
from PIL import Image, ImageDraw

from src.tratamento.fundo import recortar_bordas, remover_fundo, tem_transparencia

IA = "src.tratamento.fundo._aplicar_ia"


def _bytes(imagem: Image.Image, formato: str) -> bytes:
    saida = BytesIO()
    imagem.save(saida, formato)
    return saida.getvalue()


def _foto_fundo_branco() -> bytes:
    """Uma garrafa desenhada sobre branco."""
    imagem = Image.new("RGB", (600, 600), "white")
    desenho = ImageDraw.Draw(imagem)
    desenho.rounded_rectangle((200, 180, 400, 540), 40, fill=(20, 90, 160))
    desenho.rectangle((260, 90, 340, 190), fill=(20, 90, 160))
    desenho.rectangle((255, 60, 345, 100), fill=(200, 30, 30))
    desenho.rectangle((200, 300, 400, 420), fill=(250, 190, 0))
    return _bytes(imagem, "JPEG")


def _produto_pequeno() -> Image.Image:
    imagem = Image.new("RGBA", (500, 500), (0, 0, 0, 0))
    ImageDraw.Draw(imagem).rectangle((200, 220, 299, 279), fill="red")
    return imagem


def test_recortar_bordas_deixa_so_a_margem() -> None:
    recorte = recortar_bordas(_produto_pequeno(), margem=10)

    assert recorte.size == (120, 80)
    assert recorte.getbbox() == (10, 10, 110, 70)


def test_recortar_bordas_ignora_residuo_da_mascara() -> None:
    imagem = _produto_pequeno()
    imagem.putpixel((0, 0), (0, 0, 0, 3))

    assert recortar_bordas(imagem).size == (120, 80)


def test_margem_mesmo_com_produto_na_borda() -> None:
    cheia = Image.new("RGBA", (50, 40), "red")

    assert recortar_bordas(cheia, margem=5).size == (60, 50)


def test_tem_transparencia() -> None:
    assert tem_transparencia(_bytes(_produto_pequeno(), "PNG"))
    assert not tem_transparencia(_foto_fundo_branco())
    assert not tem_transparencia(b"nao e imagem")


def test_foto_transparente_nao_chama_a_ia() -> None:
    foto = _bytes(_produto_pequeno(), "PNG")

    with patch(IA) as ia:
        assert remover_fundo(foto) is foto

    ia.assert_not_called()


@pytest.mark.parametrize(
    "comportamento",
    [
        {"side_effect": RuntimeError("sem internet")},
        {"side_effect": SystemExit(1)},
        {"return_value": Image.new("RGBA", (10, 10), (0, 0, 0, 0))},
    ],
    ids=["erro", "sys_exit", "apagou_tudo"],
)
def test_falha_devolve_a_original(comportamento: dict) -> None:
    foto = _foto_fundo_branco()

    with patch(IA, **comportamento):
        assert remover_fundo(foto) is foto


def test_bytes_invalidos_voltam_iguais() -> None:
    assert remover_fundo(b"nao e imagem") == b"nao e imagem"


@pytest.mark.lento
def test_remove_fundo_branco_de_verdade() -> None:
    resultado = remover_fundo(_foto_fundo_branco())

    imagem = Image.open(BytesIO(resultado))
    largura, altura = imagem.size
    assert (imagem.format, imagem.mode) == ("PNG", "RGBA")
    assert largura < 600 and altura < 600
    for canto in ((0, 0), (largura - 1, 0), (0, altura - 1), (largura - 1, altura - 1)):
        assert imagem.getpixel(canto)[3] == 0
    assert imagem.getpixel((largura // 2, altura // 2))[3] > 200

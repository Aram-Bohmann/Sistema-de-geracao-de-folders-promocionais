# tests/test_folder.py
"""Testes do renderizador do folder."""

import itertools
from decimal import Decimal
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image, ImageChops

from src.dados.produto import Produto
from src.renderizacao.config_modelo import carregar_modelo
from src.renderizacao.folder import encaixar_imagem, renderizar_folder

MODELO = carregar_modelo(
    Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "classico.json"
)
AREAS = MODELO.formatos["post"].areas


def _png(tamanho: tuple[int, int], cor: tuple[int, int, int, int]) -> bytes:
    buffer = BytesIO()
    Image.new("RGBA", tamanho, cor).save(buffer, "PNG")
    return buffer.getvalue()


def _tem_desenho(imagem: Image.Image, nome: str) -> bool:
    area = AREAS[nome]
    recorte = imagem.crop(
        (area.x, area.y, area.x + area.largura, area.y + area.altura)
    ).convert("RGB")
    fundo = Image.new("RGB", recorte.size, MODELO.cor("fundo"))
    return ImageChops.difference(recorte, fundo).getbbox() is not None


@pytest.mark.parametrize(
    ("nome", "de", "por", "cnpj", "descricoes", "foto", "logo"),
    list(itertools.product(
        ("", "Ração"), (None, "189.90"), (None, "149.90"), (None, "139.90"),
        (0, 1, 2, 3), (False, True), (False, True),
    )),
)
def test_todas_as_combinacoes(
    nome: str, de: str | None, por: str | None, cnpj: str | None,
    descricoes: int, foto: bool, logo: bool,
) -> None:
    textos = ["Sem corantes"] * descricoes + [""] * (3 - descricoes)
    figura = _png((60, 40), (0, 0, 255, 255))
    produto = Produto(
        nome,
        *(Decimal(v) if v else None for v in (de, por, cnpj)),
        *textos,
        foto=figura if foto else None,
    )

    imagem = renderizar_folder(produto, MODELO, logo=figura if logo else None)

    assert imagem.mode == "RGBA"
    assert imagem.size == (1080, 1080)


def test_produto_completo_desenha_todas_as_areas() -> None:
    produto = Produto(
        "Ração", Decimal("189.90"), Decimal("149.90"), Decimal("139.90"), "A"
    )

    imagem = renderizar_folder(produto, MODELO, logo=_png((10, 10), (0, 0, 0, 255)))

    assert all(_tem_desenho(imagem, nome) for nome in AREAS)


def test_so_nome_e_preco() -> None:
    imagem = renderizar_folder(
        Produto("Ração", preco_por=Decimal("149.90")), MODELO
    )

    for nome in ("beneficios", "preco_cnpj", "selo"):
        assert not _tem_desenho(imagem, nome)
    assert _tem_desenho(imagem, "preco_por")


def test_so_preco_de_vira_principal() -> None:
    como_de = renderizar_folder(Produto(preco_de=Decimal("10")), MODELO)
    como_por = renderizar_folder(Produto(preco_por=Decimal("10")), MODELO)

    assert como_de.tobytes() == como_por.tobytes()


def test_preco_de_recebe_risco() -> None:
    imagem = renderizar_folder(
        Produto(preco_de=Decimal("189.90"), preco_por=Decimal("149.90")), MODELO
    ).convert("RGB")
    area = AREAS["preco_de"]
    cor = (255, 205, 210)  # cores.preco_de

    mais_longa = max(
        max(
            (
                len(list(grupo))
                for igual, grupo in itertools.groupby(
                    imagem.getpixel((x, y)) == cor
                    for x in range(area.x, area.x + area.largura)
                )
                if igual
            ),
            default=0,
        )
        for y in range(area.y, area.y + area.altura)
    )

    assert mais_longa > 100


def test_foto_transparente_respeita_alfa() -> None:
    imagem = renderizar_folder(
        Produto(foto=_png((50, 50), (0, 0, 0, 0))), MODELO
    )

    assert not _tem_desenho(imagem, "foto")


def test_foto_larga_nao_distorce() -> None:
    foto = Image.new("RGB", (3000, 500), "blue")

    encaixada = encaixar_imagem(foto, 520, 540)

    esquerda, topo, direita, base = encaixada.getbbox()
    assert encaixada.size == (520, 540)
    assert (direita - esquerda, base - topo) == (520, 87)
    assert abs(topo - (540 - base)) <= 1

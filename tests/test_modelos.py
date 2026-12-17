# tests/test_modelos.py
"""Testes dos modelos entregues na pasta modelos/."""

from decimal import Decimal

import pytest
from PIL import Image

from src.dados.produto import Produto
from src.renderizacao.config_modelo import ModeloVisual, listar_modelos
from src.renderizacao.encarte import renderizar_encarte
from src.renderizacao.folder import renderizar_folder
from src.renderizacao.layout import TAMANHOS, resolver_formato

MODELOS = listar_modelos()


def _cores(imagem: Image.Image, lado: int = 60) -> int:
    """Quantas cores diferentes a imagem tem, depois de reduzida."""
    pequena = imagem.convert("RGB").resize((lado, lado))
    return len(pequena.getcolors(lado * lado))
TAMANHOS_DE_TESTE = [*TAMANHOS.values(), (1920, 1080), (1200, 628), (700, 2000)]
COMPLETO = Produto(
    "Ração Premium Sabor Carne e Vegetais 15kg",
    Decimal("189.90"), Decimal("149.90"), Decimal("139.90"),
    "Alta digestibilidade", "Sem corantes", "Para cães adultos",
)


def test_os_tres_modelos_estao_na_pasta() -> None:
    assert {m.id for m in MODELOS} == {"oferta_amarela", "black_friday", "oferta_verde"}


@pytest.mark.parametrize("modelo", MODELOS, ids=lambda m: m.id)
def test_tem_os_quatro_formatos_com_logo(modelo: ModeloVisual) -> None:
    assert set(modelo.formatos) == {"post", "retrato", "story", "encarte"}
    for nome in ("post", "retrato", "story"):
        assert {"nome", "foto", "preco_por", "selo"} <= set(modelo.formatos[nome].areas)
    assert {"cabecalho", "grade", "rodape"} <= set(modelo.formatos["encarte"].areas)


@pytest.mark.parametrize("modelo", MODELOS, ids=lambda m: m.id)
@pytest.mark.parametrize(("largura", "altura"), TAMANHOS_DE_TESTE)
def test_renderiza_em_qualquer_tamanho(modelo, largura: int, altura: int) -> None:
    imagem = renderizar_folder(COMPLETO, modelo, tamanho=(largura, altura))

    assert imagem.size == (largura, altura)
    assert _cores(imagem) > 5


@pytest.mark.parametrize("modelo", MODELOS, ids=lambda m: m.id)
def test_a_decoracao_aparece_mesmo_sem_produto(modelo: ModeloVisual) -> None:
    imagem = renderizar_folder(Produto(), modelo, tamanho=(1080, 1920))

    assert _cores(imagem) > 5


@pytest.mark.parametrize("modelo", MODELOS, ids=lambda m: m.id)
@pytest.mark.parametrize(
    ("tamanho", "esperado"),
    [((2480, 3508), "retrato"), ((1080, 1920), "story"), ((1080, 1080), "post"),
     ((1080, 1350), "retrato")],
)
def test_usa_o_formato_mais_parecido(modelo, tamanho, esperado: str) -> None:
    formato, _ = resolver_formato(modelo, "post", *tamanho)

    assert formato is modelo.formatos[esperado]


@pytest.mark.parametrize("modelo", MODELOS, ids=lambda m: m.id)
def test_encarte_com_decoracao(modelo: ModeloVisual) -> None:
    produtos = [Produto(f"Produto {n}", preco_por=Decimal("9.9")) for n in range(14)]

    paginas = renderizar_encarte(produtos, modelo, validade="Até 20/12")

    assert [p.size for p in paginas] == [(1240, 1754)] * 2
    assert _cores(paginas[0]) > 5


def test_o_story_deixa_livre_o_topo_e_a_base_do_aplicativo() -> None:
    for modelo in MODELOS:
        areas = modelo.formatos["story"].areas
        altura = modelo.formatos["story"].altura
        assert min(a.y for a in areas.values()) >= 0.13 * altura, modelo.id
        assert max(a.y + a.altura for a in areas.values()) <= 0.82 * altura, modelo.id

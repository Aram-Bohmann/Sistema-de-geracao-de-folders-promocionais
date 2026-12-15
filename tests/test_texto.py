# tests/test_texto.py
"""Testes do ajuste e do desenho de texto."""

from pathlib import Path

import pytest
from PIL import Image

from src.renderizacao.texto import TextoAjustado, ajustar_texto, desenhar_texto

FONTE = str(
    Path(__file__).resolve().parents[1]
    / "assets" / "fontes" / "Montserrat-ExtraBold.ttf"
)
NOME_LONGO = "Ração Premium Sabor Carne e Vegetais para Cães Adultos 15kg"


def _ajustar(texto: str, largura: int, altura: int, **opcoes) -> TextoAjustado:
    opcoes = {"tamanho_max": 76, "tamanho_min": 36} | opcoes
    return ajustar_texto(texto, FONTE, largura, altura, **opcoes)


def _cabe(ajustado: TextoAjustado, largura: int, altura: int) -> bool:
    return ajustado.altura_total <= altura and all(
        ajustado.fonte.getlength(linha) <= largura for linha in ajustado.linhas
    )


def test_texto_curto_usa_o_tamanho_maximo() -> None:
    ajustado = _ajustar("Ração", 960, 170)

    assert ajustado.linhas == ["Ração"]
    assert ajustado.fonte.size == 76
    assert not ajustado.truncado


def test_nome_longo_quebra_e_reduz() -> None:
    ajustado = _ajustar(NOME_LONGO, 960, 170)

    assert len(ajustado.linhas) >= 2
    assert ajustado.fonte.size < 76
    assert not ajustado.truncado
    assert " ".join(ajustado.linhas) == NOME_LONGO
    assert _cabe(ajustado, 960, 170)


def test_texto_enorme_e_truncado() -> None:
    ajustado = _ajustar("palavra " * 63, 300, 100)

    assert ajustado.truncado
    assert ajustado.linhas[-1].endswith("…")
    assert ajustado.fonte.size == 36
    assert _cabe(ajustado, 300, 100)


@pytest.mark.parametrize("texto", ["", "   \n "])
def test_texto_vazio(texto: str) -> None:
    ajustado = _ajustar(texto, 300, 100)

    assert ajustado.linhas == []
    assert ajustado.altura_total == 0
    assert not ajustado.truncado


def test_palavra_gigante_e_quebrada_por_caracteres() -> None:
    palavra = "abcdefghij" * 4

    ajustado = _ajustar(palavra, 300, 600)

    assert len(ajustado.linhas) > 1
    assert "".join(ajustado.linhas) == palavra
    assert not ajustado.truncado
    assert _cabe(ajustado, 300, 600)


def test_prefere_reduzir_a_partir_uma_palavra() -> None:
    ajustado = _ajustar("Antipulgas", 300, 600)

    assert ajustado.linhas == ["Antipulgas"]
    assert ajustado.fonte.size < 76


def test_respeita_max_linhas() -> None:
    reduzido = _ajustar("R$ 1.299,90", 410, 400, max_linhas=1)
    cortado = _ajustar(NOME_LONGO, 960, 170, max_linhas=1)

    assert reduzido.linhas == ["R$ 1.299,90"]
    assert not reduzido.truncado
    assert len(cortado.linhas) == 1
    assert cortado.truncado


def test_tamanho_minimo_e_testado_mesmo_fora_do_passo() -> None:
    ajustado = _ajustar("palavra " * 63, 300, 100, tamanho_max=41, tamanho_min=18)

    assert ajustado.fonte.size == 18


@pytest.mark.parametrize(("largura", "altura"), [(5, 100), (300, 10), (0, 0)])
def test_caixa_minuscula_nao_desenha_fora(largura: int, altura: int) -> None:
    ajustado = _ajustar("Ração", largura, altura)

    assert ajustado.linhas == []
    assert ajustado.truncado


@pytest.mark.parametrize("alinhamento", ["esquerda", "centro", "direita"])
@pytest.mark.parametrize("vertical", ["topo", "centro", "base"])
def test_desenho_fica_dentro_da_caixa(alinhamento: str, vertical: str) -> None:
    imagem = Image.new("L", (600, 500), 0)
    caixa = (100, 100, 400, 300)
    ajustado = _ajustar("Ágil Çapa jegue pequi", 400, 300)

    desenhar_texto(imagem, caixa, ajustado, "#FFFFFF", alinhamento, vertical)

    esquerda, topo, direita, base = imagem.getbbox()
    # 2 px de folga para a suavização das bordas.
    assert esquerda >= 98 and topo >= 98
    assert direita <= 502 and base <= 402


def test_alinhamentos_posicionam_o_texto() -> None:
    ajustado = _ajustar("Oi", 400, 300)
    caixas = []
    for alinhamento, vertical in (("esquerda", "topo"), ("direita", "base")):
        imagem = Image.new("L", (400, 300), 0)
        desenhar_texto(
            imagem, (0, 0, 400, 300), ajustado, "#FFFFFF", alinhamento, vertical
        )
        caixas.append(imagem.getbbox())

    assert caixas[0][0] < caixas[1][0]
    assert caixas[0][1] < caixas[1][1]


@pytest.mark.parametrize(
    "opcoes", [{"alinhamento": "meio"}, {"vertical": "meio"}]
)
def test_alinhamento_invalido(opcoes: dict) -> None:
    with pytest.raises(ValueError, match="meio"):
        desenhar_texto(
            Image.new("RGB", (10, 10)), (0, 0, 10, 10),
            _ajustar("Oi", 10, 10), "#FFFFFF", **opcoes,
        )

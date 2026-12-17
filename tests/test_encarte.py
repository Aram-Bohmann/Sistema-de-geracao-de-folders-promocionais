# tests/test_encarte.py
"""Testes do encarte A4."""

import json
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import pytest
from PIL import Image, ImageChops

from src.dados.produto import Produto
from src.renderizacao import folder
from src.renderizacao.config_modelo import carregar_modelo
from src.renderizacao.encarte import renderizar_encarte

CLASSICO = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "classico.json"
MODELO = carregar_modelo(CLASSICO)


def _produtos(quantos: int) -> list[Produto]:
    return [
        Produto(f"Produto {n}", Decimal("20"), Decimal("10"), Decimal("9"))
        for n in range(quantos)
    ]


def _so_fundo(imagem: Image.Image, caixa: tuple[int, int, int, int]) -> bool:
    recorte = imagem.crop(caixa).convert("RGB")
    fundo = Image.new("RGB", recorte.size, MODELO.cor("fundo"))
    return ImageChops.difference(recorte, fundo).getbbox() is None


@pytest.mark.parametrize(("quantos", "paginas"), [(1, 1), (12, 1), (13, 2), (14, 2)])
def test_paginacao(quantos: int, paginas: int) -> None:
    resultado = renderizar_encarte(_produtos(quantos), MODELO)

    assert len(resultado) == paginas
    assert all(p.size == (1240, 1754) and p.mode == "RGBA" for p in resultado)


def test_segunda_pagina_tem_um_produto() -> None:
    segunda = renderizar_encarte(_produtos(13), MODELO)[1]

    assert not _so_fundo(segunda, (50, 230, 420, 560))  # primeira célula
    assert _so_fundo(segunda, (430, 230, 1190, 1650))  # demais colunas
    assert _so_fundo(segunda, (50, 600, 1190, 1650))  # demais linhas


def test_tamanho_para_grafica() -> None:
    assert renderizar_encarte(_produtos(1), MODELO, dpi=300)[0].size == (2480, 3508)


def test_lista_vazia() -> None:
    assert renderizar_encarte([], MODELO) == []


@pytest.mark.parametrize(("preco_de", "riscos"), [("20", 1), (None, 0)])
def test_preco_riscado_so_com_preco_de(preco_de: str | None, riscos: int) -> None:
    produto = Produto(
        "X", Decimal(preco_de) if preco_de else None, Decimal("10")
    )

    with patch.object(folder, "_preco_riscado", wraps=folder._preco_riscado) as risco:
        renderizar_encarte([produto], MODELO)

    assert risco.call_count == riscos


def test_nome_usa_no_maximo_duas_linhas() -> None:
    produto = Produto("Ração Premium Sabor Carne " * 8)

    with patch.object(folder, "desenhar_texto", wraps=folder.desenhar_texto) as texto:
        renderizar_encarte([produto], MODELO, titulo="")

    assert len(texto.call_args_list[0].args[2].linhas) == 2


def test_nao_desenha_beneficios() -> None:
    com = Produto("X", descricao_01="Sem corantes")

    assert (
        renderizar_encarte([com], MODELO)[0].tobytes()
        == renderizar_encarte([Produto("X")], MODELO)[0].tobytes()
    )


def test_cabecalho_rodape_e_logo() -> None:
    logo = (
        Path(__file__).resolve().parents[1] / "assets" / "placeholders" / "produto.png"
    ).read_bytes()

    pagina = renderizar_encarte(
        _produtos(1), MODELO, validade="Até 20/12", logo=logo
    )[0]

    assert not _so_fundo(pagina, (50, 50, 260, 208))
    assert not _so_fundo(pagina, (50, 1650, 1190, 1704))


def test_bloco_encarte_do_json_define_a_grade(tmp_path: Path) -> None:
    dados = json.loads(CLASSICO.read_text(encoding="utf-8"))
    dados["formatos"]["encarte"] = {
        "largura": 620, "altura": 877,
        "areas": {"grade": {"x": 20, "y": 110, "largura": 280, "altura": 720}},
    }
    caminho = tmp_path / "meu.json"
    caminho.write_text(json.dumps(dados), encoding="utf-8")

    pagina = renderizar_encarte(_produtos(12), carregar_modelo(caminho))[0]

    assert _so_fundo(pagina, (620, 230, 1240, 1650))


@pytest.mark.parametrize("opcoes", [{"colunas": 0}, {"linhas": 0}, {"dpi": 0}])
def test_parametros_invalidos(opcoes: dict) -> None:
    with pytest.raises(ValueError):
        renderizar_encarte(_produtos(1), MODELO, **opcoes)

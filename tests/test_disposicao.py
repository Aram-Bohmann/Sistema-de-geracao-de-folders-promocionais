# tests/test_disposicao.py
"""Testes das disposições dos elementos do folder."""

import itertools
from decimal import Decimal
from pathlib import Path

import pytest
from PIL import Image
from streamlit.testing.v1 import AppTest

from src.dados.produto import Produto
from src.exportacao import massa
from src.leitura.planilha import LinhaPlanilha
from src.renderizacao.config_modelo import listar_modelos
from src.renderizacao.disposicao import DISPOSICOES, PADRAO, aplicar_disposicao
from src.renderizacao.folder import renderizar_folder
from src.renderizacao.layout import resolver_formato

RAIZ = Path(__file__).resolve().parents[1]
MODELOS = listar_modelos()
VARIACOES = [d for d in DISPOSICOES if d != PADRAO]
TAMANHOS = [(2480, 3508), (1080, 1920), (1080, 1080), (1080, 1350)]
ELEMENTOS = ("nome", "foto", "beneficios", "preco_de", "preco_por")


def _produto(beneficios: bool = True, riscado: bool = True, cnpj: bool = True,
             nome: str = "Bobina de ignição VW GOL") -> Produto:
    return Produto(
        nome,
        Decimal("67") if riscado else None,
        Decimal("54.89"),
        Decimal("49.9") if cnpj else None,
        "Serve nos volkswagen GOL" if beneficios else "",
        "Padrão original de fábrica" if beneficios else "",
    )


def _areas(modelo, tamanho):
    return resolver_formato(modelo, "post", *tamanho)[1]


def _sobrepoe(a, b) -> bool:
    return (
        a.x < b.x + b.largura and b.x < a.x + a.largura
        and a.y < b.y + b.altura and b.y < a.y + a.altura
    )


@pytest.mark.parametrize("modelo", MODELOS, ids=lambda m: m.id)
@pytest.mark.parametrize("disposicao", VARIACOES)
@pytest.mark.parametrize("tamanho", TAMANHOS)
@pytest.mark.parametrize(
    ("beneficios", "riscado", "cnpj", "logo"),
    list(itertools.product((True, False), repeat=4)),
)
def test_elementos_dentro_da_imagem_e_sem_sobreposicao(
    modelo, disposicao, tamanho, beneficios, riscado, cnpj, logo
) -> None:
    produto = _produto(beneficios, riscado, cnpj)

    areas = aplicar_disposicao(_areas(modelo, tamanho), disposicao, produto, logo)

    nucleo = {n: areas[n] for n in ELEMENTOS if n in areas}
    assert {"nome", "foto", "preco_por"} <= set(nucleo)
    for nome, a in nucleo.items():
        assert a.x >= 0 and a.y >= 0, nome
        assert a.x + a.largura <= tamanho[0] and a.y + a.altura <= tamanho[1], nome
    for (n1, a), (n2, b) in itertools.combinations(nucleo.items(), 2):
        assert not _sobrepoe(a, b), (n1, n2)
    # a faixa CNPJ e a logo ficam onde o modelo as colocou
    for nome in ("preco_cnpj", "selo"):
        assert areas[nome] == _areas(modelo, tamanho)[nome]


def test_padrao_devolve_as_areas_do_modelo() -> None:
    areas = _areas(MODELOS[0], (2480, 3508))

    assert aplicar_disposicao(areas, PADRAO, _produto(), True) is areas


def test_disposicao_desconhecida() -> None:
    with pytest.raises(ValueError, match="inexistente"):
        aplicar_disposicao(_areas(MODELOS[0], (1080, 1080)), "inexistente", _produto(), False)


@pytest.mark.parametrize("disposicao", VARIACOES)
def test_quem_nao_tem_conteudo_nao_ocupa_espaco(disposicao: str) -> None:
    areas = _areas(MODELOS[0], (2480, 3508))
    completo = aplicar_disposicao(areas, disposicao, _produto(), True)

    sem = aplicar_disposicao(
        areas, disposicao, _produto(beneficios=False, riscado=False, nome=""), True
    )

    assert "beneficios" not in sem and "preco_de" not in sem and "nome" not in sem
    if disposicao in ("vertical", "foto_grande", "preco_destaque", "essencial"):
        assert sem["foto"].altura > completo["foto"].altura  # a foto cresce


@pytest.mark.parametrize("disposicao", VARIACOES)
def test_sem_faixa_cnpj_e_sem_logo_o_conteudo_usa_a_pagina_toda(disposicao: str) -> None:
    areas = _areas(MODELOS[0], (2480, 3508))

    cheio = aplicar_disposicao(areas, disposicao, _produto(cnpj=False), False)
    limitado = aplicar_disposicao(areas, disposicao, _produto(cnpj=True), True)

    fim = lambda a: max(x.y + x.altura for n, x in a.items() if n in ELEMENTOS)  # noqa: E731
    assert fim(cheio) > fim(limitado)


def test_posicao_da_foto() -> None:
    areas = _areas(MODELOS[0], (2480, 3508))
    produto = _produto()

    direita = aplicar_disposicao(areas, "foto_direita", produto, True)
    esquerda = aplicar_disposicao(areas, "foto_esquerda", produto, True)
    grande = aplicar_disposicao(areas, "foto_grande", produto, True)

    assert direita["foto"].x > direita["preco_por"].x
    assert esquerda["foto"].x < esquerda["nome"].x
    assert grande["foto"].altura > areas["foto"].altura * 1.3
    assert direita["nome"].extras["max_linhas"] == 3  # coluna estreita


@pytest.mark.parametrize("modelo", MODELOS, ids=lambda m: m.id)
@pytest.mark.parametrize("disposicao", VARIACOES)
@pytest.mark.parametrize(
    "produto",
    [_produto(), _produto(False, False, False), Produto(), Produto(preco_de=Decimal("9"))],
    ids=["completo", "simples", "vazio", "so_preco_de"],
)
def test_renderiza_todas_as_combinacoes(modelo, disposicao, produto) -> None:
    imagem = renderizar_folder(produto, modelo, tamanho=(620, 877), disposicao=disposicao)

    assert imagem.size == (620, 877)


def test_a_disposicao_muda_a_imagem() -> None:
    produto = _produto()

    imagens = {
        d: renderizar_folder(produto, MODELOS[0], tamanho=(620, 877), disposicao=d).tobytes()
        for d in DISPOSICOES
    }

    assert len(set(imagens.values())) == len(DISPOSICOES)


def test_geracao_em_massa_usa_a_disposicao() -> None:
    linhas = [LinhaPlanilha(2, _produto(), "", [])]

    padrao = massa.gerar_folders(linhas, MODELOS[0], None, False, {}, tamanho=(620, 877))
    grande = massa.gerar_folders(
        linhas, MODELOS[0], None, False, {}, tamanho=(620, 877), disposicao="foto_grande"
    )

    assert padrao.miniaturas[0][1] != grande.miniaturas[0][1]


def test_a_tela_troca_a_disposicao_e_mostra_a_galeria() -> None:
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=90).run()
    assert app.session_state["disposicao"] == PADRAO

    app.text_input(key="nome").input("Bobina")
    app.text_input(key="preco_por").input("54,89")
    app.button[0].click().run()
    assert not app.exception
    assert len([b for b in app.button if b.key and b.key.startswith("usar_")]) == len(DISPOSICOES)

    app.button(key="usar_foto_direita").click().run()

    assert app.session_state["disposicao"] == "foto_direita"
    assert app.selectbox(key="disposicao_id").value == DISPOSICOES["foto_direita"]
    assert len(app.get("download_button")) == 2

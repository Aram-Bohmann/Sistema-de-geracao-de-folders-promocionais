# tests/test_layout.py
"""Testes dos tamanhos de imagem."""

from decimal import Decimal
from pathlib import Path

import pytest
from PIL import Image, ImageChops
from streamlit.testing.v1 import AppTest

from src.dados.produto import Produto
from src.renderizacao.config_modelo import carregar_modelo
from src.renderizacao.folder import renderizar_folder
from src.renderizacao.layout import TAMANHO_PADRAO, TAMANHOS, areas_para_tamanho

RAIZ = Path(__file__).resolve().parents[1]
MODELOS = [
    carregar_modelo(RAIZ / "tests" / "fixtures" / f"{n}.json")
    for n in ("classico", "azul")
]
CASOS = [*TAMANHOS.values(), (1920, 1080), (300, 300), (800, 3000), (1000, 1010)]
COMPLETO = Produto(
    "Pacote de 12 unidades", Decimal("49.90"), Decimal("38.90"), Decimal("35.90"),
    "contêm 12 unidades", "Frescos todos os dias", "Granja selecionada",
)


def test_o_padrao_e_o_a4() -> None:
    assert TAMANHO_PADRAO == (2480, 3508)
    assert next(iter(TAMANHOS.values())) == TAMANHO_PADRAO


@pytest.mark.parametrize("modelo", MODELOS, ids=lambda m: m.id)
@pytest.mark.parametrize(("largura", "altura"), CASOS)
def test_areas_cabem_na_imagem(modelo, largura: int, altura: int) -> None:
    areas = areas_para_tamanho(modelo.formatos["post"], largura, altura)

    assert set(areas) == set(modelo.formatos["post"].areas)
    for nome, a in areas.items():
        assert a.x >= 0 and a.y >= 0, nome
        assert a.x + a.largura <= largura + 1, nome
        assert a.y + a.altura <= altura + 1, nome


@pytest.mark.parametrize(("largura", "altura"), [(2480, 3508), (1080, 1920)])
def test_formatos_altos_nao_sobrepoem_areas(largura: int, altura: int) -> None:
    areas = areas_para_tamanho(MODELOS[0].formatos["post"], largura, altura)

    ordenadas = sorted(areas.values(), key=lambda a: a.y)
    for acima, abaixo in zip(ordenadas, ordenadas[1:]):
        assert acima.y + acima.altura <= abaixo.y


def test_story_respeita_as_margens_do_aplicativo() -> None:
    areas = areas_para_tamanho(MODELOS[0].formatos["post"], 1080, 1920)

    assert min(a.y for a in areas.values()) >= 0.12 * 1920
    assert max(a.y + a.altura for a in areas.values()) <= 0.83 * 1920


def test_mesma_forma_so_escala() -> None:
    base = MODELOS[0].formatos["post"]

    dobro = areas_para_tamanho(base, 2160, 2160)

    assert dobro["foto"].x == base.areas["foto"].x * 2
    assert dobro["preco_por"].tamanho_max == base.areas["preco_por"].tamanho_max * 2


@pytest.mark.parametrize(("largura", "altura"), CASOS)
def test_renderiza_no_tamanho_pedido(largura: int, altura: int) -> None:
    imagem = renderizar_folder(
        COMPLETO, MODELOS[0], logo=None, tamanho=(largura, altura)
    )

    assert imagem.size == (largura, altura)


def test_sem_tamanho_nada_muda() -> None:
    modelo = MODELOS[0]

    padrao = renderizar_folder(COMPLETO, modelo)
    explicito = renderizar_folder(COMPLETO, modelo, tamanho=(1080, 1080))

    assert padrao.size == (1080, 1080)
    assert ImageChops.difference(padrao, explicito).getbbox() is None


def test_a4_a_tela_escolhe_o_tamanho() -> None:
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60).run()
    assert app.session_state["tamanho"] == (2480, 3508)

    app.selectbox(key="tamanho_id").select("Story / Status · 1080 × 1920").run()
    assert app.session_state["tamanho"] == (1080, 1920)

    app.selectbox(key="tamanho_id").select("Personalizado").run()
    app.number_input(key="largura_px").set_value(1200).run()
    app.number_input(key="altura_px").set_value(628).run()
    assert app.session_state["tamanho"] == (1200, 628)
    assert not app.exception


def test_a_previa_cabe_na_janela_e_o_fundo_vem_marcado() -> None:
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60).run()

    assert any("100vh" in estilo.value for estilo in app.markdown)
    assert app.checkbox(key="remover_fundo").value is True


def test_gera_e_nomeia_o_arquivo_com_a_medida() -> None:
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60).run()

    app.text_input(key="nome").input("Ração")
    app.text_input(key="preco_por").input("10,00")
    app.button[0].click().run()

    assert not app.exception
    assert "2480 × 3508" in app.caption[0].value
    assert len(app.get("download_button")) == 2

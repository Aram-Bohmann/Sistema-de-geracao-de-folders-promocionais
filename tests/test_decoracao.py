# tests/test_decoracao.py
"""Testes das decorações dos modelos."""

import json
from pathlib import Path

import pytest
from PIL import Image

from src.renderizacao.config_modelo import ErroModelo, ModeloVisual, carregar_modelo
from src.renderizacao.decoracao import desenhar_decoracao

RAIZ = Path(__file__).resolve().parents[1]
FONTE = str(RAIZ / "assets" / "fontes" / "Anton-Regular.ttf")
MODELO = ModeloVisual(
    "t", "Teste", {"deco": FONTE}, {"vermelho": "#FF0000", "azul": "#0000FF"}, {}
)
VERMELHO, BRANCO = (255, 0, 0, 255), (255, 255, 255, 255)


def _cores(imagem: Image.Image) -> set[tuple]:
    return {cor for _, cor in imagem.getcolors(imagem.width * imagem.height)}


def _desenhar(itens: list[dict], tamanho: tuple[int, int] = (200, 400)) -> Image.Image:
    imagem = Image.new("RGBA", tamanho, "white")
    desenhar_decoracao(imagem, MODELO, itens)
    return imagem


@pytest.mark.parametrize(
    ("ancora", "caixa", "com_cor", "sem_cor"),
    [
        ("topo", [0, 0, 1, 0.25], (100, 10), (100, 60)),    # 0,25 larguras = 50 px
        ("base", [0, 0, 1, 0.25], (100, 390), (100, 330)),
        ("tela", [0, 0.5, 1, 1], (100, 390), (100, 100)),   # frações da altura
    ],
)
def test_ancoras(ancora, caixa, com_cor, sem_cor) -> None:
    imagem = _desenhar(
        [{"tipo": "retangulo", "ancora": ancora, "caixa": caixa, "cor": "vermelho"}]
    )

    assert imagem.getpixel(com_cor) == VERMELHO
    assert imagem.getpixel(sem_cor) == BRANCO


def test_a_altura_das_faixas_do_topo_nao_depende_da_altura_da_imagem() -> None:
    item = [{"tipo": "retangulo", "ancora": "topo", "caixa": [0, 0, 1, 0.25], "cor": "vermelho"}]

    baixa, alta = _desenhar(item, (200, 300)), _desenhar(item, (200, 900))

    assert baixa.getpixel((100, 45)) == alta.getpixel((100, 45)) == VERMELHO
    assert baixa.getpixel((100, 60)) == alta.getpixel((100, 60)) == BRANCO


def test_cor_por_nome_ou_hexadecimal() -> None:
    itens = [
        {"tipo": "retangulo", "caixa": [0, 0, 1, 0.5], "cor": "azul"},
        {"tipo": "retangulo", "caixa": [0, 0.5, 1, 1], "cor": "#00FF00"},
    ]

    imagem = _desenhar(itens)

    assert imagem.getpixel((100, 50)) == (0, 0, 255, 255)
    assert imagem.getpixel((100, 350)) == (0, 255, 0, 255)


def test_poligono_ganha_borda_suave_em_imagens_pequenas() -> None:
    imagem = _desenhar([{"tipo": "poligono", "ancora": "tela", "cor": "vermelho",
                         "pontos": [[0, 0], [1, 0], [0, 1]]}])

    intermediarios = {c for _, c in imagem.getcolors(200 * 400)} - {VERMELHO, BRANCO}

    assert intermediarios


def test_onda_preenche_ate_a_linha() -> None:
    imagem = _desenhar([{"tipo": "onda", "ancora": "base", "altura": 0.1,
                         "amplitude": 0, "periodos": 1, "cor": "vermelho"}])

    assert imagem.getpixel((100, 390)) == VERMELHO   # 0,1 larguras = 20 px
    assert imagem.getpixel((100, 360)) == BRANCO


def test_irregular_e_estavel_e_fica_dentro_da_caixa() -> None:
    def item(semente: int) -> list[dict]:
        return [{"tipo": "irregular", "caixa": [0.2, 0.2, 0.8, 0.8], "amplitude": 0.05,
                 "dentes": 20, "semente": semente, "cor": "vermelho"}]

    primeira, repetida, outra = _desenhar(item(1)), _desenhar(item(1)), _desenhar(item(2))

    assert primeira.tobytes() == repetida.tobytes()
    assert primeira.tobytes() != outra.tobytes()
    assert primeira.getpixel((5, 5)) == BRANCO
    assert primeira.getpixel((100, 200)) == VERMELHO


def test_repetir() -> None:
    imagem = _desenhar([{
        "tipo": "retangulo", "ancora": "tela", "caixa": [0.05, 0.05, 0.15, 0.1],
        "cor": "vermelho", "repetir": {"colunas": 3, "dx": 0.3},
    }])

    assert [imagem.getpixel((x, 30)) for x in (20, 80, 140)] == [VERMELHO] * 3
    assert imagem.getpixel((50, 30)) == BRANCO


@pytest.mark.parametrize("rotacao", [0, 7.5, -45, 90])
def test_texto_aparece_e_pode_sair_da_imagem(rotacao: float) -> None:
    imagem = _desenhar([{
        "tipo": "texto", "ancora": "topo", "caixa": [-0.2, 0, 1.2, 0.3],
        "texto": "OFERTA", "fonte": "deco", "cor": "vermelho", "rotacao": rotacao,
    }])

    assert VERMELHO in _cores(imagem)


def test_formas_ficam_sob_os_textos() -> None:
    imagem = _desenhar([
        {"tipo": "texto", "ancora": "tela", "caixa": [0, 0, 1, 1], "texto": "I",
         "fonte": "deco", "cor": "vermelho"},
        {"tipo": "retangulo", "caixa": [0, 0, 1, 1], "cor": "azul"},
    ])

    cores = _cores(imagem)
    assert VERMELHO in cores and (0, 0, 255, 255) in cores


def test_lista_vazia_nao_muda_nada() -> None:
    assert _desenhar([]).tobytes() == Image.new("RGBA", (200, 400), "white").tobytes()


def _com_decoracao(tmp_path: Path, itens: list) -> Path:
    dados = json.loads((RAIZ / "tests" / "fixtures" / "classico.json").read_text("utf-8"))
    dados["decoracao"] = itens
    caminho = tmp_path / "m.json"
    caminho.write_text(json.dumps(dados), encoding="utf-8")
    return caminho


@pytest.mark.parametrize(
    ("item", "chave"),
    [
        ({"tipo": "estrela", "cor": "fundo"}, "decoracao[0].tipo"),
        ({"tipo": "retangulo", "cor": "roxo", "caixa": [0, 0, 1, 1]}, "decoracao[0].cor"),
        ({"tipo": "retangulo", "cor": "fundo"}, "decoracao[0].caixa"),
        ({"tipo": "retangulo", "cor": "fundo", "caixa": [0, 0, 1]}, "decoracao[0].caixa"),
        ({"tipo": "poligono", "cor": "fundo", "pontos": [[0, 0], [1, 1]]}, "decoracao[0].pontos"),
        ({"tipo": "retangulo", "cor": "fundo", "caixa": [0, 0, 1, 1], "ancora": "meio"}, "decoracao[0].ancora"),
        ({"tipo": "texto", "cor": "fundo", "caixa": [0, 0, 1, 1], "texto": "X"}, "decoracao[0].fonte"),
        ({"tipo": "texto", "cor": "fundo", "caixa": [0, 0, 1, 1], "texto": "X", "fonte": "x"}, "decoracao[0].fonte"),
        ({"tipo": "onda", "cor": "fundo", "altura": 0.1}, "decoracao[0].amplitude"),
    ],
)
def test_modelo_com_decoracao_invalida(tmp_path: Path, item: dict, chave: str) -> None:
    with pytest.raises(ErroModelo, match=chave.replace("[", r"\[").replace("]", r"\]")):
        carregar_modelo(_com_decoracao(tmp_path, [item]))


def test_modelo_com_decoracao_valida(tmp_path: Path) -> None:
    modelo = carregar_modelo(_com_decoracao(tmp_path, [
        {"tipo": "retangulo", "cor": "fundo", "caixa": [0, 0, 1, 1]},
    ]))

    assert len(modelo.decoracao) == 1

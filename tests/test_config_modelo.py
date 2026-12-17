# tests/test_config_modelo.py
"""Testes do carregamento de modelos visuais."""

import json
import logging
from pathlib import Path

import pytest
from PIL import ImageFont

from src.renderizacao.config_modelo import (
    ErroModelo,
    carregar_modelo,
    listar_modelos,
)

CLASSICO = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "classico.json"


@pytest.fixture
def dados() -> dict:
    return json.loads(CLASSICO.read_text(encoding="utf-8"))


def _salvar(pasta: Path, dados: dict, nome: str = "teste.json") -> Path:
    caminho = pasta / nome
    caminho.write_text(json.dumps(dados), encoding="utf-8")
    return caminho


def _mensagem_de_erro(pasta: Path, dados: dict) -> str:
    caminho = _salvar(pasta, dados)
    with pytest.raises(ErroModelo) as erro:
        carregar_modelo(caminho)
    mensagem = str(erro.value)
    assert str(caminho) in mensagem
    return mensagem


def test_carrega_o_classico() -> None:
    modelo = carregar_modelo(CLASSICO)
    post = modelo.formatos["post"]

    assert (post.largura, post.altura, post.fundo) == (1080, 1080, None)
    assert len(post.areas) == 7
    assert post.areas["beneficios"].extras == {"marcador": "•"}
    assert post.areas["preco_cnpj"].extras["fundo"] == "faixa_cnpj"
    assert post.areas["foto"].alinhamento == "esquerda"
    assert modelo.cor("preco_por") == "#FFEB3B"


def test_fontes_do_classico_abrem_no_pillow() -> None:
    modelo = carregar_modelo(CLASSICO)

    for chave in modelo.fontes:
        assert ImageFont.truetype(modelo.fonte(chave), 40)


@pytest.mark.parametrize(
    ("metodo", "chave"), [("cor", "cores.roxo"), ("fonte", "fontes.roxo")]
)
def test_chave_nao_declarada(metodo: str, chave: str) -> None:
    modelo = carregar_modelo(CLASSICO)

    with pytest.raises(ErroModelo, match=chave):
        getattr(modelo, metodo)("roxo")


@pytest.mark.parametrize("cor", ["vermelho", "#FFF", "#GGGGGG", 123])
def test_cor_invalida(tmp_path: Path, dados: dict, cor: object) -> None:
    dados["cores"]["titulo"] = cor

    assert "cores.titulo" in _mensagem_de_erro(tmp_path, dados)


def test_fonte_inexistente(tmp_path: Path, dados: dict) -> None:
    dados["fontes"]["titulo"] = "assets/fontes/NaoExiste.ttf"

    mensagem = _mensagem_de_erro(tmp_path, dados)

    assert "fontes.titulo" in mensagem
    assert "assets/fontes/NaoExiste.ttf" in mensagem


def test_fundo_inexistente(tmp_path: Path, dados: dict) -> None:
    dados["formatos"]["post"]["fundo"] = "assets/bases/nao.png"

    assert "assets/bases/nao.png" in _mensagem_de_erro(tmp_path, dados)


def test_sem_imagem_de_fundo_exige_cor(tmp_path: Path, dados: dict) -> None:
    del dados["cores"]["fundo"]

    assert "cores.fundo" in _mensagem_de_erro(tmp_path, dados)


@pytest.mark.parametrize(
    ("chave", "valor"),
    [("x", 600), ("y", 600), ("x", -1), ("largura", 0), ("altura", "540")],
)
def test_area_invalida(
    tmp_path: Path, dados: dict, chave: str, valor: object
) -> None:
    dados["formatos"]["post"]["areas"]["foto"][chave] = valor

    assert "formatos.post.areas.foto" in _mensagem_de_erro(tmp_path, dados)


@pytest.mark.parametrize(
    ("chave", "valor"),
    [
        ("fonte", "cursiva"),
        ("cor", "roxo"),
        ("fundo", "roxo"),
        ("alinhamento", "meio"),
        ("tamanho_min", 99),
        ("tamanho_max", "44"),
    ],
)
def test_opcao_de_area_invalida(
    tmp_path: Path, dados: dict, chave: str, valor: object
) -> None:
    dados["formatos"]["post"]["areas"]["preco_cnpj"][chave] = valor

    mensagem = _mensagem_de_erro(tmp_path, dados)

    assert "formatos.post.areas.preco_cnpj" in mensagem


@pytest.mark.parametrize("chave", ["id", "nome", "fontes", "cores", "formatos"])
def test_chave_obrigatoria(tmp_path: Path, dados: dict, chave: str) -> None:
    del dados[chave]

    assert f"'{chave}'" in _mensagem_de_erro(tmp_path, dados)


def test_formato_desconhecido(tmp_path: Path, dados: dict) -> None:
    dados["formatos"]["storie"] = dados["formatos"]["post"]

    assert "formatos.storie" in _mensagem_de_erro(tmp_path, dados)


@pytest.mark.parametrize("conteudo", [b"{ quebrado", b"[]", b"\xff\xfe"])
def test_arquivo_ilegivel(tmp_path: Path, conteudo: bytes) -> None:
    caminho = tmp_path / "ruim.json"
    caminho.write_bytes(conteudo)

    with pytest.raises(ErroModelo, match="ruim.json"):
        carregar_modelo(caminho)


def test_listar_ignora_invalidos_e_registra(
    tmp_path: Path, dados: dict, caplog: pytest.LogCaptureFixture
) -> None:
    _salvar(tmp_path, dados, "bom.json")
    (tmp_path / "ruim.json").write_text("{", encoding="utf-8")

    with caplog.at_level(logging.WARNING):
        modelos = listar_modelos(tmp_path)

    assert [modelo.id for modelo in modelos] == ["classico"]
    assert "ruim.json" in caplog.text


def test_listar_padrao_funciona_de_qualquer_pasta(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    ids = {modelo.id for modelo in listar_modelos()}

    assert ids == {"oferta_amarela", "black_friday", "oferta_verde"}

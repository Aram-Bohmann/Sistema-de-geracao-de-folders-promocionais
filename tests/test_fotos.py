# tests/test_fotos.py
"""Testes da associação de fotos, sem acesso à rede."""

import zipfile
from collections.abc import Iterator
from io import BytesIO
from unittest.mock import MagicMock, patch
from urllib.error import URLError

import pytest
from PIL import Image

from src.dados.produto import Produto
from src.leitura.fotos import associar_fotos, baixar_foto, fotos_do_zip
from src.leitura.planilha import LinhaPlanilha


def _png() -> bytes:
    saida = BytesIO()
    Image.new("RGB", (20, 20), "red").save(saida, "PNG")
    return saida.getvalue()


PNG = _png()


def _zip(arquivos: dict[str, bytes]) -> bytes:
    saida = BytesIO()
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as arquivo:
        for nome, dados in arquivos.items():
            arquivo.writestr(nome, dados)
    return saida.getvalue()


def _linha(referencia: str, nome: str = "Ração") -> LinhaPlanilha:
    return LinhaPlanilha(2, Produto(nome), referencia, [])


@pytest.fixture
def rede() -> Iterator[MagicMock]:
    with patch("urllib.request.urlopen") as urlopen:
        yield urlopen


def _responder(rede: MagicMock, dados: bytes, tipo: str = "image/png") -> None:
    resposta = rede.return_value.__enter__.return_value
    resposta.headers = {"Content-Type": tipo}
    resposta.read.side_effect = lambda limite: dados[:limite]


@pytest.mark.parametrize(
    "referencia", ["Racao_Premium.PNG", "racao_premium", "outra/RACAO_PREMIUM.jpg"]
)
def test_foto_do_zip(referencia: str) -> None:
    fotos = fotos_do_zip(_zip({"fotos/racao_premium.png": PNG}))
    linha = _linha(referencia)

    associar_fotos([linha], fotos)

    assert linha.produto.foto == PNG
    assert linha.avisos == []


def test_zip_ignora_o_que_nao_e_foto() -> None:
    fotos = fotos_do_zip(_zip({
        "__MACOSX/fotos/a.png": PNG,
        "fotos/._b.png": PNG,
        "leia-me.txt": b"oi",
        "quebrada.png": b"nao e imagem",
        "Ração 1.5kg.png": PNG,
    }))

    assert list(fotos) == ["racao 1.5kg"]


def test_zip_com_acentos_do_windows() -> None:
    conteudo = _zip({"XXXXX.png": PNG}).replace(b"XXXXX", "Ração".encode("cp850"))

    assert list(fotos_do_zip(conteudo)) == ["racao"]


@pytest.mark.lento
def test_zip_de_1_gb_e_recusado() -> None:
    saida = BytesIO()
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as arq:
        with arq.open("gigante.png", "w") as destino:
            for _ in range(1024):
                destino.write(bytes(1024 * 1024))

    with pytest.raises(ValueError, match="200 MB"):
        fotos_do_zip(saida.getvalue())


def test_zip_invalido() -> None:
    with pytest.raises(ValueError, match="zip"):
        fotos_do_zip(b"nao e zip")


def test_baixa_imagem(rede: MagicMock) -> None:
    _responder(rede, PNG)

    assert baixar_foto("https://site.com/ração 1.png", timeout=5) == PNG

    pedido = rede.call_args.args[0]
    assert pedido.full_url == "https://site.com/ra%C3%A7%C3%A3o%201.png"
    assert pedido.get_header("User-agent")
    assert rede.call_args.kwargs["timeout"] == 5


@pytest.mark.parametrize(
    ("dados", "tipo"),
    [
        (b"<html></html>", "text/html"),
        (b"<html></html>", "image/png"),
        (PNG + bytes(1024 * 1024), "image/png"),
    ],
    ids=["html", "imagem_falsa", "grande_demais"],
)
def test_download_recusado(rede: MagicMock, dados: bytes, tipo: str) -> None:
    _responder(rede, dados, tipo)

    with pytest.raises(ValueError):
        baixar_foto("http://site.com/a.png", limite_mb=1)


def test_nao_aceita_arquivo_local(rede: MagicMock) -> None:
    with pytest.raises(ValueError):
        baixar_foto("file:///etc/passwd")

    rede.assert_not_called()


@pytest.mark.parametrize("falha", [URLError("sem rede"), TimeoutError()])
def test_falha_de_rede_vira_aviso(rede: MagicMock, falha: Exception) -> None:
    rede.side_effect = falha
    linhas = [_linha("http://site.com/a.png"), _linha("http://site.com/a.png")]

    associar_fotos(linhas)
    associar_fotos(linhas)

    assert all(linha.produto.foto is None for linha in linhas)
    assert [len(linha.avisos) for linha in linhas] == [1, 1]
    assert rede.call_count == 2  # uma vez por chamada, não por linha


def test_biblioteca_usa_o_nome_do_produto() -> None:
    buscar = MagicMock(return_value=PNG)
    linha = _linha("")

    associar_fotos([linha], buscar_na_biblioteca=buscar)

    buscar.assert_called_once_with("Ração")
    assert linha.produto.foto == PNG


@pytest.mark.parametrize(
    "buscar",
    [lambda nome: None, lambda nome: b"ruim", MagicMock(side_effect=OSError)],
)
def test_falha_na_biblioteca_vira_aviso(buscar) -> None:
    linha = _linha("")

    associar_fotos([linha], buscar_na_biblioteca=buscar)

    assert linha.avisos[0].mensagem == (
        "foto não encontrada, será usada a imagem padrão"
    )


def test_sem_referencia_e_sem_biblioteca_nao_avisa() -> None:
    linha = _linha("")

    associar_fotos([linha])

    assert linha.avisos == []

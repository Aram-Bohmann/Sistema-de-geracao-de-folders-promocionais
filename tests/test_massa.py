# tests/test_massa.py
"""Testes da geração em massa e da página correspondente."""

import zipfile
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pytest
from PIL import Image
from streamlit.testing.v1 import AppTest

from src.exportacao import massa
from src.renderizacao.config_modelo import carregar_modelo

MODELO = carregar_modelo(
    Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "classico.json"
)
PLANILHA = (
    "nome;preco;foto\nRação;10,00;a.png\nColeira;abc;\nRação;12,00;a.png\n"
).encode("cp1252")


def _zip_fotos() -> bytes:
    foto, saida = BytesIO(), BytesIO()
    Image.new("RGB", (40, 40), "blue").save(foto, "PNG")
    with zipfile.ZipFile(saida, "w") as arquivo:
        arquivo.writestr("a.png", foto.getvalue())
    return saida.getvalue()


def _leitura() -> massa.ResultadoLeitura:
    return massa.preparar_leitura(PLANILHA, "a.csv", _zip_fotos())


def test_status_por_linha() -> None:
    status = [massa.resumo_da_linha(l)[0] for l in _leitura().linhas]

    assert status == ["OK", "Erro", "OK"]


def test_zip_invalido_vira_erro_geral() -> None:
    resultado = massa.preparar_leitura(PLANILHA, "a.csv", b"ruim")

    assert "zip" in resultado.erros_gerais[0]
    assert len(resultado.linhas) == 3


def test_gera_so_as_linhas_validas_com_progresso() -> None:
    passos = []

    geracao = massa.gerar_folders(
        _leitura().linhas, MODELO, None, False, {},
        lambda feitos, total: passos.append((feitos, total)),
    )

    assert passos == [(1, 2), (2, 2)]
    assert geracao.falhas == []
    assert [nome for nome, _ in geracao.miniaturas] == [
        "racao_classico_post.png", "racao_classico_post-2.png",
    ]
    with zipfile.ZipFile(BytesIO(geracao.zip_folders)) as pacote:
        assert len(pacote.namelist()) == 2


@pytest.mark.parametrize(("sucesso", "chamadas"), [(True, 1), (False, 4)])
def test_recorte_e_guardado_so_quando_funciona(
    sucesso: bool, chamadas: int
) -> None:
    transparente = BytesIO()
    Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(transparente, "PNG")
    saida = (lambda f: transparente.getvalue()) if sucesso else (lambda f: f)
    linhas, cache = _leitura().linhas, {}

    with patch.object(massa, "remover_fundo", side_effect=saida) as recorte:
        for _ in range(2):
            geracao = massa.gerar_folders(linhas, MODELO, None, True, cache)

    assert recorte.call_count == chamadas
    assert len(geracao.falhas) == (0 if sucesso else 2)
    assert linhas[0].produto.foto != transparente.getvalue()  # original intacta


def _pagina() -> None:
    from src.interface.comum import mostrar_barra_lateral
    from src.interface.pagina_lote import mostrar_pagina_lote

    mostrar_barra_lateral()
    mostrar_pagina_lote()


def test_pagina_nao_gera_de_novo_a_cada_interacao() -> None:
    # O AppTest não envia arquivos: a leitura entra direto no estado.
    app = AppTest.from_function(_pagina, default_timeout=30)
    app.session_state["lote_leitura"] = (None, _leitura())
    app.run()

    with patch.object(
        massa, "renderizar_folder", wraps=massa.renderizar_folder
    ) as folder:
        app.button(key="lote_gerar").click().run()
        app.text_input(key="lote_titulo").input("Natal").run()
        app.run()

    assert not app.exception
    assert folder.call_count == 2
    assert len(app.get("download_button")) == 3  # modelo, .zip e PDF
    assert len(app.dataframe) == 1

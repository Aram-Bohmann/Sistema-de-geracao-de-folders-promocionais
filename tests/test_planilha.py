# tests/test_planilha.py
"""Testes da leitura de planilhas."""

import csv
from decimal import Decimal
from io import BytesIO, StringIO
from pathlib import Path

import pytest
from openpyxl import Workbook

from src.leitura.planilha import (
    gerar_planilha_modelo,
    ler_planilha,
    normalizar_cabecalho,
)


def _xlsx(*linhas: list) -> bytes:
    livro = Workbook()
    for numero, linha in enumerate(linhas, start=1):
        for coluna, valor in enumerate(linha, start=1):
            livro.active.cell(numero, coluna, valor)
    saida = BytesIO()
    livro.save(saida)
    return saida.getvalue()


def _csv(*linhas: list, separador: str = ";", codificacao: str = "latin-1") -> bytes:
    saida = StringIO()
    csv.writer(saida, delimiter=separador).writerows(linhas)
    return saida.getvalue().encode(codificacao)


@pytest.mark.parametrize(
    ("titulo", "esperado"),
    [
        ("Preço na Promoção", "preco_na_promocao"),
        ("  Preço CNPJ com I.E. ", "preco_cnpj_com_ie"),
        ("Descrição_01", "descricao_01"),
    ],
)
def test_normalizar_cabecalho(titulo: str, esperado: str) -> None:
    assert normalizar_cabecalho(titulo) == esperado


def test_xlsx_com_numeros() -> None:
    resultado = ler_planilha(
        _xlsx(["Produto", "Preço na Promoção", "Foto"], ["Ração", 189.9, "a.png"]),
        "ofertas.XLSX",
    )

    linha = resultado.linhas[0]
    assert resultado.erros_gerais == []
    assert linha.numero == 2
    assert linha.produto.preco_por == Decimal("189.90")
    assert linha.referencia_foto == "a.png"


@pytest.mark.parametrize(
    ("separador", "codificacao"),
    [(";", "latin-1"), (",", "utf-8-sig"), ("\t", "utf-8")],
)
def test_csv(separador: str, codificacao: str) -> None:
    conteudo = _csv(
        ["Nome", "Preço de", "Preço por"],
        ["Ração Cães", "1.299,90", "999,90"],
        separador=separador,
        codificacao=codificacao,
    )

    produto = ler_planilha(conteudo, "ofertas.csv").linhas[0].produto

    assert produto.nome == "Ração Cães"
    assert produto.preco_de == Decimal("1299.90")
    assert produto.preco_por == Decimal("999.90")


def test_erro_em_uma_linha_nao_interrompe() -> None:
    precos = ["10", "20", "30", "abc", "50"]
    conteudo = _xlsx(["Nome", "Preço"], *[[f"P{p}", p] for p in precos])

    linhas = ler_planilha(conteudo, "a.xlsx").linhas

    assert [linha.numero for linha in linhas if linha.avisos] == [5]
    aviso = linhas[3].avisos[0]
    assert (aviso.campo, aviso.nivel) == ("preco_por", "erro")
    assert linhas[4].produto.preco_por == Decimal("50.00")


@pytest.mark.parametrize("extensao", ["xlsx", "csv"])
def test_linhas_em_branco(extensao: str) -> None:
    montar = _xlsx if extensao == "xlsx" else _csv
    conteudo = montar(["Nome"], ["A"], [""], [""], [""], ["B"])

    linhas = ler_planilha(conteudo, f"a.{extensao}").linhas

    assert [(l.numero, l.produto.nome) for l in linhas] == [(2, "A"), (6, "B")]


@pytest.mark.parametrize(
    ("conteudo", "arquivo", "trecho"),
    [
        (_xlsx(["Código", "Foto"], [1, "a.png"]), "a.xlsx", "nome ou de preço"),
        (b"qualquer", "a.xls", ".xlsx"),
        (b"qualquer", "a.pdf", "Formato"),
        (b"nao e um zip", "a.xlsx", "Não foi possível"),
        (b"", "a.csv", "vazia"),
        (_csv(["Nome"]), "a.csv", "nenhum produto"),
    ],
)
def test_erros_gerais(conteudo: bytes, arquivo: str, trecho: str) -> None:
    resultado = ler_planilha(conteudo, arquivo)

    assert resultado.linhas == []
    assert trecho in resultado.erros_gerais[0]


def test_limite_de_linhas() -> None:
    conteudo = _csv(["Nome"], ["A"], ["B"], ["C"])

    resultado = ler_planilha(conteudo, "a.csv", limite_linhas=2)

    assert len(resultado.linhas) == 2
    assert "limite de 2" in resultado.erros_gerais[0]
    assert ler_planilha(conteudo, "a.csv", limite_linhas=3).erros_gerais == []


def test_planilha_modelo_pode_ser_lida(tmp_path: Path) -> None:
    destino = tmp_path / "exemplos" / "modelo.xlsx"

    gerar_planilha_modelo(destino)
    resultado = ler_planilha(destino.read_bytes(), destino.name)

    primeira, segunda = resultado.linhas
    assert resultado.erros_gerais == []
    assert primeira.produto.preco_cnpj == Decimal("139.90")
    assert primeira.produto.descricao_03 == "Para cães adultos"
    assert primeira.referencia_foto == "racao_premium.png"
    assert segunda.produto.preco_de is None

# src/leitura/planilha.py
"""Transforma uma planilha Excel ou CSV em uma lista de Produtos."""

import csv
import re
import unicodedata
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from decimal import Decimal
from io import BytesIO, StringIO
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from src.dados.produto import Produto, converter_preco
from src.dados.validacao import Aviso

SINONIMOS = {
    'nome': ['nome', 'produto', 'nome_do_produto'],
    'preco_de': ['preco_de', 'de', 'preco_antes', 'preco_antes_da_promocao', 'preco_original'],
    'preco_por': ['preco_por', 'por', 'preco_promocional', 'preco_na_promocao', 'preco'],
    'preco_cnpj': ['preco_cnpj', 'cnpj', 'preco_cnpj_com_ie', 'preco_atacado'],
    'descricao_01': ['descricao_01', 'descricao_1', 'beneficio_1'],
    'descricao_02': ['descricao_02', 'descricao_2', 'beneficio_2'],
    'descricao_03': ['descricao_03', 'descricao_3', 'beneficio_3'],
    'foto': ['foto', 'imagem', 'arquivo_foto', 'url_foto'],
}

_PRECOS = ("preco_de", "preco_por", "preco_cnpj")
_TEXTOS = ("nome", "descricao_01", "descricao_02", "descricao_03")

Registro = tuple[int, Sequence[object]]


@dataclass
class LinhaPlanilha:
    """Uma linha da planilha já convertida."""

    numero: int                 # número da linha como o usuário vê no Excel
    produto: Produto
    referencia_foto: str        # conteúdo bruto da coluna foto
    avisos: list[Aviso]


@dataclass
class ResultadoLeitura:
    """Linhas lidas e problemas do arquivo como um todo."""

    linhas: list[LinhaPlanilha]
    erros_gerais: list[str]     # ex.: 'Coluna de nome ou de preço não encontrada'


def normalizar_cabecalho(texto: str) -> str:
    """"Preço CNPJ com I.E." -> "preco_cnpj_com_ie"."""
    decomposto = unicodedata.normalize("NFKD", texto)
    ascii_puro = decomposto.encode("ascii", "ignore").decode("ascii").lower()
    limpo = re.sub(r"[^a-z0-9_\s-]", "", ascii_puro)
    return re.sub(r"[\s_-]+", "_", limpo).strip("_")


def ler_planilha(
    conteudo: bytes, nome_arquivo: str, limite_linhas: int = 500
) -> ResultadoLeitura:
    """Lê o arquivo; um erro em uma linha não interrompe as demais."""
    extensao = Path(nome_arquivo).suffix.lower()
    if extensao == ".xls":
        return _falha(
            "Arquivos .xls antigos não são aceitos. Abra no Excel e salve "
            "como .xlsx."
        )
    leitores = {".xlsx": _registros_xlsx, ".csv": _registros_csv}
    if extensao not in leitores:
        return _falha("Formato não aceito. Envie um arquivo .xlsx ou .csv.")

    try:
        return _processar(leitores[extensao](conteudo), limite_linhas)
    except Exception:  # openpyxl e csv lançam vários tipos para arquivo ruim
        return _falha(
            "Não foi possível ler a planilha. Confira se o arquivo não está "
            "corrompido ou protegido por senha."
        )


def gerar_planilha_modelo(destino: Path) -> None:
    """Cria a planilha de exemplo para o usuário preencher."""
    colunas = [
        ("Nome do Produto", 36), ("Preço de", 14), ("Preço por", 14),
        ("Preço CNPJ com IE", 22), ("Descrição 01", 30),
        ("Descrição 02", 30), ("Descrição 03", 30), ("Foto", 28),
    ]
    exemplos = [
        ["Ração Premium 15kg", Decimal("189.90"), Decimal("149.90"),
         Decimal("139.90"), "Alta digestibilidade", "Sem corantes",
         "Para cães adultos", "racao_premium.png"],
        ["Coleira Ajustável", None, Decimal("39.90"), None,
         "Vários tamanhos", None, None, None],
    ]

    livro = Workbook()
    aba = livro.active
    aba.title = "Ofertas"
    aba.append([titulo for titulo, _ in colunas])
    for linha in exemplos:
        aba.append(linha)

    for celula, (_, largura) in zip(aba[1], colunas):
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor="C62828")
        celula.alignment = Alignment(horizontal="center", vertical="center")
        aba.column_dimensions[celula.column_letter].width = largura
    for linha in aba.iter_rows(min_row=2, min_col=2, max_col=4):
        for celula in linha:
            celula.number_format = "#,##0.00"
    aba.freeze_panes = "A2"

    destino.parent.mkdir(parents=True, exist_ok=True)
    livro.save(destino)


def _falha(mensagem: str) -> ResultadoLeitura:
    return ResultadoLeitura(linhas=[], erros_gerais=[mensagem])


def _registros_xlsx(conteudo: bytes) -> Iterator[Registro]:
    livro = load_workbook(BytesIO(conteudo), read_only=True, data_only=True)
    try:
        aba = livro.worksheets[0]
        # Alguns programas gravam um tamanho errado no arquivo.
        aba.reset_dimensions()
        yield from enumerate(aba.iter_rows(values_only=True), start=1)
    finally:
        livro.close()


def _registros_csv(conteudo: bytes) -> Iterator[Registro]:
    texto = _decodificar(conteudo)
    # Só o cabeçalho é analisado: vírgulas decimais nos dados confundem.
    cabecalho = next((l for l in texto.splitlines() if l.strip(" ;,\t")), "")
    try:
        separador = csv.Sniffer().sniff(cabecalho, delimiters=";,\t").delimiter
    except csv.Error:  # planilha de uma coluna só
        separador = ";"
    yield from enumerate(
        csv.reader(StringIO(texto, newline=""), delimiter=separador), start=1
    )


def _decodificar(conteudo: bytes) -> str:
    # cp1252 é o latin-1 do Windows, com aspas curvas e travessão.
    for codificacao in ("utf-8-sig", "cp1252"):
        try:
            return conteudo.decode(codificacao)
        except UnicodeDecodeError:
            continue
    return conteudo.decode("latin-1")


def _processar(
    registros: Iterator[Registro], limite_linhas: int
) -> ResultadoLeitura:
    preenchidos = (
        (numero, valores)
        for numero, valores in registros
        if any(_texto(valor) for valor in valores)
    )
    cabecalho = next(preenchidos, None)
    if cabecalho is None:
        return _falha("A planilha está vazia.")

    colunas = _mapear_colunas(cabecalho[1])
    if not {"nome", *_PRECOS} & colunas.keys():
        return _falha(
            "Coluna de nome ou de preço não encontrada. Use os títulos da "
            "planilha modelo na primeira linha."
        )

    resultado = ResultadoLeitura([], [])
    for numero, valores in preenchidos:
        if len(resultado.linhas) == limite_linhas:
            resultado.erros_gerais.append(
                f"A planilha passa do limite de {limite_linhas} produtos. As "
                f"linhas a partir da {numero} foram ignoradas."
            )
            break
        resultado.linhas.append(_converter_linha(numero, valores, colunas))

    if not resultado.linhas:
        resultado.erros_gerais.append("A planilha não tem nenhum produto.")
    return resultado


def _mapear_colunas(cabecalho: Sequence[object]) -> dict[str, int]:
    """Campo -> posição; o primeiro sinônimo da lista tem prioridade."""
    posicoes: dict[str, int] = {}
    for indice, titulo in enumerate(cabecalho):
        posicoes.setdefault(normalizar_cabecalho(_texto(titulo)), indice)

    colunas = {}
    for campo, sinonimos in SINONIMOS.items():
        for sinonimo in sinonimos:
            if sinonimo in posicoes:
                colunas[campo] = posicoes[sinonimo]
                break
    return colunas


def _converter_linha(
    numero: int, valores: Sequence[object], colunas: dict[str, int]
) -> LinhaPlanilha:
    celulas = {
        campo: valores[indice]
        for campo, indice in colunas.items()
        if indice < len(valores)
    }
    precos, avisos = {}, []
    for campo in _PRECOS:
        try:
            precos[campo] = converter_preco(celulas.get(campo))
        except ValueError as erro:
            avisos.append(Aviso(campo, str(erro), "erro"))

    textos = {campo: _texto(celulas.get(campo)) for campo in _TEXTOS}
    return LinhaPlanilha(
        numero=numero,
        produto=Produto(**textos, **precos),
        referencia_foto=_texto(celulas.get("foto")),
        avisos=avisos,
    )


def _texto(valor: object) -> str:
    """Célula como texto; o Excel entrega 15 como 15.0."""
    if valor is None:
        return ""
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor).strip()


if __name__ == "__main__":
    _destino = Path(__file__).resolve().parents[2] / "exemplos" / "planilha_modelo.xlsx"
    gerar_planilha_modelo(_destino)
    print(f"Planilha modelo salva em {_destino}")

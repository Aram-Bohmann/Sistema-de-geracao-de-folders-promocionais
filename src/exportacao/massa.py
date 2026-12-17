# src/exportacao/massa.py
"""Etapas da geração em massa, sem nada de tela."""

import hashlib
from collections.abc import Callable
from dataclasses import dataclass, replace
from io import BytesIO

from PIL import Image

from src.dados.produto import Produto
from src.dados.validacao import tem_erro, validar_produto
from src.exportacao.arquivos import dpi_para_largura, imagem_para_bytes, nome_arquivo
from src.exportacao.lote import gerar_zip, nomes_unicos
from src.leitura.fotos import associar_fotos, fotos_do_zip
from src.leitura.planilha import LinhaPlanilha, ResultadoLeitura, ler_planilha
from src.renderizacao.config_modelo import ModeloVisual
from src.renderizacao.disposicao import PADRAO
from src.renderizacao.folder import renderizar_folder
from src.tratamento.fundo import remover_fundo, tem_transparencia


@dataclass
class Geracao:
    """Tudo o que foi gerado em um clique."""

    produtos: list[Produto]               # já com as fotos tratadas
    zip_folders: bytes
    miniaturas: list[tuple[str, bytes]]   # (nome do arquivo, JPG pequeno)
    falhas: list[str]


def preparar_leitura(
    planilha: bytes, nome_planilha: str, zip_fotos: bytes | None = None
) -> ResultadoLeitura:
    """Lê a planilha, associa as fotos e valida cada linha."""
    resultado = ler_planilha(planilha, nome_planilha)
    fotos = None
    if zip_fotos is not None:
        try:
            fotos = fotos_do_zip(zip_fotos)
        except ValueError as erro:
            resultado.erros_gerais.append(str(erro))

    associar_fotos(resultado.linhas, fotos)
    for linha in resultado.linhas:
        linha.avisos += validar_produto(linha.produto)
    return resultado


def resumo_da_linha(linha: LinhaPlanilha) -> tuple[str, str]:
    """Status ('OK', 'Aviso' ou 'Erro') e as mensagens da linha."""
    if tem_erro(linha.avisos):
        status = "Erro"
    else:
        status = "Aviso" if linha.avisos else "OK"
    return status, "; ".join(aviso.mensagem for aviso in linha.avisos)


def gerar_folders(
    linhas: list[LinhaPlanilha],
    modelo: ModeloVisual,
    logo: bytes | None,
    remover_fundos: bool,
    fotos_tratadas: dict[str, bytes],
    ao_avancar: Callable[[int, int], None] = lambda feitos, total: None,
    tamanho: tuple[int, int] | None = None,
    disposicao: str = PADRAO,
) -> Geracao:
    """Gera os folders das linhas sem erro.

    `fotos_tratadas` é preenchido com os recortes para não repeti-los.
    """
    validas = [linha for linha in linhas if not tem_erro(linha.avisos)]
    produtos, imagens, nomes, miniaturas, falhas = [], [], [], [], []

    for feitos, linha in enumerate(validas, start=1):
        try:
            produto = linha.produto
            if remover_fundos and produto.foto:
                foto = sem_fundo(produto.foto, fotos_tratadas)
                if not tem_transparencia(foto):
                    falhas.append(
                        f"Linha {linha.numero}: não foi possível remover o "
                        "fundo; a foto original foi usada."
                    )
                produto = replace(produto, foto=foto)
            imagem = renderizar_folder(
                produto, modelo, logo=logo, tamanho=tamanho, disposicao=disposicao
            )
            png = imagem_para_bytes(imagem, "PNG", dpi=dpi_para_largura(imagem.width))
            imagens.append(png)
            medida = "post" if tamanho is None else "x".join(map(str, tamanho))
            nomes.append(nome_arquivo(produto, modelo.id, medida, "png"))
            miniaturas.append(_miniatura(imagem))
            produtos.append(produto)
        except Exception as erro:  # uma linha ruim não pode parar o lote
            falhas.append(f"Linha {linha.numero}: folder não gerado ({erro}).")
        ao_avancar(feitos, len(validas))

    nomes = nomes_unicos(nomes)
    return Geracao(
        produtos=produtos,
        zip_folders=gerar_zip(dict(zip(nomes, imagens))),
        miniaturas=list(zip(nomes, miniaturas)),
        falhas=falhas,
    )


def sem_fundo(foto: bytes, cache: dict[str, bytes]) -> bytes:
    """Remove o fundo; o resultado fica em `cache` e a falha, não."""
    chave = hashlib.sha256(foto).hexdigest()
    if chave in cache:
        return cache[chave]
    resultado = remover_fundo(foto)
    # Falhas não são guardadas, para tentar de novo no próximo clique.
    if tem_transparencia(resultado):
        cache[chave] = resultado
    return resultado


def _miniatura(imagem: Image.Image) -> bytes:
    pequena = imagem.copy()
    pequena.thumbnail((360, 360))
    saida = BytesIO()
    pequena.convert("RGB").save(saida, "JPEG", quality=85)
    return saida.getvalue()

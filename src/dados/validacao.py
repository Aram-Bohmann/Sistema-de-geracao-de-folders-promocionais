# src/dados/validacao.py
"""Detecta inconsistências na oferta antes de gerar o folder."""

from dataclasses import dataclass
from io import BytesIO
from typing import Literal

from PIL import Image

from src.dados.formatacao import formatar_brl
from src.dados.produto import Produto

_LIMITE_DESCRICAO = 60

_PRECOS = (
    ("preco_de", "preço original"),
    ("preco_por", "preço da promoção"),
    ("preco_cnpj", "preço para CNPJ"),
)


@dataclass
class Aviso:
    """Problema encontrado em uma oferta."""

    campo: str          # 'preco_por', 'foto', 'geral'...
    mensagem: str       # texto pronto para mostrar ao usuário
    nivel: Literal['aviso', 'erro']


def validar_produto(produto: Produto) -> list[Aviso]:
    """Avisos não impedem a geração; erros impedem."""
    avisos: list[Aviso] = []

    if produto.vazio:
        avisos.append(Aviso(
            "geral",
            "Preencha o nome do produto ou pelo menos um preço.",
            "erro",
        ))

    avisos += _validar_precos(produto)
    avisos += _comparar_precos(produto)
    avisos += _validar_descricoes(produto)

    if produto.foto is not None:
        avisos += _validar_foto(produto.foto)

    return avisos


def tem_erro(avisos: list[Aviso]) -> bool:
    """True se algum item impede a geração do folder."""
    return any(aviso.nivel == "erro" for aviso in avisos)


def _validar_precos(produto: Produto) -> list[Aviso]:
    """Todo preço informado precisa ser maior que zero."""
    erros = []
    for campo, rotulo in _PRECOS:
        valor = getattr(produto, campo)
        if valor is not None and valor <= 0:
            erros.append(Aviso(
                campo,
                f"O {rotulo} ({formatar_brl(valor)}) precisa ser maior que zero.",
                "erro",
            ))
    return erros


def _comparar_precos(produto: Produto) -> list[Aviso]:
    """Compara só preços válidos, para não repetir o erro de valor zerado."""
    de, por, cnpj = (
        valor if valor is not None and valor > 0 else None
        for valor in (produto.preco_de, produto.preco_por, produto.preco_cnpj)
    )
    avisos = []

    if por is not None and de is not None and por >= de:
        if por > de:
            mensagem = (
                f"O preço da promoção ({formatar_brl(por)}) está maior que "
                f"o preço original ({formatar_brl(de)})."
            )
        else:
            mensagem = (
                "O preço da promoção está igual ao preço original "
                f"({formatar_brl(de)})."
            )
        avisos.append(Aviso("preco_por", mensagem, "aviso"))

    if cnpj is not None and por is not None and cnpj > por:
        avisos.append(Aviso(
            "preco_cnpj",
            f"O preço para CNPJ ({formatar_brl(cnpj)}) está maior que "
            f"o preço da promoção ({formatar_brl(por)}).",
            "aviso",
        ))

    return avisos


def _validar_descricoes(produto: Produto) -> list[Aviso]:
    """Avisa sobre descrições longas demais para o folder."""
    avisos = []
    for numero in (1, 2, 3):
        campo = f"descricao_0{numero}"
        tamanho = len(getattr(produto, campo).strip())
        if tamanho > _LIMITE_DESCRICAO:
            avisos.append(Aviso(
                campo,
                f"A descrição {numero} tem {tamanho} caracteres e pode ficar "
                f"pequena no folder. O ideal é até {_LIMITE_DESCRICAO}.",
                "aviso",
            ))
    return avisos


def _validar_foto(foto: bytes) -> list[Aviso]:
    """Confere se o Pillow consegue abrir e ler a imagem inteira."""
    try:
        with Image.open(BytesIO(foto)) as imagem:
            imagem.verify()
        # verify() não detecta JPEG cortado; é preciso reabrir e decodificar.
        with Image.open(BytesIO(foto)) as imagem:
            imagem.load()
    except Image.DecompressionBombError:
        mensagem = "A foto é grande demais. Envie uma versão com resolução menor."
    except Exception:  # o Pillow lança vários tipos para arquivos corrompidos
        mensagem = (
            "Não foi possível abrir a foto. Envie uma imagem válida, "
            "como JPG ou PNG."
        )
    else:
        return []
    return [Aviso("foto", mensagem, "erro")]

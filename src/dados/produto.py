# src/dados/produto.py
"""Modelo de dados de uma oferta e conversão de preços."""

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

_CENTAVOS = Decimal("0.01")

# Inteiro simples ("1299") ou com milhar em grupos de 3 ("1.299").
_MILHAR = r"[0-9]{1,3}(?:\.[0-9]{3})+"
_INTEIRO = rf"(?:[0-9]+|{_MILHAR})"

_COM_VIRGULA = re.compile(rf"{_INTEIRO}?,[0-9]+")
_PONTO_DECIMAL = re.compile(r"[0-9]*\.[0-9]{1,2}")
_SEM_DECIMAL = re.compile(_INTEIRO)


@dataclass
class Produto:
    """Uma oferta, independente do modelo visual."""

    nome: str = ''
    preco_de: Decimal | None = None      # preço antes da promoção
    preco_por: Decimal | None = None     # preço na promoção
    preco_cnpj: Decimal | None = None    # preço CNPJ com I.E.
    descricao_01: str = ''
    descricao_02: str = ''
    descricao_03: str = ''
    foto: bytes | None = None            # bytes da imagem original
    id: int | None = None                # preenchido pela biblioteca (M15)

    def __post_init__(self) -> None:
        """Remove espaços extras do nome e das descrições."""
        self.nome = _limpar_texto(self.nome)
        self.descricao_01 = _limpar_texto(self.descricao_01)
        self.descricao_02 = _limpar_texto(self.descricao_02)
        self.descricao_03 = _limpar_texto(self.descricao_03)

    @property
    def descricoes(self) -> list[str]:
        """Descrições não vazias, sem espaços nas pontas, na ordem original."""
        todas = (self.descricao_01, self.descricao_02, self.descricao_03)
        return [texto.strip() for texto in todas if texto.strip()]

    @property
    def vazio(self) -> bool:
        """True se não houver nome nem nenhum preço."""
        precos = (self.preco_de, self.preco_por, self.preco_cnpj)
        return not self.nome.strip() and all(preco is None for preco in precos)


def converter_preco(valor: str | int | float | Decimal | None) -> Decimal | None:
    """Converte entradas como "189,90", "R$ 1.299,90" ou 189.9 em Decimal com 2 casas."""
    if valor is None:
        return None

    if isinstance(valor, str):
        texto = re.sub(r"R\$|\s", "", valor, flags=re.IGNORECASE)
        if not texto:
            return None
        texto = _normalizar_texto(texto)
    elif isinstance(valor, (int, float, Decimal)) and not isinstance(valor, bool):
        # Números não passam pela regra de milhar: 1.299 (float) vale 1,30.
        texto = str(valor)
    else:
        texto = None

    if texto is None:
        raise _erro_preco(valor)

    try:
        numero = Decimal(texto)
        if not numero.is_finite() or numero < 0:
            raise _erro_preco(valor)
        # copy_abs evita "-0.00".
        return numero.quantize(_CENTAVOS, rounding=ROUND_HALF_UP).copy_abs()
    except InvalidOperation:
        raise _erro_preco(valor) from None


def _normalizar_texto(texto: str) -> str | None:
    """Passa o preço digitado para o formato do Decimal; None se for inválido."""
    if _COM_VIRGULA.fullmatch(texto):
        return texto.replace(".", "").replace(",", ".")
    if _PONTO_DECIMAL.fullmatch(texto):
        return texto
    if _SEM_DECIMAL.fullmatch(texto):
        return texto.replace(".", "")
    return None


def _limpar_texto(texto: str) -> str:
    """Remove espaços nas pontas e repetidos no meio."""
    return " ".join(texto.split())


def _erro_preco(valor: object) -> ValueError:
    """Monta o erro exibido ao usuário."""
    return ValueError(
        f'Preço inválido: "{valor}". Digite um valor como 189,90 ou R$ 1.299,90.'
    )

# src/dados/formatacao.py
"""Formatação de preços no padrão brasileiro, sem depender de locale."""

from decimal import ROUND_HALF_UP, Decimal

_CENTAVOS = Decimal("0.01")


def formatar_brl(valor: Decimal) -> str:
    """Decimal("1299.9") -> "R$ 1.299,90"."""
    reais, centavos = dividir_preco(valor)
    return f"R$ {reais},{centavos}"


def dividir_preco(valor: Decimal) -> tuple[str, str]:
    """Decimal("1299.90") -> ("1.299", "90"), para desenhar centavos menores."""
    arredondado = valor.quantize(_CENTAVOS, rounding=ROUND_HALF_UP)
    # f"{...:,}" gera "1,299.90"; basta trocar os separadores.
    reais, centavos = f"{arredondado:,.2f}".split(".")
    return reais.replace(",", "."), centavos

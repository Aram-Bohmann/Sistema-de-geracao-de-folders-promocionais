# src/renderizacao/texto.py
"""Ajusta um texto para caber em uma caixa e o desenha na imagem."""

from dataclasses import dataclass
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

_RETICENCIAS = "…"
# Acentos em maiúsculas e descendentes definem a altura de qualquer linha.
_REFERENCIA = "ÁÉÇgjpqy"
_HORIZONTAL = {"esquerda": 0.0, "centro": 0.5, "direita": 1.0}
_VERTICAL = {"topo": 0.0, "centro": 0.5, "base": 1.0}


@dataclass
class TextoAjustado:
    """Texto já quebrado em linhas, com a fonte escolhida."""

    linhas: list[str]
    fonte: ImageFont.FreeTypeFont
    altura_linha: int
    altura_total: int
    truncado: bool


def ajustar_texto(texto: str, caminho_fonte: str, largura: int, altura: int,
                  tamanho_max: int, tamanho_min: int,
                  espacamento: float = 1.15,
                  max_linhas: int | None = None) -> TextoAjustado:
    """Escolhe o maior tamanho de fonte em que o texto cabe na caixa."""
    palavras = texto.split()
    if not palavras:
        fonte = _carregar_fonte(caminho_fonte, tamanho_max)
        return _montar([], fonte, espacamento)

    # Palavra que cabe inteira no tamanho mínimo nunca é partida: a fonte diminui.
    fonte_minima = _carregar_fonte(caminho_fonte, tamanho_min)
    inteiras = {p for p in palavras if fonte_minima.getlength(p) <= largura}

    # De 2 em 2, sempre terminando exatamente no mínimo.
    for tamanho in (*range(tamanho_max, tamanho_min, -2), tamanho_min):
        fonte = _carregar_fonte(caminho_fonte, tamanho)
        linhas = _quebrar_linhas(palavras, fonte, largura, inteiras)
        if linhas is None:
            continue
        ajustado = _montar(linhas, fonte, espacamento)
        if ajustado.altura_total <= altura and (
            max_linhas is None or len(linhas) <= max_linhas
        ):
            return ajustado

    fonte = fonte_minima
    cabem = _linhas_que_cabem(fonte, altura, espacamento)
    if max_linhas is not None:
        cabem = min(cabem, max_linhas)
    linhas = _quebrar_linhas(palavras, fonte, largura, inteiras) or []
    return _montar(
        _truncar(linhas, fonte, largura, cabem), fonte, espacamento, truncado=True
    )


def desenhar_texto(imagem: Image.Image, caixa: tuple[int, int, int, int],
                   ajustado: TextoAjustado, cor: str,
                   alinhamento: str = 'esquerda',
                   vertical: str = 'centro') -> None:
    """Desenha na caixa (x, y, largura, altura).

    alinhamento: 'esquerda', 'centro' ou 'direita'.
    vertical: 'topo', 'centro' ou 'base'.
    """
    if alinhamento not in _HORIZONTAL:
        raise ValueError(f"Alinhamento inválido: {alinhamento!r}.")
    if vertical not in _VERTICAL:
        raise ValueError(f"Alinhamento vertical inválido: {vertical!r}.")

    x, y, largura, altura = caixa
    topo = y + (altura - ajustado.altura_total) * _VERTICAL[vertical]
    # getbbox informa quanto o desenho começa abaixo da origem da fonte.
    recuo = ajustado.fonte.getbbox(_REFERENCIA)[1]
    desenho = ImageDraw.Draw(imagem)

    for indice, linha in enumerate(ajustado.linhas):
        sobra = largura - ajustado.fonte.getlength(linha)
        inicio = x + sobra * _HORIZONTAL[alinhamento]
        # Letras como "j" avançam além da largura medida: traz para dentro.
        esquerda, _, direita, _ = ajustado.fonte.getbbox(linha)
        inicio = max(min(inicio, x + largura - direita), x - esquerda)
        posicao = (
            round(inicio),
            round(topo - recuo + indice * ajustado.altura_linha),
        )
        desenho.text(posicao, linha, font=ajustado.fonte, fill=cor)


@lru_cache(maxsize=256)
def _carregar_fonte(caminho: str, tamanho: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(caminho, tamanho)


def _altura_glifos(fonte: ImageFont.FreeTypeFont) -> int:
    _, topo, _, base = fonte.getbbox(_REFERENCIA)
    return round(base - topo)


def _altura_linha(fonte: ImageFont.FreeTypeFont, espacamento: float) -> int:
    return max(1, round(_altura_glifos(fonte) * espacamento))


def _linhas_que_cabem(
    fonte: ImageFont.FreeTypeFont, altura: int, espacamento: float
) -> int:
    sobra = altura - _altura_glifos(fonte)
    return 0 if sobra < 0 else 1 + sobra // _altura_linha(fonte, espacamento)


def _montar(
    linhas: list[str],
    fonte: ImageFont.FreeTypeFont,
    espacamento: float,
    truncado: bool = False,
) -> TextoAjustado:
    altura_linha = _altura_linha(fonte, espacamento)
    # A última linha não leva o espaçamento abaixo dela.
    altura_total = (
        (len(linhas) - 1) * altura_linha + _altura_glifos(fonte) if linhas else 0
    )
    return TextoAjustado(linhas, fonte, altura_linha, altura_total, truncado)


def _quebrar_linhas(
    palavras: list[str],
    fonte: ImageFont.FreeTypeFont,
    largura: int,
    inteiras: set[str],
) -> list[str] | None:
    """Quebra por palavras; None se este tamanho de fonte não serve."""
    linhas: list[str] = []
    atual = ""

    for palavra in palavras:
        candidata = f"{atual} {palavra}" if atual else palavra
        if fonte.getlength(candidata) <= largura:
            atual = candidata
            continue

        if atual:
            linhas.append(atual)
        if fonte.getlength(palavra) <= largura:
            atual = palavra
            continue
        if palavra in inteiras:
            return None

        atual = ""
        for letra in palavra:
            if fonte.getlength(letra) > largura:
                return None
            if fonte.getlength(atual + letra) <= largura:
                atual += letra
            else:
                linhas.append(atual)
                atual = letra

    linhas.append(atual)
    return linhas


def _truncar(
    linhas: list[str],
    fonte: ImageFont.FreeTypeFont,
    largura: int,
    maximo: int,
) -> list[str]:
    """Mantém até `maximo` linhas e encerra a última com reticências."""
    mantidas = linhas[:maximo]
    if not mantidas or fonte.getlength(_RETICENCIAS) > largura:
        return []

    ultima = mantidas[-1]
    while ultima and fonte.getlength(ultima.rstrip() + _RETICENCIAS) > largura:
        ultima = ultima[:-1]
    mantidas[-1] = ultima.rstrip() + _RETICENCIAS
    return mantidas

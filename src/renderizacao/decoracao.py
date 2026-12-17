# src/renderizacao/decoracao.py
"""Desenha as decorações (faixas, ondas, pinceladas, textos) de um modelo."""

import math
import random

from PIL import Image, ImageDraw

from src.renderizacao.config_modelo import ModeloVisual
from src.renderizacao.texto import ajustar_texto, desenhar_texto

# Nas imagens pequenas as formas são desenhadas em dobro e reduzidas, para
# suavizar as bordas; nas grandes (A4 a 300 dpi) isso pesaria na memória.
_LIMITE_SUAVIZACAO = 1500


def desenhar_decoracao(
    imagem: Image.Image, modelo: ModeloVisual, itens: list[dict]
) -> None:
    """Desenha os itens sobre a imagem, na ordem; textos ficam por cima.

    Coordenadas: x em frações da largura. Em y, a âncora decide a unidade:
    "topo" e "base" medem a partir da borda, em larguras da imagem (assim as
    faixas do cabeçalho têm a mesma inclinação em qualquer altura); "tela"
    usa frações da altura.
    """
    if not itens:
        return
    largura, altura = imagem.size
    fator = 2 if largura <= _LIMITE_SUAVIZACAO else 1

    formas = Image.new("RGBA", (largura * fator, altura * fator), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(formas)
    for item in (i for i in itens if i["tipo"] != "texto"):
        for ajuste in _repeticoes(item):
            _desenhar_forma(desenho, modelo, item, ajuste, largura, altura, fator)
    if fator > 1:
        formas = formas.resize((largura, altura), Image.Resampling.LANCZOS)
    imagem.alpha_composite(formas)

    for item in (i for i in itens if i["tipo"] == "texto"):
        _desenhar_texto(imagem, modelo, item)


def _cor(modelo: ModeloVisual, chave: str) -> str:
    return chave if chave.startswith("#") else modelo.cor(chave)


def _repeticoes(item: dict) -> list[tuple[float, float]]:
    """Deslocamentos (dx, dy) de cada cópia; uma só quando não há "repetir"."""
    regra = item.get("repetir", {})
    return [
        (coluna * regra.get("dx", 0), linha * regra.get("dy", 0))
        for linha in range(regra.get("linhas", 1))
        for coluna in range(regra.get("colunas", 1))
    ]


def _ponto(
    x: float, y: float, ancora: str, largura: int, altura: int, fator: int
) -> tuple[float, float]:
    """Converte coordenadas do modelo em pixels."""
    if ancora == "topo":
        py = y * largura
    elif ancora == "base":
        py = altura - y * largura
    else:
        py = y * altura
    return x * largura * fator, py * fator


def _desenhar_forma(
    desenho: ImageDraw.ImageDraw, modelo: ModeloVisual, item: dict,
    ajuste: tuple[float, float], largura: int, altura: int, fator: int,
) -> None:
    ancora, dx, dy = item.get("ancora", "tela"), *ajuste
    cor = _cor(modelo, item["cor"])

    def pixels(pontos: list[list[float]]) -> list[tuple[float, float]]:
        return [
            _ponto(x + dx, y + dy, ancora, largura, altura, fator)
            for x, y in pontos
        ]

    tipo = item["tipo"]
    if tipo == "poligono":
        desenho.polygon(pixels(item["pontos"]), fill=cor)
    elif tipo == "retangulo":
        x0, y0, x1, y1 = item["caixa"]
        (ax, ay), (bx, by) = pixels([[x0, y0], [x1, y1]])
        caixa = (min(ax, bx), min(ay, by), max(ax, bx), max(ay, by))
        raio = item.get("raio", 0) * largura * fator
        contorno = item.get("contorno")
        desenho.rounded_rectangle(
            caixa, radius=raio, fill=None if contorno else cor,
            outline=cor if contorno else None,
            width=round((contorno or 0) * largura * fator),
        )
    elif tipo == "onda":
        desenho.polygon(pixels(_ponto_onda(item)), fill=cor)
    elif tipo == "irregular":
        desenho.polygon(pixels(_contorno_irregular(item, largura, altura)), fill=cor)


def _ponto_onda(item: dict) -> list[list[float]]:
    """Região entre a borda da âncora e uma linha ondulada."""
    passos = 120
    linha = [
        [
            n / passos,
            item["altura"] + item["amplitude"] * math.sin(
                2 * math.pi * item["periodos"] * n / passos + item.get("fase", 0)
            ),
        ]
        for n in range(passos + 1)
    ]
    return [[0, 0], *linha, [1, 0]]


def _contorno_irregular(item: dict, largura: int, altura: int) -> list[list[float]]:
    """Retângulo de bordas com dentes, como uma pincelada. Sempre igual para a
    mesma `semente`, então o desenho não muda a cada geração."""
    x0, y0, x1, y1 = item["caixa"]
    sorteio = random.Random(item.get("semente", 1))
    # A amplitude vem em larguras; o contorno é montado em coordenadas do
    # modelo, então o deslocamento vertical é convertido para a mesma unidade.
    ancora = item.get("ancora", "tela")
    vertical = largura / altura if ancora == "tela" else 1.0
    amplitude, dentes = item["amplitude"], item.get("dentes", 30)

    def lado(inicio, fim, normal):
        pontos = []
        for n in range(dentes):
            t = n / dentes
            fundo = amplitude * (
                sorteio.random() ** 2 * (1.6 if sorteio.random() < 0.18 else 1.0)
            )
            base = [inicio[0] + (fim[0] - inicio[0]) * t,
                    inicio[1] + (fim[1] - inicio[1]) * t]
            pontos.append([base[0] + normal[0] * fundo,
                           base[1] + normal[1] * fundo * vertical])
        return pontos

    return [
        *lado((x0, y0), (x1, y0), (0, 1)),
        *lado((x1, y0), (x1, y1), (-1, 0)),
        *lado((x1, y1), (x0, y1), (0, -1)),
        *lado((x0, y1), (x0, y0), (1, 0)),
    ]


def _desenhar_texto(imagem: Image.Image, modelo: ModeloVisual, item: dict) -> None:
    largura, altura = imagem.size
    ancora = item.get("ancora", "topo")
    x0, y0, x1, y1 = item["caixa"]
    (ax, ay), (bx, by) = (
        _ponto(x0, y0, ancora, largura, altura, 1),
        _ponto(x1, y1, ancora, largura, altura, 1),
    )
    esquerda, topo = round(min(ax, bx)), round(min(ay, by))
    caixa_l, caixa_a = round(abs(bx - ax)), round(abs(by - ay))

    ajustado = ajustar_texto(
        item["texto"], modelo.fonte(item["fonte"]), caixa_l, caixa_a,
        tamanho_max=caixa_a, tamanho_min=1,
        espacamento=item.get("espacamento", 1.0),
    )
    camada = Image.new("RGBA", (caixa_l, caixa_a), (0, 0, 0, 0))
    desenhar_texto(
        camada, (0, 0, caixa_l, caixa_a), ajustado, _cor(modelo, item["cor"]),
        item.get("alinhamento", "centro"), "centro",
    )
    if item.get("rotacao"):
        camada = camada.rotate(
            item["rotacao"], resample=Image.Resampling.BICUBIC, expand=True
        )
    centro = (esquerda + caixa_l / 2, topo + caixa_a / 2)
    _compor(
        imagem, camada,
        round(centro[0] - camada.width / 2), round(centro[1] - camada.height / 2),
    )


def _compor(imagem: Image.Image, camada: Image.Image, x: int, y: int) -> None:
    """alpha_composite que aceita camada saindo da imagem (texto girado)."""
    esquerda, topo = max(0, -x), max(0, -y)
    direita = min(camada.width, imagem.width - x)
    base = min(camada.height, imagem.height - y)
    if direita <= esquerda or base <= topo:
        return
    imagem.alpha_composite(
        camada.crop((esquerda, topo, direita, base)), (x + esquerda, y + topo)
    )

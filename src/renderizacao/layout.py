# src/renderizacao/layout.py
"""Adapta as áreas de um formato do modelo a qualquer tamanho de imagem."""

import math
from dataclasses import replace

from src.renderizacao.config_modelo import Area, FormatoModelo, ModeloVisual

TAMANHO_PADRAO = (2480, 3508)
TAMANHOS = {
    "A4 retrato · 2480 × 3508": TAMANHO_PADRAO,
    "Story / Status · 1080 × 1920": (1080, 1920),
    "Post quadrado · 1080 × 1080": (1080, 1080),
    "Post retrato 4:5 · 1080 × 1350": (1080, 1350),
}
LIMITE_MINIMO, LIMITE_MAXIMO = 300, 5000

# (x, y, largura, altura) em frações da imagem.
_RETRATO = {
    "nome": (0.055, 0.035, 0.89, 0.125),
    "foto": (0.055, 0.170, 0.89, 0.380),
    "beneficios": (0.180, 0.565, 0.64, 0.125),
    "preco_de": (0.055, 0.700, 0.89, 0.050),
    "preco_por": (0.055, 0.750, 0.89, 0.105),
    "preco_cnpj": (0.0, 0.875, 1.0, 0.050),
    "selo": (0.350, 0.940, 0.30, 0.050),
}
# Story: o Instagram e o WhatsApp cobrem cerca de 13% no topo e 18% embaixo.
_STORY = {
    "selo": (0.350, 0.130, 0.30, 0.050),
    "nome": (0.055, 0.190, 0.89, 0.090),
    "foto": (0.055, 0.290, 0.89, 0.240),
    "beneficios": (0.150, 0.540, 0.70, 0.100),
    "preco_de": (0.055, 0.650, 0.89, 0.035),
    "preco_por": (0.055, 0.695, 0.89, 0.075),
    "preco_cnpj": (0.0, 0.780, 1.0, 0.040),
}
_CENTRALIZADOS = ("nome", "preco_de", "preco_por", "preco_cnpj")
# Nos formatos altos os benefícios pedem letra maior para equilibrar com o nome.
_REFORCO_DA_LETRA = {"beneficios": 1.25}


# Formatos de folder de um produto; o "encarte" tem outra estrutura.
_FORMATOS_DE_FOLDER = ("post", "retrato", "story")
# Até esta diferença de proporção (logaritmo; 0,25 ≈ 28%) vale o formato
# pronto do modelo, com as áreas esticadas; acima disso, o layout automático.
_TOLERANCIA = 0.25


def resolver_formato(
    modelo: ModeloVisual, formato: str, largura: int, altura: int
) -> tuple[FormatoModelo, dict[str, Area]]:
    """Formato do modelo mais parecido com largura × altura e suas áreas."""
    proporcao = largura / altura
    candidatos = [n for n in _FORMATOS_DE_FOLDER if n in modelo.formatos]
    distancia = {
        n: abs(math.log(proporcao / (modelo.formatos[n].largura / modelo.formatos[n].altura)))
        for n in candidatos
    }
    melhor = min(distancia, key=distancia.get, default=None)
    if melhor is not None and distancia[melhor] < _TOLERANCIA:
        base = modelo.formatos[melhor]
        return base, _escalar(
            base.areas, largura / base.largura, altura / base.altura
        )
    base = modelo.formatos[formato]
    return base, areas_para_tamanho(base, largura, altura)


def areas_para_tamanho(
    base: FormatoModelo, largura: int, altura: int
) -> dict[str, Area]:
    """Áreas do formato `base` para uma imagem largura × altura."""
    razao = (largura / altura) / (base.largura / base.altura)
    if abs(razao - 1) < 0.06:  # mesma forma: só escala
        return _escalar(base.areas, largura / base.largura, altura / base.altura)

    proporcao = largura / altura
    if proporcao < 0.6:
        return _pela_tabela(base, largura, altura, _STORY)
    if proporcao < 0.9:
        return _pela_tabela(base, largura, altura, _RETRATO)

    # Paisagem: o desenho original, inteiro e centralizado.
    escala = min(largura / base.largura, altura / base.altura)
    return _escalar(
        base.areas, escala, escala,
        (largura - base.largura * escala) / 2,
        (altura - base.altura * escala) / 2,
    )


def _escalar(
    areas: dict[str, Area], sx: float, sy: float, dx: float = 0, dy: float = 0
) -> dict[str, Area]:
    letra = min(sx, sy)
    return {
        nome: replace(
            area,
            x=round(dx + area.x * sx),
            y=round(dy + area.y * sy),
            largura=max(1, round(area.largura * sx)),
            altura=max(1, round(area.altura * sy)),
            tamanho_max=max(1, round(area.tamanho_max * letra)),
            tamanho_min=max(1, round(area.tamanho_min * letra)),
        )
        for nome, area in areas.items()
    }


def _pela_tabela(
    base: FormatoModelo, largura: int, altura: int,
    tabela: dict[str, tuple[float, float, float, float]],
) -> dict[str, Area]:
    letra = largura / base.largura
    areas = {}
    for nome, area in base.areas.items():
        if nome not in tabela:
            continue
        x, y, w, h = tabela[nome]
        reforco = _REFORCO_DA_LETRA.get(nome, 1.0)
        areas[nome] = replace(
            area,
            x=round(x * largura), y=round(y * altura),
            largura=max(1, round(w * largura)), altura=max(1, round(h * altura)),
            tamanho_max=max(1, round(area.tamanho_max * letra * reforco)),
            tamanho_min=max(1, round(area.tamanho_min * letra * reforco)),
            alinhamento="centro" if nome in _CENTRALIZADOS else area.alinhamento,
        )
    return areas

# src/renderizacao/encarte.py
"""Encarte A4 com vários produtos por página: nome, foto e preços."""

from dataclasses import replace
from io import BytesIO

from PIL import Image

from src.dados.produto import Produto
from src.renderizacao.config_modelo import Area, FormatoModelo, ModeloVisual
from src.renderizacao.decoracao import desenhar_decoracao
from src.renderizacao.folder import (
    colar_imagem,
    criar_tela,
    desenhar_produto,
    escrever_texto,
)

_A4_MM = (210, 297)


def renderizar_encarte(produtos: list[Produto], modelo: ModeloVisual,
                       titulo: str = 'Ofertas da Semana', validade: str = '',
                       logo: bytes | None = None, colunas: int = 3, linhas: int = 4,
                       dpi: int = 150) -> list[Image.Image]:
    '''Uma imagem por página A4 (retrato).'''
    if min(colunas, linhas, dpi) < 1:
        raise ValueError("colunas, linhas e dpi precisam ser maiores que zero.")
    if not produtos:
        return []

    largura, altura = (round(mm / 25.4 * dpi) for mm in _A4_MM)
    formato = modelo.formatos.get("encarte")
    areas = _areas_da_pagina(modelo, formato, largura, altura)
    # Se o JSON tiver a área "logo", o lugar já está reservado.
    if logo and "logo" not in areas:
        areas["logo"], areas["cabecalho"] = _dividir_cabecalho(areas["cabecalho"])

    # Cabeçalho e rodapé são iguais em todas as páginas.
    base = criar_tela(
        (largura, altura),
        formato.fundo if formato else None,
        modelo.cores.get("fundo", "#FFFFFF"),
    )
    if formato is not None and formato.decoracao:
        desenhar_decoracao(base, modelo, formato.decoracao)
    if logo:
        colar_imagem(base, areas["logo"], BytesIO(logo))
    for nome, texto in (("cabecalho", titulo), ("rodape", validade)):
        if texto.strip():
            escrever_texto(base, modelo, areas[nome], texto)

    celulas = _celulas(areas["grade"], colunas, linhas)
    paginas = []
    for inicio in range(0, len(produtos), len(celulas)):
        pagina = base.copy()
        for produto, celula in zip(produtos[inicio:], celulas):
            desenhar_produto(
                pagina, modelo, _areas_da_celula(modelo, *celula), produto
            )
        paginas.append(pagina)
    return paginas


def _primeira(disponiveis: dict[str, str], *chaves: str) -> str:
    """Primeira chave que o modelo tem, para aceitar modelos com outros nomes."""
    return next((c for c in chaves if c in disponiveis), next(iter(disponiveis)))


def _areas_da_pagina(
    modelo: ModeloVisual,
    formato: FormatoModelo | None,
    largura: int,
    altura: int,
) -> dict[str, Area]:
    """Padrão proporcional à página, substituído pelo que o JSON definir."""
    margem = round(largura * 0.04)
    vao = round(largura * 0.016)
    util = largura - 2 * margem
    cabecalho = round(altura * 0.09)
    rodape = round(altura * 0.03)
    topo_grade = margem + cabecalho + vao
    topo_rodape = altura - margem - rodape
    texto = _primeira(modelo.cores, "texto", "titulo")

    areas = {
        "cabecalho": Area(
            margem, margem, util, cabecalho,
            fonte=_primeira(modelo.fontes, "titulo", "texto"),
            tamanho_max=round(cabecalho * 0.6),
            tamanho_min=round(cabecalho * 0.25),
            cor=_primeira(modelo.cores, "titulo", "texto"),
            alinhamento="centro",
        ),
        "grade": Area(
            margem, topo_grade, util, topo_rodape - vao - topo_grade,
            extras={"espacamento": vao},
        ),
        "rodape": Area(
            margem, topo_rodape, util, rodape,
            fonte=_primeira(modelo.fontes, "texto", "titulo"),
            tamanho_max=round(rodape * 0.55),
            tamanho_min=round(rodape * 0.3),
            cor=texto,
            alinhamento="centro",
        ),
    }
    if formato is None:
        return areas

    # O JSON usa a própria largura/altura de referência, qualquer que seja o dpi.
    ex, ey = largura / formato.largura, altura / formato.altura
    for nome, area in formato.areas.items():
        extras = dict(area.extras)
        if nome == "grade":
            extras["espacamento"] = round(extras.get("espacamento", vao / ex) * ex)
        areas[nome] = replace(
            area,
            x=round(area.x * ex),
            y=round(area.y * ey),
            largura=max(1, round(area.largura * ex)),
            altura=max(1, round(area.altura * ey)),
            tamanho_max=max(1, round(area.tamanho_max * ey)),
            tamanho_min=max(1, round(area.tamanho_min * ey)),
            extras=extras,
        )
    return areas


def _dividir_cabecalho(area: Area) -> tuple[Area, Area]:
    """Logo à esquerda; o título fica com o restante."""
    logo = min(area.largura // 4, round(area.altura * 1.6))
    vao = logo // 10
    return (
        Area(area.x, area.y, logo, area.altura),
        replace(area, x=area.x + logo + vao, largura=area.largura - logo - vao),
    )


def _celulas(
    grade: Area, colunas: int, linhas: int
) -> list[tuple[int, int, int, int]]:
    """Caixas (x, y, largura, altura), da esquerda para a direita."""
    vao = grade.extras.get("espacamento", 0)
    largura = (grade.largura - vao * (colunas - 1)) // colunas
    altura = (grade.altura - vao * (linhas - 1)) // linhas
    if min(largura, altura) < 1:
        raise ValueError("A grade tem colunas ou linhas demais para a página.")
    return [
        (grade.x + c * (largura + vao), grade.y + l * (altura + vao), largura, altura)
        for l in range(linhas)
        for c in range(colunas)
    ]


def _areas_da_celula(
    modelo: ModeloVisual, x: int, y: int, largura: int, altura: int
) -> dict[str, Area]:
    """Divide a célula em foto, nome e preços, em frações da altura."""
    titulo = _primeira(modelo.fontes, "titulo", "texto")
    preco = _primeira(modelo.fontes, "preco", "titulo")
    texto_faixa = _primeira(modelo.cores, "cnpj_texto", "texto", "titulo")

    def faixa(
        topo: float, parte: float, letra: float, fonte: str, cor: str, **extras: object
    ) -> Area:
        tamanho = max(1, round(altura * letra))
        return Area(
            x, y + round(altura * topo), largura, max(1, round(altura * parte)),
            fonte=fonte, cor=cor, tamanho_max=tamanho,
            tamanho_min=max(1, tamanho // 2), alinhamento="centro", extras=extras,
        )

    cnpj = {"rotulo": "CNPJ com I.E.: "}
    if "faixa_cnpj" in modelo.cores:
        cnpj["fundo"] = "faixa_cnpj"

    return {
        "foto": Area(x, y, largura, max(1, round(altura * 0.43))),
        "nome": faixa(0.44, 0.20, 0.075, titulo,
                      _primeira(modelo.cores, "titulo", "texto"), max_linhas=2),
        "preco_de": faixa(0.64, 0.10, 0.075,
                          _primeira(modelo.fontes, "texto", "titulo"),
                          _primeira(modelo.cores, "preco_de", "texto")),
        "preco_por": faixa(0.74, 0.16, 0.125, preco,
                           _primeira(modelo.cores, "preco_por", "texto")),
        "preco_cnpj": faixa(0.91, 0.09, 0.06, titulo, texto_faixa, **cnpj),
    }

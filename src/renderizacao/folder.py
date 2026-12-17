# src/renderizacao/folder.py
"""Une um Produto e um ModeloVisual em uma imagem."""

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from src.dados.formatacao import formatar_brl
from src.dados.produto import Produto
from src.renderizacao.config_modelo import Area, ErroModelo, ModeloVisual
from src.renderizacao.decoracao import desenhar_decoracao
from src.renderizacao.disposicao import PADRAO, aplicar_disposicao
from src.renderizacao.layout import resolver_formato
from src.renderizacao.texto import TextoAjustado, ajustar_texto, desenhar_texto

_RAIZ = Path(__file__).resolve().parents[2]


def renderizar_folder(produto: Produto, modelo: ModeloVisual,
                      formato: str = 'post', logo: bytes | None = None,
                      placeholder: Path = Path('assets/placeholders/produto.png'),
                      tamanho: tuple[int, int] | None = None,
                      disposicao: str = PADRAO) -> Image.Image:
    '''Retorna imagem RGBA no tamanho do formato (ou em `tamanho`, se informado).

    Não salva nada em disco.
    '''
    if formato not in modelo.formatos:
        raise ErroModelo(f"Modelo '{modelo.id}' não tem o formato '{formato}'.")
    tela = modelo.formatos[formato]
    largura, altura = tamanho or (tela.largura, tela.altura)
    areas = tela.areas
    if (largura, altura) != (tela.largura, tela.altura):
        tela, areas = resolver_formato(modelo, formato, largura, altura)
    imagem = criar_tela(
        (largura, altura), tela.fundo,
        modelo.cor("fundo") if tela.fundo is None else None,
    )
    desenhar_decoracao(
        imagem, modelo,
        modelo.decoracao if tela.decoracao is None else tela.decoracao,
    )
    areas = aplicar_disposicao(areas, disposicao, produto, bool(logo))
    desenhar_produto(imagem, modelo, areas, produto, placeholder)
    if "selo" in areas and logo:
        colar_imagem(imagem, areas["selo"], BytesIO(logo))
    return imagem


def criar_tela(
    tamanho: tuple[int, int], fundo: str | None, cor: str | None
) -> Image.Image:
    """Tela RGBA com a imagem de fundo redimensionada ou, sem ela, a cor."""
    if fundo is None:
        return Image.new("RGBA", tamanho, cor)
    with Image.open(fundo) as base:
        return base.convert("RGBA").resize(tamanho, Image.Resampling.LANCZOS)


def desenhar_produto(
    imagem: Image.Image,
    modelo: ModeloVisual,
    areas: dict[str, Area],
    produto: Produto,
    placeholder: Path = Path("assets/placeholders/produto.png"),
) -> None:
    """Desenha a oferta nas áreas informadas; área ausente é ignorada."""
    if "foto" in areas:
        origem = BytesIO(produto.foto) if produto.foto else _RAIZ / placeholder
        colar_imagem(imagem, areas["foto"], origem)
    if "nome" in areas and produto.nome.strip():
        escrever_texto(imagem, modelo, areas["nome"], produto.nome)
    if "beneficios" in areas:
        _beneficios(imagem, modelo, areas["beneficios"], produto.descricoes)
    _precos(imagem, modelo, areas, produto)
    if "preco_cnpj" in areas and produto.preco_cnpj is not None:
        _faixa_cnpj(imagem, modelo, areas["preco_cnpj"], produto)


def encaixar_imagem(imagem: Image.Image, largura: int, altura: int) -> Image.Image:
    '''Redimensiona mantendo a proporção (contain), centralizada em fundo transparente.'''
    escala = min(largura / imagem.width, altura / imagem.height)
    tamanho = (
        max(1, round(imagem.width * escala)),
        max(1, round(imagem.height * escala)),
    )
    reduzida = imagem.convert("RGBA").resize(tamanho, Image.Resampling.LANCZOS)
    tela = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    tela.paste(reduzida, ((largura - tamanho[0]) // 2, (altura - tamanho[1]) // 2))
    return tela


def _caixa(area: Area) -> tuple[int, int, int, int]:
    return area.x, area.y, area.largura, area.altura


def colar_imagem(
    imagem: Image.Image, area: Area, origem: BytesIO | Path
) -> None:
    """Encaixa a imagem na área, respeitando a transparência."""
    with Image.open(origem) as aberta:
        # Fotos de celular guardam a rotação no EXIF.
        figura = ImageOps.exif_transpose(aberta).convert("RGBA")
    imagem.alpha_composite(
        encaixar_imagem(figura, area.largura, area.altura), (area.x, area.y)
    )


def _ajustar(
    modelo: ModeloVisual, area: Area, texto: str, **opcoes: int
) -> TextoAjustado:
    parametros = {
        "largura": area.largura,
        "altura": area.altura,
        "tamanho_max": area.tamanho_max,
        "tamanho_min": area.tamanho_min,
    } | opcoes
    return ajustar_texto(texto, modelo.fonte(area.fonte or "texto"), **parametros)


def _ajustar_preco(modelo: ModeloVisual, area: Area, texto: str) -> TextoAjustado:
    """Uma linha só e nunca cortado: a fonte pode passar do tamanho mínimo."""
    ajustado = _ajustar(modelo, area, texto, tamanho_min=1, max_linhas=1)
    if ajustado.truncado:
        raise ErroModelo(
            f"Modelo '{modelo.id}': o preço '{texto}' não cabe na área."
        )
    return ajustado


def escrever_texto(
    imagem: Image.Image, modelo: ModeloVisual, area: Area, texto: str
) -> None:
    """Escreve na área; a opção max_linhas da área limita as linhas."""
    limite = area.extras.get("max_linhas")
    desenhar_texto(
        imagem, _caixa(area), _ajustar(modelo, area, texto, max_linhas=limite),
        modelo.cor(area.cor or "texto"), area.alinhamento,
    )


def _precos(
    imagem: Image.Image,
    modelo: ModeloVisual,
    areas: dict[str, Area],
    produto: Produto,
) -> None:
    principal, riscado = produto.preco_por, produto.preco_de
    if principal is None:
        principal, riscado = riscado, None
    if principal is None or "preco_por" not in areas:
        return

    area = areas["preco_por"]
    caixa, alinhamento = _caixa(area), area.alinhamento
    anterior = areas.get("preco_de")

    if riscado is not None and anterior is not None:
        _preco_riscado(imagem, modelo, anterior, formatar_brl(riscado))
    elif anterior is not None:
        # Sem preço riscado, o principal ocupa as duas áreas, centralizado.
        x, y = min(area.x, anterior.x), min(area.y, anterior.y)
        direita = max(area.x + area.largura, anterior.x + anterior.largura)
        base = max(area.y + area.altura, anterior.y + anterior.altura)
        caixa, alinhamento = (x, y, direita - x, base - y), "centro"

    unida = Area(*caixa, fonte=area.fonte, tamanho_max=area.tamanho_max)
    desenhar_texto(
        imagem, caixa, _ajustar_preco(modelo, unida, formatar_brl(principal)),
        modelo.cor(area.cor or "texto"), alinhamento,
    )


def _preco_riscado(
    imagem: Image.Image, modelo: ModeloVisual, area: Area, texto: str
) -> None:
    cor = modelo.cor(area.cor or "texto")
    camada = Image.new("RGBA", (area.largura, area.altura), (0, 0, 0, 0))
    ajustado = _ajustar_preco(modelo, area, texto)
    desenhar_texto(
        camada, (0, 0, area.largura, area.altura), ajustado, cor, area.alinhamento
    )
    # Mede o que foi desenhado para o risco cair no meio do texto.
    esquerda, topo, direita, base = camada.getbbox()
    meio = (topo + base) // 2
    ImageDraw.Draw(camada).line(
        (esquerda, meio, direita, meio),
        fill=cor,
        width=max(2, ajustado.fonte.size // 12),
    )
    imagem.alpha_composite(camada, (area.x, area.y))


def _faixa_cnpj(
    imagem: Image.Image, modelo: ModeloVisual, area: Area, produto: Produto
) -> None:
    if fundo := area.extras.get("fundo"):
        imagem.paste(
            modelo.cor(fundo),
            (area.x, area.y, area.x + area.largura, area.y + area.altura),
        )
    texto = area.extras.get("rotulo", "") + formatar_brl(produto.preco_cnpj)
    desenhar_texto(
        imagem, _caixa(area), _ajustar_preco(modelo, area, texto),
        modelo.cor(area.cor or "texto"), area.alinhamento,
    )


def _beneficios(
    imagem: Image.Image, modelo: ModeloVisual, area: Area, textos: list[str]
) -> None:
    """Empilha os benefícios com a mesma fonte, sem lacunas."""
    if not textos:
        return
    marcador = area.extras.get("marcador", "")
    espaco = max(4, round(area.tamanho_max / 3))
    altura_maxima = (area.altura - espaco * (len(textos) - 1)) // len(textos)

    def montar(tamanho: int, altura: int) -> tuple[int, list[TextoAjustado]]:
        fixo = {"tamanho_max": tamanho, "tamanho_min": tamanho}
        fonte = _ajustar(modelo, area, "x", **fixo).fonte
        recuo = round(fonte.getlength(f"{marcador} ")) if marcador else 0
        return recuo, [
            _ajustar(modelo, area, t, largura=area.largura - recuo,
                     altura=altura, **fixo)
            for t in textos
        ]

    for tamanho in (*range(area.tamanho_max, area.tamanho_min, -2), area.tamanho_min):
        recuo, itens = montar(tamanho, area.altura)
        total = sum(i.altura_total for i in itens) + espaco * (len(itens) - 1)
        if total <= area.altura and not any(i.truncado for i in itens):
            break
    else:
        # Nem no mínimo: cada item recebe uma fatia igual e é cortado.
        recuo, itens = montar(area.tamanho_min, altura_maxima)

    cor = modelo.cor(area.cor or "texto")
    y = area.y
    for item in itens:
        if not item.linhas:
            continue
        if marcador:
            simbolo = TextoAjustado(
                [marcador], item.fonte, item.altura_linha, item.altura_total, False
            )
            simbolo.altura_total = _ajustar(
                modelo, area, marcador,
                tamanho_max=item.fonte.size, tamanho_min=item.fonte.size,
            ).altura_total
            desenhar_texto(
                imagem, (area.x, y, recuo, simbolo.altura_total),
                simbolo, cor, vertical="topo",
            )
        desenhar_texto(
            imagem, (area.x + recuo, y, area.largura - recuo, item.altura_total),
            item, cor, area.alinhamento, "topo",
        )
        y += item.altura_total + espaco

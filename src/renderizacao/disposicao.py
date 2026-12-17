# src/renderizacao/disposicao.py
"""Disposições: formas de distribuir foto, nome, benefícios e preços no folder.

Uma disposição é independente do modelo visual. Ela redistribui os elementos
da oferta dentro da "zona de conteúdo" do modelo (a região entre o cabeçalho e
a faixa do preço CNPJ), sem mexer na decoração, na faixa CNPJ e na logo.
O espaço de quem não tem conteúdo (sem benefícios, sem preço "de") passa para
os demais.
"""

from dataclasses import dataclass, replace

from src.dados.produto import Produto
from src.renderizacao.config_modelo import Area

PADRAO = "padrao"

# id -> nome mostrado ao usuário
DISPOSICOES = {
    PADRAO: "Padrão do modelo",
    "vertical": "Vertical",
    "foto_grande": "Foto grande",
    "foto_direita": "Foto à direita",
    "foto_esquerda": "Foto à esquerda",
    "preco_destaque": "Preço em destaque",
    "essencial": "Essencial",
}

# Nó = nome do elemento ou (direção, [(peso, nó), ...]).
# "v" empilha de cima para baixo; "h" coloca lado a lado.
_Arvore = str | tuple

_TEXTOS = ("nome", "beneficios", "preco_de", "preco_por")
_ELEMENTOS = ("nome", "foto", "beneficios", "preco_de", "preco_por")


def _coluna_de_texto(*pesos: float) -> _Arvore:
    return ("v", list(zip(pesos, _TEXTOS)))


# disposição -> {"alta": (árvore, alinhamento), "larga": (árvore, alinhamento)}
# "alta": zona mais alta que larga (A4, story); "larga": zona mais larga (post).
_ARVORES: dict[str, dict[str, tuple[_Arvore, str]]] = {
    "vertical": {
        "alta": (("v", [(.10, "nome"), (.46, "foto"), (.16, "beneficios"),
                        (.06, "preco_de"), (.18, "preco_por")]), "centro"),
        "larga": (("v", [(.17, "nome"), (.83, ("h", [
            (.50, "foto"),
            (.50, ("v", [(.38, "beneficios"), (.12, "preco_de"), (.50, "preco_por")])),
        ]))]), "esquerda"),
    },
    "foto_grande": {
        "alta": (("v", [(.08, "nome"), (.63, "foto"), (.10, "beneficios"),
                        (.05, "preco_de"), (.14, "preco_por")]), "centro"),
        "larga": (("h", [(.62, "foto"), (.38, _coluna_de_texto(.30, .26, .08, .36))]), "esquerda"),
    },
    "foto_direita": {
        "alta": (("h", [(.46, _coluna_de_texto(.26, .30, .07, .30)), (.54, "foto")]), "esquerda"),
        "larga": (("h", [(.46, _coluna_de_texto(.28, .26, .08, .34)), (.54, "foto")]), "esquerda"),
    },
    "foto_esquerda": {
        "alta": (("h", [(.54, "foto"), (.46, _coluna_de_texto(.26, .30, .07, .30))]), "esquerda"),
        "larga": (("h", [(.54, "foto"), (.46, _coluna_de_texto(.28, .26, .08, .34))]), "esquerda"),
    },
    "preco_destaque": {
        "alta": (("v", [(.09, "nome"), (.36, "foto"), (.06, "preco_de"),
                        (.27, "preco_por"), (.12, "beneficios")]), "centro"),
        "larga": (("v", [(.18, "nome"), (.82, ("h", [
            (.40, "foto"),
            (.60, ("v", [(.14, "preco_de"), (.52, "preco_por"), (.34, "beneficios")])),
        ]))]), "esquerda"),
    },
    "essencial": {
        "alta": (("v", [(.11, "nome"), (.60, "foto"), (.06, "preco_de"),
                        (.23, "preco_por")]), "centro"),
        "larga": (("h", [(.55, "foto"),
                         (.45, ("v", [(.36, "nome"), (.10, "preco_de"), (.54, "preco_por")]))]),
                  "esquerda"),
    },
}

# Tamanho máximo da letra, em frações da largura da zona; o texto ainda é
# reduzido até caber na caixa que a disposição lhe deu.
_LETRA_MAXIMA = {"nome": 0.085, "beneficios": 0.048, "preco_de": 0.05, "preco_por": 0.30}
_MINIMO_DA_LETRA = {"nome": 0.35, "beneficios": 0.5, "preco_de": 0.4, "preco_por": 0.3}


@dataclass(frozen=True)
class _Zona:
    x: int
    y: int
    largura: int
    altura: int


def aplicar_disposicao(
    areas: dict[str, Area], disposicao: str, produto: Produto, tem_logo: bool
) -> dict[str, Area]:
    """Devolve as áreas redistribuídas; `padrao` devolve as do modelo."""
    if disposicao == PADRAO:
        return areas
    if disposicao not in _ARVORES:
        raise ValueError(f"Disposição desconhecida: {disposicao!r}.")
    zona = _zona(areas, produto, tem_logo)
    if zona is None:  # modelo sem nome, foto ou preço: nada a redistribuir
        return areas

    arvore, alinhamento = _ARVORES[disposicao][
        "alta" if zona.altura >= 0.95 * zona.largura else "larga"
    ]
    presentes = _presentes(areas, produto)
    caixas: dict[str, tuple[float, float, float, float]] = {}
    _distribuir(
        arvore, (zona.x, zona.y, zona.largura, zona.altura),
        presentes, 0.02 * zona.largura, caixas,
    )

    novas = {
        nome: area for nome, area in areas.items() if nome not in _ELEMENTOS
    }
    for nome, (x, y, largura, altura) in caixas.items():
        area = areas[nome]
        letra = round(_LETRA_MAXIMA.get(nome, 0.05) * zona.largura)
        extras = dict(area.extras)
        if nome == "nome" and largura < 0.7 * zona.largura:
            extras["max_linhas"] = 3  # coluna estreita: o nome precisa de mais linhas
        novas[nome] = replace(
            area,
            x=round(x), y=round(y),
            largura=max(1, round(largura)), altura=max(1, round(altura)),
            tamanho_max=max(1, letra),
            tamanho_min=max(1, round(letra * _MINIMO_DA_LETRA.get(nome, 0.4))),
            alinhamento="centro" if nome == "foto" else alinhamento,
            extras=extras,
        )
        if nome == "beneficios" and alinhamento == "centro":
            # Lista centralizada: caixa mais estreita, texto alinhado à esquerda.
            recuo = 0.10 * largura
            novas[nome] = replace(
                novas[nome], x=round(x + recuo), largura=max(1, round(largura - 2 * recuo)),
                alinhamento="esquerda",
            )
    return novas


def _zona(areas: dict[str, Area], produto: Produto, tem_logo: bool) -> _Zona | None:
    """Região livre para a oferta: do nome até a faixa CNPJ ou a logo."""
    nome, foto, preco = areas.get("nome"), areas.get("foto"), areas.get("preco_por")
    if nome is None or foto is None or preco is None:
        return None

    esquerda = min(nome.x, foto.x)
    direita = max(nome.x + nome.largura, foto.x + foto.largura)
    topo = min(nome.y, foto.y)
    folga = round(0.02 * (direita - esquerda))

    limites = []
    if produto.preco_cnpj is not None and "preco_cnpj" in areas:
        limites.append(areas["preco_cnpj"].y)
    if tem_logo and "selo" in areas:
        limites.append(areas["selo"].y)
    base = (
        min(limites) if limites
        else max(a.y + a.altura for a in areas.values())  # nada embaixo: usa tudo
    ) - folga
    if base - topo < 0.2 * (direita - esquerda):
        return None
    return _Zona(esquerda, topo, direita - esquerda, base - topo)


def _presentes(areas: dict[str, Area], produto: Produto) -> set[str]:
    """Elementos que existem no modelo e têm conteúdo para desenhar."""
    tem_de = produto.preco_de is not None and produto.preco_por is not None
    tem_preco = produto.preco_de is not None or produto.preco_por is not None
    com_conteudo = {
        "nome": bool(produto.nome.strip()),
        "foto": True,
        "beneficios": bool(produto.descricoes),
        "preco_de": tem_de,
        "preco_por": tem_preco,
    }
    return {n for n, ok in com_conteudo.items() if ok and n in areas}


def _usa(no: _Arvore, presentes: set[str]) -> bool:
    if isinstance(no, str):
        return no in presentes
    return any(_usa(filho, presentes) for _, filho in no[1])


def _distribuir(
    no: _Arvore,
    caixa: tuple[float, float, float, float],
    presentes: set[str],
    vao: float,
    saida: dict[str, tuple[float, float, float, float]],
) -> None:
    """Reparte a caixa entre os filhos, na proporção dos pesos."""
    if isinstance(no, str):
        if no in presentes:
            saida[no] = caixa
        return
    direcao, filhos = no
    filhos = [(peso, filho) for peso, filho in filhos if _usa(filho, presentes)]
    if not filhos:
        return
    x, y, largura, altura = caixa
    espaco = (altura if direcao == "v" else largura) - vao * (len(filhos) - 1)
    soma = sum(peso for peso, _ in filhos)
    cursor = y if direcao == "v" else x
    for peso, filho in filhos:
        tamanho = espaco * peso / soma
        sub = (x, cursor, largura, tamanho) if direcao == "v" else (cursor, y, tamanho, altura)
        _distribuir(filho, sub, presentes, vao, saida)
        cursor += tamanho + vao

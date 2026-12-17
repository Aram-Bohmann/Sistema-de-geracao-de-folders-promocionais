# src/renderizacao/config_modelo.py
"""Carrega e valida os modelos visuais descritos em JSON."""

import json
import logging
import re
from dataclasses import dataclass, field, fields
from pathlib import Path

# Caminhos escritos nos modelos são relativos à raiz do projeto.
_RAIZ = Path(__file__).resolve().parents[2]
_COR_HEX = re.compile(r"#[0-9A-Fa-f]{6}")
_FORMATOS = ("post", "retrato", "story", "encarte")
_ANCORAS = ("topo", "base", "tela")
_FORMAS = ("poligono", "retangulo", "onda", "irregular")
_ALINHAMENTOS = ("esquerda", "centro", "direita")

_logger = logging.getLogger(__name__)


@dataclass
class Area:
    """Retângulo do folder onde um elemento é desenhado."""

    x: int
    y: int
    largura: int
    altura: int
    fonte: str | None = None        # chave em ModeloVisual.fontes
    tamanho_max: int = 40
    tamanho_min: int = 18
    cor: str | None = None          # chave em ModeloVisual.cores
    alinhamento: str = 'esquerda'   # 'esquerda' | 'centro' | 'direita'
    extras: dict = field(default_factory=dict)  # marcador, rotulo, fundo...


@dataclass
class FormatoModelo:
    """Tela e áreas de um formato (post, story ou encarte)."""

    largura: int
    altura: int
    fundo: str | None               # caminho da imagem base ou None (cor sólida)
    areas: dict[str, Area]
    decoracao: list[dict] | None = None  # None: vale a do modelo


@dataclass
class ModeloVisual:
    """Estilo visual completo."""

    id: str
    nome: str
    fontes: dict[str, str]
    cores: dict[str, str]
    formatos: dict[str, FormatoModelo]   # 'post', 'retrato', 'story', 'encarte'
    decoracao: list[dict] = field(default_factory=list)  # formas e textos de fundo

    def cor(self, chave: str) -> str:
        """Cor em #RRGGBB."""
        try:
            return self.cores[chave]
        except KeyError:
            raise ErroModelo(
                f"Modelo '{self.id}': chave 'cores.{chave}' não existe."
            ) from None

    def fonte(self, chave: str) -> str:
        """Caminho absoluto do arquivo da fonte."""
        try:
            return self.fontes[chave]
        except KeyError:
            raise ErroModelo(
                f"Modelo '{self.id}': chave 'fontes.{chave}' não existe."
            ) from None


class ErroModelo(Exception):
    """Modelo visual ilegível ou mal configurado."""


def carregar_modelo(caminho: Path) -> ModeloVisual:
    """Lê um JSON e devolve o modelo validado; lança ErroModelo."""
    try:
        # utf-8-sig aceita o BOM que alguns editores do Windows gravam.
        dados = json.loads(caminho.read_text(encoding="utf-8-sig"))
    except OSError as erro:
        raise ErroModelo(
            f"{caminho}: não foi possível ler o arquivo ({erro.strerror})."
        ) from None
    except UnicodeDecodeError:
        raise ErroModelo(f"{caminho}: salve o arquivo em UTF-8.") from None
    except json.JSONDecodeError as erro:
        raise ErroModelo(
            f"{caminho}: JSON inválido na linha {erro.lineno}, "
            f"coluna {erro.colno} ({erro.msg})."
        ) from None

    try:
        return _montar_modelo(dados)
    except _Falha as falha:
        raise ErroModelo(
            f"{caminho}: chave '{falha.chave}': {falha.motivo}"
        ) from None


def listar_modelos(pasta: Path = Path('modelos')) -> list[ModeloVisual]:
    """Modelos válidos da pasta, em ordem de nome de arquivo."""
    modelos = []
    for caminho in sorted((_RAIZ / pasta).glob("*.json")):
        try:
            modelos.append(carregar_modelo(caminho))
        except ErroModelo as erro:
            _logger.warning("Modelo ignorado: %s", erro)
    return modelos


class _Falha(Exception):
    """Problema em uma chave; carregar_modelo acrescenta o arquivo."""

    def __init__(self, chave: str, motivo: str) -> None:
        super().__init__(chave, motivo)
        self.chave = chave
        self.motivo = motivo


def _montar_modelo(dados: object) -> ModeloVisual:
    dados = _objeto(dados, "(raiz)")

    fontes = {
        nome: _arquivo(valor, f"fontes.{nome}")
        for nome, valor in _objeto(_exigir(dados, "fontes"), "fontes").items()
    }

    cores = _objeto(_exigir(dados, "cores"), "cores")
    for nome, valor in cores.items():
        if not isinstance(valor, str) or not _COR_HEX.fullmatch(valor):
            raise _Falha(f"cores.{nome}", f"cor inválida {valor!r}; use #RRGGBB.")

    formatos = {}
    for nome, valor in _objeto(_exigir(dados, "formatos"), "formatos").items():
        chave = f"formatos.{nome}"
        if nome not in _FORMATOS:
            raise _Falha(chave, f"formato desconhecido; use {', '.join(_FORMATOS)}.")
        formatos[nome] = _montar_formato(valor, chave, fontes, cores)

    return ModeloVisual(
        id=_texto(_exigir(dados, "id"), "id"),
        nome=_texto(_exigir(dados, "nome"), "nome"),
        fontes=fontes,
        cores=cores,
        formatos=formatos,
        decoracao=_decoracao(dados.get("decoracao", []), "decoracao", fontes, cores),
    )


def _montar_formato(
    dados: object, chave: str, fontes: dict[str, str], cores: dict[str, str]
) -> FormatoModelo:
    dados = _objeto(dados, chave)
    largura = _inteiro(_exigir(dados, "largura", chave), f"{chave}.largura", 1)
    altura = _inteiro(_exigir(dados, "altura", chave), f"{chave}.altura", 1)

    fundo = dados.get("fundo")
    if fundo is not None:
        fundo = _arquivo(fundo, f"{chave}.fundo")
    elif "fundo" not in cores:
        raise _Falha("cores.fundo", f"obrigatória quando {chave}.fundo é null.")

    chave_areas = f"{chave}.areas"
    areas = _objeto(_exigir(dados, "areas", chave), chave_areas)
    decoracao = dados.get("decoracao")
    return FormatoModelo(
        largura=largura,
        altura=altura,
        fundo=fundo,
        decoracao=(
            None if decoracao is None
            else _decoracao(decoracao, f"{chave}.decoracao", fontes, cores)
        ),
        areas={
            nome: _montar_area(
                valor, f"{chave_areas}.{nome}", largura, altura, fontes, cores
            )
            for nome, valor in areas.items()
        },
    )


def _montar_area(
    dados: object,
    chave: str,
    largura_tela: int,
    altura_tela: int,
    fontes: dict[str, str],
    cores: dict[str, str],
) -> Area:
    dados = _objeto(dados, chave)
    conhecidas = {campo.name for campo in fields(Area)} - {"extras"}
    valores = {nome: v for nome, v in dados.items() if nome in conhecidas}
    extras = {nome: v for nome, v in dados.items() if nome not in conhecidas}

    for nome, minimo in (("x", 0), ("y", 0), ("largura", 1), ("altura", 1)):
        _inteiro(_exigir(dados, nome, chave), f"{chave}.{nome}", minimo)

    area = Area(**valores, extras=extras)

    _inteiro(area.tamanho_max, f"{chave}.tamanho_max", 1)
    _inteiro(area.tamanho_min, f"{chave}.tamanho_min", 1)
    if area.tamanho_min > area.tamanho_max:
        raise _Falha(f"{chave}.tamanho_min", "é maior que tamanho_max.")

    if area.alinhamento not in _ALINHAMENTOS:
        raise _Falha(
            f"{chave}.alinhamento",
            f"valor {area.alinhamento!r}; use {', '.join(_ALINHAMENTOS)}.",
        )

    _referencia(area.fonte, f"{chave}.fonte", fontes, "fontes")
    _referencia(area.cor, f"{chave}.cor", cores, "cores")
    _referencia(extras.get("fundo"), f"{chave}.fundo", cores, "cores")

    for posicao, tamanho, limite, dimensao in (
        ("x", "largura", largura_tela, "largura"),
        ("y", "altura", altura_tela, "altura"),
    ):
        fim = getattr(area, posicao) + getattr(area, tamanho)
        if fim > limite:
            raise _Falha(
                chave,
                f"{posicao} + {tamanho} = {fim} ultrapassa a "
                f"{dimensao} da tela ({limite}).",
            )

    return area


def _decoracao(
    itens: object, chave: str, fontes: dict[str, str], cores: dict[str, str]
) -> list[dict]:
    """Confere cada forma ou texto de decoração."""
    if not isinstance(itens, list):
        raise _Falha(chave, "deve ser uma lista.")
    for posicao, item in enumerate(itens):
        onde = f"{chave}[{posicao}]"
        if not isinstance(item, dict):
            raise _Falha(onde, "deve ser um objeto JSON.")
        tipo = item.get("tipo")
        if tipo not in (*_FORMAS, "texto"):
            raise _Falha(
                f"{onde}.tipo",
                f"valor {tipo!r}; use {', '.join((*_FORMAS, 'texto'))}.",
            )
        if item.get("ancora", "tela") not in _ANCORAS:
            raise _Falha(f"{onde}.ancora", f"use {', '.join(_ANCORAS)}.")

        cor = item.get("cor")
        if not (isinstance(cor, str) and (cor in cores or _COR_HEX.fullmatch(cor))):
            raise _Falha(f"{onde}.cor", f"{cor!r} não é uma cor do modelo nem #RRGGBB.")
        if tipo == "texto":
            _texto(item.get("texto"), f"{onde}.texto")
            _referencia(item.get("fonte"), f"{onde}.fonte", fontes, "fontes")
            if item.get("fonte") is None:
                raise _Falha(f"{onde}.fonte", "chave obrigatória ausente.")

        for nome, quantidade in (
            ("pontos", None), ("caixa", 4)
        ):
            if nome in item:
                _numeros(item[nome], f"{onde}.{nome}", quantidade)
        exigido = {
            "poligono": "pontos", "retangulo": "caixa",
            "irregular": "caixa", "texto": "caixa",
        }.get(tipo)
        if exigido and exigido not in item:
            raise _Falha(f"{onde}.{exigido}", "chave obrigatória ausente.")
        if tipo == "onda":
            for nome in ("altura", "amplitude", "periodos"):
                if not isinstance(item.get(nome), (int, float)):
                    raise _Falha(f"{onde}.{nome}", "deve ser um número.")
        if tipo == "irregular" and not isinstance(item.get("amplitude"), (int, float)):
            raise _Falha(f"{onde}.amplitude", "deve ser um número.")
    return itens


def _numeros(valor: object, chave: str, quantidade: int | None) -> None:
    """Lista de números (caixa) ou de pares [x, y] (pontos)."""
    if quantidade is not None:
        valido = (
            isinstance(valor, list) and len(valor) == quantidade
            and all(isinstance(n, (int, float)) for n in valor)
        )
        motivo = f"deve ter {quantidade} números."
    else:
        valido = (
            isinstance(valor, list) and len(valor) >= 3
            and all(
                isinstance(p, list) and len(p) == 2
                and all(isinstance(n, (int, float)) for n in p)
                for p in valor
            )
        )
        motivo = "deve ser uma lista de pelo menos 3 pares [x, y]."
    if not valido:
        raise _Falha(chave, motivo)


def _exigir(dados: dict, nome: str, prefixo: str = "") -> object:
    if nome not in dados:
        chave = f"{prefixo}.{nome}" if prefixo else nome
        raise _Falha(chave, "chave obrigatória ausente.")
    return dados[nome]


def _objeto(valor: object, chave: str) -> dict:
    if not isinstance(valor, dict) or not valor:
        raise _Falha(chave, "deve ser um objeto JSON não vazio.")
    return valor


def _texto(valor: object, chave: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise _Falha(chave, "deve ser um texto não vazio.")
    return valor


def _inteiro(valor: object, chave: str, minimo: int) -> int:
    # bool é subclasse de int e precisa ser recusado à parte.
    if not isinstance(valor, int) or isinstance(valor, bool) or valor < minimo:
        raise _Falha(chave, f"deve ser um número inteiro a partir de {minimo}.")
    return valor


def _arquivo(valor: object, chave: str) -> str:
    """Confere se o arquivo existe e devolve o caminho absoluto."""
    declarado = _texto(valor, chave)
    caminho = _RAIZ / declarado
    if not caminho.is_file():
        raise _Falha(chave, f"arquivo não encontrado: {declarado}")
    return str(caminho)


def _referencia(valor: object, chave: str, existentes: dict, secao: str) -> None:
    """Uma área só pode citar fontes e cores declaradas no modelo."""
    if valor is not None and (not isinstance(valor, str) or valor not in existentes):
        raise _Falha(chave, f"'{valor}' não está definido em '{secao}'.")

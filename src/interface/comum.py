# src/interface/comum.py
"""Partes da tela usadas por todas as páginas."""

from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image

from src.renderizacao.config_modelo import ModeloVisual, listar_modelos
from src.renderizacao.disposicao import DISPOSICOES
from src.renderizacao.layout import (
    LIMITE_MAXIMO,
    LIMITE_MINIMO,
    TAMANHOS,
)

_PASTA_MODELOS = Path(__file__).resolve().parents[2] / "modelos"


def mostrar_barra_lateral() -> None:
    """Logo e modelo; a escolha fica em st.session_state["modelo"]."""
    versao = tuple(
        (arquivo.name, arquivo.stat().st_mtime_ns)
        for arquivo in sorted(_PASTA_MODELOS.glob("*.json"))
    )
    modelos = {modelo.id: modelo for modelo in _carregar_modelos(versao)}

    with st.sidebar:
        st.file_uploader(
            "Logo da empresa",
            type=["png", "jpg", "jpeg", "webp"],
            key="arquivo_logo",
            on_change=_guardar_logo,
        )
        if st.session_state.get("erro_logo"):
            st.error("Não foi possível abrir a logo. Envie outra imagem.")
        elif st.session_state.get("logo"):
            st.image(st.session_state["logo"], width=140)

        st.session_state["tamanho"] = _escolher_tamanho()
        rotulo = st.selectbox(
            "Disposição dos elementos",
            list(DISPOSICOES.values()),
            key="disposicao_id",
            help="Muda a posição da foto, do nome, dos benefícios e dos preços.",
        )
        st.session_state["disposicao"] = next(
            chave for chave, nome in DISPOSICOES.items() if nome == rotulo
        )

        if not modelos:
            st.session_state["modelo"] = None
            return
        escolhido = st.selectbox(
            "Modelo",
            list(modelos),
            format_func=lambda chave: modelos[chave].nome,
            key="modelo_id",
        )
    st.session_state["modelo"] = modelos[escolhido]


def _escolher_tamanho() -> tuple[int, int]:
    """Tamanho da imagem em pixels; a primeira opção é o padrão."""
    opcoes = [*TAMANHOS, "Personalizado"]
    escolha = st.selectbox("Tamanho da imagem", opcoes, key="tamanho_id")
    if escolha in TAMANHOS:
        return TAMANHOS[escolha]
    esquerda, direita = st.columns(2)
    parametros = {
        "min_value": LIMITE_MINIMO, "max_value": LIMITE_MAXIMO, "step": 10,
    }
    largura = esquerda.number_input(
        "Largura (px)", value=1080, key="largura_px", **parametros
    )
    altura = direita.number_input(
        "Altura (px)", value=1920, key="altura_px", **parametros
    )
    return int(largura), int(altura)


def escapar(texto: str) -> str:
    """O Streamlit lê texto entre dois "$" como fórmula; "R$" precisa de escape."""
    return texto.replace("$", r"\$")


@st.cache_data
def _carregar_modelos(versao: tuple) -> list[ModeloVisual]:
    # `versao` muda quando um JSON é criado ou editado e renova o cache.
    return listar_modelos(_PASTA_MODELOS)


def _guardar_logo() -> None:
    """Só roda quando o usuário envia ou remove o arquivo."""
    arquivo = st.session_state["arquivo_logo"]
    dados = arquivo.getvalue() if arquivo else None
    st.session_state["erro_logo"] = False
    if dados:
        try:
            with Image.open(BytesIO(dados)) as imagem:
                imagem.load()
        except Exception:  # o Pillow lança vários tipos para arquivos ruins
            dados = None
            st.session_state["erro_logo"] = True
    st.session_state["logo"] = dados

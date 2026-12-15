# src/interface/pagina_individual.py
"""Tela de geração de um folder por vez."""

import streamlit as st

from src.dados.produto import Produto, converter_preco
from src.dados.validacao import tem_erro, validar_produto
from src.exportacao.arquivos import (
    dpi_para_largura,
    imagem_para_bytes,
    nome_arquivo,
)
from src.interface.comum import escapar
from src.renderizacao.config_modelo import ErroModelo, ModeloVisual
from src.renderizacao.folder import renderizar_folder

_FORMATO = "post"
_PRECOS = (
    ("preco_de", "Preço antes (de)"),
    ("preco_por", "Preço na promoção (por)"),
    ("preco_cnpj", "Preço CNPJ com I.E."),
)


@st.cache_data(show_spinner="Gerando o folder…", max_entries=6)
def _gerar_arquivos(
    produto: Produto, modelo: ModeloVisual, logo: bytes | None,
    tamanho: tuple[int, int],
) -> tuple[bytes, bytes, bytes]:
    """Prévia leve, PNG e JPG. Guardado para não refazer a cada clique."""
    imagem = renderizar_folder(produto, modelo, _FORMATO, logo=logo, tamanho=tamanho)
    previa = imagem.copy()
    previa.thumbnail((900, 900))
    dpi = dpi_para_largura(imagem.width)
    return (
        imagem_para_bytes(previa, "PNG"),
        imagem_para_bytes(imagem, "PNG", dpi=dpi),
        imagem_para_bytes(imagem, "JPG", dpi=dpi),
    )


def mostrar_pagina_individual() -> None:
    """Formulário e pré-visualização."""
    modelo: ModeloVisual | None = st.session_state.get("modelo")
    if modelo is None:
        st.error("Nenhum modelo válido encontrado na pasta modelos/.")
        return

    coluna_dados, coluna_folder = st.columns(2, gap="large")
    with coluna_dados:
        _formulario()
    with coluna_folder:
        _resultado(modelo)


def _formulario() -> None:
    erros_preco = {}
    with st.form("oferta"):
        nome = st.text_input("Nome do produto", key="nome")

        textos, avisos_campo = {}, {}
        for coluna, (campo, rotulo) in zip(st.columns(3), _PRECOS):
            with coluna:
                textos[campo] = st.text_input(
                    rotulo, key=campo, placeholder="189,90"
                )
                avisos_campo[campo] = st.empty()

        descricoes = [
            st.text_input(f"Descrição {n}", key=f"descricao_0{n}")
            for n in (1, 2, 3)
        ]
        foto = st.file_uploader(
            "Foto do produto", type=["png", "jpg", "jpeg", "webp"], key="foto"
        )
        enviado = st.form_submit_button("Gerar folder", type="primary")

    if enviado:
        precos = {}
        for campo, texto in textos.items():
            try:
                precos[campo] = converter_preco(texto)
            except ValueError as erro:
                erros_preco[campo] = str(erro)
        st.session_state["erros_preco"] = erros_preco

        if erros_preco:
            # Não deixa na tela um folder com os preços anteriores.
            st.session_state.pop("produto", None)
        else:
            st.session_state["produto"] = Produto(
                nome,
                **precos,
                descricao_01=descricoes[0],
                descricao_02=descricoes[1],
                descricao_03=descricoes[2],
                foto=foto.getvalue() if foto else None,
            )

    for campo, mensagem in st.session_state.get("erros_preco", {}).items():
        avisos_campo[campo].error(escapar(mensagem))


def _resultado(modelo: ModeloVisual) -> None:
    produto: Produto | None = st.session_state.get("produto")
    if produto is None:
        st.info("Preencha a oferta e clique em Gerar folder.")
        return

    avisos = validar_produto(produto)
    for aviso in avisos:
        mostrar = st.error if aviso.nivel == "erro" else st.warning
        mostrar(escapar(aviso.mensagem))
    if tem_erro(avisos):
        return

    tamanho = st.session_state["tamanho"]
    try:
        previa, png, jpg = _gerar_arquivos(
            produto, modelo, st.session_state.get("logo"), tamanho
        )
    except ErroModelo as erro:
        st.error(escapar(str(erro)))
        return

    st.image(previa, width="stretch")
    st.caption(f"{tamanho[0]} × {tamanho[1]} px")
    medida = "x".join(map(str, tamanho))
    for coluna, (formato, dados, mime) in zip(
        st.columns(2),
        (("PNG", png, "image/png"), ("JPG", jpg, "image/jpeg")),
    ):
        coluna.download_button(
            f"Baixar {formato}",
            data=dados,
            file_name=nome_arquivo(produto, modelo.id, medida, formato),
            mime=mime,
            on_click="ignore",
            width="stretch",
        )

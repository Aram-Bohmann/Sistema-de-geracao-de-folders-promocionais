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
from src.exportacao.massa import sem_fundo
from src.interface.comum import escapar
from src.renderizacao.config_modelo import ErroModelo, ModeloVisual
from src.renderizacao.disposicao import DISPOSICOES
from src.renderizacao.folder import renderizar_folder
from src.tratamento.fundo import tem_transparencia

_FORMATO = "post"
_ALTURA_PREVIA = 700  # px; o estilo do app.py limita pela janela
_PRECOS = (
    ("preco_de", "Preço antes (de)"),
    ("preco_por", "Preço na promoção (por)"),
    ("preco_cnpj", "Preço CNPJ com I.E."),
)


@st.cache_data(show_spinner="Gerando o folder…", max_entries=6)
def _gerar_arquivos(
    produto: Produto, modelo: ModeloVisual, logo: bytes | None,
    tamanho: tuple[int, int], disposicao: str,
) -> tuple[bytes, bytes, bytes]:
    """Prévia leve, PNG e JPG. Guardado para não refazer a cada clique."""
    imagem = renderizar_folder(
        produto, modelo, _FORMATO, logo=logo, tamanho=tamanho, disposicao=disposicao
    )
    previa = imagem.copy()
    previa.thumbnail((900, 900))
    dpi = dpi_para_largura(imagem.width)
    return (
        imagem_para_bytes(previa, "PNG"),
        imagem_para_bytes(imagem, "PNG", dpi=dpi),
        imagem_para_bytes(imagem, "JPG", dpi=dpi),
    )


@st.cache_data(show_spinner=False, max_entries=64)
def _miniatura(
    produto: Produto, modelo: ModeloVisual, logo: bytes | None,
    tamanho: tuple[int, int], disposicao: str,
) -> bytes:
    """Versão pequena do folder para comparar as disposições."""
    largura = 320
    pequeno = (largura, max(1, round(largura * tamanho[1] / tamanho[0])))
    imagem = renderizar_folder(
        produto, modelo, _FORMATO, logo=logo, tamanho=pequeno, disposicao=disposicao
    )
    return imagem_para_bytes(imagem, "PNG")


def _usar_disposicao(rotulo: str) -> None:
    st.session_state["disposicao_id"] = rotulo


def _galeria(produto: Produto, modelo: ModeloVisual) -> None:
    """Todas as disposições lado a lado, com um botão para escolher."""
    with st.expander("Ver todas as disposições", expanded=False):
        colunas = st.columns(4)
        for posicao, (chave, rotulo) in enumerate(DISPOSICOES.items()):
            try:
                miniatura = _miniatura(
                    produto, modelo, st.session_state.get("logo"),
                    st.session_state["tamanho"], chave,
                )
            except ErroModelo:
                continue
            with colunas[posicao % 4]:
                st.image(miniatura, caption=rotulo)
                st.button(
                    "Usar esta", key=f"usar_{chave}", width="stretch",
                    on_click=_usar_disposicao, args=(rotulo,),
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

    produto: Produto | None = st.session_state.get("produto")
    if produto is not None and not tem_erro(validar_produto(produto)):
        _galeria(produto, modelo)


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
        remover_fundo = st.checkbox(
            "Remover o fundo da foto",
            value=True,
            key="remover_fundo",
            help="Na primeira vez, o modelo de IA é baixado da internet.",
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

        dados_foto = foto.getvalue() if foto else None
        st.session_state["aviso_fundo"] = False
        if dados_foto and remover_fundo and not erros_preco:
            with st.spinner("Removendo o fundo da foto… (na primeira vez o "
                            "modelo de IA é baixado)"):
                dados_foto = sem_fundo(
                    dados_foto, st.session_state.setdefault("fotos_tratadas", {})
                )
            st.session_state["aviso_fundo"] = not tem_transparencia(dados_foto)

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
                foto=dados_foto,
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

    if st.session_state.get("aviso_fundo"):
        st.warning(
            "Não foi possível remover o fundo da foto; foi usada a original."
        )
    tamanho = st.session_state["tamanho"]
    try:
        previa, png, jpg = _gerar_arquivos(
            produto, modelo, st.session_state.get("logo"), tamanho,
            st.session_state["disposicao"],
        )
    except ErroModelo as erro:
        st.error(escapar(str(erro)))
        return

    st.image(previa, width=round(_ALTURA_PREVIA * tamanho[0] / tamanho[1]))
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

# src/interface/pagina_individual.py
"""Tela de geração de um folder por vez."""

from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image

from src.dados.produto import Produto, converter_preco
from src.dados.validacao import tem_erro, validar_produto
from src.exportacao.arquivos import imagem_para_bytes, nome_arquivo
from src.renderizacao.config_modelo import ErroModelo, ModeloVisual, listar_modelos
from src.renderizacao.folder import renderizar_folder

_PASTA_MODELOS = Path(__file__).resolve().parents[2] / "modelos"
_FORMATO = "post"
_PRECOS = (
    ("preco_de", "Preço antes (de)"),
    ("preco_por", "Preço na promoção (por)"),
    ("preco_cnpj", "Preço CNPJ com I.E."),
)


def mostrar_pagina_individual() -> None:
    """Barra lateral, formulário e pré-visualização."""
    modelo = _barra_lateral()
    if modelo is None:
        st.error("Nenhum modelo válido encontrado na pasta modelos/.")
        return

    coluna_dados, coluna_folder = st.columns(2, gap="large")
    with coluna_dados:
        _formulario()
    with coluna_folder:
        _resultado(modelo)


@st.cache_data
def _carregar_modelos(versao: tuple) -> list[ModeloVisual]:
    # `versao` muda quando um JSON é criado ou editado e renova o cache.
    return listar_modelos(_PASTA_MODELOS)


def _barra_lateral() -> ModeloVisual | None:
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

        if not modelos:
            return None
        escolhido = st.selectbox(
            "Modelo",
            list(modelos),
            format_func=lambda chave: modelos[chave].nome,
            key="modelo_id",
        )
    return modelos[escolhido]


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
        avisos_campo[campo].error(_escapar(mensagem))


def _resultado(modelo: ModeloVisual) -> None:
    produto: Produto | None = st.session_state.get("produto")
    if produto is None:
        st.info("Preencha a oferta e clique em Gerar folder.")
        return

    avisos = validar_produto(produto)
    for aviso in avisos:
        mostrar = st.error if aviso.nivel == "erro" else st.warning
        mostrar(_escapar(aviso.mensagem))
    if tem_erro(avisos):
        return

    try:
        imagem = renderizar_folder(
            produto, modelo, _FORMATO, logo=st.session_state.get("logo")
        )
    except ErroModelo as erro:
        st.error(_escapar(str(erro)))
        return

    st.image(imagem, width="stretch")
    for coluna, (formato, mime) in zip(
        st.columns(2), (("PNG", "image/png"), ("JPG", "image/jpeg"))
    ):
        coluna.download_button(
            f"Baixar {formato}",
            data=imagem_para_bytes(imagem, formato),
            file_name=nome_arquivo(produto, modelo.id, _FORMATO, formato),
            mime=mime,
            on_click="ignore",
            width="stretch",
        )


def _escapar(texto: str) -> str:
    """O Streamlit lê texto entre dois "$" como fórmula; "R$" precisa de escape."""
    return texto.replace("$", r"\$")

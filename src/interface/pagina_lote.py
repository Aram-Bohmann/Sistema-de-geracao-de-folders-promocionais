# src/interface/pagina_lote.py
"""Página de geração em massa a partir de uma planilha."""

import hashlib
import tempfile
from pathlib import Path

import streamlit as st

from src.dados.formatacao import formatar_brl
from src.exportacao.lote import paginas_para_pdf
from src.exportacao.massa import (
    Geracao,
    gerar_folders,
    preparar_leitura,
    resumo_da_linha,
)
from src.interface.comum import escapar
from src.leitura.planilha import LinhaPlanilha, gerar_planilha_modelo
from src.renderizacao.config_modelo import ModeloVisual
from src.renderizacao.encarte import renderizar_encarte

_ICONES = {"OK": "✅ OK", "Aviso": "⚠️ Aviso", "Erro": "❌ Erro"}
_COLUNAS_GALERIA = 4


def mostrar_pagina_lote() -> None:
    """Planilha, conferência, geração e downloads."""
    modelo: ModeloVisual | None = st.session_state.get("modelo")
    if modelo is None:
        st.error("Nenhum modelo válido encontrado na pasta modelos/.")
        return

    st.download_button(
        "Baixar planilha modelo",
        data=_planilha_modelo(),
        file_name="planilha_modelo.xlsx",
        on_click="ignore",
    )
    _enviar_arquivos()
    if "lote_leitura" not in st.session_state:
        return

    _, leitura = st.session_state["lote_leitura"]
    for erro in leitura.erros_gerais:
        st.error(escapar(erro))
    if not leitura.linhas:
        return
    _tabela(leitura.linhas)

    remover = st.checkbox("Remover fundo das fotos", key="lote_remover_fundo")
    if remover:
        st.caption("Na primeira vez, o modelo de IA é baixado da internet.")
    logo = st.session_state.get("logo")
    tamanho = st.session_state["tamanho"]
    disposicao = st.session_state["disposicao"]
    opcoes = (
        modelo.id, hashlib.sha256(logo or b"").hexdigest(), remover, tamanho,
        disposicao,
    )

    if st.button("Gerar", type="primary", key="lote_gerar"):
        _gerar(leitura.linhas, modelo, logo, remover, opcoes, tamanho, disposicao)

    if "lote_geracao" not in st.session_state:
        return
    gerado_com, modelo_gerado, logo_gerada, geracao = st.session_state["lote_geracao"]
    if gerado_com != opcoes:
        st.info("As opções mudaram. Clique em Gerar para atualizar.")
    _resultados(geracao, modelo_gerado, logo_gerada)


@st.cache_data
def _planilha_modelo() -> bytes:
    with tempfile.TemporaryDirectory() as pasta:
        destino = Path(pasta) / "planilha_modelo.xlsx"
        gerar_planilha_modelo(destino)
        return destino.read_bytes()


def _esquecer_lote() -> None:
    """Arquivo trocado ou removido: o que veio dele deixa de valer."""
    st.session_state.pop("lote_leitura", None)
    st.session_state.pop("lote_geracao", None)


def _enviar_arquivos() -> None:
    planilha = st.file_uploader(
        "Planilha de ofertas",
        type=["xlsx", "csv", "xls"],
        key="lote_planilha",
        on_change=_esquecer_lote,
    )
    fotos = st.file_uploader(
        "Fotos em .zip (opcional)",
        type=["zip"],
        key="lote_zip",
        on_change=_esquecer_lote,
    )
    # Ao voltar de outra página o envio está vazio: vale o que já foi lido.
    if planilha is None:
        return

    conteudo = planilha.getvalue()
    zip_fotos = fotos.getvalue() if fotos else None
    assinatura = tuple(
        hashlib.sha256(parte or b"").hexdigest() for parte in (conteudo, zip_fotos)
    )
    if st.session_state.get("lote_leitura", (None,))[0] != assinatura:
        with st.spinner("Lendo a planilha e procurando as fotos…"):
            leitura = preparar_leitura(conteudo, planilha.name, zip_fotos)
        st.session_state["lote_leitura"] = (assinatura, leitura)


def _tabela(linhas: list[LinhaPlanilha]) -> None:
    dados = []
    for linha in linhas:
        produto = linha.produto
        status, mensagem = resumo_da_linha(linha)
        precos = (produto.preco_de, produto.preco_por, produto.preco_cnpj)
        de, por, cnpj = ("" if v is None else formatar_brl(v) for v in precos)
        dados.append({
            "Linha": linha.numero,
            "Status": _ICONES[status],
            "Produto": produto.nome,
            "De": de,
            "Por": por,
            "CNPJ": cnpj,
            "Foto": "Sim" if produto.foto else "Padrão",
            "Mensagem": mensagem,
        })
    st.dataframe(dados, hide_index=True, width="stretch")


def _gerar(
    linhas: list[LinhaPlanilha],
    modelo: ModeloVisual,
    logo: bytes | None,
    remover: bool,
    opcoes: tuple,
    tamanho: tuple[int, int],
    disposicao: str,
) -> None:
    barra = st.progress(0.0, text="Gerando…")

    def avancar(feitos: int, total: int) -> None:
        barra.progress(feitos / total, text=f"{feitos} de {total} folders")

    geracao = gerar_folders(
        linhas, modelo, logo, remover,
        st.session_state.setdefault("fotos_tratadas", {}),
        avancar,
        tamanho,
        disposicao,
    )
    barra.empty()
    st.session_state["lote_geracao"] = (opcoes, modelo, logo, geracao)
    st.session_state.pop("lote_pdf", None)


def _resultados(
    geracao: Geracao, modelo: ModeloVisual, logo: bytes | None
) -> None:
    for falha in geracao.falhas:
        st.warning(escapar(falha))
    if not geracao.produtos:
        st.error("Nenhum folder foi gerado. Corrija as linhas marcadas com erro.")
        return

    st.success(f"{len(geracao.produtos)} folders gerados.")
    st.download_button(
        "Baixar folders (.zip)",
        data=geracao.zip_folders,
        file_name="folders.zip",
        mime="application/zip",
        on_click="ignore",
    )

    st.subheader("Encarte")
    titulo = st.text_input("Título", "Ofertas da Semana", key="lote_titulo")
    validade = st.text_input(
        "Validade",
        placeholder="Ofertas válidas até 20/12 ou enquanto durarem os estoques",
        key="lote_validade",
    )
    st.download_button(
        "Baixar encarte (PDF)",
        data=_pdf(geracao, modelo, logo, titulo, validade),
        file_name="encarte.pdf",
        mime="application/pdf",
        on_click="ignore",
    )

    st.subheader("Folders")
    colunas = st.columns(_COLUNAS_GALERIA)
    for indice, (nome, miniatura) in enumerate(geracao.miniaturas):
        colunas[indice % _COLUNAS_GALERIA].image(miniatura, caption=nome)


def _pdf(
    geracao: Geracao,
    modelo: ModeloVisual,
    logo: bytes | None,
    titulo: str,
    validade: str,
) -> bytes:
    """Refaz o PDF só quando o título ou a validade mudam."""
    assinatura = (titulo, validade)
    if st.session_state.get("lote_pdf", (None,))[0] != assinatura:
        with st.spinner("Montando o encarte…"):
            paginas = renderizar_encarte(
                geracao.produtos, modelo, titulo, validade, logo
            )
            st.session_state["lote_pdf"] = (assinatura, paginas_para_pdf(paginas))
    return st.session_state["lote_pdf"][1]

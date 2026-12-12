# app.py
"""Ponto de entrada da aplicacao Streamlit."""

import streamlit as st

TITULO = "Sistema de Geração de Folders Promocionais"


def main() -> None:
    """Monta a pagina inicial."""
    st.set_page_config(page_title=TITULO, page_icon="🛒")
    st.title(TITULO)


if __name__ == "__main__":
    main()

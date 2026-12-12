# app.py
"""Ponto de entrada da aplicacao Streamlit."""

import streamlit as st

from src.interface.pagina_individual import mostrar_pagina_individual

TITULO = "Sistema de Geração de Folders Promocionais"


def main() -> None:
    """Monta a pagina inicial."""
    st.set_page_config(page_title=TITULO, page_icon="🛒", layout="wide")
    st.title(TITULO)
    mostrar_pagina_individual()


if __name__ == "__main__":
    main()

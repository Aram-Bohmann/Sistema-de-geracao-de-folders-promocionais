# app.py
"""Ponto de entrada da aplicacao Streamlit."""

import streamlit as st

from src.interface.comum import mostrar_barra_lateral
from src.interface.pagina_individual import mostrar_pagina_individual
from src.interface.pagina_lote import mostrar_pagina_lote

TITULO = "Sistema de Geração de Folders Promocionais"


def main() -> None:
    """Monta a navegacao e a barra lateral comum."""
    st.set_page_config(page_title=TITULO, page_icon="🛒", layout="wide")
    pagina = st.navigation([
        st.Page(mostrar_pagina_individual, title="Folder individual", icon="🛒"),
        st.Page(mostrar_pagina_lote, title="Ofertas em massa", icon="📋"),
    ])
    # Na entrada, a logo e o modelo se mantem ao trocar de pagina.
    mostrar_barra_lateral()
    st.title(TITULO)
    pagina.run()


if __name__ == "__main__":
    main()

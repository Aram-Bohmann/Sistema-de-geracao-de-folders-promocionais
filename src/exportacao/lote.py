# src/exportacao/lote.py
"""Empacota vários folders em .zip e páginas de encarte em um PDF."""

import os
import zipfile
from io import BytesIO

from PIL import Image

from src.exportacao.arquivos import sobre_branco


def gerar_zip(arquivos: dict[str, bytes]) -> bytes:
    """Cria um .zip em memória; chave é o nome do arquivo."""
    saida = BytesIO()
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as pacote:
        for nome, dados in arquivos.items():
            pacote.writestr(nome, dados)
    return saida.getvalue()


def paginas_para_pdf(paginas: list[Image.Image], dpi: int = 150) -> bytes:
    """Um PDF com uma página por imagem. Use o mesmo dpi da geração."""
    if not paginas:
        raise ValueError("Não há páginas para gerar o PDF.")
    primeira, *demais = [sobre_branco(pagina) for pagina in paginas]
    saida = BytesIO()
    primeira.save(
        saida, "PDF", save_all=True, append_images=demais,
        resolution=dpi,
        quality=92,  # o padrão do Pillow (75) borra textos pequenos
    )
    return saida.getvalue()


def nomes_unicos(nomes: list[str]) -> list[str]:
    '''["a.png", "a.png"] -> ["a.png", "a-2.png"]'''
    # Compara sem diferenciar maiúsculas: o Windows sobrescreveria o arquivo.
    usados: set[str] = set()
    resultado = []
    for nome in nomes:
        base, extensao = os.path.splitext(nome)
        candidato, numero = nome, 2
        while candidato.casefold() in usados:
            candidato = f"{base}-{numero}{extensao}"
            numero += 1
        usados.add(candidato.casefold())
        resultado.append(candidato)
    return resultado

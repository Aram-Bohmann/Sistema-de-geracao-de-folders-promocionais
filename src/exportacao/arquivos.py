# src/exportacao/arquivos.py
"""Converte imagens para download e cria nomes de arquivo."""

import re
import unicodedata
from io import BytesIO
from typing import Literal

from PIL import Image

from src.dados.produto import Produto

# Nomes muito longos falham ao salvar ou extrair no Windows.
_LIMITE_NOME = 80


def imagem_para_bytes(imagem: Image.Image, formato: Literal['PNG', 'JPG', 'PDF'],
                      qualidade: int = 92, dpi: int = 150) -> bytes:
    """Gera o arquivo em memória. O dpi define o tamanho da página do PDF."""
    saida = BytesIO()
    if formato == "PNG":
        imagem.save(saida, "PNG", dpi=(dpi, dpi))
    elif formato == "JPG":
        sobre_branco(imagem).save(saida, "JPEG", quality=qualidade, dpi=(dpi, dpi))
    elif formato == "PDF":
        sobre_branco(imagem).save(saida, "PDF", quality=qualidade, resolution=dpi)
    else:
        raise ValueError(f"Formato inválido: {formato!r}. Use PNG, JPG ou PDF.")
    return saida.getvalue()


def dpi_para_largura(largura: int) -> int:
    """300 dpi para imagens de impressão (A4); 72 dpi para telas."""
    return 300 if largura >= 2000 else 72


def slug(texto: str) -> str:
    """"Ração Premium 15kg" -> "racao-premium-15kg"."""
    decomposto = unicodedata.normalize("NFKD", texto)
    ascii_puro = decomposto.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_puro.lower()).strip("-")


def nome_arquivo(
    produto: Produto, modelo_id: str, formato: str, extensao: str
) -> str:
    """-> "racao-premium-15kg_classico_post.png"."""
    base = slug(produto.nome)[:_LIMITE_NOME].rstrip("-") or "oferta"
    return f"{base}_{modelo_id}_{formato}.{extensao.lower().lstrip('.')}"


def sobre_branco(imagem: Image.Image) -> Image.Image:
    """JPG e PDF não têm transparência: compõe sobre branco."""
    frente = imagem.convert("RGBA")
    fundo = Image.new("RGBA", frente.size, "white")
    return Image.alpha_composite(fundo, frente).convert("RGB")

# exemplos/gerar_amostras.py
"""Salva 6 posts e um encarte em exemplos/saida/ para conferência visual."""

from decimal import Decimal as D
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

from src.dados.produto import Produto
from src.renderizacao.config_modelo import carregar_modelo
from src.renderizacao.encarte import renderizar_encarte
from src.renderizacao.folder import renderizar_folder

RAIZ = Path(__file__).resolve().parents[1]


def _figura(tamanho: tuple[int, int], cor: str) -> bytes:
    imagem = Image.new("RGBA", tamanho, (0, 0, 0, 0))
    ImageDraw.Draw(imagem).ellipse((0, 0, tamanho[0] - 1, tamanho[1] - 1), fill=cor)
    buffer = BytesIO()
    imagem.save(buffer, "PNG")
    return buffer.getvalue()


def main() -> None:
    """Gera os PNGs."""
    modelo = carregar_modelo(RAIZ / "modelos" / "classico.json")
    foto = _figura((500, 700), "#FFB300")
    logo = _figura((280, 240), "#FFFFFF")
    completo = Produto(
        "Ração Premium 15kg", D("189.90"), D("149.90"), D("139.90"),
        "Alta digestibilidade", "Sem corantes", "Para cães adultos", foto,
    )
    casos = {
        "1_completo": completo,
        "2_nome_e_preco": Produto("Ração Premium 15kg", preco_por=D("149.90")),
        "3_so_preco_de": Produto("Coleira", preco_de=D("39.9"), foto=foto),
        "4_nome_longo": Produto(
            "Ração Premium Sabor Carne e Vegetais para Cães Adultos 15kg",
            D("1899.90"), D("1299.90"), foto=foto,
        ),
        "5_descricoes_longas": Produto(
            "Areia Higiênica", preco_por=D("24.9"), preco_cnpj=D("19.9"),
            descricao_01="Controle de odores por muito mais tempo no ambiente",
            descricao_03="Grãos finos que formam torrões firmes e fáceis",
        ),
        "6_foto_larga": Produto(
            "Comedouro Duplo", D("59.9"), D("49.9"),
            foto=_figura((3000, 500), "#64B5F6"),
        ),
    }

    destino = RAIZ / "exemplos" / "saida"
    destino.mkdir(exist_ok=True)
    for nome, produto in casos.items():
        renderizar_folder(produto, modelo, logo=logo).save(destino / f"{nome}.png")

    paginas = renderizar_encarte(
        (list(casos.values()) * 3)[:14], modelo, logo=logo,
        validade="Ofertas válidas até 20/12 ou enquanto durarem os estoques",
    )
    for numero, pagina in enumerate(paginas, start=1):
        pagina.save(destino / f"encarte_pagina_{numero}.png")
    print(f"{len(casos)} posts e {len(paginas)} páginas de encarte em {destino}")


if __name__ == "__main__":
    main()

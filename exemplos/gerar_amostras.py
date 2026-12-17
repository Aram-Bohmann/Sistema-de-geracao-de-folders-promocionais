# exemplos/gerar_amostras.py
"""Salva amostras de todos os modelos em exemplos/saida/ para conferência visual."""

from decimal import Decimal as D
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

from src.dados.produto import Produto
from src.renderizacao.config_modelo import listar_modelos
from src.renderizacao.disposicao import DISPOSICOES
from src.renderizacao.encarte import renderizar_encarte
from src.renderizacao.folder import renderizar_folder
from src.renderizacao.layout import TAMANHO_PADRAO, TAMANHOS

RAIZ = Path(__file__).resolve().parents[1]


def _figura(tamanho: tuple[int, int], cor: str) -> bytes:
    imagem = Image.new("RGBA", tamanho, (0, 0, 0, 0))
    ImageDraw.Draw(imagem).ellipse((0, 0, tamanho[0] - 1, tamanho[1] - 1), fill=cor)
    buffer = BytesIO()
    imagem.save(buffer, "PNG")
    return buffer.getvalue()


def main() -> None:
    """Gera, para cada modelo, o folder em todos os tamanhos e disposições e o encarte."""
    foto = _figura((500, 700), "#FFB300")
    logo = _figura((300, 110), "#2255C8")
    completo = Produto(
        "Ração Premium 15kg", D("189.90"), D("149.90"), D("139.90"),
        "Alta digestibilidade", "Sem corantes", "Para cães adultos", foto,
    )
    simples = Produto("Coleira Ajustável", preco_por=D("39.90"))
    nome_longo = Produto(
        "Ração Premium Sabor Carne e Vegetais para Cães Adultos 15kg",
        D("1899.90"), D("1299.90"), foto=foto,
    )
    produtos = [completo, simples, nome_longo] * 5

    destino = RAIZ / "exemplos" / "saida"
    destino.mkdir(exist_ok=True)
    total = 0
    for modelo in listar_modelos():
        for tamanho in TAMANHOS.values():
            imagem = renderizar_folder(completo, modelo, logo=logo, tamanho=tamanho)
            imagem.save(destino / f"{modelo.id}_{tamanho[0]}x{tamanho[1]}.png")
            total += 1
        for chave in DISPOSICOES:
            imagem = renderizar_folder(
                completo, modelo, logo=logo, tamanho=TAMANHO_PADRAO, disposicao=chave
            )
            imagem.save(destino / f"{modelo.id}_disposicao_{chave}.png")
            total += 1
        casos = {"simples": simples, "nome_longo": nome_longo}
        for nome, produto in casos.items():
            imagem = renderizar_folder(produto, modelo, logo=logo, tamanho=(1080, 1920))
            imagem.save(destino / f"{modelo.id}_story_{nome}.png")
            total += 1
        paginas = renderizar_encarte(
            produtos[:14], modelo, logo=logo,
            validade="Ofertas válidas até 20/12 ou enquanto durarem os estoques",
        )
        for numero, pagina in enumerate(paginas, start=1):
            pagina.save(destino / f"{modelo.id}_encarte_{numero}.png")
            total += 1
    print(f"{total} imagens salvas em {destino}")


if __name__ == "__main__":
    main()

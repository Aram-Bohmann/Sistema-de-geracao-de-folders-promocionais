# ferramentas/testar_texto.py
"""Gera dados/teste_texto.png para conferir o ajuste de texto a olho."""

from pathlib import Path

from PIL import Image, ImageDraw

from src.renderizacao.texto import ajustar_texto, desenhar_texto

RAIZ = Path(__file__).resolve().parents[1]
FONTE = str(RAIZ / "assets" / "fontes" / "Montserrat-ExtraBold.ttf")

# (texto, largura, altura)
CASOS = [
    ("Ração", 960, 170),
    ("Ração Premium Sabor Carne e Vegetais para Cães Adultos 15kg", 960, 170),
    ("Alta digestibilidade, sem corantes e para cães adultos. " * 9, 500, 150),
    ("Anticonstitucionalissimamenteextralongoo", 300, 170),
]


def main() -> None:
    """Desenha cada caso com o contorno da caixa."""
    imagem = Image.new("RGB", (1080, 820), "#C62828")
    desenho = ImageDraw.Draw(imagem)
    y = 30

    for texto, largura, altura in CASOS:
        x = (imagem.width - largura) // 2
        desenho.rectangle((x, y, x + largura, y + altura), outline="#FFEB3B")
        ajustado = ajustar_texto(texto, FONTE, largura, altura, 76, 36)
        desenhar_texto(imagem, (x, y, largura, altura), ajustado, "#FFFFFF", "centro")
        y += altura + 30

    destino = RAIZ / "dados" / "teste_texto.png"
    destino.parent.mkdir(exist_ok=True)
    imagem.save(destino)
    print(f"Imagem salva em {destino}")


if __name__ == "__main__":
    main()

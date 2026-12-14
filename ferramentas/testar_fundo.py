# ferramentas/testar_fundo.py
"""Remove o fundo de uma foto e salva em dados/sem_fundo.png.

Uso: poetry run python -m ferramentas.testar_fundo caminho/da/foto.jpg
"""

import sys
from pathlib import Path

from src.tratamento.fundo import remover_fundo, tem_transparencia

RAIZ = Path(__file__).resolve().parents[1]


def main() -> None:
    """Processa a foto informada na linha de comando."""
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print("Removendo o fundo. Na primeira vez, o modelo de IA é baixado.")
    modelo = sys.argv[2] if len(sys.argv) > 2 else "u2netp"
    resultado = remover_fundo(Path(sys.argv[1]).read_bytes(), modelo)
    if not tem_transparencia(resultado):
        sys.exit("Não foi possível remover o fundo desta foto.")

    destino = RAIZ / "dados" / "sem_fundo.png"
    destino.parent.mkdir(exist_ok=True)
    destino.write_bytes(resultado)
    print(f"Salvo em {destino}")


if __name__ == "__main__":
    main()

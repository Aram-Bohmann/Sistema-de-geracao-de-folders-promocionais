# src/tratamento/fundo.py
"""Remove o fundo da foto do produto."""

import logging
from functools import lru_cache
from io import BytesIO

from PIL import Image, ImageOps

# Alfa abaixo disto é resíduo quase invisível da máscara da IA.
_ALFA_VISIVEL = 10

_logger = logging.getLogger(__name__)


def tem_transparencia(foto: bytes) -> bool:
    """True se algum pixel for transparente; False também se não abrir."""
    try:
        with Image.open(BytesIO(foto)) as imagem:
            menor_alfa = imagem.convert("RGBA").getchannel("A").getextrema()[0]
    except Exception:  # o Pillow lança vários tipos para arquivos ruins
        return False
    # Folga para exportações que gravam alfa 254 em uma foto opaca.
    return menor_alfa < 250


def remover_fundo(foto: bytes, modelo_ia: str = 'u2netp') -> bytes:
    '''Retorna PNG RGBA. Se a foto já tiver transparência, retorna sem processar.

    Se não for possível recortar, devolve a foto original. Para saber se deve
    avisar o usuário, a interface testa tem_transparencia(resultado).
    '''
    if tem_transparencia(foto):
        return foto
    try:
        with Image.open(BytesIO(foto)) as aberta:
            # O PNG de saída não leva o EXIF: a rotação é aplicada antes.
            imagem = ImageOps.exif_transpose(aberta).convert("RGB")
        recorte = _aplicar_ia(imagem, modelo_ia).convert("RGBA")
        if _area_visivel(recorte) is None:
            _logger.warning("O recorte apagou a foto inteira; mantida a original.")
            return foto
        saida = BytesIO()
        recortar_bordas(recorte).save(saida, "PNG")
        return saida.getvalue()
    # O rembg chama sys.exit se o onnxruntime não carregar.
    except (Exception, SystemExit):
        _logger.warning("Não foi possível remover o fundo.", exc_info=True)
        return foto


def recortar_bordas(imagem: Image.Image, margem: int = 10) -> Image.Image:
    """Remove a área transparente em volta do produto, mantendo uma margem."""
    rgba = imagem.convert("RGBA")
    area = _area_visivel(rgba)
    if area is None:
        return rgba
    esquerda, topo, direita, base = area
    # Fora da imagem o crop preenche com transparente: a margem é sempre igual.
    return rgba.crop(
        (esquerda - margem, topo - margem, direita + margem, base + margem)
    )


def _area_visivel(imagem: Image.Image) -> tuple[int, int, int, int] | None:
    alfa = imagem.getchannel("A")
    return alfa.point(lambda a: 255 if a > _ALFA_VISIVEL else 0).getbbox()


@lru_cache(maxsize=2)
def _sessao(modelo_ia: str) -> object:
    # Importado só aqui: o rembg demora a carregar.
    from rembg import new_session

    return new_session(modelo_ia)


def _aplicar_ia(imagem: Image.Image, modelo_ia: str) -> Image.Image:
    sessao = _sessao(modelo_ia)
    from rembg import remove

    return remove(imagem, session=sessao)

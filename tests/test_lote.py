# tests/test_lote.py
"""Testes da exportação em lote."""

import re
import zipfile
from io import BytesIO

import pytest
from PIL import Image

from src.exportacao.arquivos import imagem_para_bytes
from src.exportacao.lote import gerar_zip, nomes_unicos, paginas_para_pdf


def _pagina(cor: str) -> Image.Image:
    return Image.new("RGBA", (300, 150), cor)


def test_zip_com_tres_pngs() -> None:
    png = imagem_para_bytes(_pagina("red"), "PNG")

    conteudo = gerar_zip({"a.png": png, "b.png": png, "c.png": png})

    with zipfile.ZipFile(BytesIO(conteudo)) as pacote:
        assert pacote.namelist() == ["a.png", "b.png", "c.png"]
        for info in pacote.infolist():
            assert info.compress_type == zipfile.ZIP_DEFLATED
            Image.open(BytesIO(pacote.read(info))).load()


def test_pdf_com_duas_paginas() -> None:
    dados = paginas_para_pdf([_pagina("red"), _pagina("blue")], dpi=150)

    assert dados.startswith(b"%PDF")
    assert len(re.findall(rb"/Type\s*/Page\b", dados)) == 2
    assert b"/MediaBox [ 0 0 144" in dados


def test_pdf_sem_paginas() -> None:
    with pytest.raises(ValueError):
        paginas_para_pdf([])


@pytest.mark.parametrize(
    ("nomes", "esperado"),
    [
        (["a.png", "a.png", "a.png"], ["a.png", "a-2.png", "a-3.png"]),
        (["a.png", "a-2.png", "a.png"], ["a.png", "a-2.png", "a-3.png"]),
        (["a.png", "A.png"], ["a.png", "A-2.png"]),
        (["a", "a", "b"], ["a", "a-2", "b"]),
        ([], []),
    ],
)
def test_nomes_unicos(nomes: list[str], esperado: list[str]) -> None:
    assert nomes_unicos(nomes) == esperado

# src/leitura/fotos.py
"""Preenche a foto de cada linha a partir de um .zip, de um link ou da biblioteca."""

import http.client
import unicodedata
import urllib.parse
import urllib.request
import zipfile
import zlib
from collections.abc import Callable
from io import BytesIO

from src.dados.produto import Produto
from src.dados.validacao import Aviso, tem_erro, validar_produto
from src.leitura.planilha import LinhaPlanilha

_MB = 1024 * 1024
_EXTENSOES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".jfif")
# Cobrem os .zip do Windows e do macOS e têm descompressão com memória limitada.
_COMPRESSOES = (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
_AVISO_SEM_FOTO = "foto não encontrada, será usada a imagem padrão"


def fotos_do_zip(conteudo_zip: bytes, limite_total_mb: int = 200) -> dict[str, bytes]:
    """Chave: nome do arquivo normalizado, sem pasta e sem extensão.

    Lança ValueError se o .zip não puder ser usado.
    """
    try:
        with zipfile.ZipFile(BytesIO(conteudo_zip)) as arquivo:
            return _ler_zip(arquivo, limite_total_mb)
    except zipfile.BadZipFile:
        raise ValueError("Não foi possível abrir o arquivo .zip.") from None


def baixar_foto(url: str, timeout: int = 10, limite_mb: int = 10) -> bytes:
    """Baixa uma imagem por http(s); lança ValueError em qualquer falha."""
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError("O link precisa começar com http:// ou https://.")
    limite = limite_mb * _MB
    try:
        pedido = urllib.request.Request(
            # Codifica espaços e acentos sem mexer no que já está codificado.
            urllib.parse.quote(url, safe=":/?&=#%+,;@!$'()*[]~"),
            headers={"User-Agent": "Mozilla/5.0 (compatible; FoldersPromocionais/1.0)"},
        )
        with urllib.request.urlopen(pedido, timeout=timeout) as resposta:
            tipo = resposta.headers.get("Content-Type", "")
            if not tipo.lower().startswith("image/"):
                raise ValueError("O link não aponta direto para uma imagem.")
            dados = resposta.read(limite + 1)
    except (OSError, http.client.HTTPException) as erro:
        raise ValueError(f"Não foi possível baixar a imagem: {erro}") from None

    if len(dados) > limite:
        raise ValueError(f"A imagem passa do limite de {limite_mb} MB.")
    if not _imagem_valida(dados):
        raise ValueError("O arquivo baixado não é uma imagem válida.")
    return dados


def associar_fotos(linhas: list[LinhaPlanilha],
                   fotos_zip: dict[str, bytes] | None = None,
                   buscar_na_biblioteca: Callable[[str], bytes | None] | None = None) -> None:
    """Preenche linha.produto.foto e adiciona Avisos na linha quando necessário."""
    baixadas: dict[str, bytes | None] = {}  # o mesmo link é baixado uma vez

    for linha in linhas:
        if linha.produto.foto is not None:
            continue
        referencia = linha.referencia_foto.strip()

        if referencia.lower().startswith(("http://", "https://")):
            if referencia not in baixadas:
                try:
                    baixadas[referencia] = baixar_foto(referencia)
                except ValueError:
                    baixadas[referencia] = None
            foto = baixadas[referencia]
        elif referencia:
            foto = (fotos_zip or {}).get(_chave(referencia))
        elif buscar_na_biblioteca and linha.produto.nome:
            foto = _da_biblioteca(buscar_na_biblioteca, linha.produto.nome)
        else:
            continue  # nada foi pedido: o folder usa a imagem padrão

        if foto is not None:
            linha.produto.foto = foto
            continue
        aviso = Aviso("foto", _AVISO_SEM_FOTO, "aviso")
        if aviso not in linha.avisos:
            linha.avisos.append(aviso)


def _ler_zip(arquivo: zipfile.ZipFile, limite_total_mb: int) -> dict[str, bytes]:
    entradas = arquivo.infolist()
    # Confere o tamanho declarado antes de descompactar qualquer coisa.
    if sum(entrada.file_size for entrada in entradas) > limite_total_mb * _MB:
        raise ValueError(
            f"O .zip passa de {limite_total_mb} MB descompactado. "
            "Divida as fotos em arquivos menores."
        )

    fotos: dict[str, bytes] = {}
    for entrada in entradas:
        caminho = _nome_no_zip(entrada).replace("\\", "/")
        partes = caminho.split("/")
        if entrada.is_dir() or "__MACOSX" in partes or partes[-1].startswith("._"):
            continue
        if not caminho.lower().endswith(_EXTENSOES):
            continue
        if entrada.flag_bits & 0x1:
            raise ValueError("O .zip tem senha. Envie um arquivo sem senha.")
        if entrada.compress_type not in _COMPRESSOES:
            raise ValueError(
                "Compactação não aceita. Crie o .zip pelo Windows ou pelo macOS."
            )
        try:
            dados = arquivo.read(entrada)
        except (zipfile.BadZipFile, zlib.error):
            continue  # só esta foto está corrompida
        if _imagem_valida(dados):
            fotos.setdefault(_chave(caminho), dados)
    return fotos


def _nome_no_zip(entrada: zipfile.ZipInfo) -> str:
    """Recupera acentos de nomes gravados sem a marca de UTF-8."""
    if entrada.flag_bits & 0x800:
        return entrada.filename
    originais = entrada.filename.encode("cp437")
    try:
        return originais.decode("utf-8")
    except UnicodeDecodeError:
        return originais.decode("cp850")  # Windows em português


def _chave(nome: str) -> str:
    """"Fotos/Ração.PNG" -> "racao"."""
    base = nome.replace("\\", "/").rsplit("/", 1)[-1].strip().casefold()
    decomposto = unicodedata.normalize("NFKD", base)
    base = "".join(c for c in decomposto if not unicodedata.combining(c))
    # Só remove extensões de imagem: "ração 1.5kg" continua inteiro.
    for extensao in _EXTENSOES:
        if base.endswith(extensao):
            return base.removesuffix(extensao)
    return base


def _imagem_valida(dados: bytes) -> bool:
    return not tem_erro(validar_produto(Produto(nome="foto", foto=dados)))


def _da_biblioteca(
    buscar: Callable[[str], bytes | None], nome: str
) -> bytes | None:
    try:
        foto = buscar(nome)
    except Exception:  # falha na biblioteca não pode parar o lote
        return None
    return foto if foto and _imagem_valida(foto) else None

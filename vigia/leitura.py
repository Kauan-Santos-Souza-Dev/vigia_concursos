"""Leitura dos arquivos XML do DOU. Não interpreta o conteúdo."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

from vigia.modelos import ErroLeitura, Publicacao

_SUFIXO_FRAGMENTO = re.compile(r"-(\d+)\.xml$", re.IGNORECASE)


def ler_arquivo(caminho: Path) -> Publicacao:
    """Lê um XML. Levanta ValueError (com mensagem legível) se for inválido."""
    try:
        raiz = ET.parse(caminho).getroot()
    except ET.ParseError as e:
        raise ValueError(f"XML malformado: {e}") from e
    except OSError as e:
        raise ValueError(f"não foi possível ler o arquivo: {e}") from e

    artigo = raiz.find("article")
    if artigo is None:
        raise ValueError("elemento <article> não encontrado")
    corpo = artigo.find("body")
    if corpo is None:
        raise ValueError("elemento <body> não encontrado")
    id_materia = artigo.get("idMateria")
    if not id_materia:
        raise ValueError("atributo idMateria ausente")

    def texto(tag: str) -> str:
        elemento = corpo.find(tag)
        return (elemento.text or "") if elemento is not None else ""

    sufixo = _SUFIXO_FRAGMENTO.search(caminho.name)
    return Publicacao(
        arquivo=caminho,
        id_artigo=artigo.get("id", ""),
        id_materia=id_materia,
        id_oficio=artigo.get("idOficio", ""),
        tipo=artigo.get("artType", ""),
        orgao=artigo.get("artCategory", ""),
        data=artigo.get("pubDate", ""),
        secao=artigo.get("pubName", ""),
        url=artigo.get("pdfPage", ""),
        identifica=texto("Identifica").strip(),
        texto_html=texto("Texto"),
        fragmento=int(sufixo.group(1)) if sufixo else 1,
    )


def ler_diretorio(diretorio: Path) -> tuple[list[Publicacao], list[ErroLeitura]]:
    """Lê todos os XMLs (recursivamente). Um arquivo ruim não interrompe os demais."""
    publicacoes: list[Publicacao] = []
    erros: list[ErroLeitura] = []
    for caminho in sorted(diretorio.rglob("*.xml")):
        try:
            publicacoes.append(ler_arquivo(caminho))
        except ValueError as e:
            erros.append(ErroLeitura(caminho, str(e)))
    return publicacoes, erros

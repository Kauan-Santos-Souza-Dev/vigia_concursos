"""Fixtures compartilhadas: gera XMLs pequenos no formato do DOU."""

from pathlib import Path

import pytest

from vigia.extracao import agrupar_materias
from vigia.identificacao import analisar
from vigia.leitura import ler_diretorio

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"

MODELO = """\ufeff<xml><article id="{id}" name="x" idOficio="{oficio}" pubName="DO3" artType="{tipo}" pubDate="16/12/2026" artCategory="{orgao}" numberPage="1" pdfPage="http://exemplo/{materia}" idMateria="{materia}">
  <body>
    <Identifica><![CDATA[{identifica}]]></Identifica>
    <Texto><![CDATA[{texto}]]></Texto>
  </body>
</article></xml>
"""


@pytest.fixture
def criar_xml(tmp_path):
    """criar_xml(nome, texto_html, ...) grava um XML em tmp_path e devolve o caminho."""

    def _criar(nome, texto, *, identifica="EDITAL Nº 1/2026", tipo="Edital", materia="1000",
               orgao="Orgao/Teste", id_artigo="1", oficio="9"):
        caminho = tmp_path / nome
        caminho.write_text(
            MODELO.format(id=id_artigo, oficio=oficio, tipo=tipo, orgao=orgao,
                          materia=materia, identifica=identifica, texto=texto),
            encoding="utf-8",
        )
        return caminho

    return _criar


@pytest.fixture
def analisar_xml(tmp_path, criar_xml):
    """analisar_xml(texto_html, ...) -> Analise da (única) publicação criada."""

    def _analisar(texto, **kwargs):
        criar_xml("pub.xml", texto, **kwargs)
        publicacoes, erros = ler_diretorio(tmp_path)
        assert not erros
        return analisar(agrupar_materias(publicacoes)[0])

    return _analisar

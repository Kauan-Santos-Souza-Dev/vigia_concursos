"""Casos reais de dados/ (pulados se a pasta não existir; ela não é versionada)."""

import pytest

from tests.conftest import DADOS
from vigia.extracao import agrupar_materias
from vigia.identificacao import analisar, analisar_todas
from vigia.leitura import ler_diretorio
from vigia.modelos import Area

pytestmark = pytest.mark.skipif(not DADOS.is_dir(), reason="pasta dados/ ausente")


@pytest.fixture(scope="module")
def analises():
    publicacoes, erros = ler_diretorio(DADOS)
    assert not erros
    return {a.materia.id_materia: a for a in analisar_todas(agrupar_materias(publicacoes))}


def test_concurso_trt23_com_cargos_de_ti_distribuido_em_varios_arquivos(analises):
    a = analises["24759644"]
    assert len(a.materia.publicacoes) == 6  # fragmentos agrupados por idMateria
    assert a.relevante and a.abertura.tipo_selecao == "efetivo"
    nomes = [c.nome for c in a.cargos_ti]
    assert len(nomes) == 2 and all("Tecnologia da Informação" in n for n in nomes)
    assert all(c.areas == (Area.TI_GERAL,) for c in a.cargos_ti)


def test_extrato_de_contrato_nao_e_relevante(analises):
    a = analises["23431351"]
    assert not a.abertura.eh_abertura and not a.relevante


def test_professor_substituto_de_quimica_nao_e_relevante(analises):
    a = next(x for x in analises.values() if "QUÍMICA E MINERAÇÃO" in x.materia.texto.upper() and x.abertura.eh_abertura)
    assert a.abertura.docencia and a.abertura.tipo_selecao == "temporário" and not a.relevante


def test_consulta_a_remanescentes_de_aprendizado_de_maquina_nao_e_abertura(analises):
    assert not analises["24761570"].abertura.eh_abertura


def test_homologacao_de_professores_de_computacao_nao_e_abertura(analises):
    assert not analises["24757684"].abertura.eh_abertura


def test_corpus_completo_sem_falhas_e_so_o_trt23_e_relevante(analises):
    assert [i for i, a in analises.items() if a.relevante] == ["24759644"]

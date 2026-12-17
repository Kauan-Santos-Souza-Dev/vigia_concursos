from pathlib import Path

from vigia.extracao import agrupar_materias, extrair_cargos, html_para_texto, normalizar
from vigia.modelos import Publicacao


def _pub(nome, materia, fragmento, html="<p>x</p>", identifica=""):
    return Publicacao(Path(nome), "1", materia, "9", "Edital", "Org", "16/12/2026", "DO3", "", identifica, html, fragmento)


def test_html_em_cdata_vira_texto_sem_tags_e_com_entidades_resolvidas():
    html = '<p class="identifica">EDITAL &amp; AVISO</p><p>Linha&nbsp;dois <b>negrito</b></p><p />'
    assert html_para_texto(html) == "EDITAL & AVISO\nLinha dois negrito"


def test_celulas_de_tabela_viram_linhas_separadas():
    html = "<table><tr><td><p>Cargo</p></td><td><p>Analista de Sistemas</p></td></tr></table>"
    assert html_para_texto(html).split("\n") == ["Cargo", "Analista de Sistemas"]


def test_normalizar_remove_acentos_e_caixa():
    assert normalizar("Tecnologia da Informação") == "tecnologia da informacao"


def test_fragmentos_do_mesmo_idmateria_formam_uma_publicacao_em_ordem():
    pubs = [
        _pub("m-2.xml", "10", 2, "<p>segunda parte</p>"),
        _pub("m-1.xml", "10", 1, "<p>primeira parte</p>", identifica="TÍTULO"),
        _pub("outra.xml", "11", 1),
    ]
    materias = {m.id_materia: m for m in agrupar_materias(pubs)}
    assert len(materias) == 2
    assert materias["10"].texto == "primeira parte\nsegunda parte"
    assert materias["10"].titulo == "TÍTULO"  # só o 1º fragmento tem título


def test_extrai_cargos_e_requisito_da_linha_seguinte():
    texto = "Analista Judiciário - Especialidade Tecnologia da Informação\nDiploma em Informática\nO candidato deve..."
    [cargo] = extrair_cargos(texto)
    assert cargo.nome.startswith("Analista Judiciário")
    assert cargo.contexto == "Diploma em Informática"


def test_cargo_quebrado_em_duas_linhas_e_deduplicado():
    texto = (
        "Técnico Judiciário - Área Apoio Especializado - Especialidade TI\nCurso superior\n"
        "Técnico Judiciário - Área Apoio Especializado -\nEspecialidade TI"
    )
    assert len(extrair_cargos(texto)) == 1


def test_docencia_extrai_area_como_cargo():
    texto = "EDITAL 1\nProcesso seletivo para Professor Substituto\nÁrea: Informática"
    nomes = [c.nome for c in extrair_cargos(texto)]
    assert nomes == ["Docência — Área: Informática"]

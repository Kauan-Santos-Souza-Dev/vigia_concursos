"""Cenários de negócio ponta a ponta (XML -> Analise), com fixtures pequenas."""

from vigia.modelos import Area

CABECALHO = "<p>A Universidade X torna pública a abertura de inscrições para o processo seletivo simplificado {obj}</p>"


def test_uma_vaga_de_ti_entre_varias_torna_a_publicacao_relevante(analisar_xml):  # RN01
    texto = (
        "<p>O Órgão torna pública a abertura de inscrições do concurso público para provimento de cargos do quadro permanente.</p>"
        "<p>Analista Administrativo</p><p>Diploma de graduação em qualquer área</p>"
        "<p>Analista de Sistemas</p><p>Diploma em Ciência da Computação</p>"
        "<p>Total: 40 vagas.</p>"
    )
    a = analisar_xml(texto)
    assert a.relevante and a.abertura.tipo_selecao == "efetivo"
    assert [c.nome for c in a.cargos_ti] == ["Analista de Sistemas"]
    assert a.cargos_ti[0].areas == (Area.DESENVOLVIMENTO,)
    assert a.confianca == "alta"


def test_processo_seletivo_temporario_de_ti_e_relevante(analisar_xml):  # RN02
    texto = (
        "<p>Torna pública a abertura de inscrições do processo seletivo simplificado para contratação "
        "por tempo determinado, nos termos da Lei nº 8.745/93.</p>"
        "<p>Técnico de Suporte em Informática</p><p>Ensino médio completo</p>"
    )
    a = analisar_xml(texto, tipo="Edital de Processo Seletivo")
    assert a.relevante
    assert a.abertura.tipo_selecao == "temporário"
    assert Area.SUPORTE in a.cargos_ti[0].areas


def test_docencia_de_informatica_e_relevante(analisar_xml):  # RN06
    texto = CABECALHO.format(obj="para contratação de Professor Substituto.") + "<p>Área: Informática</p><p>Vagas: 01</p>"
    a = analisar_xml(texto, tipo="Edital de Processo Seletivo")
    assert a.relevante and a.abertura.docencia
    assert a.cargos_ti[0].areas == (Area.TI_GERAL,)


def test_docencia_de_quimica_nao_e_relevante(analisar_xml):  # RN06 (caso negativo)
    texto = CABECALHO.format(obj="para contratação de Professor Substituto.") + "<p>Área: Química e Mineração</p>"
    a = analisar_xml(texto)
    assert a.abertura.eh_abertura and not a.relevante


def test_requisito_de_formacao_em_ti_conta_como_ti(analisar_xml):  # RN06: formação exigida
    texto = (
        "<p>Torna pública a abertura de inscrições do concurso público para provimento de cargos.</p>"
        "<p>Analista Judiciário - Especialidade Apoio</p><p>Diploma de curso superior em Informática</p>"
    )
    assert analisar_xml(texto).relevante


def test_homologacao_que_cita_ti_nao_e_abertura(analisar_xml):
    texto = "<p>Homologar o resultado final do Processo Seletivo Simplificado, Departamento de Computação, Programação de Computadores I.</p>"
    a = analisar_xml(texto, identifica="HOMOLOGAÇÃO DO PROCESSO SELETIVO")
    assert not a.abertura.eh_abertura and not a.relevante


def test_convocacao_de_aprovados_nao_e_abertura(analisar_xml):
    texto = "<p>Convoca os aprovados no concurso público para o cargo de Analista de Sistemas para apresentação de documentos.</p>"
    a = analisar_xml(texto, identifica="EDITAL DE CONVOCAÇÃO", tipo="Edital de Convocação")
    assert not a.relevante


def test_consulta_a_remanescentes_sobre_aprendizado_de_maquina_nao_e_abertura(analisar_xml):
    texto = (
        "<p>Torna pública a presente consulta administrativa aos candidatos remanescentes do concurso público "
        "na área de Aprendizado de Máquina para eventual nomeação.</p>"
    )
    assert not analisar_xml(texto).relevante


def test_extrato_de_contrato_de_ti_nao_e_relevante(analisar_xml):
    texto = "<p>Objeto: contratação de empresa de desenvolvimento de software. Vigência: 12 meses.</p>"
    a = analisar_xml(texto, identifica="EXTRATO DE CONTRATO Nº 3/2026", tipo="Extrato de Contrato")
    assert not a.abertura.eh_abertura and not a.relevante


def test_selecao_de_alunos_de_mestrado_em_computacao_nao_e_oportunidade_de_trabalho(analisar_xml):
    texto = "<p>Torna pública a abertura de inscrições para seleção de alunos do Mestrado em Ciência da Computação.</p>"
    assert not analisar_xml(texto, tipo="Edital de Processo Seletivo").relevante


def test_cargo_com_duas_areas(analisar_xml):  # RN03
    texto = (
        "<p>Torna pública a abertura de inscrições do concurso público para provimento de cargos.</p>"
        "<p>Analista de Segurança da Informação e Banco de Dados</p><p>Graduação</p>"
    )
    areas = analisar_xml(texto).cargos_ti[0].areas
    assert set(areas) == {Area.SEGURANCA, Area.BANCO_DE_DADOS}


def test_cargo_de_ti_sem_area_clara_e_ti_geral(analisar_xml):  # RN04
    texto = (
        "<p>Torna pública a abertura de inscrições do concurso público para provimento de cargos.</p>"
        "<p>Analista - Especialidade Tecnologia da Informação</p><p>Graduação na área</p>"
    )
    assert analisar_xml(texto).cargos_ti[0].areas == (Area.TI_GERAL,)


def test_edital_sem_cargos_no_texto_com_ti_no_cabecalho_gera_aviso_de_baixa_confianca(analisar_xml):  # RN05
    texto = (
        "<p>Torna pública a abertura de inscrições do concurso público para provimento de vagas "
        "na área de Tecnologia da Informação. Os cargos constam do edital completo em site externo.</p>"
    )
    a = analisar_xml(texto)
    assert a.relevante and a.confianca == "baixa" and not a.cargos_detalhados


def test_edital_sem_cargos_e_sem_ti_nao_e_relevante(analisar_xml):
    texto = "<p>Torna pública a abertura de inscrições do concurso público para provimento de vagas. Detalhes no site.</p>"
    assert not analisar_xml(texto).relevante


def test_fragmentos_sao_analisados_juntos(tmp_path, criar_xml):
    from vigia.extracao import agrupar_materias
    from vigia.identificacao import analisar
    from vigia.leitura import ler_diretorio

    criar_xml("p-1.xml", "<p>Torna pública a abertura de inscrições do concurso público para provimento de cargos.</p>", materia="77")
    criar_xml("p-2.xml", "<p>Analista de Redes</p><p>Diploma em Redes de Computadores</p>", materia="77", identifica="", id_artigo="2")
    publicacoes, _ = ler_diretorio(tmp_path)
    [materia] = agrupar_materias(publicacoes)
    a = analisar(materia)
    assert len(materia.publicacoes) == 2 and a.relevante
    assert a.cargos_ti[0].areas == (Area.INFRAESTRUTURA,)

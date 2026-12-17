import pytest

from vigia.classificacao import classificar
from vigia.modelos import Area


def test_uma_area_especifica():
    assert classificar("Analista de Banco de Dados") == (Area.BANCO_DE_DADOS,)


def test_cargo_em_mais_de_uma_area():  # RN03
    areas = classificar("Analista de Segurança da Informação e Infraestrutura de TI")
    assert set(areas) == {Area.SEGURANCA, Area.INFRAESTRUTURA}


def test_ti_sem_area_clara_vira_ti_geral():  # RN04
    assert classificar("Analista - Especialidade Tecnologia da Informação") == (Area.TI_GERAL,)
    assert classificar("Professor de Informática") == (Area.TI_GERAL,)


def test_area_especifica_dispensa_ti_geral():
    areas = classificar("Analista de Tecnologia da Informação - desenvolvimento de sistemas")
    assert areas == (Area.DESENVOLVIMENTO,)


def test_sigla_ti_so_vale_em_maiusculas():
    assert classificar("Analista de TI") == (Area.TI_GERAL,)
    assert classificar("Eu confio em ti") == ()


@pytest.mark.parametrize("texto", [
    "Analista Judiciário - Especialidade Engenharia Civil",
    "Professor Substituto de Química e Mineração",
    "Técnico em Enfermagem",
])
def test_cargo_sem_relacao_com_ti(texto):
    assert classificar(texto) == ()


@pytest.mark.parametrize("texto, esperada", [
    ("Cientista de Dados", Area.DADOS_BI_IA),
    ("Suporte ao usuário de informática", Area.SUPORTE),
    ("Governança de TI", Area.GOVERNANCA),
    ("Arquiteto de Soluções", Area.ARQUITETURA),
    ("Perito em computação forense", Area.AUDITORIA_PERICIA),
    ("Engenheiro de Telecomunicações", Area.TELECOM),
])
def test_demais_areas(texto, esperada):
    assert esperada in classificar(texto)

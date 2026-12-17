"""Classificação de cargos nas áreas de atuação (requisitos, seção 7).

As regras são listas de expressões regulares sobre texto normalizado (minúsculo,
sem acentos). Elas são o ponto de evolução do projeto: refine-as conforme novas
publicações reais forem analisadas. Não é um classificador infalível.

RN03: um cargo pode cair em mais de uma área.
RN04: se o cargo é de TI mas nenhuma área específica casa, vira "TI geral".
"""

import re

from vigia.extracao import normalizar
from vigia.modelos import Area

# Termos que identificam uma área específica.
REGRAS_ESPECIFICAS: dict[Area, list[str]] = {
    Area.DESENVOLVIMENTO: [
        r"desenvolvimento de (software|sistemas|aplicac)", r"desenvolvedor", r"programador",
        r"programacao (de computadores|web|orientada)", r"linguagens? de programacao",
        r"engenharia de software", r"analise e desenvolvimento de sistemas",
        r"analista de sistemas", r"analise de sistemas", r"\bsoftware\b",
    ],
    Area.INFRAESTRUTURA: [
        r"infraestrutura de (ti|tic|tecnologia|redes|servidores)", r"redes de computadores",
        r"administra\w+ de redes", r"sistemas operacionais", r"\bservidores de (rede|dados)",
        r"virtualizacao", r"computacao em nuvem", r"\bcloud\b", r"devops", r"data ?center",
        r"administra\w+ de sistemas",
    ],
    Area.BANCO_DE_DADOS: [
        r"banco(s)? de dados", r"\bsgbd\b", r"administrador de dados", r"modelagem de dados",
    ],
    Area.DADOS_BI_IA: [
        r"ciencia de dados", r"cientista de dados", r"analista de dados", r"engenharia de dados",
        r"business intelligence", r"inteligencia artificial", r"aprendizado (de maquina|profundo)",
        r"machine learning", r"mineracao de dados", r"\bbig data\b", r"analytics",
    ],
    Area.SEGURANCA: [
        r"seguranca (da informacao|cibernetica|computacional|de redes|digital)",
        r"ciberseguranca", r"ciberneti", r"criptografia", r"pentest", r"incidentes de seguranca",
    ],
    Area.SUPORTE: [
        r"suporte (tecnico )?(ao usuario|de ti|de informatica|em informatica|tecnico em (ti|informatica))",
        r"help ?desk", r"atendimento (de|em) (ti|informatica)", r"central de servicos? de ti",
        r"manutencao de (computadores|equipamentos de informatica)", r"tecnico (em|de) informatica",
    ],
    Area.GOVERNANCA: [
        r"governanca de (ti|tic|tecnologia)", r"gestao de (ti|tic|tecnologia da informacao)",
        r"gestao de servicos de ti", r"analise de negocios", r"analista de negocios",
        r"\bitil\b", r"\bcobit\b", r"gerenciamento de projetos de (ti|tic|software)",
        r"planejamento (estrategico )?de (ti|tic|tecnologia da informacao)",
    ],
    Area.ARQUITETURA: [
        r"arquitetura de (software|solucoes|sistemas|tecnologia)",
        r"arquiteto de (software|solucoes|sistemas|tecnologia)",
    ],
    Area.AUDITORIA_PERICIA: [
        r"auditoria de (ti|tic|sistemas|tecnologia)", r"auditor de (ti|sistemas|tecnologia)",
        r"pericia (computacional|em informatica|digital)", r"perito (em )?(computacao|informatica|computacional)",
        r"computacao forense", r"forense digital",
    ],
    Area.TELECOM: [
        r"telecomunicac", r"engenharia de (computacao|telecomunicac|redes de comunicac)",
        r"radiofrequencia", r"engenharia de tecnologia",
    ],
}

# Termos que indicam TI, mas sem apontar uma área específica -> "TI geral" (RN04).
TERMOS_TI_GERAL = [
    r"tecnologia da informacao", r"tecnologias? da informacao e comunicacao", r"informatica",
    r"ciencia da computacao", r"\bcomputacao\b", r"processamento de dados",
    r"sistemas de informacao", r"engenharia de computacao",
]

# Siglas só valem em maiúsculas (evita confundir "ti", "bi", "dba" com outras palavras).
SIGLAS_TI_GERAL = r"\b(TI|TIC|TICs)\b"
SIGLAS_ESPECIFICAS: dict[Area, str] = {
    Area.DADOS_BI_IA: r"\bBI\b",
    Area.BANCO_DE_DADOS: r"\bDBA\b",
}


def classificar(texto: str) -> tuple[Area, ...]:
    """Devolve as áreas do texto; vazio se o texto não for relacionado a TI."""
    norm = normalizar(texto)
    areas = [
        area
        for area, padroes in REGRAS_ESPECIFICAS.items()
        if any(re.search(p, norm) for p in padroes)
        or (area in SIGLAS_ESPECIFICAS and re.search(SIGLAS_ESPECIFICAS[area], texto))
    ]
    if areas:
        return tuple(areas)
    if any(re.search(p, norm) for p in TERMOS_TI_GERAL) or re.search(SIGLAS_TI_GERAL, texto):
        return (Area.TI_GERAL,)
    return ()

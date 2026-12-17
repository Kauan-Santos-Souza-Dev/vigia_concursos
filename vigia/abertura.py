"""Decide se uma publicação é um edital de ABERTURA (concurso/processo seletivo).

Heurística por sinais textuais. Toda decisão guarda os sinais que a motivaram,
para que um humano possa auditá-la. As listas de padrões abaixo são o ponto de
evolução: ajuste-as conforme surgirem falsos positivos/negativos.

Operam sobre texto normalizado (minúsculo, sem acentos).
"""

import re

from vigia.extracao import eh_docencia, normalizar
from vigia.modelos import Abertura, Materia

# Frases que anunciam abertura de inscrições para ocupar cargos/vagas de trabalho.
SINAIS_ABERTURA = [
    r"abertura (das |de )?inscricoes",
    r"(estao|ficam) abertas? as inscricoes",
    r"inscricoes abertas",
    r"torna(m)? publica a abertura",
    r"realizara concurso publico",
    r"concurso publico para (o )?(provimento|preenchimento)",
    r"processo seletivo (simplificado )?(publico )?(para|visando|com vistas)",
    r"selecao publica (simplificada )?para",
    r"periodo de inscri[a-z]+",
]

# Em título/tipo/início do texto, indicam que NÃO é uma abertura (é etapa posterior,
# ato administrativo ou outro tipo de publicação). RF fora de escopo: retificações,
# cronogramas, resultados e convocações.
SINAIS_NAO_ABERTURA = [
    r"homologa", r"resultado", r"convoca", r"retifica", r"gabarito", r"classificacao",
    r"nomeacao", r"prorrogacao", r"cancelamento", r"anulacao", r"revoga", r"suspensao",
    r"consulta (administrativa|aos candidatos)", r"candidatos remanescentes",
    r"extrato de ", r"licitacao", r"pregao", r"dispensa", r"credenciamento",
    r"chamamento", r"chamada publica", r"notificacao", r"intimacao", r"extincao", r"penalidade",
    r"termo aditivo", r"contrato n",
]

# Seleções que não são oportunidade de trabalho (vagas de aluno, estágio...).
# Só valem quando o início do texto não fala em contratação/provimento de cargo.
SINAIS_NAO_TRABALHO = [
    r"selecao de alunos", r"pos-graduacao", r"mestrado", r"doutorado", r"residencia",
    r"estagio", r"residente", r"cursos? de formacao", r"proficiencia", r"avaliacao seriada", r"ingresso nos cursos", r"cursos de graduacao", r"vestibular",
]
SINAIS_TRABALHO = [
    r"provimento (de|dos) cargos?", r"quadro (permanente )?de pessoal",
    r"professor(a)?(\(a\))? (substituto|visitante|temporario)",
    r"contratacao de (professor|servidor|pessoal|temporari|empregado|profissional)",
]

# Mesmo no corpo do texto, estas frases só aparecem em publicações que não são abertura.
SINAIS_NAO_ABERTURA_NO_CORPO = [
    r"consulta administrativa", r"candidatos remanescentes", r"homologa(r|cao)",
    r"prorroga (por|o prazo)", r"torna publico o resultado", r"resultado final", r"torna publica a retificacao",
]

SINAIS_TEMPORARIO = [r"temporari", r"tempo determinado", r"lei n[ºo.]? ?8\.?745", r"professor substituto", r"professor visitante"]
SINAIS_EFETIVO = [r"concurso publico", r"provimento de cargo", r"quadro permanente"]

_TAMANHO_MAX_TITULO = 200
_TAMANHO_CABECALHO = 1500  # caracteres iniciais do texto considerados "cabeçalho"


def _achados(padroes: list[str], texto: str) -> list[str]:
    return [m.group(0) for p in padroes if (m := re.search(p, texto))]


def avaliar_abertura(materia: Materia) -> Abertura:
    cabecalho_bruto = materia.texto[:_TAMANHO_CABECALHO]
    # título e tipo pesam mais: dizem o que a publicação É, não o que ela cita
    # (só linhas curtas: um parágrafo longo no início não é título, é corpo do texto)
    linhas_titulo = [l for l in materia.texto.split("\n")[:3] if len(l) <= _TAMANHO_MAX_TITULO]
    identificacao = normalizar(f"{materia.primeira.tipo} {materia.titulo} " + " ".join(linhas_titulo))
    cabecalho = normalizar(cabecalho_bruto)

    sinais_abertura = _achados(SINAIS_ABERTURA, cabecalho)
    # Sinais negativos pesam no título/tipo (o que a publicação É). No corpo, palavras
    # como "resultado" ou "prorrogável" aparecem em editais normais; só frases fortes valem.
    sinais_contra = _achados(SINAIS_NAO_ABERTURA, identificacao)
    sinais_contra += [s for s in _achados(SINAIS_NAO_ABERTURA_NO_CORPO, cabecalho[:800]) if s not in sinais_contra]
    tem_trabalho = _achados(SINAIS_TRABALHO, cabecalho)
    nao_trabalho = [] if tem_trabalho else _achados(SINAIS_NAO_TRABALHO, identificacao + " " + cabecalho[:800])

    sinais = [f"+ {s}" for s in sinais_abertura] + [f"- {s}" for s in sinais_contra + nao_trabalho]
    eh_abertura = bool(sinais_abertura) and not sinais_contra and not nao_trabalho

    texto_norm = normalizar(materia.texto)
    if _achados(SINAIS_TEMPORARIO, cabecalho) or _achados(SINAIS_TEMPORARIO, texto_norm[:4000]):
        tipo = "temporário"
    elif _achados(SINAIS_EFETIVO, cabecalho):
        tipo = "efetivo"
    else:
        tipo = "não identificado"

    return Abertura(eh_abertura, tipo, eh_docencia(cabecalho_bruto), tuple(sinais))

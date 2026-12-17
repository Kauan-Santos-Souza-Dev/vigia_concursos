"""Apresentação dos resultados no terminal. Só formata; não decide nada."""

from vigia.modelos import Analise, ErroLeitura


def _linha(rotulo: str, valor: str, recuo: str = "  ") -> str:
    return f"{recuo}{rotulo:<11}{valor}"


def formatar_relevante(a: Analise) -> str:
    m, p = a.materia, a.materia.primeira
    arquivos = ", ".join(x.arquivo.name for x in m.publicacoes[:3])
    if len(m.publicacoes) > 3:
        arquivos += f" (+{len(m.publicacoes) - 3})"
    docencia = " · docência" if a.abertura.docencia else ""
    linhas = [
        f"■ {m.titulo}",
        _linha("Órgão:", p.orgao),
        _linha("Tipo DOU:", p.tipo),
        _linha("Seleção:", f"{a.abertura.tipo_selecao}{docencia}"),
        _linha("Data:", f"{p.data}   Confiança: {a.confianca}"),
        _linha("IDs:", f"idMateria={m.id_materia}  id={p.id_artigo}  idOficio={p.id_oficio}"),
        _linha("Link:", p.url),
        _linha("Arquivos:", arquivos),
        "  Cargos de TI:",
    ]
    for c in a.cargos_ti:
        linhas.append(f"    - {c.nome}")
        linhas.append(f"        áreas: {'; '.join(x.value for x in c.areas)}")
    ocultos = len(a.cargos) - len(a.cargos_ti)
    if a.cargos_detalhados and ocultos:
        linhas.append(f"  ({ocultos} outro(s) cargo(s) sem relação com TI omitido(s))")
    if not a.cargos_detalhados:
        linhas.append("  ! Cargos não isolados no texto; classificação inferida do cabeçalho.")
    return "\n".join(linhas)


def formatar_relatorio(
    analises: list[Analise], erros: list[ErroLeitura], total_arquivos: int, detalhar_descartes: bool = False
) -> str:
    relevantes = [a for a in analises if a.relevante]
    aberturas = [a for a in analises if a.abertura.eh_abertura]
    sem_ti = [a for a in aberturas if not a.relevante]
    saida = ["=" * 72, "VIGIA — Oportunidades de TI no DOU", "=" * 72]
    saida += [
        f"Arquivos encontrados:        {total_arquivos}",
        f"Arquivos com erro:           {len(erros)}",
        f"Publicações (idMateria):     {len(analises)}",
        f"Editais de abertura:         {len(aberturas)}",
        f"Relevantes (TI):             {len(relevantes)}",
        "",
    ]
    if relevantes:
        saida += [formatar_relevante(a) + "\n" for a in relevantes]
    else:
        saida.append("Nenhuma oportunidade relacionada a TI encontrada.\n")

    if detalhar_descartes and sem_ti:
        saida.append(f"-- Aberturas sem relação com TI ({len(sem_ti)}) --")
        saida += [f"  · {a.materia.titulo[:60]} | {a.materia.primeira.orgao.split('/')[-1][:40]}" for a in sem_ti]
        saida.append("")
    if erros:
        saida.append(f"-- Arquivos com erro ({len(erros)}) --")
        saida += [f"  ! {e.arquivo.name}: {e.motivo}" for e in erros]
        saida.append("")
    return "\n".join(saida)

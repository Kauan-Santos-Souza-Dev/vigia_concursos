"""Texto puro (sem parse_mode) da notificação do Telegram — RF04."""

from vigia.banco import NotificacaoPendente

LIMITE_TELEGRAM = 4096


def formatar_mensagem(n: NotificacaoPendente) -> str:
    areas = list(dict.fromkeys(a for c in n.cargos for a in c.areas))
    selecao = n.tipo_selecao + (" · docência" if n.docencia else "")

    def montar(mostrar: int) -> str:
        nomes = [c.nome for c in n.cargos[:mostrar]]
        resto = len(n.cargos) - mostrar
        if resto > 0:
            nomes.append(f"(+{resto})")
        linhas = ["Nova oportunidade de TI no DOU", n.titulo, f"Órgão: {n.orgao}", f"Seleção: {selecao}"]
        linhas.append(f"Áreas: {'; '.join(areas) if areas else 'não identificadas'}")
        linhas.append(f"Cargos: {'; '.join(nomes) if nomes else 'não identificados'}")
        if n.confianca == "baixa":
            linhas.append("Atenção: cargos não detalhados no texto; conferir o edital.")
        linhas.append(f"Link: {n.url}")
        return "\n".join(linhas)

    for mostrar in range(len(n.cargos), -1, -1):  # reduz a lista de cargos até caber
        texto = montar(mostrar)
        if len(texto) <= LIMITE_TELEGRAM:
            return texto
    return texto[: LIMITE_TELEGRAM - 1] + "…"

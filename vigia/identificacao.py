"""Une as etapas: abertura -> extração de cargos -> classificação."""

from vigia.abertura import avaliar_abertura
from vigia.classificacao import classificar
from vigia.extracao import extrair_cargos
from vigia.modelos import Analise, Cargo, Materia

_CABECALHO_SEM_CARGOS = 1500  # caracteres usados quando nenhum cargo foi isolado


def analisar(materia: Materia) -> Analise:
    abertura = avaliar_abertura(materia)
    if not abertura.eh_abertura:
        return Analise(materia, abertura)  # não gasta esforço com o que não é abertura

    brutos = extrair_cargos(materia.texto)
    cargos = tuple(
        Cargo(b.nome, classificar(f"{b.nome}\n{b.contexto}"), (b.contexto or b.nome)[:200])
        for b in brutos
    )
    if cargos:
        return Analise(materia, abertura, cargos)

    # Nenhum cargo isolado (ex.: edital que remete a anexos): RN05 manda priorizar o
    # aviso, então classificamos o cabeçalho e marcamos a confiança como baixa.
    cabecalho = materia.texto[:_CABECALHO_SEM_CARGOS]
    areas = classificar(f"{materia.titulo}\n{cabecalho}")
    cargo = Cargo("(cargos não detalhados no texto)", areas, cabecalho[:200])
    return Analise(materia, abertura, (cargo,), cargos_detalhados=False)


def analisar_todas(materias: list[Materia]) -> list[Analise]:
    return [analisar(m) for m in materias]

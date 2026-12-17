# Vigia

Monitorador de concursos e processos seletivos de **Tecnologia da Informação** no Diário Oficial da
União. Esta primeira entrega é local: lê os XMLs da pasta `dados/`, identifica editais de abertura
com oportunidades de TI, classifica os cargos por área e imprime um relatório no terminal.

Fora desta entrega (conforme `docs/requisitos-v1.md`, seção 11): banco de dados, Telegram, coleta
pela internet, agendamento e deduplicação persistente.

## Instalação

Requer Python 3.10+. O programa usa só a biblioteca padrão; o `pytest` é necessário apenas para os testes.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

## Execução

```powershell
python -m vigia                       # processa a pasta dados/
python -m vigia caminho\para\xmls     # outra pasta (busca em subpastas)
python -m vigia --detalhar-descartes  # lista também as aberturas sem relação com TI
```

O relatório traz contadores, depois cada publicação relevante (título, órgão, tipo de seleção,
data, ids, link, arquivos de origem, cargos de TI e áreas) e, por fim, os arquivos com erro.
Código de saída: `0` normal (inclusive sem XMLs), `2` se a pasta não existir.

## Testes

```powershell
python -m pytest
```

Os testes de `tests/test_dados_reais.py` usam `dados/` e são pulados se a pasta não existir.

## Organização

| Módulo | Responsabilidade |
|---|---|
| `vigia/modelos.py` | Estruturas de dados e o enum `Area`. |
| `vigia/leitura.py` | Lê XML -> `Publicacao`. Arquivo inválido vira `ErroLeitura`, sem parar os demais. |
| `vigia/extracao.py` | HTML -> texto; agrupa fragmentos por `idMateria`; extrai candidatos a cargo. |
| `vigia/abertura.py` | Decide se a publicação é um edital de **abertura** (e se é temporário/efetivo/docência). |
| `vigia/classificacao.py` | Associa texto a áreas (regras em listas de regex). |
| `vigia/identificacao.py` | Orquestra: abertura -> cargos -> classificação -> `Analise`. |
| `vigia/relatorio.py` | Formata o relatório. |
| `vigia/__main__.py` | Linha de comando. |

Fluxo: `ler_diretorio` -> `agrupar_materias` -> `analisar` (por publicação) -> `formatar_relatorio`.

Uma publicação é **relevante** quando é abertura **e** tem ao menos um cargo de TI (RN01). Os cargos
sem relação com TI são extraídos, mas omitidos do relatório. Análises sem cargos isolados recebem
confiança `baixa` (ver abaixo).

A análise dos XMLs e a conclusão sobre `id` / `idMateria` / `idOficio` estão em
[docs/analise-xmls.md](docs/analise-xmls.md).

## Limitações conhecidas

Tudo aqui é **heurística por regras** — nenhuma parte é um classificador infalível. As regras estão em
listas no topo de `abertura.py` e `classificacao.py`, justamente para serem refinadas.

- **Validado com um único dia de DOU.** Só um edital de TI real apareceu (TRT-23). Os demais cenários
  (docência de Informática, temporário de TI, multi-área) são verificados apenas com fixtures sintéticas.
- **Detecção de abertura** depende de frases (`abertura de inscrições`, `processo seletivo … para`…) e de
  sinais negativos no título (`homologação`, `resultado`, `convocação`, `retificação`…). Pode errar
  quando o título é genérico (`EDITAL`) ou quando uma publicação mistura abertura com outro ato.
  **Retificações que reabrem inscrições são tratadas como não-abertura** (fora do escopo da v1).
- **Seleções que não são trabalho** (mestrado/doutorado, residência, estágio, cursos, vestibular) são
  descartadas por palavras-chave. Estágio e residência de TI **não** são tratados como oportunidade — a
  decisão de incluí-los cabe ao dono dos requisitos.
- **Extração de cargos** busca linhas que começam com nomes de cargo conhecidos (Analista, Técnico,
  Professor…), `Cargo: …` e rótulos de docência (`Área:`, `Departamento`, `Disciplina`). Cargos com
  outros nomes, ou escritos em prosa, não são isolados. Se nenhum cargo for isolado, o **cabeçalho** (1.500
  caracteres) é classificado e a confiança fica `baixa`.
- **Não varre o texto inteiro atrás de "informática"**: concursos costumam ter "Noções de Informática" no
  conteúdo programático, o que geraria falso positivo em quase todo edital. O custo: um cargo de TI que o
  extrator não isolou pode passar despercebido (risco para RNF/sinal de sucesso). Candidato a decisão.
- **Editais curtos** remetem o detalhamento a sites externos; sem acesso a ele, só se classifica o que está no DOU.
- **Classificação por área** usa termos literais; termos novos ou grafias incomuns caem em "TI geral" ou
  ficam de fora. A classificação é feita sobre o nome do cargo e uma linha de contexto (requisito).
- **`ElementTree`** da biblioteca padrão não é endurecida contra XML malicioso; aceitável para XML do DOU, a
  revisar quando houver coleta pela internet.

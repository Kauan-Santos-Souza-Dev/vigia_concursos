# Vigia

Monitorador de concursos e processos seletivos de **Tecnologia da Informação** no Diário Oficial da
União. Lê os XMLs da pasta `dados/`, identifica editais de abertura com oportunidades de TI,
classifica os cargos por área, imprime um relatório, **grava as publicações relevantes em SQLite** e
**avisa pelo Telegram**.

Fora do escopo por enquanto: coleta pela internet, agendamento e registro de verificações (RF06/RNF03).

## Instalação

Requer Python 3.10+. O programa usa só a biblioteca padrão; o `pytest` é necessário apenas para os testes.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

## Configuração (Telegram)

O token e o chat id vêm **só de variáveis de ambiente** — nunca de código, log ou Git. Crie um bot com o
@BotFather, mande uma mensagem a ele e descubra seu chat id (ex.: `getUpdates`). Copie
`.env.example` para `.env` (já ignorado pelo Git) e preencha:

```
VIGIA_TELEGRAM_TOKEN=123456:ABC...
VIGIA_TELEGRAM_CHAT_ID=123456789
VIGIA_DB=vigia.db            # opcional
```

O programa **não lê o `.env` sozinho** (evita parser próprio ou dependência). Carregue-o antes de rodar:

```powershell
Get-Content .env | Where-Object { $_ -match '^\s*[^#=\s]+=' } | ForEach-Object {
    $n, $v = $_ -split '=', 2; Set-Item "Env:$($n.Trim())" $v.Trim() }
```

Sem as duas variáveis, o Vigia grava no banco normalmente, mas imprime em destaque (e repete no resumo)
**"Telegram não configurado, envio ignorado"**; as notificações ficam pendentes.

## Execução

```powershell
python -m vigia                       # processa a pasta dados/
python -m vigia caminho\para\xmls     # outra pasta (busca em subpastas)
python -m vigia --detalhar-descartes  # lista também as aberturas sem relação com TI
python -m vigia --banco outro.db      # outro arquivo SQLite (padrão: $VIGIA_DB ou vigia.db)
```

O relatório traz contadores, depois cada publicação relevante (título, órgão, tipo de seleção,
data, ids, link, arquivos de origem, cargos de TI e áreas) e, por fim, os arquivos com erro.
Depois vem o **resumo da execução**: novas, já conhecidas, enviadas e pendentes (cada uma com a idade;
`⚠` para as de mais de 24 h).
Código de saída: `0` normal (inclusive sem XMLs e com falhas de envio), `1` se alguma publicação não
pôde ser gravada, `2` se a pasta não existir.

## Persistência e notificações

- **Tabelas:** `publicacoes` (chave única), `cargos` (com `evidencia`), `classificacoes` (cargo × área) e
  `notificacoes` (`pendente`/`enviada`, `tentativas`, `ultimo_erro`). `PRAGMA foreign_keys = ON` em toda
  conexão. Só cargos de TI são gravados.
- **Dedupe:** a chave é escolhida em **um único lugar**, `vigia/chave.py` (hoje `dou:idMateria:<id>`).
  O `idMateria` ainda não foi validado em várias datas (ver `docs/analise-xmls.md`).
- **Atomicidade:** publicação + cargos + classificações + notificação pendente são gravados numa única
  transação; erro = rollback, sem publicação pela metade.
- **Envio (at-least-once):** só vira `enviada` depois de a API responder `ok: true`. Falha de envio deixa a
  notificação `pendente`, soma `tentativas` e guarda `ultimo_erro`; não há limite de tentativas e a execução
  continua. Toda execução reenvia **todas** as pendentes, inclusive de execuções anteriores.
  **Duplicata aceita:** se o Telegram receber a mensagem mas o registro da conclusão falhar (queda, disco
  cheio), a notificação continua pendente e será reenviada — o usuário pode receber a mesma mensagem duas vezes.
- **Timeout** de 10 s em toda chamada HTTP (`urllib`, sem dependências). Erros são higienizados: o token nunca
  é impresso nem gravado.
- O arquivo `*.db` e o `.env` estão no `.gitignore`.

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
| `vigia/chave.py` | Única função que define a chave de deduplicação. |
| `vigia/banco.py` | Esquema SQLite, transações, consultas de notificações. |
| `vigia/telegram.py` | Interface `ClienteTelegram` e implementação HTTP (`urllib`). |
| `vigia/mensagem.py` | Texto puro da notificação (RF04). |
| `vigia/config.py` | Variáveis de ambiente. |
| `vigia/execucao.py` | Persistir -> enviar pendentes -> resumo. |
| `vigia/__main__.py` | Linha de comando. |

Fluxo: `ler_diretorio` -> `agrupar_materias` -> `analisar` (por publicação) -> `formatar_relatorio` -> `executar` (gravar, enviar, resumir).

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

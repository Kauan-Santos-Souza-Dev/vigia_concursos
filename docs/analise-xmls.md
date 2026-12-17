# Análise dos XMLs reais do DOU (Seção 3)

Conjunto analisado: `dados/2026-12-16-DO3/` — edição de 16/12/2026. 2.690 arquivos XML
(mais 2 imagens `.jpg`, referenciadas em `<Midias>`, que o Vigia ignora).
Esta análise responde às questões em aberto da seção 12 dos requisitos. É baseada em **um único
dia**; conclusões sobre estabilidade ao longo do tempo precisam ser confirmadas com outras datas.

## Estrutura

Todos os arquivos têm a mesma forma, sem variação de elementos: `<xml><article …><body>` com
`Identifica`, `Data`, `Ementa`, `Titulo`, `SubTitulo`, `Texto` e `Midias`. Arquivos começam com BOM UTF-8.
Todos foram lidos sem erro.

- **Conteúdo útil:** quase só em `Identifica` (título) e `Texto` (HTML dentro de CDATA).
  `Ementa`, `Titulo`, `SubTitulo` e `Data` vieram vazios.
- **`artType` não é confiável para decidir relevância.** Editais de seleção aparecem como `Edital`,
  `Edital de Processo Seletivo`, `Edital de Concurso Público`, mas também como `Extrato` (UFMG) e
  `Retificação`; extratos de contrato aparecem como `Edital`. O Vigia usa `artType` só como um sinal entre vários.
- **Predomínio de ruído:** a edição trouxe 2.644 publicações; a maioria é contrato, aditivo, licitação,
  convênio e notificação. Só ~16 são aberturas de seleção para trabalho (Seção 3 de um dia).
- **Publicações longas são divididas em vários arquivos** (nome `…_<idMateria>-<n>.xml`): 9
  publicações, 55 arquivos. Só o fragmento 1 tem `Identifica`; os demais têm esse campo vazio. O
  concurso do TRT-23 (6 arquivos, ~280 mil caracteres) tem a lista de cargos espalhada neles. Por isso o
  Vigia **agrupa por `idMateria` antes de analisar**.
- **Cargos aparecem em tabelas HTML** e, às vezes, com a célula quebrada em duas linhas
  (`Técnico Judiciário - Área Apoio Especializado -` / `Especialidade Tecnologia da Informação`).
- **Editais curtos dependem de páginas externas.** 13 das 16 aberturas têm menos de 2.000 caracteres,
  e todas citam site/endereço eletrônico. Em geral informam área, vagas e período, mas o edital
  completo (requisitos, atribuições) fica fora do DOU. Para docência, a "Área" costuma estar no
  texto; para cargos administrativos extensos, o DOU traz a tabela completa (caso do TRT-23).

## Identificadores: `id`, `idMateria`, `idOficio`

| Atributo | Arquivos | Valores distintos | Comportamento observado |
|---|---|---|---|
| `id` | 2.690 | 2.690 | Único por **arquivo**. Os fragmentos de uma mesma publicação têm `id` diferentes (52678233, 52678236, 52678239…). |
| `idMateria` | 2.690 | 2.644 | Igual em todos os fragmentos de uma publicação; coincide com o número no nome do arquivo. Distintos por publicação. |
| `idOficio` | 2.690 | 2.157 | **Compartilhado por publicações diferentes**: 178 valores se repetem, um deles em 38 publicações (21 órgãos distintos). |

**Conclusão:** `idMateria` é o que melhor representa **uma publicação**. `id` identifica o arquivo
(fragmento), então usá-lo geraria uma notificação por fragmento. `idOficio` identifica o ofício/envio
de origem, que pode trazer várias publicações, então usá-lo descartaria publicações distintas como se
fossem repetidas.

**Ressalvas** (por isso não foi implementada deduplicação): (1) não sabemos se `idMateria` permanece o
mesmo se o DOU reprocessar ou republicar a matéria; (2) um dia de dados não prova unicidade entre dias;
(3) uma retificação provavelmente recebe novo `idMateria`, mas isso não foi observado. Recomenda-se
validar com mais edições antes de fixar a chave de deduplicação (RF05).

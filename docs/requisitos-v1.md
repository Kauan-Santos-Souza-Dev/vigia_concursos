# Vigia — Requisitos da versão 1

**Versão do documento:** 1.1 — proposta de atualização  
**Data:** 17 de dezembro de 2026

## 1. Problema e usuário

Acompanhar concursos públicos de TI exige consultar fontes repetidamente, e é fácil perder uma abertura de inscrições.

O primeiro usuário do Vigia é o próprio responsável pelo projeto. A versão 1 será desenvolvida inicialmente para uso individual.

## 2. Objetivo e sinal de sucesso

O Vigia deve monitorar o Diário Oficial da União (DOU), identificar publicações de abertura de concursos e processos seletivos com oportunidades relacionadas à Tecnologia da Informação (TI), classificá-las por área de atuação e enviar avisos pelo Telegram.

O sinal de sucesso é que as aberturas relevantes publicadas no DOU cheguem ao usuário em até 24 horas, sem necessidade de consulta manual recorrente. Na conferência manual semanal, nenhuma publicação relevante deve ter ficado de fora.

## 3. Escopo da versão 1

### Incluído

- Monitoramento do DOU, inicialmente da Seção 3.
- Identificação de editais de abertura de concursos públicos e processos seletivos com oportunidades relacionadas a TI.
- Inclusão de seleções efetivas, temporárias e oportunidades de docência relacionadas a TI.
- Identificação dos cargos e classificação por área de atuação, conforme as informações disponíveis na publicação.
- Envio de notificações pelo Telegram.
- Persistência das publicações identificadas e controle de notificações para evitar reprocessamento desnecessário.
- Registro e comunicação de falhas na verificação da fonte.

### Fora do escopo desta versão

- Filtros personalizados por área, nível ou tipo de seleção.
- Acompanhamento de etapas posteriores do concurso, como retificações, cronogramas, resultados e convocações.
- Monitoramento de fontes diferentes do DOU.
- Suporte a vários usuários.
- Interface web ou aplicativo próprio.

## 4. Requisitos funcionais

O sistema deve:

- **RF01 — Verificar a fonte:** consultar automaticamente o DOU, inicialmente a Seção 3.
- **RF02 — Identificar oportunidades relevantes:** identificar publicações de abertura de concursos ou processos seletivos que contenham ao menos uma oportunidade relacionada a TI, incluindo seleções efetivas, temporárias e de docência.
- **RF03 — Classificar oportunidades:** classificar os cargos identificados nas áreas de atuação definidas neste documento. Um cargo pode pertencer a mais de uma área.
- **RF04 — Notificar o usuário:** enviar pelo Telegram um aviso contendo, quando disponíveis, a identificação da publicação, o tipo de seleção, os cargos ou áreas identificados e o link para a publicação no DOU.
- **RF05 — Controlar notificações:** manter o registro das notificações e não criar um novo envio para uma publicação cujo envio já tenha sido registrado como concluído. Notificações pendentes devem continuar elegíveis para novas tentativas.
- **RF06 — Comunicar falhas de verificação:** informar ao usuário quando uma tentativa de consulta ao DOU falhar, distinguindo uma falha de consulta de uma consulta concluída sem encontrar publicações relevantes.

## 5. Requisitos não funcionais

- **RNF01 — Prazo de notificação:** uma publicação relevante deve gerar uma notificação em até 24 horas após sua publicação no DOU, considerando que a fonte esteja disponível e que os serviços necessários ao processamento e ao envio estejam operacionais.
- **RNF02 — Continuidade diante de falhas:** a falha ao processar um arquivo não deve impedir o processamento dos demais arquivos da mesma execução.
- **RNF03 — Rastreabilidade:** o sistema deve manter informações suficientes para identificar quando uma verificação ocorreu, qual foi seu resultado e, em caso de falha, qual erro foi observado.

## 6. Regras de negócio

- **RN01:** a existência de pelo menos uma oportunidade relacionada a TI torna a publicação relevante, independentemente da quantidade total de vagas, do cargo ou do nível de formação exigido.
- **RN02:** processos seletivos temporários também são relevantes.
- **RN03:** um cargo pode pertencer a mais de uma área de atuação.
- **RN04:** um cargo relacionado a TI que não possa ser classificado com clareza em uma área específica deve ser classificado como **TI geral**.
- **RN05:** em caso de dúvida razoável sobre a relação de uma oportunidade com TI, o sistema deve priorizar gerar um aviso em vez de descartar a publicação.
- **RN06:** oportunidades relacionadas a TI são relevantes tanto quando TI constitui a atividade exercida quanto quando constitui a área de conhecimento ou formação exigida. Isso inclui oportunidades de docência em disciplinas ou áreas relacionadas a TI.

## 7. Áreas de atuação

1. Desenvolvimento de software e sistemas.
2. Infraestrutura, redes e operações.
3. Banco de dados.
4. Ciência de dados, BI e Inteligência Artificial.
5. Segurança da informação e cibernética.
6. Suporte técnico e atendimento de TI.
7. Governança, gestão e análise de negócios de TI.
8. Arquitetura de software e soluções.
9. Auditoria de TI e perícia computacional.
10. Telecomunicações e engenharia de tecnologia.
11. TI geral — cargos relacionados a TI sem área específica claramente identificável.

A lista de termos, expressões e critérios usados para associar cargos às áreas deverá ser refinada e documentada durante a análise de publicações reais. A classificação poderá evoluir sem alterar o princípio das regras RN03 e RN04.

## 8. Regras de confiabilidade e notificações

### 8.1 Identificação de publicações

O sistema deve utilizar um identificador estável da publicação fornecido pela fonte, quando sua estabilidade e unicidade forem confirmadas. Não se deve gerar um identificador novo a cada captura para representar uma publicação que já existe no DOU.

Os atributos `id`, `idMateria` e `idOficio` foram observados em um XML real e são candidatos a identificador. A escolha definitiva depende da validação com outros arquivos e de confirmação de seu comportamento.

### 8.2 Garantia de envio

A estratégia escolhida é **at-least-once (pelo menos uma vez)**.

O sistema deve registrar a notificação como concluída somente depois de receber confirmação de sucesso do serviço de envio. Se o envio falhar, ou se o processo não conseguir registrar a conclusão, a notificação deve permanecer elegível para nova tentativa.

Essa estratégia prioriza não perder avisos, mas admite a possibilidade de uma mensagem duplicada em situações como uma queda do programa depois de o Telegram receber a mensagem e antes de o sistema registrar a conclusão.

Portanto, a garantia não é de entrega exatamente uma vez. A entrega depende de novas tentativas e da eventual disponibilidade do serviço externo.

### 8.3 Verificações da fonte

Uma consulta concluída com sucesso e sem publicações relevantes não deve ser tratada como falha. Uma falha de acesso, download ou processamento que impeça concluir a verificação deve ser registrada como falha e comunicada ao usuário.

Cada tentativa de verificação deverá poder ser distinguida das publicações encontradas durante essa tentativa.

## 9. Critérios de aceitação

|Requisito/regra|Dado que|Quando|Então|
|---|---|---|---|
|RF02 / RN01|Um edital de abertura tem 40 vagas e apenas uma é de analista de sistemas|O sistema processa a publicação|A publicação é considerada relevante e gera uma notificação|
|RF02 / RN02|Uma publicação anuncia processo seletivo temporário para uma oportunidade de TI|O sistema processa a publicação|A publicação é considerada relevante|
|RF02 / RN06|Uma seleção para professor substituto de Química não apresenta oportunidade relacionada a TI|O sistema processa a publicação|A publicação não é considerada relevante por esse motivo|
|RF02 / RN06|Uma seleção para professor substituto de Informática anuncia abertura de inscrições|O sistema processa a publicação|A publicação é considerada relevante|
|RF05|Uma publicação já teve seu envio registrado como concluído|O sistema encontra a mesma publicação em uma verificação posterior|Não é criado um novo envio para essa publicação|
|RF05|Uma notificação ainda está pendente porque o envio falhou|O sistema executa uma nova tentativa|O sistema tenta enviar novamente e só registra a conclusão após confirmação de sucesso|
|RF06|A consulta ao DOU falha antes de ser concluída|A tentativa termina|A falha é registrada e o usuário é informado|
|RF06|A consulta ao DOU é concluída com sucesso, mas não encontra publicação relevante|A tentativa termina|A verificação é registrada como bem-sucedida, sem gerar alerta de falha|
|RN04|Um cargo relacionado a TI não pode ser associado com clareza a uma área específica|O sistema classifica o cargo|O cargo recebe a classificação TI geral|
|RN03|Um cargo possui atribuições que correspondem a duas áreas|O sistema classifica o cargo|O cargo pode receber as duas classificações|

## 10. Evidências e limitações conhecidas da fonte

Foi analisado um XML real da Seção 3 do DOU. O exemplo continha:

- Um elemento `article` com atributos como `id`, `idMateria`, `idOficio`, `pubDate`, `pubName`, `artType` e `pdfPage`.
- O título ou identificação da publicação em `body/Identifica`.
- O conteúdo principal em `body/Texto`, com HTML incorporado em uma seção CDATA.
- Informações sobre a oportunidade no texto, como a expressão de abertura de inscrições e a descrição da área.

O exemplo analisado era um processo seletivo para professor de Química e Mineração. Ele serve como caso negativo para a identificação de oportunidades de TI.

Um único XML não permite concluir que todos os editais tragam os cargos e requisitos integralmente no texto publicado no DOU. Alguns podem remeter a anexos ou páginas externas. Essa limitação deve ser investigada durante a validação com dados reais.

## 11. Estratégia de desenvolvimento

O desenvolvimento será incremental, organizado em entregas funcionais de escopo significativo. Cada entrega deverá atravessar as partes necessárias do sistema para produzir um resultado utilizável, evitando fragmentar excessivamente uma funcionalidade em tarefas técnicas isoladas.

Após cada entrega, serão realizadas revisão da solução, análise dos testes, validação dos critérios de aceitação e avaliação das decisões técnicas. Mudanças de regras de negócio ou decisões arquiteturais relevantes deverão ser discutidas e registradas antes de serem incorporadas.

A primeira entrega será um processamento local de XMLs reais do DOU para identificar e apresentar publicações de abertura relacionadas a TI. Ela não incluirá banco de dados, integração com Telegram, coleta automática pela rede ou agendamento.

## 12. Questões em aberto

- Confirmar qual atributo do XML do DOU oferece o identificador mais adequado e estável para deduplicação.
- Investigar a variação estrutural entre XMLs de publicações diferentes.
- Verificar em que proporção os cargos, requisitos e áreas aparecem no próprio XML e quando dependem de anexos ou páginas externas.
- Refinar os termos e critérios de classificação para cada área de atuação.
- Definir os detalhes operacionais de agendamento e frequência de consulta, preservando o requisito de notificação em até 24 horas.
- Definir a política de retenção dos XMLs, registros de verificação, publicações e notificações.

## 13. Decisões registradas

- **Canal de notificação:** Telegram.
- **Fonte inicial:** DOU, Seção 3.
- **Escopo de oportunidades:** efetivas, temporárias e de docência relacionadas a TI.
- **Estratégia de entrega:** at-least-once, aceitando a possibilidade de notificações duplicadas em situações de falha.
- **Estratégia de desenvolvimento:** entregas funcionais incrementais, com revisão e estudo após cada entrega.
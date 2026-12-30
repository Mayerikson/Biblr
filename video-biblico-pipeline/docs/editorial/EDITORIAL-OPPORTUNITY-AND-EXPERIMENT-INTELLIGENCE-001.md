# Editorial Opportunity & Experiment Intelligence 001

**Status:** especificação de fundação e primeiro contrato puro implementado para o MVP 2; sem integração ao runtime de produção nesta PR.
**Data:** 2026-12-19.
**Owner:** Founder.
**WIP:** parte da entrega canônica `BIBLR-MVP2-MOTION-001`; não abre uma segunda entrega.
**Orçamento incremental:** R$ 0.
**Referências:** [auditoria global](../historico/GLOBAL-INTELLIGENCE-AUDIT-2026-12-19.md), [encerramento MVP 1 / plano MVP 2](../planos-antigos/MVP1-CLOSURE-MVP2-PLAN.md), [Market Benchmark Intelligence — PR #149](https://github.com/Mayerikson/Biblr/pull/149).

## 1. Decisão de produto

O Biblr terá um motor editorial com **dois modos equivalentes de avaliação**:

1. **Descoberta automática:** encontra e ordena oportunidades editoriais a partir de sinais internacionais, pesquisa factual, momento, concorrência e capacidade de produção.
2. **Ideia do proprietário:** recebe um tema escolhido pelo Founder — esteja ou não em alta — e produz um parecer fundamentado. O sistema pode recomendar produzir, testar em escala pequena, pesquisar mais, aguardar uma janela ou não recomendar, explicando os motivos e os dados ausentes.

O segundo modo é obrigatório. O motor não pode pressupor que todas as boas pautas virão de tendências nem bloquear uma escolha do proprietário. Um override humano fica registrado como decisão, não como evidência de que a hipótese estava correta.

**O objetivo não é prometer viralização.** É reduzir decisões cegas, identificar oportunidades, explicitar incerteza, testar hipóteses e aprender com resultados observados.

### 1.1 Aprovação do owner — 20/12/2026

O owner aprovou expressamente o conselheiro editorial de duas vias e a
experimentação, como parte da entrega ativa, **sem interromper a coleta M2-01B**.
A prioridade imediata continua a integração e homologação de fontes gratuitas;
não há segundo motor, nova frente, escolha definitiva de tema ou autorização
implícita de produção/publicação.

Critérios de aceite do MVP 2, na sequência M2-01C e ciclo mínimo de M2-06:

- Descobrir e recomendar oportunidades com razões, fatos, lacunas, confiança,
  cobertura, custo/viabilidade e evidências; comparar em bases equivalentes.
- Receber livremente um tema proposto pelo owner, inclusive fora do ranking,
  usando o mesmo avaliador e registrando condições que alterariam o parecer.
- Permitir comparação explícita com as recomendações automáticas. O owner pode
  aceitar, revisar, pedir mais pesquisa ou contrariar a recomendação. O parecer
  é consultivo; override não elimina gates de direitos, segurança, custo ou
  aprovação editorial/publicação, nem transforma hipótese em fato.
- Registrar antes da produção a avaliação versionada, a decisão/justificativa
  humana, a hipótese falsificável, a métrica e a janela. Registrar depois os
  resultados permitidos ou falta de dados; comparar previsão, decisão e resultado
  com limitações, incluindo casos em que a opção humana supera a recomendação.
- Preservar INSUFFICIENT_DATA e a distinção entre demanda, atenção, cobertura,
  viabilidade e confiança. Não inventar ranking, desempenho ou probabilidade.

O ciclo mínimo de decisão/hipótese/resultado pertence ao MVP 2. A calibração
automática de pesos, otimização avançada, estimativas probabilísticas e gestão
avançada de A/B ficam no roadmap futuro (P2), condicionadas a histórico
comparável, qualidade de evidência, termos das plataformas e aprovação aplicável.
Não implementar essas capacidades nesta etapa de coleta. Reutilizar os contratos
da seção 3, sem nova base ou serviço.

## 2. Separação de conceitos que não podem ser confundidos

| Conceito | Pergunta | Saída |
|---|---|---|
| Sinal de demanda | Há procura/interesse observável? | Métrica original por fonte, país e período |
| Momentum | O interesse está acelerando, estável ou caindo? | Variação dentro da mesma série comparável |
| Atenção/engajamento | Há conversa, compartilhamento ou consumo observável? | Métricas específicas por plataforma |
| Fit editorial | O tema combina com o público, identidade e formato do canal? | Avaliação editorial justificada |
| Lacuna competitiva | Já existem muitas produções equivalentes? Há abordagem pouco explorada? | Mapa de concorrência e oportunidade de diferenciação |
| Viabilidade | Podemos produzir com qualidade, fontes, direitos, prazo e orçamento disponíveis? | Gate técnico/editorial |
| Confiança da evidência | Quão completas, recentes e corroboradas são as fontes? | Grau separado de confiança e cobertura |
| Risco | Há risco factual, jurídico, de direitos, segurança, sensibilidade ou reputação? | Alertas e bloqueios específicos |
| Resultado | O que aconteceu depois do teste/publicação? | Observações e métricas originais por plataforma |

Uma tendência de busca não comprova interesse em assistir a um documentário. Visualizações de terceiros não provam que o público do Biblr responderá da mesma forma. Volume de notícias não é volume de busca. Um assunto popular não é automaticamente uma boa pauta.

## 3. Arquitetura funcional

```text
Source Registry
  ├─ Search / Trends
  ├─ News / Events
  ├─ Communities / Social listening
  ├─ Knowledge / Pageviews
  └─ Platform-native analytics (isolated where required)
          |
          v
Source-specific adapters
          |
          v
Canonical Topic Registry
  ├─ topic_id
  ├─ aliases by language and market
  ├─ entities / disambiguation
  └─ query provenance
          |
          v
Evidence & Signal Store
  ├─ original metric + unit
  ├─ geo + locale + period
  ├─ provenance + hash
  ├─ confidence + coverage
  └─ rights / terms / quota
          |
          v
Editorial Opportunity Evaluator
  ├─ automatic discovery
  └─ owner-selected topic assessment
          |
          v
Decision Card + Ranked Shortlist
          |
          v
Hypothesis / Experiment Planner
          |
          v
Production -> review -> authorized publication
          |
          v
Outcome log -> calibration -> next cycle
```

Reutilizar o Research Store, Trend Intelligence, Alert Intelligence, Global Topic Intelligence, perfis editoriais, localization e os contratos existentes. Não criar segundo banco, novo agente coordenador, outro motor de ingestão ou serviço de publicação para esta capacidade.

## 4. Score de oportunidade — não é probabilidade de viralizar

### 4.1 Índice consultivo inicial

O score de oportunidade pode ser apresentado em escala 0–100, com pesos iniciais abaixo. Os pesos são parâmetros versionados e deverão ser calibrados; não são uma lei estatística nem uma previsão de views.

| Dimensão | Peso inicial | Evidência possível |
|---|---:|---|
| Demanda/interesse observável | 20 | Trends e fontes de procura, sempre por mercado e série |
| Crescimento e momentum | 15 | Inclinação/variação temporal dentro da mesma fonte, mercado e escala |
| Sinais de atenção/engajamento | 15 | Comunidades e plataformas com acesso permitido; métricas separadas por fonte |
| Adequação ao público e identidade editorial | 15 | Perfil editorial, dados próprios permitidos e revisão humana |
| Originalidade e lacuna de abordagem | 10 | Análise de conteúdos existentes, perguntas ainda pouco respondidas e ângulo narrativo |
| Concorrência/saturação | 10 | Densidade e atualidade de produções comparáveis, sem inferir audiência |
| Janela temporal/sazonalidade | 5 | Calendário, evento, recorrência histórica comparável |
| Viabilidade de produção | 5 | Tempo, ferramentas, personagens, cenas, orçamento e direitos |
| Viabilidade factual | 5 | Fontes primárias, corroboracão, claims e possibilidade de revisão |

### 4.2 Três saídas independentes

Nunca esconder tudo em uma nota única. Cada candidato apresenta:

- **Opportunity Score:** atratividade editorial estimada, quando houver dados suficientes.
- **Evidence Confidence / Coverage:** qualidade, atualidade, diversidade e quantidade de evidências; deve permanecer explícita e separada do score.
- **Risk & Feasibility:** riscos e gates de direitos, factualidade, produção, custos, segurança e prazo.

Se faltar evidência para dimensões essenciais, o resultado é `INSUFFICIENT_DATA`; não preencher lacunas com zero, inferência silenciosa ou nota artificial. O sistema pode exibir uma faixa provisória ou apenas dimensões observadas, mas deve explicar o cálculo e a cobertura.

### 4.3 Comparabilidade

- Comparar séries do mesmo provedor, mercado, termo e período/granularidade.
- Não somar diretamente índices normalizados 0–100 de países, consultas ou exportações independentes.
- Não somar métricas de provedores diferentes como se tivessem a mesma unidade.
- Manter métrica original, unidade, período e método de transformação.
- Ranking internacional deve usar posições/percentis ou tendências normalizadas dentro de cada mercado, com método documentado; nunca somar os valores brutos.
- A pontuação editorial só usa sinais externos cuja licença, termos e política permitam essa finalidade.

### 4.4 Probabilidade de sucesso

Na primeira versão, **não exibir “73% de chance de viralizar” ou qualquer probabilidade numérica inventada**. Sem histórico suficiente de produções comparáveis do próprio canal, o sistema deve dizer “potencial promissor”, “incerto” ou “baixo suporte de evidência”, sempre com explicação.

Uma estimativa probabilística só poderá ser considerada depois de:
1. existir histórico suficiente de vídeos comparáveis;
2. haver definição estável de sucesso por formato e objetivo;
3. registrar previsões antes do resultado;
4. medir calibração, erro e intervalos de incerteza em validação temporal;
5. verificar se o uso dos dados da plataforma é permitido.

Mesmo então, apresentar calibração e intervalo, nunca promessa de viralização.

## 5. Parecer para um tema escolhido pelo proprietário

Entrada mínima: tema ou pergunta. Contexto opcional: país/idioma, público, formato, duração, data desejada e objetivo.

O relatório deve incluir:

1. **Resumo da oportunidade:** o que é o tema e por que pode interessar.
2. **Demanda e momentum:** por país/idioma/período, sem confundir ausência de dado com interesse zero.
3. **Público e fit:** quem pode se interessar e quais premissas ainda não foram verificadas.
4. **Concorrência:** produções comparáveis, saturação, lacunas e abordagens já exploradas.
5. **Ângulo editorial:** a história, conflito, pergunta ou perspectiva diferenciadora.
6. **Viabilidade factual:** fontes primárias, controvérsias, claims e pontos que exigem revisão.
7. **Viabilidade audiovisual:** personagens, cenas, continuidade, animação, recursos e esforço.
8. **Riscos e limitações:** direitos, sensibilidade, reputação, custos e dados ausentes.
9. **Decisão recomendada:** `RECOMMEND`, `TEST_SMALL`, `RESEARCH_MORE`, `WAIT_FOR_WINDOW`, `DO_NOT_RECOMMEND` ou `INSUFFICIENT_DATA`.
10. **Condições para mudar o parecer:** que evidência ou mudança de ângulo tornaria o tema mais forte.

`DO_NOT_RECOMMEND` é consultivo, não veto. O proprietário pode produzir mesmo assim; o sistema registra o override e a hipótese que será testada.

## 6. Hipóteses e testes A/B

Toda experiência deve começar com uma afirmação falsificável, não com “vamos ver se viraliza”.

### Contrato mínimo do experimento

- `experiment_id`, tópico e versão da avaliação;
- hipótese e mecanismo esperado;
- público/mercado/idioma e formato;
- variável independente (o que muda);
- controle e variante(s);
- métrica primária e métricas de proteção;
- diferença mínima que justificaria uma decisão;
- duração/janela e critério de amostra suficiente;
- regra de parada e fatores de confusão conhecidos;
- decisão pré-registrada;
- resultado observado, dados ausentes e aprendizado;
- responsável e aprovação humana aplicável.

### Exemplos válidos

- Comparar duas abordagens de título/thumbnail em uma ferramenta nativa de experimento da plataforma, quando disponível.
- Testar dois hooks narrativos em amostras comparáveis de revisão externa, identificando o resultado como qualitativo se a amostra for pequena.
- Comparar dois enquadramentos editoriais em um piloto curto, alterando uma variável por vez.
- Testar uma versão explicativa versus uma narrativa centrada em personagem, mantendo duração e qualidade de produção tão comparáveis quanto possível.

Não publicar cópias duplicadas do mesmo vídeo para “forçar” um A/B. Não alterar título, thumbnail, hook, duração e público simultaneamente e depois atribuir causalidade a um único fator. Não chamar a opinião de familiares ou três conhecidos de pesquisa representativa; ela pode servir como feedback qualitativo, com viés declarado.

### Métricas

Selecionar uma métrica primária por hipótese. Exemplos: retenção inicial, duração média assistida, tempo assistido por impressão, taxa de clique de impressão, compartilhamentos por visualização ou conversão em inscrição. Definir denominador, fonte, período e contexto antes do teste. Likes isolados não definem sucesso.

## 7. Aprendizado após publicação

O ciclo registra:
1. previsão e recomendação feitas antes da produção;
2. hipótese e variante escolhidas;
3. decisão do owner e eventuais overrides;
4. produção efetivamente entregue;
5. métricas por plataforma, formato, mercado e período;
6. limitações de amostra, tráfego, distribuição e sazonalidade;
7. comparação previsão × resultado;
8. lição aceita, rejeitada ou inconclusiva.

Não declarar fracasso quando não houve exposição/amostra suficiente. Separar falha de tema, embalagem (título/thumbnail), abertura, retenção, distribuição e execução audiovisual. Atualizar pesos apenas após acumular resultados comparáveis e avaliar viés de seleção.

## 8. Fontes e regras especiais

### 8.1 Fontes adicionais descobertas

| Fonte | Sinal útil | Limite e decisão |
|---|---|---|
| GDELT | Eventos/notícias globais, em mais de 100 idiomas, histórico desde 1979 | Bom para acontecimentos e cobertura noticiosa; não mede busca nem audiência. Dataset disponível para uso comercial sem taxa, com atribuição/citação exigida. Candidato prioritário a adaptador de eventos. |
| Wikimedia Pageviews / Trending | Atenção a páginas/entidades e mudanças de interesse enciclopédico | Sinal secundário, não representa todo o público; API de atribuição reporta janela de 30 dias, atualização diária e pode retornar null. Não confundir popularidade com qualidade/veracidade. |
| Google Trends RSS / CSV | Tendências atuais e séries de termos selecionados | RSS e CSV são complementares; os índices são relativos e a cobertura deve ser registrada. |
| Google Trends BigQuery | Exploração global de termos gerais/rising | Opcional. Não é pré-requisito do motor; avaliar somente se a consulta pública resolver uma lacuna concreta sem custo e sem duplicar os adaptadores existentes. |
| Google Alerts / RSS curado | Novas menções e acontecimentos | Não é métrica de procura; feeds privados são fornecidos pelo owner e armazenados com acesso controlado. |
| Baidu / Yandex / Naver | Sinais de procura local | Adaptadores condicionados a acesso oficial, termos, quota e possibilidade gratuita; não raspar endpoints privados. |

### 8.2 Plataformas audiovisuais e termos de uso

YouTube pode fornecer sinais e métricas úteis, mas os dados obtidos pela YouTube API têm restrições específicas. A política proíbe combinar dados da API com dados de outras fontes e restringe métricas derivadas, rankings e scores customizados de canais. Portanto:

- manter métricas obtidas pela YouTube API em uma área isolada, claramente identificada e apresentada conforme os termos;
- não misturar essas métricas com Google Trends, TikTok, Reddit, GDELT ou outras fontes em um score composto;
- não produzir score competitivo de canais, estimativa de audiência/demografia ou probabilidade de views a partir desses dados;
- usar relatórios próprios do canal apenas dentro das permissões e regras aplicáveis, mantendo a origem e o contexto visíveis;
- revalidar as políticas antes de cada integração.

TikTok Creative Center e outras superfícies públicas podem ser usadas como pesquisa manual/observacional quando permitida. Não assumir API pública, exportação automatizada ou scraping autorizado sem documentação oficial e avaliação de termos.

### 8.3 Projetos open source auditados

| Projeto | Licença / evidência pública | Relevância | Decisão |
|---|---|---|---|
| [ZJU-REAL/Easel](https://github.com/ZJU-REAL/Easel) | Apache-2.0; projeto público com workflow de tendências → planejamento → criação → publicação → atribuição | Referência forte de fluxo de ponta a ponta, perfis editoriais, skills executáveis, organização de outputs e ciclo de aprendizado; foco importante em plataformas chinesas | **Reusar padrões e estudar adaptadores**, não importar o agente inteiro nem seu fluxo de publicação. Biblr continua sendo o estúdio de produção; publicação permanece separada e governada. |
| [SocQAPI/open-social-listening](https://github.com/SocQAPI/open-social-listening) | MIT; código aberto, mas a coleta usa SocQ API cobrada por resultado | Inbox, fontes, agendamento, deduplicação, alertas e arquitetura de adaptadores | **Não adotar como dependência operacional R$ 0**: licença do código não torna gratuita a API de coleta. Reusar apenas ideias de Source Registry/normalização, sem chave nem chamadas pagas. |

A licença permissiva do código não concede direitos sobre dados coletados, APIs de terceiros, contas, marcas ou mídia. Não incorporar dependências apenas por popularidade ou estrelas; revisar versão, manutenção, cadeia de dependências, segurança, termos de cada fonte e custo real por resultado útil.

### 8.4 Regras de fonte

Cada observação guarda provedor, endpoint, país, locale, consulta, unidade, janela, instante de coleta, hash/proveniência, cobertura, quota, custo, licença/termos e limitações. Fontes desconhecidas ou não autorizadas não são ativadas. O Source Registry distingue `OFFICIAL_FREE`, `OFFICIAL_QUOTA_LIMITED`, `MANUAL`, `PAID`, `APPROVAL_REQUIRED`, `UNVERIFIED` e `REJECTED`.

## 9. Auditoria transversal e reutilização confirmada

Auditoria de escopo específico para esta fundação, em 2026-12-19. Não é auditoria empresarial 360° e não altera outros repositórios.

### Biblr — reuso direto

- `trend_intelligence.py`: já coleta RSS, importa CSV e calcula um score preliminar com abrangência internacional, presença no Brasil, recorrência sazonal e quantidade de notícias.
- `global_topic_intelligence.py`: já cruza candidatos Trends com feeds do perfil e evidências do Research Store; é triagem determinística, não previsão de audiência.
- `alert_intelligence.py`: ingestão RSS/Atom curada, deduplicação e importação explícita para Research.
- PR #149 já propõe Market Benchmark Intelligence e separa benchmark técnico, evidência de mercado e validação editorial/audiência. **Não criar outro benchmark paralelo; reconciliar #149 com esta especificação.**
- Limite operacional confirmado no checkpoint M2-01: banco analisado íntegro, 8 fontes/22 evidências de Research, mas zero snapshots Trends e zero feeds/entradas Alerts. O caminho de dados real continua bloqueado; testes sintéticos não substituem coleta homologada.

### ICS — padrões conceituais reutilizáveis, sem reativar o projeto

- PR #40 / Research & Evidence 001 (merged): briefing → pesquisa → evidências → candidatos → indicadores separados → revisão humana → promoção com manifesto de proveniência; 122 testes no checkpoint documentado. Reutilizar proveniência, indicadores independentes, promoção explícita e histórico; não importar Store, runtime, regras comerciais ou banco do ICS.
- PR #198 / PCCI-DV (aberta, roadmap): consumer/context, demanda, geografia, sazonalidade, resposta e experimentos pequenos/falsificáveis; reaproveitar como método, não como módulo comercial.
- Issue #189 / SIRO (FUTURE/POST-MVP): Source Registry, reliability benchmark, quota manager, scheduler, correlação, cross-market e learning history; já registra Easel e Open Social Listening. Esta especificação evita duplicar a pesquisa: usa esses achados e adapta-os ao domínio audiovisual.
- ICS permanece pausado. Nenhuma issue, branch, integração ou execução foi criada nele.

### PIA — modelo de conhecimento, sem alterar projeto congelado

- `KNOWLEDGE-MODEL.md` define Idea, Opportunity, Experiment, Validated Capability, Learning Pattern e estados epistemológicos.
- `OPPORTUNITY-LEARNING-SPEC.md` define scoring consultivo com justificativa/evidência, decisão humana e experimento para reduzir incerteza.
- `CROSS-PORTFOLIO-INTELLIGENCE.md` define transferência de padrões sanitizados, contexto, direitos e aplicação contextual.
- PIA está FROZEN; usar essas definições como referência documental, sem alterar runtime ou roadmap do PIA.

### AVP — controle institucional

- `portfolio/active-delivery.yml` é a fonte canônica e registra `BIBLR-MVP2-MOTION-001` como WIP=1 ACTIVE; o Markdown `ACTIVE-DELIVERY.md` está desatualizado e não deve prevalecer sobre o YAML.
- AVP Future Idea Register é estacionamento, não backlog automático.
- WIP=1, Biblr ativo, ICS pausado e PIA congelado são preservados. Esta PR é parte da entrega ativa Biblr, não uma nova entrega transversal.

## 10. Plano de implementação por gates

### P0 — Contratos e avaliação offline

- [ ] Formalizar Source Registry e envelope de observação com unidade, locale, geo, proveniência, termos, custo e cobertura.
- [ ] Formalizar Canonical Topic Registry e aliases multilíngues com desambiguação e termos negativos.
- [ ] Versionar o contrato de Opportunity Assessment, score components, confidence, coverage, risk e disposition.
- [ ] Adicionar modo de avaliação de tema escolhido pelo owner com resultado `INSUFFICIENT_DATA` quando faltarem fontes.
- [ ] Criar fixtures sintéticas e testes determinísticos sem rede; não declarar homologação real.

### P1 — Descoberta e ranking com dados permitidos

- [ ] Unificar relatório atual Trends + Alerts + Research sem duplicar ingestão ou banco.
- [ ] Acrescentar GDELT e Wikimedia somente após revisão de schema, termos, quota, atribuição, retenção e teste de adaptador.
- [ ] Reconciliar PR #149 e a avaliação editorial com scorecards independentes.
- [ ] Apresentar ranking automático e parecer para tema manual com explicações e evidência clicável.
- [ ] Homologar fontes reais apenas após acesso autorizado e zero custo comprovado.

### P2 — Hipóteses, experimentos e aprendizado

- [ ] Implementar registro prévio de hipótese, controle/variante, métrica, amostra, janela, critério e regra de parada.
- [ ] Adotar testes nativos de plataforma quando disponíveis e permitidos; revisão externa pequena é qualitativa, não representativa.
- [ ] Registrar resultados por plataforma/mercado sem violar regras de combinação de dados.
- [ ] Comparar previsão, decisão e resultado; calibrar apenas com amostras comparáveis suficientes.
- [ ] Só depois avaliar probabilidades calibradas; nunca garantir views ou viralização.

### Critérios de aceite desta fundação

- Os dois modos (descoberta e tema escolhido pelo owner) têm contratos explícitos.
- Cada recomendação mostra razões, dados, origem, confiança, cobertura, riscos e lacunas.
- `INSUFFICIENT_DATA` é um resultado válido e testado.
- Scores não são apresentados como probabilidade de sucesso.
- Dados de plataformas com restrições permanecem isolados.
- Um experimento é falsificável, versionado e tem critério de decisão prévio.
- Reutiliza módulos atuais e métodos dos outros repositórios sem importar suas dependências ou violar seu estado.
- CI aprovada; nenhuma chamada paga, publicação, ativação de provedor ou mudança nos outros projetos.

## 11. Fontes externas consultadas

- GDELT — escopo global, idiomas, histórico e termos: https://gdeltproject.org/about.html
- Wikimedia Pageviews — janelas, atualização e limites: https://attribution.wikimedia.org/attribution-signals/page-views.html
- Easel — código e licença Apache-2.0: https://github.com/ZJU-REAL/Easel
- Open Social Listening — código MIT e dependência de coleta SocQ: https://github.com/SocQAPI/open-social-listening
- YouTube Developer Policies — separação de dados e limites de métricas: https://developers.google.com/youtube/terms/developer-policies-guide
- YouTube Analytics metrics: https://developers.google.com/youtube/analytics/metrics
- Google Trends API alpha: https://developers.google.com/search/apis/trends
- Google Trends public BigQuery dataset: https://support.google.com/trends/answer/12764470

**Estado desta PR:** especificação + primeiro núcleo determinístico puro implementado, sem integração de fontes reais/CLI. Nenhuma coleta externa, chamada paga, publicação ou produção de vídeo foi ativada. Pesos v0.1 e limiar de cobertura são provisórios e devem ser calibrados com evidência.

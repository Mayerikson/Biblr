# BIBLR — ROADMAP OFICIAL DO MVP

**Versão:** 1.1
**Projeto:** Biblr 0.3.0
**Dedicação disponível:** 10 horas semanais
**Equipe:** Desenvolvedor (proprietário do projeto) + IA
**Modelo de desenvolvimento:** Local-first, incremental e com revisão humana
**Prazo operacional vigente:** 8 ciclos de 10 horas + 2–4 semanas de contingência

---

# 1. VISÃO DO PRODUTO

O Biblr será uma plataforma inteligente de produção audiovisual e distribuição de conteúdo, inicialmente voltada para narrativas bíblicas e conteúdos educativos.

O objetivo é transformar uma pauta em um pacote completo de conteúdo audiovisual, preparado para diferentes plataformas.

O sistema deverá produzir:

- Vídeos longos para YouTube e Facebook.
- Shorts para YouTube.
- Reels para Instagram e Facebook.
- Vídeos verticais para TikTok.
- Imagens, capas e thumbnails.
- Legendas sincronizadas.
- Títulos, descrições, hashtags e chamadas para ação.
- Materiais organizados para compartilhamento.

O sistema deverá permitir a evolução para outros segmentos religiosos, incluindo público católico, sem reconstruir a arquitetura central.

# 2. OBJETIVO DO MVP

Entregar um sistema funcional capaz de produzir um episódio completo, com:

- Vídeo longo de aproximadamente 8 a 15 minutos.
- De 3 a 5 vídeos curtos independentes.
- Formato horizontal 16:9.
- Formato vertical 9:16.
- Narração em português brasileiro.
- Imagens e vídeos de apoio.
- Legendas sincronizadas.
- Identidade visual consistente.
- Pacote de publicação multiplataforma.

A publicação inicial será manual, com aprovação humana obrigatória.

# 3. CRONOGRAMA DE DESENVOLVIMENTO

## MARCO 0 — Preparação técnica
**Prazo:** Semana 1
**Estimativa:** 10 horas

Tarefas:
- [ ] Verificar integração da versão 0.3.0 na branch main.
- [ ] Confirmar GitHub Actions.
- [ ] Reexecutar testes automatizados.
- [ ] Validar FFmpeg e FFprobe.
- [ ] Revisar arquitetura atual.
- [ ] Identificar funcionalidades existentes e pendências.
- [ ] Preparar backlog técnico.

Entregável: ambiente validado e planejamento técnico aprovado.

## MARCO 1 — Pesquisa e roteiro
**Prazo:** Semanas 2 e 3
**Estimativa:** 20 horas

Tarefas:
- [ ] Implementar fluxo de entrada de pautas.
- [ ] Estruturar pesquisa com fontes verificáveis.
- [ ] Implementar geração de roteiros.
- [ ] Definir estrutura narrativa para vídeos longos.
- [ ] Implementar geração de storyboard.
- [ ] Criar controle de aprovação humana.
- [ ] Preparar perfis editoriais configuráveis.
- [ ] Preparar suporte futuro para conteúdo evangélico e católico.

Entregável: roteiro e storyboard completos, revisáveis e aprováveis.

### Extensão transversal do marco 0.4.0 — Evidências, qualidade e segurança

Esta extensão complementa o Marco 1 sem criar uma infraestrutura paralela. A especificação detalhada está em [`ARCHITECTURE-EXTENSION-0.4.0.md`](ARCHITECTURE-EXTENSION-0.4.0.md).

- [ ] Criar contratos versionados de fontes, afirmações e citações por trecho/localizador.
- [ ] Implementar ingestão segura e recuperação lexical local primeiro; avaliar embeddings somente com benchmark.
- [ ] Avaliar RAG com corpus versionado (Recall@k, MRR, precisão de fonte/localizador e latência).
- [ ] Criar Content Quality Gate com três relatórios separados: qualidade, credibilidade e ética.
- [ ] Sinalizar manipulação emocional, medo inventado, urgência artificial, falsas promessas e títulos/thumbnail enganosos; encaminhar casos ambíguos à revisão humana.
- [ ] Ampliar métricas usando `vbp/obs.py` e `vbp/budget.py`, distinguindo custo estimado de custo medido.
- [ ] Criar sandbox de arquivos com confinamento ao workspace, limites e proteção contra traversal/Zip Slip.
- [ ] Preservar aprovação humana, DRY_RUN e ausência de chamadas pagas na validação offline.

**Regra de implementação:** primeiro contratos e testes; depois recuperação; depois Gate e sandbox; por fim integração E2E. Reutilizar módulos existentes e não importar infraestrutura do Batente-Harness.

## MARCO 2 — Narração e produção visual
**Prazo:** Semanas 4 e 5
**Estimativa:** 20 horas

Tarefas:
- [ ] Integrar primeiro provedor de TTS.
- [ ] Implementar geração de narração.
- [ ] Avaliar naturalidade e pronúncia.
- [ ] Implementar organização dos arquivos de áudio.
- [ ] Desenvolver fluxo de aquisição de imagens.
- [ ] Desenvolver fluxo de aquisição de vídeos.
- [ ] Registrar procedência e licenciamento dos assets.
- [ ] Implementar controle de continuidade visual.

Entregável: narração aprovada e biblioteca de mídia preparada.

### Extensão planejada — Audio Post-Production Engine

Especificação técnica: [`AUDIO-POST-PRODUCTION-ENGINE.md`](AUDIO-POST-PRODUCTION-ENGINE.md).

Objetivo: complementar o Voice Lab com análise, tratamento e validação profissional de narrações, preservando o áudio original.

Entregas incrementais:

- [ ] AP-01 — Contratos de áudio e análise.
- [ ] AP-02 — Audio Analyzer.
- [ ] AP-03 — Equalização e processamento dinâmico.
- [ ] AP-04 — De-essing e redução de ruído.
- [ ] AP-05 — Saturação opcional e perfis vocais.
- [ ] AP-06 — Loudness e Limiting.
- [ ] AP-07 — Comparação A/B.
- [ ] AP-08 — Audio Quality Gate.
- [ ] AP-09 — Observabilidade e integração com Observer/Budget.
- [ ] AP-10 — Homologação perceptiva e integração E2E.

**Separação de responsabilidades:** Voice Lab permanece responsável pela seleção, auditoria e geração de vozes. Audio Post-Production Engine será responsável pelo processamento posterior das narrações.

**Regra:** preservar o original, reutilizar infraestrutura existente e não exigir plugins comerciais.

**Estado:** planejado; nenhuma implementação declarada concluída.

## MARCO 3 — Produção de vídeos longos
**Prazo:** Semanas 6 a 8
**Estimativa:** 30 horas

Tarefas:
- [ ] Integrar mídia e áudio ao FFmpeg.
- [ ] Implementar montagem de timeline.
- [ ] Implementar transições.
- [ ] Implementar movimentos de câmera simulados.
- [ ] Implementar sincronização de narração.
- [ ] Implementar trilha sonora e mixagem básica.
- [ ] Implementar legendas.
- [ ] Gerar vídeo horizontal 16:9.
- [ ] Implementar geração de thumbnail.
- [ ] Validar qualidade final.

Entregável: primeiro episódio completo em MP4.

## MARCO 4 — Shorts, Reels e TikTok
**Prazo:** Semanas 9 e 10
**Estimativa:** 20 horas

Tarefas:
- [ ] Identificar momentos relevantes do episódio.
- [ ] Gerar roteiros independentes para vídeos curtos.
- [ ] Criar ganchos narrativos.
- [ ] Adaptar cenas para formato vertical.
- [ ] Implementar reenquadramento inteligente.
- [ ] Implementar legendas verticais.
- [ ] Criar CTAs específicos.
- [ ] Exportar vídeos em 9:16.
- [ ] Validar qualidade e legibilidade.

Entregável: de 3 a 5 vídeos curtos independentes.

## MARCO 5 — Distribuição multiplataforma
**Prazo:** Semana 11
**Estimativa:** 10 horas

Tarefas:
- [ ] Gerar títulos.
- [ ] Gerar descrições.
- [ ] Gerar hashtags contextualizadas.
- [ ] Criar capas e thumbnails.
- [ ] Criar textos de compartilhamento.
- [ ] Organizar materiais por plataforma.
- [ ] Preparar pacotes para YouTube.
- [ ] Preparar pacotes para Facebook.
- [ ] Preparar pacotes para Instagram.
- [ ] Preparar pacotes para TikTok.
- [ ] Preparar materiais para WhatsApp.

Entregável: pacote completo de publicação manual.

## MARCO 6 — Estabilização
**Prazo:** Semana 12
**Estimativa:** 10 horas

Tarefas:
- [ ] Executar produção completa novamente.
- [ ] Testar recuperação após interrupções.
- [ ] Validar cache e reprocessamento.
- [ ] Validar controle de custos.
- [ ] Testar falhas de APIs.
- [ ] Testar falhas de renderização.
- [ ] Validar licenciamento.
- [ ] Revisar segurança.
- [ ] Atualizar documentação.
- [ ] Atualizar handoff para IA.

Entregável: MVP funcional e documentado.

# 4. RESERVA DE CONTINGÊNCIA

**Prazo adicional:** Semanas 13 a 16.

- Semana 13: melhorias visuais e continuidade.
- Semana 14: ajustes de áudio, voz e legendas.
- Semana 15: desempenho, automação e recuperação.
- Semana 16: testes completos e preparação para lançamento.

# 5. FUNCIONALIDADES FORA DO MVP

As seguintes funcionalidades deverão ser preservadas no planejamento futuro, sem atrasar a primeira entrega.

## Biblr Commerce
- Integração com programas de afiliados.
- TikTok Shop.
- Amazon Associates.
- Mercado Livre.
- Shopee.
- Associação de produtos aos vídeos.
- Links de afiliados e identificação publicitária.
- Controle de cliques, vendas e comissões.

## Biblr Intelligence
- Coleta de métricas de visualizações.
- Retenção de audiência.
- Compartilhamentos.
- Comentários.
- Curtidas.
- Cliques.
- Conversões e vendas.
- Identificação de segmentos de audiência.
- Comparação de desempenho entre temas.
- Recomendações de conteúdo baseadas em dados.

## Biblr Multi-Audience
- Perfil editorial evangélico.
- Perfil editorial católico.
- Conteúdo histórico.
- Conteúdo educativo.
- Outros segmentos configuráveis.

## Biblr Distribution
- Integração com APIs das plataformas.
- Publicação assistida.
- Agendamento.
- Gerenciamento de contas.
- Relatórios de distribuição.

# 6. CRITÉRIOS DE ACEITAÇÃO DO MVP

O MVP somente será considerado concluído quando:

1. Receber uma pauta e iniciar a produção.
2. Gerar pesquisa com fontes rastreáveis.
3. Gerar roteiro e storyboard.
4. Permitir aprovação humana.
5. Gerar narração real.
6. Utilizar imagens e vídeos com procedência registrada.
7. Renderizar vídeo longo em 16:9.
8. Gerar pelo menos três vídeos curtos independentes.
9. Renderizar vídeos verticais em 9:16.
10. Gerar legendas sincronizadas.
11. Gerar títulos, descrições, CTAs e capas.
12. Organizar os materiais para publicação.
13. Conseguir recuperar uma execução interrompida.
14. Passar nos testes automatizados.
15. Atualizar a documentação técnica.

# 7. PRINCÍPIOS DE DESENVOLVIMENTO

- Não reescrever funcionalidades existentes sem necessidade.
- Priorizar reaproveitamento da arquitetura.
- Utilizar FFmpeg como renderer padrão.
- Não instalar plugins externos automaticamente.
- Manter publicação em DRY_RUN por padrão.
- Exigir aprovação humana para operações reais.
- Não armazenar segredos no GitHub.
- Registrar custos e consumo de APIs.
- Preservar rastreabilidade das fontes e dos assets.
- Implementar testes para funcionalidades novas.
- Não considerar uma funcionalidade concluída apenas porque o código foi escrito.
- Validar resultados reais de áudio e vídeo.

# 8. METODOLOGIA DE TRABALHO COM IA

A IA deverá atuar como assistente de engenharia e desenvolvimento.

Para cada tarefa:

1. Inspecionar a implementação existente.
2. Identificar dependências.
3. Propor a alteração mínima necessária.
4. Implementar.
5. Executar testes.
6. Corrigir falhas.
7. Documentar.
8. Atualizar o backlog.
9. Registrar decisões técnicas.

Não iniciar uma nova etapa crítica enquanto a anterior não possuir critérios de aceite atendidos.

# 9. CONTROLE DE PROGRESSO

Cada tarefa deverá possuir um dos seguintes estados:

- NOT_STARTED
- IN_PROGRESS
- BLOCKED
- TESTING
- DONE

Cada marco deverá registrar:
- Horas estimadas.
- Horas utilizadas.
- Dependências.
- Entregáveis.
- Testes executados.
- Pendências.
- Decisões tomadas.

# 10. DIRETRIZ FINAL

O objetivo principal é construir um MVP utilizável no menor prazo realista, considerando somente 10 horas semanais e desenvolvimento individual com apoio de IA.

A prioridade é entregar primeiro um fluxo audiovisual reproduzível, com qualidade consistente.

Comércio, inteligência de audiência, monetização e distribuição automatizada deverão evoluir sobre essa base.

**Meta inicial: MVP funcional em 12 semanas, com até 4 semanas adicionais de contingência.**

Este documento é o planejamento oficial do MVP e deverá ser atualizado conforme o desenvolvimento real do Biblr.


## Extensão transversal — Perennial Adaptive Enterprise

A diretriz `BIBLR-PERENNIAL-ADAPTIVE-ENTERPRISE.md` e a ADR-018 (`ACEITA`) passam a orientar todos os marcos do roadmap.

A perenidade será construída incrementalmente, sem interromper o fluxo prioritário do MVP audiovisual:

- **PEA-01 — Constituição e governança documental:** princípios referenciados em AGENTS, README, HANDOFF e ADR. Entrega documental.
- **PEA-02 — Inventário de dependências e contratos:** identificar fornecedores, formatos, pontos de acoplamento, opções de exportação e riscos.
- **PEA-03 — Memória institucional mínima:** registrar decisões, incidentes, experimentos e lições com versão, origem e pesquisa/exportação.
- **PEA-04 — Observabilidade de aprendizado:** ampliar Observer/Budget com métricas de qualidade, falhas, custo e resultado, sem duplicar módulos.
- **PEA-05 — Laboratório de experimentos:** executar alternativas isoladas, comparar com baseline e registrar rollback.
- **PEA-06 — Portabilidade validada:** testar exportação, migração e restauração em ambiente alternativo.
- **PEA-07 — Recomendações adaptativas:** recomendações explicáveis, baseadas em evidências e sujeitas à aprovação.
- **PEA-08 — Revisão estratégica recorrente:** avaliar mudanças de mercado, produto e modelo de negócio com evidências e decisão humana.

**Regra de prioridade:** PEA-02 em diante deve ser planejado junto às entregas do MVP e 0.4.0, priorizando reutilização, baixo custo e redução de risco. Não antecipar infraestrutura distribuída, multi-cloud, ML ou agentes autônomos sem necessidade demonstrada. Nenhuma dessas fases deve ser marcada como concluída antes de implementação e homologação.

<!-- BIBLR-QUALITY-EXTENSION-2026-12 -->
## Extensão transversal — Qualidade editorial, identidade e direção cinematográfica

**Status:** aprovada para planejamento; implementação ainda não comprovada. Esta extensão complementa os marcos existentes e não os substitui.

### Objetivo
Elevar a qualidade verificável dos roteiros e dos artefatos audiovisuais, reduzindo padrões genéricos sem impor templates repetitivos, aumentar desnecessariamente o número de agentes ou alterar a stack sem evidência.

### Trilhas e prioridade

| Trilha | Prioridade | Entrega | Dependência / regra |
|---|---|---|---|
| Q1 — Qualidade editorial anti-slop | Após estabilizar PEA-03 e em coordenação com 0.4.0 | Critérios de repetição, clichês, especificidade narrativa, consistência e revisão editorial | Aproveitar contratos, evidências, Quality Gate e Observer existentes |
| Q2 — Identidade visual e Design System | Especificação agora; implementação incremental após auditoria | Tokens visuais, referências aprovadas, regras de composição e variação intencional | Não impor uma composição única a todos os episódios |
| Q3 — Direção cinematográfica | Especificação agora; implementação após storyboard/asset contracts | Enquadramento, intenção dramática, movimento de câmera, iluminação e continuidade | Integrar ao storyboard existente; não criar pipeline paralelo |
| Q4 — Avaliação audiovisual | Planejar após os gates de evidência e assets | Revisão de imagem-base, continuidade, áudio, render e pacote final | Resultados precisam ser explicáveis; aprovação humana permanece |
| Q5 — Engenharia de agentes | Transversal | Skills/capacidades especializadas, contratos e avaliação independente quando justificável | Orquestrador determinístico; sem enxame autônomo no MVP |

### Critérios mínimos de qualidade
- Avaliar originalidade e repetição em relação ao histórico disponível, sem tratar similaridade lexical isolada como prova de baixa qualidade.
- Verificar se cada cena representa uma informação, ação, lugar, objeto ou detalhe específico do roteiro.
- Verificar continuidade de personagem, cenário, figurino, iluminação e linguagem visual.
- Verificar se enquadramento e movimento de câmera servem à intenção narrativa; movimento não é decoração automática.
- Distinguir validações determinísticas, avaliações de modelo e decisões humanas.
- Registrar critérios, versão do avaliador, evidências, limitações, resultado e eventual revisão.
- Não declarar qualidade aprovada apenas porque a geração terminou ou o schema é válido.

### Sequência de implementação
1. Concluir e homologar o trabalho em andamento no checkpoint PEA-03; não reiniciar nem substituir essa frente.
2. Executar a sequência de contratos, recuperação, Quality Gate, sandbox e integração E2E já definida em `ARCHITECTURE-EXTENSION-0.4.0.md`.
3. Auditar os módulos existentes (`budget`, `obs`, `approval`, `evidence`, `assets`, `script`, `pipeline` e `renderers`) antes de propor novos componentes.
4. Implementar primeiro critérios e contratos testáveis; depois avaliadores; por último automações de correção, sempre limitadas e auditáveis.
5. Homologar em episódio real antes de marcar qualquer capacidade como concluída.

### Fora do escopo desta extensão
- Importar integralmente frameworks ou repositórios externos de agentes.
- Adicionar dezenas de Skills sem caso de uso mensurável.
- Treinar ou alterar pesos/logits de modelos comerciais.
- Publicar automaticamente ou remover gates humanos.
- Trocar framework, linguagem, banco ou provedor sem ADR e benchmark que demonstrem necessidade.

> **DECISÃO DE PRIORIDADE VIGENTE — 09/12/2026**
>
> Este bloco atualiza a prioridade e o cronograma operacional do MVP. O objetivo, os critérios de aceite e os princípios deste documento permanecem válidos. Em caso de divergência de prazo ou sequência, prevalece o plano operacional de ciclos em `MVP-IMPLEMENTATION-PLAN.md`.
>
> **Prioridade P0:** concluir e homologar um fluxo audiovisual reproduzível: pauta aprovada → pesquisa rastreável → roteiro/storyboard → voz real → mídia licenciada → vídeo longo 16:9 de 8–15 minutos → 3–5 Shorts 9:16 com narrativa própria → legendas, thumbnails, créditos e pacote de publicação manual, sempre com revisão humana.
>
> **Estimativa operacional vigente:** 8 ciclos de 10 horas (80 horas), com reserva de 2–4 semanas para contingências, considerando aproximadamente 10 horas semanais. É uma estimativa de planejamento, não uma garantia. O cronograma anterior de 12 semanas/120 horas fica substituído como plano de execução, sem apagar seu histórico.
>
> **Fora do caminho crítico:** Trend Intelligence internacional, Google Trends, Baidu Index, Yandex Wordstat, Naver DataLab, monitoramento de concorrentes, analytics avançado, comércio/afiliados, publicação automática multiplataforma, novos agentes autônomos, ML próprio e migração ampla para cloud.
>
> **Fase 2 — Trend Intelligence:** permanece como evolução planejada, separada do MVP e sem dependência no pipeline de produção. A implementação iniciada na branch `feature/trend-intelligence-v1` e no PR #56 deve permanecer isolada até decisão explícita de retomada após a homologação do MVP.
>
> **Regra de avanço:** não iniciar uma nova frente estratégica enquanto o gate anterior do MVP não tiver evidência de execução e aceite. Código escrito, documentação ou teste unitário isolado não equivalem à homologação de um episódio real.


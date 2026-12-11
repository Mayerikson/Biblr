# Biblr --- Revisão Estratégica do Roadmap MVP

**Versão:** 1.0\
**Data:** 02/12/2026\
**Disponibilidade:** 10 horas/semana; alvo inicial de 120 horas em 12
semanas\
**Equipe:** proprietário + IA\
**Decisões:** computer-first, hybrid, supervised\
**Prioridade:** MVP audiovisual primeiro.

> Complementa `ROADMAP-MVP.md` e `ROADMAP-MVP-AGENTIC-REVISION.md`.
> Preserva os marcos existentes e adiciona as novas iniciativas sem
> antecipar implementação.

## 1. Regra de prioridade

O MVP continua sendo o fluxo funcional:

`pauta → pesquisa rastreável → roteiro → storyboard → assets/voz → edição → episódio 16:9 → derivados 9:16 → QC → pacote de exportação`

A publicação real permanece opt-in, autorizada e auditável. Não
construir agora agentes avançados, ML, cloud ampla ou cinco idiomas se
isso atrasar um episódio completo e seus derivados.

## 2. Marcos existentes preservados

-   **0.3.0 --- Consolidação:** estrutura, renderer registry, FFmpeg
    builtin, contratos, Voice Lab, compliance, evidências, documentação
    e testes.
-   **0.4.0 --- Pesquisa/roteiro/storyboard:** fontes bíblicas e
    históricas, distinção entre texto/contexto/interpretação, roteiro,
    storyboard e plano de assets.
-   **0.5.0 --- Produção visual/voz:** integrações validadas,
    continuidade, amostras e narração real, direitos e procedência.
-   **0.6.0 --- Pós-produção multiplataforma:** episódio 16:9,
    Shorts/Reels/TikToks 9:16 autônomos, cards, metadados, QC e revisão.
-   **0.7.0 --- Affiliate Commerce:** AC-0 pesquisa oficial; AC-1
    cadastro manual de programas, produtos, vendedores e links.
-   **0.8.0 --- Analytics comercial:** adapters oficiais selecionados;
    cliques, pedidos, vendas e comissões.
-   **0.9.0 --- Audience Intelligence:** CSV, análise agregada,
    recomendações com evidências e experimentos.
-   **1.0.0 --- Estúdio integrado:** pipeline, QC, custos, direitos,
    distribuição assistida e inteligência baseada em dados.

Não reabrir 0.3.0 sem evidência de defeito. Auditar código e testes
antes de planejar 0.4.0.

## 3. Plano de 12 semanas / 120 horas

  -------------------------------------------------------------------------------------
  Período           Foco              Entregável        Critério de saída
  ----------------- ----------------- ----------------- -------------------------------
  Semanas 1--2      Auditoria 0.3.0 e Inventário de     Estado
                    episódio-piloto   código/riscos,    implementado/validado/NOT_RUN
                                      briefing, fontes  documentado; episódio definido
                                      e escopo          

  Semanas 3--4      0.4.0 pesquisa,   Dossiê de fontes, Episódio planejado e revisão
                    roteiro e         roteiro           humana concluída
                    storyboard        revisável,        
                                      storyboard e      
                                      plano de assets   

  Semanas 5--8      0.5.0 produção    Assets            Episódio de teste renderizado;
                    visual e voz      licenciados, voz  procedência e custos
                                      aprovada,         registrados
                                      narração e prova  
                                      renderizada       

  Semanas 9--12     0.6.0             Episódio 16:9,    QC aprovado; derivados com
                    pós-produção e    Shorts 9:16,      narrativa independente e
                    derivados         legendas e pacote exportação reproduzível
                                      de publicação     
  -------------------------------------------------------------------------------------

Metas de planejamento, não garantia. Reestimar após a auditoria inicial.

### Permitido durante o MVP

-   Atualizar arquitetura, contratos e handoff.
-   Limites de custo, chamadas, tempo e retries.
-   Logs, evidências e gates humanos.
-   Metadados mínimos de tema, perfil editorial, idioma e país.
-   Interfaces portáveis para futura cloud, sem migração.
-   Verificações básicas de segurança no código e dependências.

### Fora do caminho crítico

-   App mobile e controle total pelo celular.
-   E-mail como canal de aprovação crítica.
-   Integrações automáticas de todos os marketplaces.
-   Monitoramento contínuo de muitos concorrentes.
-   Dublagem em cinco idiomas.
-   Treinamento de ML próprio.
-   Agente de inovação autônomo.
-   Agente Dev com alteração automática.
-   Migração total para cloud.
-   Testes ativos de intrusão em produção.

## 4. Evolução posterior

  --------------------------------------------------------------------------------
  Marco             Iniciativa                Escopo inicial    Dependência
  ----------------- ------------------------- ----------------- ------------------
  0.7.0             Affiliate Commerce        Pesquisa oficial  Conteúdo e
                                              e catálogo/link   disclosures
                                              manual            

  0.8.0             Analytics comercial       CSV e adapters    Elegibilidade e
                                              oficiais          APIs
                                              selecionados      

  0.9.0             Audience Intelligence     CSV, painel       Dados normalizados
                                              agregado e        
                                              experimentos      

  1.0.0             Estúdio integrado         Fluxo audiovisual 0.4--0.9 validados
                                              e inteligência    
                                              básica            

  1.1.x             Tendências/concorrência   Google Trends,    Fontes permitidas
                                              fontes públicas e e histórico
                                              canais            
                                              comparáveis       

  1.2.x             Localização               EN, ES; depois RU Voz, tradução e QA
                                              e ZH              cultural

  1.3.x             A/B e ML                  Experimentos,     Histórico
                                              baselines e       suficiente
                                              previsões         
                                              avaliadas         

  1.4.x             Inovação e Dev Agent      Relatórios,       Sandbox e
                                              análise de        observabilidade
                                              código, testes e  
                                              PRs               

  1.5.x             Operação híbrida          Backup, storage,  Custo/benefício,
                                              painel/API e      segurança e
                                              workers cloud     rollback

  1.6.x             Cybersecurity Agent       Auditorias e      Inventário,
                                              testes ativos     staging, escopo e
                                              autorizados       kill switch
  --------------------------------------------------------------------------------

Versões são marcos propostos, não datas garantidas.

## 5. Critérios por iniciativa

### Tendências e concorrência

Registrar termo, país, idioma, janela, fonte e data. Comparar vídeos por
idade, formato, duração e tamanho de canal. Não presumir analytics
privados nem copiar conteúdo. Recomendações mostram evidência,
confiança, esforço e limitações.

### Produtos e comércio

Separar produto relacionado ao vídeo de produto com demanda observada.
"Mais vendido" exige evidência da fonte. Primeira entrega manual:
catálogo, link, disclosure, associação ao conteúdo e importação de
relatório.

### Audience Intelligence e A/B

Começar com CSV e métricas agregadas. Preservar definição, origem,
período e granularidade. Distinguir indisponível de zero, clique de
compra e comissão estimada de paga. Cada experimento tem hipótese,
variável, métrica, guardrails, janela e regra de parada.

### Internacionalização

PT-BR → EN → ES → RU/ZH. Adaptar cultura, referências, voz, legendas,
títulos e CTA; não tratar tradução literal como localização concluída.

### Innovation Radar

Relatório semanal com fonte/data, impacto, oportunidade/risco,
esforço/custo, experimento e decisão humana. O agente recomenda; não
muda produção ou orçamento sozinho.

### Development Agent

Executa em ambiente isolado, branch e PR; entrega diff, testes e riscos.
Sem merge, publicação, instalação sensível ou alteração de produção sem
aprovação.

### Hybrid Cloud

Local-first no MVP. Migrar componente por componente com custo total,
credenciais mínimas, backup, teste de restauração e rollback. Modo local
deve continuar funcional.

### Cybersecurity Agent

Staging é padrão. Produção requer aprovação específica por alvo, método,
janela e intensidade. Rate limits, timeout, kill switch e logs. Sem DoS,
destruição, persistência, exfiltração ou testes em terceiros.

## 6. Governança e indicadores

Cada execução registra agente, objetivo, escopo, nível Bloom, risco,
ferramentas, orçamento, evidências, justificativa, confiança,
incertezas, uso, duração, erros, artefatos e aprovações. Não registrar
cadeia de pensamento privada.

Indicadores: - produção: tempo/custo por episódio, taxa de render/QC,
derivados úteis e retrabalho; - audiência: retenção, conclusão,
compartilhamentos e salvamentos, quando disponíveis; - comércio:
cliques, vendas confirmadas, cancelamentos e comissão paga; - operação:
custo por tarefa, latência, erros, bloqueios, incidentes e restauração.

## 7. Gate de avanço

Não avançar apenas porque o código foi escrito. Exigir testes,
demonstração representativa, evidência de execução, custo
medido/estimado, riscos documentados, handoff atualizado e aprovação
humana.

**Regra final:** se uma iniciativa estratégica aumentar risco, custo ou
prazo do fluxo audiovisual, ela é documentada e adiada. Resultado
esperado do MVP: um episódio longo e um pacote de derivados com
qualidade, rastreabilidade, controle de custos e revisão humana.

## Decisão de prioridade vigente — 09/12/2026

**O MVP audiovisual tem precedência sobre todas as iniciativas de evolução.** A sequência operacional é a dos ciclos C0–C7 em `MVP-IMPLEMENTATION-PLAN.md`: baseline; amostra de voz real; mídia real e procedência; episódio longo 16:9; Shorts 9:16; pacote editorial; publicação privada/controlada quando autorizada; estabilização em duas execuções consecutivas.

O plano anterior de 12 semanas/120 horas permanece como referência histórica de planejamento estratégico, mas a execução deve usar a estimativa operacional atual de 80 horas em oito ciclos, mais 2–4 semanas de contingência. Reestimar após C0 com base em bloqueios reais.

**Trend Intelligence internacional é Fase 2, fora do MVP.** A branch `feature/trend-intelligence-v1` e o PR #56 permanecem isolados. Não integrar conectores de Google Trends, Baidu Index, Yandex Wordstat, Naver DataLab ou monitoramento internacional ao caminho crítico antes da homologação do primeiro MVP. A proposta deve ser preservada para retomada posterior, com fontes, disponibilidade, custo e limitações verificados.

A primeira meta de produto é entregar um documentário real, revisado integralmente, com ativos licenciados, narração aprovada e 3–5 derivados verticais autônomos. A demo sintética não conta como esse resultado.


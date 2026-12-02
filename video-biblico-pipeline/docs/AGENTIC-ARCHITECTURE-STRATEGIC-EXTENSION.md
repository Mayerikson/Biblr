# Biblr --- Extensão da Arquitetura Agêntica e Estratégica

**Versão:** 1.0\
**Data:** 02/12/2026\
**Status:** direção arquitetural aprovada; recursos futuros permanecem
PLANEJADOS / NÃO IMPLEMENTADOS.\
**Decisões:** controle computer-first; infraestrutura hybrid; segurança
supervised.

> Documento aditivo a `AGENTIC-ARCHITECTURE.md`, `AGENTIC-CONTRACTS.md`,
> `AGENTIC-DECISIONS.md`, ao framework cognitivo e a
> `BIBLR_AI_HANDOFF.md`. Não substitui documentos anteriores nem afirma
> que recursos planejados já existem. O código e os testes são a fonte
> de verdade.

## 1. Decisões aprovadas

  -----------------------------------------------------------------------
  Dimensão                Decisão                 Regra
  ----------------------- ----------------------- -----------------------
  Controle                **Computer-first**      Computador é a estação
                                                  principal para
                                                  configurar, produzir,
                                                  revisar e aprovar.

  Mobile/e-mail           Complementares e        Acompanhamento e
                          posteriores             alertas; aprovações
                                                  móveis limitadas. Não
                                                  são o centro do MVP.

  Infraestrutura          **Hybrid**              Preservar local-first e
                                                  mover componentes para
                                                  cloud apenas com
                                                  justificativa
                                                  mensurável.

  Segurança               **Supervised**          Testes ativos
                                                  autorizados, com
                                                  escopo, limites, trilha
                                                  de auditoria e
                                                  aprovação por risco.

  Prioridade              **MVP audiovisual       Agentes avançados, ML e
                          primeiro**              cloud ampla não podem
                                                  atrasar o episódio
                                                  longo e seus derivados.
  -----------------------------------------------------------------------

## 2. Princípios

1.  Preservar Python, pipeline determinístico, FFmpeg builtin e o
    caminho de renderização validado.
2.  Manter revisão teológica/editorial humana, direitos, evidências e
    gates de publicação.
3.  Começar com poucos agentes especializados e contratos comuns.
4.  Tornar inteligência comercial, analytics, conectores e cloud módulos
    opcionais.
5.  A falha de um serviço externo não pode impedir a produção local
    essencial.
6.  Não construir um agente separado quando uma etapa determinística ou
    função simples for suficiente.

## 3. Arquitetura lógica

``` mermaid
flowchart TD
 U[Operador no computador] --> UI[Painel desktop-first]
 UI --> O[Orquestrador]
 O --> G[Políticas, aprovações e orçamento]
 O --> Q[Fila e estado de tarefas]
 Q --> A[Agentes especializados]
 A --> T[Conectores permitidos]
 O --> P[Pipeline audiovisual determinístico]
 P --> R[FFmpeg / Renderer Registry]
 R --> W[Workspace e artefatos locais]
 A --> D[Fontes, dados e evidências]
 O --> OBS[Logs, métricas, traces e auditoria]
 O -. expansão posterior .-> C[Camada cloud opcional]
 C --> CW[Workers e armazenamento remoto]
 UI -. futuro .-> M[Mobile / e-mail]
```

### Planos

-   **Controle:** recebe tarefas, aplica políticas, seleciona agentes,
    impõe orçamento e solicita aprovação.
-   **Execução:** pipeline Python e etapas determinísticas; LLMs
    planejam e auxiliam, não substituem indiscriminadamente processos
    previsíveis.
-   **Dados:** SQLite, arquivos locais, workspaces, registry de assets e
    evidências no MVP.
-   **Integração:** adapters independentes para tendências, plataformas,
    marketplaces, analytics e cloud.
-   **Confiança:** segurança, privacidade, compliance, auditoria,
    avaliação e recuperação.

## 4. Agentes e implantação gradual

### Núcleo do MVP

Preservar as quatro responsabilidades mínimas já propostas: -
**Research:** fontes bíblicas/históricas, evidências e separação entre
fato, interpretação e hipótese. - **Editorial:** briefing, roteiro e
propostas de derivados. - **Director:** storyboard, assets, voz e plano
de produção. - **Quality:** contratos, referências, direitos, coerência
editorial e QC técnico.

Não é necessário criar quatro serviços/processos autônomos: podem ser
etapas controladas do orquestrador.

### Agentes posteriores

  -----------------------------------------------------------------------
  Agente                  Responsabilidade        Dependência
  ----------------------- ----------------------- -----------------------
  Trend & Market          Google Trends,          Fontes permitidas e
  Intelligence            pesquisas relacionadas, perfis editoriais
                          sazonalidade, notícias  
                          e sinais por            
                          país/idioma             

  Competitive             Canais semelhantes,     Dados comparáveis; sem
  Intelligence            vídeos fora do padrão   analytics privados de
                          histórico, temas e      terceiros
                          formatos                

  Product & Commerce      Produtos relacionados e Affiliate Commerce
  Intelligence            produtos com demanda    
                          comercial observada, em 
                          classificações          
                          separadas               

  Audience Intelligence   Métricas agregadas,     Dados reais
                          comparações e           normalizados
                          recomendações           

  Experimentation         Hipóteses e testes A/B  Baseline de métricas

  Localization            Adaptação cultural,     QA
                          voz, legendas, títulos  linguístico/editorial
                          e CTAs                  

  Innovation Radar        Tecnologia, mercado,    Fontes e
                          políticas, concorrência observabilidade
                          e oportunidades         

  Development Agent       Análise de código,      Sandbox e revisão
                          testes, branches e PRs  humana

  Cybersecurity Agent     Auditoria e testes      Escopo, staging,
                          ativos autorizados      limites e kill switch

  Executive / Operations  Custos, produção,       Eventos e métricas
                          receita, falhas e       consistentes
                          riscos                  
  -----------------------------------------------------------------------

## 5. Tendências, concorrência e produtos

O Trend Agent pode combinar Google Trends, notícias, fontes públicas,
metadados públicos de vídeos, dados próprios autorizados e CSVs. Cada
observação preserva `source`, `observed_at`, país, idioma, janela,
definição e limitações.

A análise competitiva compara vídeos por idade, tamanho do canal,
formato, duração e janela temporal. Não copiar roteiros, thumbnails ou
identidade visual; não presumir acesso a analytics privados; não usar
scraping incompatível com termos.

A pontuação de oportunidade deve explicar tendência, adequação
editorial, concorrência, compartilhamento, esforço, potencial comercial
e confiança. Não prometer viralização.

Manter separados: 1. **Produto relacionado ao vídeo:** relevância
editorial. 2. **Produto com demanda observada:**
ranking/vendas/popularidade comprovados pela fonte.

Comissão alta, sozinha, não determina recomendação. "Mais vendido" exige
evidência da fonte. Registrar preço, moeda, vendedor, comissão,
disponibilidade, origem e data.

## 6. Localização internacional

Idiomas planejados: português, inglês, espanhol, russo e chinês.

Ordem: PT-BR → EN → ES → RU/ZH. Localização não é tradução literal:
adaptar referências, termos religiosos, gancho, ritmo, narração,
legendas, título e CTA. Cada idioma/mercado exige perfil editorial e QA
linguístico/cultural.

## 7. Computer-first e controle remoto

O painel no computador é a interface principal para configuração,
produção, revisão, aprovação, credenciais, orçamento e auditoria. Mobile
e e-mail serão complementares. E-mail não autoriza ações de alto risco.

Ferramentas remotas de assistentes de código são opcionais para o
desenvolvedor; não são dependência do runtime e não devem receber acesso
irrestrito à máquina.

## 8. Infraestrutura híbrida

**Durante o MVP:** aplicação, SQLite, workspaces, artefatos e FFmpeg
permanecem locais; chamadas externas são opcionais, estimadas e
limitadas.

**Migração posterior por componente:** painel/API, backup, object
storage, fila, workers e banco gerenciado. Exigir justificativa
mensurável, custo total, credenciais mínimas, backup, teste de
restauração, rollback, latência e plano de continuidade local. Não
migrar apenas por tendência tecnológica.

## 9. Cibersegurança supervisionada

-   Inventário, análise estática, dependências, segredos, permissões e
    configuração desde o início.
-   Staging/homologação é o padrão para testes ativos.
-   Produção só com aprovação específica para alvo, técnica, janela e
    intensidade.
-   Usar contas de teste e dados sintéticos; aplicar rate limits,
    timeouts, kill switch e logs.
-   Proibidos sem autorização/procedimento específico: DoS, destruição,
    persistência, movimentação lateral, exfiltração e testes em
    terceiros.
-   Interromper se o alvo ficar ambíguo, sair do escopo ou houver
    impacto inesperado.
-   Relatório: evidência reproduzível, severidade, correção e reteste.

## 10. Machine Learning e experimentos

Primeiro acumular dados próprios, normalizar métricas e criar baselines
simples. Só adotar modelos de previsão/ranking se superarem o baseline
em validação temporal fora da amostra. Monitorar drift e manter revisão
humana.

Cada A/B test declara hipótese, variável, métrica primária, guardrails,
janela, amostra mínima e regra de parada. Não declarar vencedor com
amostra insuficiente.

## 11. Explainability, bounded efficiency e observability

Não armazenar cadeia de pensamento privada. Registrar explicação
operacional: objetivo, plano resumido, fontes, evidências, critérios,
incertezas, confiança, recomendação e aprovação.

Cada execução tem limites impostos pelo runtime para custo, tokens,
chamadas, duração, retries, paralelismo e tamanho de saída. Estimar
antes, monitorar durante, alertar e interromper ao atingir o teto.

Registrar `trace_id`, `task_id`, agente, versão de prompt/modelo,
ferramentas, duração, custo, status, erros, aprovações e artefatos.
Separar logs operacionais de dados sensíveis.

## 12. Bloom, privacidade e liberação

Bloom classifica complexidade cognitiva; não concede permissão nem
define autonomia. Risco e autonomia são eixos separados.

Não inferir religião de espectadores individuais; preferir dados
agregados por canal, perfil editorial, série, conteúdo e período.
Minimizar dados, proteger credenciais e respeitar termos de plataformas
e programas.

Uma capacidade só entra em implementação quando o marco anterior foi
validado, contratos/limites estão definidos, custo e riscos foram
avaliados e testes/aceite foram especificados.

**Estado:** direção aprovada; agentes, conectores, painel mobile, cloud,
ML e agente de cibersegurança permanecem planejados até validação no
código.

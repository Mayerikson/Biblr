# BIBLR --- Atualização do Handoff Estratégico

**Data:** 02/12/2026\
**Aplicar junto com:** `BIBLR_AI_HANDOFF.md`\
**Status:** decisões aprovadas; recursos novos permanecem PLANEJADOS até
implementação e validação.

## Decisões recentes

-   **Computer-first:** computador é a estação principal; mobile/e-mail
    são complementares e posteriores.
-   **Hybrid:** preservar local-first no MVP; cloud por componente
    quando houver justificativa mensurável.
-   **Supervised security:** testes ativos autorizados; staging como
    padrão; produção somente com aprovação específica, escopo, janela,
    limites, logs e kill switch.
-   **MVP primeiro:** não atrasar episódio longo e derivados curtos para
    agentes avançados.

## Direções aprovadas para fases posteriores

Trend/Market Intelligence com Google Trends e fontes públicas
permitidas; Competitive Intelligence; inteligência comercial que separa
produto relacionado de demanda comprovada; localização PT/EN/ES/RU/ZH;
Innovation Radar; Development Agent em sandbox/branches; Cybersecurity
Agent supervisionado; A/B testing e ML após dados confiáveis; painel
executivo computer-first.

## Documentos de extensão

-   `video-biblico-pipeline/docs/AGENTIC-ARCHITECTURE-STRATEGIC-EXTENSION.md`
-   `video-biblico-pipeline/docs/ROADMAP-MVP-STRATEGIC-REVISION.md`
-   `video-biblico-pipeline/docs/AGENTIC-STRATEGIC-CONTRACTS.md`
-   `video-biblico-pipeline/docs/OPERATING-DECISIONS-2026-12-02.md`

Ler em conjunto com os documentos existentes de arquitetura agêntica,
contratos, decisões, handoff de implementação, roadmap e framework
cognitivo Bloom.

## Caminho crítico preservado

1.  **0.4.0:** pesquisa, roteiro e storyboard.
2.  **0.5.0:** produção visual e narração real.
3.  **0.6.0:** pós-produção, episódio 16:9 e derivados 9:16.
4.  Depois: Affiliate Commerce, Audience Intelligence, tendências,
    inovação, ML, cloud e agentes Dev/Cyber avançados.

## Estado Git histórico (superado pela seção de baseline abaixo)

-   `main` sincronizada com `origin/main` em `df81586`, após merge do PR
    #4.
-   `docs/biblr-cognitive-framework` em `8c2749e`; não integrada em
    `main` no último estado apresentado.
-   Working tree da `main` limpa no último comando informado.

Esse retrato é histórico; verificar novamente antes de operações Git.

## Regras para a próxima IA

-   Não começar do zero; ler handoff e arquitetura.
-   Verificar `git status`, branch, commits, PRs e CI.
-   Trabalhar em branch e Pull Request.
-   Não fazer commit, push, merge, publicação, chamadas pagas ou testes
    de alto impacto sem autorização explícita.
-   Distinguir `IMPLEMENTED`, `VALIDATED`, `PLANNED`, `NOT_RUN` e
    `BLOCKED`.
-   Não registrar cadeia de pensamento privada; registrar evidências e
    justificativas auditáveis.
-   Atualizar o handoff após cada marco real.


## Estado técnico atualizado após baseline — 02/12/2026

- O owner sincronizou `main` e exportou `Biblr-baseline-audit.zip`; o terminal indicava commit `4581201`. O ZIP não contém `.git`, portanto o hash não foi conferido internamente.
- A auditoria executou 75 testes no snapshot original; após correção de configuração, 78 testes passaram.
- `doctor`: Python, FFmpeg, FFprobe, Pillow, workspace e renderer FFmpeg PASS; LLM local NOT_RUN; Gemini sem chave.
- A demo gera somente artefato de teste: LLM fake, placeholder visual, áudio silencioso, 640×360 e ~47 s. Não é prova de produção real.
- O Voice Lab de amostras ainda não está conectado ao gerador de narração por cena.
- Shorts 9:16, publicação em Instagram/Facebook/TikTok/Bilibili, Google Trends, Analytics, Affiliate Commerce, runtime agêntico e Bloom em execução continuam PLANEJADOS.
- Ver `video-biblico-pipeline/docs/BASELINE-TECHNICO.md` e `video-biblico-pipeline/docs/MVP-IMPLEMENTATION-PLAN.md`.
- O primeiro ciclo corrigiu a divergência entre as chaves de duração/segmentação em `[render]` e as leituras em `[video]`, com migração compatível para TOMLs locais legados.

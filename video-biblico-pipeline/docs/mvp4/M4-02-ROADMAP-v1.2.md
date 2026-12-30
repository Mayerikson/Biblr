# Biblr MVP4 — M4-02 · Roadmap v1.2

## 27/12/2026 · Matriz de resiliência e recuperação de contratos

Founder aceitou consolidar a [matriz M4-05/M4-06](M4-05-PROVIDER-RESILIENCE-AND-REUSE.md): selecionar por modalidade e evidência, reutilizar LLMClient/Budget/roteiro/storyboard/direção MVP2, recuperar AVP #117, Gemini preflight após reconciliação, alternativas diretas elegíveis, composição JSON2Video apenas se lacuna em M4-06. Sem novo gateway ou pipeline. Sequência, aceites, duração G1–G4, WIP e limites originais preservados; 5/12 por contagem, 0/4 integrais, M4-05 aberto. A matriz não autoriza chamada, render ou novo gasto.

26/12/2026 · Proposta reconstruída para revisão do Founder · G0 pendente

## Adendo de alinhamento — 27/12/2026

O Founder confirmou o motor audiovisual híbrido e versátil por tema livre. O [handoff de alinhamento e proposta da próxima sessão](M4-05-ALIGNMENT-AND-NEXT-SESSION.md) distingue piloto P1/P2 de integração ponta a ponta, reconcilia o estado (G0 restrito aceito; 5/12; protocolo ratificado, comparação M4-05 pendente; 0/4 vídeos), vincula AVP #108/#110/#111/#113 por fase e propõe a prova offline de planejamento por dois temas, sem render. Não altera a ordem M4-00→11, duração ou aceite G1–G4, nem autoriza execução. Os estados de referência abaixo são históricos.

## Adendo documental — 26/12/2026: tema e sincronização das ideias AVP

O briefing aprovado fornece o tema; o MVP4 não está restrito à Bíblia. Preservar a fidelidade editorial nas narrativas bíblicas e as regras de segurança/direitos/revisão existentes em todos os casos. O nome histórico do diretório e o legado MVP1–3 não mudam. Trata-se de esclarecimento do [kickoff](BIBLR-MVP4-KICKOFF.md) e do [contrato](MVP4-PRODUCT-SCOPE.md), sem revisar a sequência, critérios de saída ou duração de v1.2.

| Marco (ordem inalterada) | Ponto de recuperação das PRs #382, AVP #104 e #105 |
|---|---|
| M4-00/01/02 | Referências históricas concluídas documentalmente; não reabrir por novidade. |
| M4-03 · corrente | D08/Wan004, direitos, equivalência, Budget, router e observabilidade. Revisar candidatos restantes por lote, priorizando dependências e recuperação segura; não ativar workflow. |
| M4-04 · G0 | Conferir baseline, contraprovas, classificação, exclusões, regressão e aceite humano. Integridade técnica não equivale a ação correta. |
| M4-05 | Fixar hipótese, rubrica, originalidade, linguagem cinematográfica, comparação dos três métodos no mesmo briefing e FinOps; conceitos Prompty/OpenInference, candidatos externos só se lacuna e autorização. |
| M4-06 | Identidade/ação/câmera, referências, composição/timeline, prévias, recuperação, curvas, narração quando pertinente e custo por trecho aceito. Nenhum fornecedor obrigatório. |
| M4-07 · G1 (1 min) | Áudio/voz elegível, legendas, sincronismo, continuidade, retomada e direitos. |
| M4-08 · G2 (5 min) | Continuidade inter-cenas, identidade, sincronismo, reuso e retrabalho. |
| M4-09 · G3 (10 min) | Deriva em escala, recuperação, correção localizada e custo total. |
| M4-10 · G4 (15 min) | MP4 integral, autoria, direitos, qualidade, custo por minuto aceito e simulação 30–120 min. |
| M4-11 | Consolidar aceitos, rejeitados, fontes, versões, evidência e custos para revisão na entrada MVP5–8. |

O [recorte de recuperação](M4-03-REUSO-E-EVIDENCIAS.md) é o detalhe operacional dessas referências. Consultá-lo e revisar deltas do registro central AVP por marco e sessão; documentar decisão/falha, benefício e custo observados ou UNKNOWN, autorização e gatilho, inclusive para HOLD/REJECT. Não antecipar etapas.

**Reconciliação do estado de referência:** main Biblr `14be8f82794e4f3b831ca6412cc2fe53a3b52c75`, #383 integrada, [CI 52041023384 SUCCESS](https://github.com/Mayerikson/Biblr/actions/runs/52041023384); AVP `838f81310b2e1e4473f9dc628e9482e765006470`, #105 integrada, [CI 52041627913 SUCCESS](https://github.com/Mayerikson/ai-venture-powerhouse/actions/runs/52041627913). M4-00/01/02 integrados; M4-03 parcial, 25/35 candidatos ADAPT originalmente classificados ainda não abordados (10 abordados, não 10 adaptações concluídas). M4-04/G0 pendente, nenhuma produção completa MVP4. Não iniciar M4-05 prematuramente. Os checkpoints/propostas anteriores abaixo continuam históricos. Próxima ação única deste adendo: Founder revisar esta PR documental e checks antes do merge; depois retomar M4-03 sob FD-017, saldo e prazo válidos.

## Base e alcance

A entrega BIBLR-MVP4-GENERATIVE-001 é a única frente ativa segundo FD-017 ([registro AVP](https://github.com/Mayerikson/ai-venture-powerhouse/blob/7795857c5ffb4efdf58c1ccb43527dddf1307698/portfolio/active-delivery.yml)). P0, WIP 1, R$0 incremental. A janela termina em 30/12/2026 ou ao atingir cinco horas do Founder, o que ocorrer primeiro. Horas consumidas e cotas UNKNOWN. Confirmar saldo antes de avançar. A sessão documental não reinicia a janela. MVP1/2 congelados e MVP3 reservado ao Claude, sem retomada automática.

Base Biblr 76334bf, [PR 376](https://github.com/Mayerikson/Biblr/pull/376) integrado e [CI da main](https://github.com/Mayerikson/Biblr/actions/runs/52015877483) verde. Aplicam-se [kickoff](BIBLR-MVP4-KICKOFF.md), [escopo](MVP4-PRODUCT-SCOPE.md) e [inventário M4-01](M4-01-INVENTORY.md).

O [roadmap geral v1.1](../planos-antigos/ROADMAP-MVP.md) descreve Biblr 0.3.0. O plano de integração do laboratório OI cobre H3. A consulta às árvores principais, nomes de branches e buscas por roadmap nos commits e PRs de ambos não identificou uma v1.1 exclusiva do MVP4. Esta proposta preserva os dois antecedentes. Se surgir o original, comparar requisito por requisito e registrar divergências antes de ratificar.

Da seção 6 geral, manter 1–7 como entradas e referência de produção 16:9 (pauta, fontes, roteiro, storyboard, aprovação, voz e ativos), 10 para legendas e 13–15 para recuperação, testes e documentação. Adiar 8–9 e 11–12 (Shorts, embalagem e distribuição). A antiga meta de 8–15 minutos e a estimativa de 80 horas não definem o orçamento desta janela.

## Matriz transversal

Decisões sobre contratos e conhecimento. As referências por SHA e interfaces estão em M4-01. Nenhuma linha libera execução ou transferência de código.

| Origem | Decisão | Aplicação e evidência exigida |
|---|---|---|
| Biblr MVP1/2 | REUSE conceitual | Conservar registry, router, dispatcher e hashes request/result. Comparar uma requisição fictícia e sua retomada sem duplicar saída. |
| MVP3 | REFERENCE | Consumir apenas contrato aprovado de roteiro, storyboard, quadros e áudio. Conferir duração e versão sem editar runtime. |
| OI e833ecc · identidade e cenas | ADAPT | Mapear para asset_registry e shot_timeline. Rejeitar autorização sem licença, hash divergente e corte fora do intervalo. |
| OI · grafos e execução | BLOCK para ativação | Distinguir grafo de UI de API. Exigir classes permitidas, links válidos, dependências fixadas e revisão de segurança antes de considerar RenderRequest. |
| OI · evidências de movimento | REFERENCE | Preservar falhas e condições do ensaio. Verificar deslocamento do sujeito separadamente da câmera e dos artefatos. |
| Biblr · Blender, Atlas, voz e montagem | REFERENCE | Comparar capacidades existentes com a mesma cena e voz autorizada. Registrar lacuna antes de propor extensão. |
| AVP · protocolo e 13 lotes Portfolio Innovation 2027 | REUSE de processo | Registrar origem, alternativa, evidência negativa e decisão por ativo. Ideias do portfólio não ampliam WIP. |
| ICS ADR-011 | REFERENCE | Separar ingestão, revisão e aceite. Preservar hash da evidência e revisão humana sem acoplar Store. |
| PIA / Enterprise360 | REFERENCE | Separar relato de artefato verificável. Exigir reprodução e parecer de risco no primeiro vídeo. |
| Repositórios inativos, Sandeco e SAMDSON | BLOCK para incorporação | Cobertura individual e permissões UNKNOWN. Exigir origem, licença, finalidade e autorização por item. |

[Lista por arquivo](M4-01-INVENTORY.json) · 126 = 35 ADAPT + 45 REFERENCE + 46 BLOCK + 0 REUSE direto. Nenhum aprovado para cópia ou execução. A matriz sintetiza interfaces e não substitui a classificação individual.

## Sequência e critérios de saída

| Etapa | Dependência | Saída verificável |
|---|---|---|
| M4-00 | Escopo | Kickoff e limites registrados |
| M4-01 | 00 | Inventário integrado, equivalência ainda aberta |
| M4-02 | 01 | Esta matriz e roadmap, pendentes de revisão e integração |
| M4-03 | 02 aceito, janela válida e bloqueios do lote resolvidos | PR isolado com origem, destino, direitos, segurança, hashes, diff sem colisão, testes de equivalência e reversão por item |
| M4-04 · G0 | 03 e CI | Comparar saídas e regressão com baseline, registrar exclusões e obter aceite do Founder. Arquivo OI exige decisão específica posterior. |
| M4-05 | G0 e autorização experimental | Fixar protocolo, hipóteses, recursos e limites antes de executar |
| M4-06 | 05 | Avaliar cenas de 3–10 s e sequência de 30 s, preservar rejeições |
| M4-07 · G1 | 06 e interfaces aprovadas | 1 min híbrido completo, demonstrar retomada após interrupção |
| M4-08 · G2 | G1 aceito | 5 min, verificar identidade e sincronismo entre cenas |
| M4-09 · G3 | G2 aceito | 10 min, medir deriva e custo de refazer uma cena |
| M4-10 · G4 | G3 aceito | 15 min, reprodução completa, aceite e simulação de 30–120 min |
| M4-11 | G4 aceito | Consolidar evidências, falhas, custos e handoff MVP5 |

Reestimar após G0 e G1. MVP5 prevê engenharia cinematográfica e 30–45 min, MVP6 produção profissional de 60–120 min, MVP7 industrialização e MVP8 autonomia delimitada internacional. Nenhuma dessas etapas futuras está ativa.

## Protocolo proposto para ratificação em M4-05

Wan004 histórico teve 3/3 sucessos técnicos e 0/3 em movimento integral. H3 002/003 teve condições de cache diferentes. Sem reprodução independente. Hipótese a testar futuramente — reservar geração às cenas em que melhore o resultado frente à base programática.

1. Fixar cenas de diálogo, movimento e transição, referências autorizadas, roteiro, duração, idioma, voz e enquadramento. Comparar programático, generativo e híbrido. Registrar versões, parâmetros, seeds, ambiente, cache e hashes. Propor três repetições por condição. Antes do ensaio aprovar limites de tempo, VRAM, cotas, tolerância de sincronismo e ganho mínimo relevante. Sem limites, suspender.
2. Pontuar de 1 a 5 identidade, continuidade, movimento intencional, composição e ausência de artefatos. 1 indica falha impeditiva, 3 requer retrabalho, 5 atende integralmente. Proposta de média mínima 4/5 com revisão humana, melhoria relevante sobre a base e zero defeito crítico técnico, de direitos ou segurança. Registrar rejeições e divergências. Métricas automáticas são auxiliares.
3. Em cada G1–G4 entregar MP4 completo reproduzível, áudio e legendas sincronizados, manifesto, ambiente, relatório de QA, teste de recuperação e aceite explícito do Founder. Se falhar, manter o último gate aceito, isolar a cena, corrigir e repetir sob autorização.
4. Registrar tempo total, horas CPU/GPU, pico VRAM, tokens, cotas, intervenção humana, reutilização, aprovados/tentativas e retrabalho. Dividir tempo e custos totais, incluindo rejeições, pelos minutos aprovados. Com denominador zero registrar indisponível. Separar caixa de custo econômico. Simular escala variando fração gerada e taxa de rejeição. CTR, retenção, RPM e ROI dependem de dados futuros.

## Recuperação de ideias por marco

Consultar [recorte documental da PR AVP #104 — ideias e evidências do MVP4](M4-03-REUSO-E-EVIDENCIAS.md) em cada sessão e antes da revisão dos marcos pertinentes, inclusive M4-11. Aplicar critérios e autorizações existentes; registrar mudanças materiais, rejeições e aprendizados para MVP5, sem promover ideias nem alterar os gates.

## Checkpoint e retomada

PASS documental para reconciliação de fontes e contagem. PARTIAL para proveniência, direitos, cobertura externa e equivalência. NOT_RUN para runtime, regressão de migração, geração e GPU. Sem Benchmark005, provedor, publicação, deploy, alteração de governança ou novo pipeline. Reversão por descarte ou revert deste PR documental.

**Próxima ação única** — Founder revisar M4-02 após checks e confirmar saldo da janela. Sem integração automática.

Prompt portátil — Leia COMECE POR AQUI no AVP, valide FD-017, entrega, horas e prazo. Confira main, CI, aceite de M4-02 e inventário. Se válidos, delimite o primeiro lote de M4-03 e comprove direitos, segurança e ausência de colisões antes de qualquer cópia. Se faltar evidência, registre UNKNOWN e mantenha o item bloqueado. Preserve MVP3, WIP 1 e R$0. Não arquive OI.

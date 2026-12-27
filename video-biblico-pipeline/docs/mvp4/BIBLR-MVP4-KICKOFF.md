# BIBLR MVP 4 — Reunião de kickoff e termo de abertura
Data: 25/12/2026. Versão 1.0. Escopo v1.1 aprovado.
## Mandato e produto
AVP FD-017, BIBLR-MVP4-GENERATIVE-001, P0, WIP=1, R$0 incremental. POC de motor audiovisual híbrido integrado: recebe tema, idioma, público, estilo, duração e orçamento; entrega MP4 completo, narração, legendas, áudio sincronizado, manifesto e evidências de qualidade, tempo, custos e direitos. Marcos 1/5/10/15 minutos. Founder aprova roteiro e vídeo. MVP8 é produto empresarial autônomo; MVP4 é laboratório, não fábrica final.
## Adendo documental — 26/12/2026: independência temática e recuperação de ideias

O Founder esclareceu nesta sessão: o MVP4 é uma POC de **motor audiovisual híbrido independente de tema**. O campo `theme`/tema do contrato é uma entrada do briefing, não um valor fixo bíblico. Narrativas bíblicas são um caso de uso histórico e opcional; podem ser escolhidas pelo Founder, assim como outros temas originais lícitos. Cada briefing deve determinar público, idioma, estilo, fontes, intenção narrativa e regras editoriais aplicáveis. Fidelidade bíblica continua obrigatória nas produções bíblicas; não é requisito temático universal do motor MVP4. A ADR-001 e os documentos/regras dos MVP1–3 conservam seu contexto histórico e suas obrigações. Não renomear `video-biblico-pipeline`, modificar prompts/runtime legado ou liberar outro produto por este adendo. Qualquer adaptação de contrato/editorial que exija alterar invariantes passa pelos gates e autorizações vigentes.

As PRs [Biblr #382](https://github.com/Mayerikson/Biblr/pull/382), [AVP #104](https://github.com/Mayerikson/ai-venture-powerhouse/pull/104) e [AVP #105](https://github.com/Mayerikson/ai-venture-powerhouse/pull/105) integradas são insumos documentais, não escopo de implementação adicional. [Escopo](MVP4-PRODUCT-SCOPE.md), [roadmap v1.2](M4-02-ROADMAP-v1.2.md) e [matriz por marco](M4-03-REUSO-E-EVIDENCIAS.md) registram quando recuperar, avaliar, reutilizar ou adiar cada ideia. A IA consulta a matriz e deltas AVP em cada sessão e antes do aceite de cada marco, registrando decisão e evidência; no M4-11 transfere o aprendizado aos MVPs seguintes. Mantêm-se 1/5/10/15 min, gates, R$0, WIP=1, FD-017 e aprovação humana; nenhuma integração, geração ou prioridade nova.

## Referências
- [Contrato de escopo](MVP4-PRODUCT-SCOPE.md), [PR374](https://github.com/Mayerikson/Biblr/pull/374), merge 3f03c47f9120384584c624825c1c86ff2a017724, [CI aprovado](https://github.com/Mayerikson/Biblr/actions/runs/51879894145).
- [AVP PR103](https://github.com/Mayerikson/ai-venture-powerhouse/pull/103), FD-017 e active-delivery.yml.
- [OI PR3](https://github.com/Mayerikson/oi/pull/3), checkpoint organizador; baseline OI e833ecc36ae0ed3384c4a8ba6b4d36f42569c1b4. Biblr histórico 22283173fe96cae4a97fdd9984fdb11f2f79d460; reconciliar destino com main atual.
## Responsabilidades
Founder: patrocinador, cliente inicial, orçamento, aprovação de roteiro/vídeo, merges e mudanças de escopo. ChatGPT: gerência, auditoria, engenharia, QA, documentação e recomendações durante sessões autorizadas, sem trabalho autônomo entre sessões. Claude: reservado ao MVP3, sem trabalho simultâneo. AVP: governança normativa; GitHub: versionamento e CI. Ferramentas especializadas selecionadas por evidências. Papéis funcionais, não equipe contratada.
## Patrimônio inicial
OI PR1: ModelJutsu, workflows/notebooks Kaggle, H3, Wan e licenças. PR2: QA técnico/temporal sintético, não universal. Wan004: 3/3 técnico, 0/3 movimento integral, 65 frames por clipe, 832x480, 24fps, 2,708s; lote 1010,53s, pico 14411MiB, um T4. H3 002/003: 1s em 746/732s, cache confunde comparação, direitos pendentes. Biblr: Atlas 4/5 histórico, 9 cenas ~55s sem áudio reportadas, Blender/OIDN CPU, roteador multimodal, contratos e QA existentes. Qwen3-TTS Colab reportado, artefatos a recuperar. ICS/PIA/AVP: inteligência, auditorias e ideias a recuperar. Inventário integral, equivalência, licenças e mídia externa pendentes. Nenhum novo teste nesta reunião.
## Programação e entregáveis
Primeira tranche: até 30/12/2026 ou cinco horas do Founder, o que ocorrer primeiro, ou parada antecipada por troca WIP explícita, segurança, direitos ou custo. Horas consumidas desconhecidas. Não é prazo de conclusão do MVP4.

| Etapa | Entrega | Dependência | Estimativa |
|---|---|---|---|
| 00 | Kickoff e escopo | PR374 | sessão atual |
| 01 | Inventário por SHA e classificação | escopo | 1–2 sessões |
| 02 | Matriz transversal e roadmap v1.2 | inventário | 1–2 sessões |
| 03 | PR isolada de migração e equivalência | direitos e colisões resolvidos | 1–3 sessões |
| 04 | Aceite G0 e decisão sobre arquivo OI | CI e regressão | 1 sessão |
| 05 | Comparação tecnológica e protocolo | G0 e autorização aplicável | 2–4 sessões |
| 06 | Cenas 3–10s e sequência 30s | hipótese e critérios | 2–4 sessões |
| 07 | G1: 1 min híbrido | base MVP3 ou interfaces aprovadas | 2–4 sessões |
| 08 | G2: 5 min | G1 | 2–4 sessões |
| 09 | G3: 10 min | G2 | 2–4 sessões |
| 10 | G4: 15 min e aceite | G3 | 2–4 sessões |
| 11 | Encerramento e handoff MVP5 | G4 | a estimar |

Estimativas preliminares, não compromissadas; dependem de cotas, disponibilidade, evidências e autorizações. Reestimar após G0/G1. Sem data final confiável antes disso.
## Aceite e indicadores
G0: inventário, origem, hashes, REUSE/ADAPT/REFERENCE/BLOCK, ausência de colisão, equivalência e regressão; aceite antes de arquivar OI. G1–G4: MP4 completo reproduzível, áudio/legendas sincronizados, qualidade artística proposta >=4/5, zero defeito crítico, continuidade, movimento, identidade, recuperação, direitos e segurança; melhoria relevante sobre baseline. Fixar limites de tempo, custo e repetição antes dos testes. Medir tempo ponta a ponta e por minuto aprovado, aprovação/retrabalho, VRAM, GPU/CPU horas, tokens/cotas, custo caixa e econômico separados, intervenção humana e reutilização. Futuro: CTR, retenção, RPM e ROI com dados reais; recuperar métricas históricas antes de criar novas.
## Riscos
Dependência MVP3: não alterar runtime; usar interfaces existentes, bloquear integração final se necessário. GPU/cotas/tempo: pequenos testes autorizados, métodos híbridos e checkpoints. Direitos H3/mídia: bloquear até evidência; não migrar segredos, pesos ou mídia protegida. Duplicação: auditoria transversal. Escopo infinito: mapear tarefa ao requisito/gate; registrar ideias fora de escopo sem executar. Qualidade sem retorno: medir custo/tempo por minuto aprovado. Perda de contexto: checkpoint versionado e uma próxima ação.
## Rotina de acompanhamento
Em cada sessão: COMECE POR AQUI, ler escopo, recuperar evidências, identificar concluídos, impedimentos e riscos, executar uma entrega autorizada, registrar diff/checks/horas do Founder e próxima ação. Replanejar por evidências sem expansão automática. Global-first, modularidade, experimentação, melhoria contínua e qualidade-custo-tempo conforme contrato. Idiomas e thumbnails são hipóteses delimitadas, não fábrica internacional agora.
## Restrições e ata
MVP1/2 congelados; MVP3 pausado, retorno Claude esperado 30/12 não garantido. Sem merge automático, GPU nova, Benchmark005, serviços pagos, deploy, publicação, ativação externa ou alteração de runtime MVP3. Arquivo OI só após equivalência e aceite específico. Kickoff não amplia autorização. Próxima ação única M4-01: inventário integral OI por SHA e mapa de destinos Biblr, incluindo duplicações, direitos, segurança e lacunas; depois roadmap v1.2 e migração conforme FD-017. Nenhuma migração, auditoria integral ou nova execução nesta reunião. Estado de horas e cotas desconhecido. Registro documental submetido ao Founder para merge.

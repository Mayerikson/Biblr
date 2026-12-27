# M4-03 · Lote 10 — serviço declarado, regressão técnica e fechamento da triagem

27/12/2026 BRT · FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE, P0, IN-SCOPE. WIP=1, R$0 incremental. Founder confirmou merge #388 e continuidade na janela vigente, até 30/12/2026 ou cinco horas cumulativas do Founder, primeiro limite; saldo anteriormente confirmado, consumo exato/quotas UNKNOWN. Sem reinício do teto. MVP1/2 congelados, MVP3 pausado para Claude, ICS pausado, PIA congelado; motor MVP4 independente de tema. Nenhuma mudança de escopo, runtime ou prioridade.

## Preflight e recuperação

- [Biblr #388 integrada](https://github.com/Mayerikson/Biblr/pull/388) em `c58628e3f3d7f0c66e2805ba2026007f434af7c3`; [CI push 52047295279 SUCCESS](https://github.com/Mayerikson/Biblr/actions/runs/52047295279), [CI PR 52047302223 SUCCESS](https://github.com/Mayerikson/Biblr/actions/runs/52047302223) e [CI pós-merge 52047929725 SUCCESS](https://github.com/Mayerikson/Biblr/actions/runs/52047929725). [Checkpoint anterior](M4-03-INFERENCE-CONTRACT.md), [kickoff](BIBLR-MVP4-KICKOFF.md), [escopo](MVP4-PRODUCT-SCOPE.md) e [roadmap v1.2](M4-02-ROADMAP-v1.2.md).
- AVP [#107 integrada](https://github.com/Mayerikson/ai-venture-powerhouse/pull/107) em `4b1001a664492f5fee01c3df219595f4f6d5caf4`, [CI 52047237380 SUCCESS](https://github.com/Mayerikson/ai-venture-powerhouse/actions/runs/52047237380); [FD-017](https://github.com/Mayerikson/ai-venture-powerhouse/blob/4b1001a664492f5fee01c3df219595f4f6d5caf4/portfolio/active-delivery.yml) mantém a mesma entrega. [Parecer HyperFrames, H3, continuidade e dramas](https://github.com/Mayerikson/ai-venture-powerhouse/blob/4b1001a664492f5fee01c3df219595f4f6d5caf4/docs/PORTFOLIO-IDEA-REVIEW-HYPERFRAMES-H3-DRAMA-2026-12-26.md) e [registro central](https://github.com/Mayerikson/ai-venture-powerhouse/blob/4b1001a664492f5fee01c3df219595f4f6d5caf4/portfolio/FUTURE-IDEA-REGISTER.md). Preservar decisões #104/#105/#106, [matriz anterior](M4-03-REUSO-E-EVIDENCIAS.md) e [recorte lote 8](M4-03-STORAGE-REVIEW.md).
- REUSE dos contratos de [grafo](../../labs/mvp4/oi/workflow_review.py), [recuperação](../../labs/mvp4/oi/recovery_review.py), [armazenamento](../../labs/mvp4/oi/storage_review.py), [inferência declarada](../../labs/mvp4/oi/inference_contract.py), [resumo de movimento](../../labs/mvp4/quality/motion_summary.py) e [evidência técnica](../../labs/mvp4/quality/wan004_evidence.py). Preservar [compute runtime](../../vbp/compute_runtime.py), [dispatcher](../../vbp/multimodal/dispatcher.py) e [continuidade](../../vbp/continuity_audit.py). Lacuna: separar presença declarada de catálogo, vínculo da instância, encerramento declarado e integridade técnica. Alternativas: revisão offline isolada (adotada), copiar cliente de serviço/CLI/detector e rodar (BLOCK agora), instalar novos pacotes (HOLD). Nenhuma nova métrica, dependência ou mecanismo operacional.

## Delta público AVP #107 por fase — CAPTURE-ONLY

| Marco | Recuperação pertinente, decisão e gatilho |
|---|---|
| M4-03/04 G0 · D08/E21/B14 | REUSE estado persistente, versões, integridade de contexto/modelos, contraprovas e recuperação seletiva; reaproveitar verificação de grafo/recibos e baseline, não novo executor, H3, HyperFrames ou métrica experimental. |
| M4-05/06 | REUSE conceitos de brief→roteiro/cenas editáveis→narração/legendas→render, diagramas animados, cortes/transcrição/motion, variação e transições originais, previs 3D simples, fichas de identidade/objeto, cenário mestre e ângulos, modo corte ou continuidade de contexto, versões por segmento e pós-produção de texto/som. Comparar mesma cena/briefing e baseline native/programático/generativo/híbrido, continuidade, custo/tempo por trecho aprovado, dependências e direitos. HyperFrames experimental HOLD salvo lacuna real e gate; H3/LoRA/ComfyUI, Anime Studio/MCP e ferramentas/repos de motion/skills HOLD; não copiar templates, IP, personagens, prompts, trilhas ou estética distintiva. |
| M4-07/08 G1/G2 | REUSE continuidade intersegmento (estado persistente de personagem/objeto/cena e invalidação seletiva), sincronismo, áudio original autorizado, revisão humana, custo por minuto aprovado; 1/5 min. Não tornar valores de contexto, duração, créditos ou tentativas relatados pelo fornecedor em requisitos universais. |
| M4-09/10 G3/G4 | REUSE análise de deriva, dependências, retomada localizada, integridade e custo total por vídeo aceito de 10/15 min; não extrapolar para longa duração. |
| M4-11 → MVP5–8 | Recuperar lições e falhas: MVP5 direção/previs/câmera/motion original/identidade; MVP6 continuidade longa e estado entre cenas, edição e áudio; MVP7 escala, variedade e custo após repetibilidade; MVP8 idiomas, cultura, mercados e distribuição elegível. Incentivos/dramas/canais HOLD; demanda e receita não comprovadas. |

A referência central continua AVP; nenhum novo repo, skill, pipeline, ferramenta ou tarefa. HOLD acesso/instalação/fornecedor até lacuna, licença, segurança, custo, evidência e autorização; REJECT duplicação de fábrica, burla de quota e cópia de conteúdo protegido. Benefício econômico/artístico não medido; revisão própria, não independente. Consultar antes de cada marco, incluindo M4-11.

## Decisões sobre os nove candidatos remanescentes

[Revisor de serviço](../../labs/mvp4/oi/service_review.py) e [testes](../../tests/test_mvp4_oi_service_quality_review.py), novos destinos isolados. Nove fontes originais revisadas privadamente e conferidas com o inventário fixo; sem publicar seus conteúdos privados, hashes, endpoints, flags, dados de modelos, mídia ou paths reais. Direitos declarados de adaptação de código não estabelecem direitos dos modelos, mídia ou serviços.

| Grupo dos candidatos originais | Quantidade | Decisão |
|---|---:|---|
| Contrato de ciclo de vida de serviço e seu teste | 2 | ADAPT parcial — revisão de declarações, catálogo, vínculo da instância, prazo e encerramento; BLOCK lançamento, probe, logs, processo, terminate/kill e execução real. |
| Regressão sintética de resumo temporal | 1 | ADAPT parcial — casos de transição repetida/estática, salto, ausência de salto e entrada vazia usando resumo público existente; sem nova métrica. |
| Inicializador de pacote vazio e CLI agregador | 2 | REFERENCE — organização/importação isolada já existente; não duplicar CLI, execução implícita ou rotas por diretório. |
| Detector visual específico e respectivo teste | 2 | REFERENCE/HOLD — hipótese restrita a caso histórico, não generaliza para o motor independente de tema. Extrator e dependências não migrados; só reavaliar com lacuna, mídia/direitos, protocolo e autorização. |
| Teste de extrator de movimento por imagem | 1 | REFERENCE/HOLD — distingue extração de vetores do resumo de vetores declarados; não copiar extrator ou instalar dependências. |
| Lista de dependências sem fixação | 1 | REFERENCE/BLOCK instalação — sem requisito ou alteração de dependências agora, rever versão/direitos/compatibilidade se lacuna autorizada. |

Total: 3 ADAPT parciais, 6 REFERENCE/HOLD/BLOCK de partes, nove candidatos abordados. Não são nove componentes operacionais homologados. Inventário histórico imutável; decisões não promovem arquivos BLOCK nem autorizam cópia de dados privados.

## Contrato de serviço offline

- `review_service_contract`: plano declarativo OFFLINE_REVIEW em bytes JSON e digest esperado obrigatório, hash do grafo, identificador canônico de tentativa e deadline inteiro positivo limitado. Valida grafo pelo perfil fechado já existente; deriva classes, nomes de portas e contagem mínima de saídas necessárias; não importa grafo como execução.
- Snapshots normalizados de início, prontidão e encerramento vinculam digest de plano, tentativa e instância declarada. Catálogo de prontidão normalizado tem nomes de portas e contagens de saídas; formatos, duplicidades, limites ou bind inválidos são rejeitados. Não é objeto de API real, assinatura de tipo, instalação, versão de nó ou compatibilidade de runtime. Uma classe presente não equivale à prontidão.
- Saída prematura, catálogo com lacunas, instância divergente, deadline excedido/timeout ou encerramento reportado ainda ativo → DECLARED_CONFLICT; dados ausentes ou incompletos → DECLARED_INCOMPLETE. DECLARED_CONSISTENT só representa conjunto de declarações completas e coerentes, não prova de listener, processo, resposta real, saúde, limpeza ou direitos. Código declarado de saída não garante ausência de subprocessos.
- Toda saída mantém start_allowed, execution_eligible, retry_eligible, terminate_allowed e reuse_eligible falsos; runtime, limpeza real, schema real, direitos, modelos e quota NOT_ASSESSED. Nenhum ID de instância/tentativa, nome de nó, prompt, caminho ou dado bruto retornado. Sem ler/gravar arquivo, subir serviço, consultar rede, controlar processo ou executar ação. Testes de qualidade chamam o resumo existente sem inferir movimento do sujeito ou publicação.

## Evidências e reconciliação integral da triagem

- PASS — 18 novos testes (13 serviço e 5 regressão de qualidade, com casos múltiplos); `python -m unittest discover -s tests -p test_mvp4_oi_service_quality_review.py -v`. PASS — 114 focados acumulados (96 anteriores +18), `python -m unittest discover -s tests -v`; 18 arquivos anteriores conferidos com main por SHA Git; compileall. BLOCKED pytest local indisponível; CI integral do head a conferir. Helpers reduzidos verificados anteriormente; não é regressão integral.
- PASS — nove blobs de origem validados privadamente. Comparação somente da função histórica de ciclo de vida extraída via AST, com processo, rede, relógio e log inteiramente simulados em memória e sem efeitos externos. 4/4 contraprovas aceitas historicamente agora rejeitadas/conflito: presença de só uma classe, entrada de catálogo inválida, instância não vinculada, deadline booleano. Prazo fora do limite recusado por ambos. Regressão curta de resumo temporal reaproveitada. Não equivale a teste de processo, ambiente ou mídia real.
- PASS — reconciliação privada dos candidatos por lotes, sem repetir identificadores da origem no documento público:

| Lote | Candidatos abordados | Acumulado |
|---|---:|---:|
| 1 — cenas | 2 | 2 |
| 2 — personagens | 2 | 4 |
| 3 — mídia | 1 | 5 |
| 4 — movimento | 2 | 7 |
| 5 — evidência técnica | 3 | 10 |
| 6 — grafo | 4 | 14 |
| 7 — recuperação | 4 | 18 |
| 8 — armazenamento | 4 | 22 |
| 9 — aquisição/inferência | 4 | 26 |
| 10 — serviço/qualidade | 9 | 35 |

Os 35 candidatos originais ADAPT são distintos; contagem cruzada com inventário (35/35, sem repetição). Na main: 26/35. Após integração: **35/35 triados (100% desta triagem, não 100% da migração operacional nem do produto)**; zero candidatos dessa classe sem decisão. As 45 REFERENCES e 46 BLOCK do inventário original preservadas; partes excluídas, prova de direitos/segurança e equivalência operacional relevantes permanecem para revisão e aceite. Não reclassificar o inventário histórico.

M4-00/01/02 integrados (3/12 = 25% dos marcos por contagem); M4-03 em revisão de fechamento. G0 pendente, Wan004 histórico 3/3 técnico e 0/3 movimento integral, nenhum vídeo completo MVP4 homologado (0/4). NOT_RUN: direitos/segurança runtime, mídia real, serviço, GPU, quota, geração, integração completa, benchmark e homologação. Economia e ganho artístico NÃO MEDIDOS; custo incremental R$0, consumo de horas/econômico UNKNOWN. Rollback por descarte/revert. OI não arquivado.

Este relatório isolado é o checkpoint atual do lote 10; matriz e handoffs históricos permanecem intactos para proteção das fontes. Próxima ação única: Founder revisar diff e checks desta PR e decidir merge. Após integração e revalidação FD-017/saldo/prazo, compilar **revisão de fechamento do M4-03 e pacote de decisão M4-04/G0**: conferir baseline, revisão das exclusões e direitos/segurança, CI integral, equivalências/contraprovas, efeitos operacionais não testados, reversão e aceite do Founder. Não marcar G0 PASS, arquivar OI, ativar servidor, ou iniciar M4-05 sem aceites/autorizações aplicáveis. Nenhuma nova geração.

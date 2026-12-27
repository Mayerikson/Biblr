# MVP4 — revisão de ideias e evidências por marco

26/12/2026 · FD-017 · BIBLR-MVP4-GENERATIVE-001 · CAPTURE-ONLY para ideias, IN-SCOPE para esta documentação explicitamente autorizada pelo Founder. Base Biblr `96dfc10a7db02b03a5429e15a7bdb484cc085065` (#381 integrada, CI 52023778849 SUCCESS). Base AVP `17bb7f327abdb05295e582b5c9c54fdf0f5bca88` (PR #104 integrada, CI 52024617681 SUCCESS).

## Objetivo e fonte de verdade

Aplicar o [ciclo de desenvolvimento](../DEVELOPMENT-CYCLE.md) e a recuperação de conhecimento já exigida no [escopo MVP4](MVP4-PRODUCT-SCOPE.md) à triagem DobraLabs/curadoria de 26/12. O [registro central AVP](https://github.com/Mayerikson/ai-venture-powerhouse/blob/17bb7f327abdb05295e582b5c9c54fdf0f5bca88/portfolio/FUTURE-IDEA-REGISTER.md#2026-12-26--dobralabs-curadoria-e-evidências-audiovisuais) e sua [PR #104](https://github.com/Mayerikson/ai-venture-powerhouse/pull/104) preservam todas as famílias de ideias. Este documento é um recorte para decisão no MVP4. Não cria outro registro, item de backlog, gate, orçamento, arquitetura ou autorização. O cliente interno é o Founder, que precisa de vídeo fiel à intenção, com qualidade, segurança e menor retrabalho. Demanda externa e retorno econômico não demonstrados.

## Matriz de recuperação no desenvolvimento

| Marco já previsto | Ideia e problema | Reuso a consultar | O que verificar/registrar antes de decidir |
|---|---|---|---|
| M4-03, M4-04 (G0) | D08 — mídia tecnicamente válida pode não cumprir a ação prevista. Curadoria visual e avaliação de movimento. | [Mídia](M4-03-MEDIA-QC.md), [movimento global](M4-03-MOTION.md), [evidências existentes](../../vbp/multimodal/benchmark_evidence.py), [inventário](M4-01-INVENTORY.md). | Recuperar Wan004 e preservar rejeições. Distinguir movimento do sujeito, câmera, fundo, artefatos e integridade. Comparar com baseline apenas se entradas e saídas forem pareadas e confiáveis. Não usar um vídeo como sua própria referência de equivalência. |
| M4-05 | D08/E21 — hipótese verificável por cena antes de experimentar. | [Roadmap](M4-02-ROADMAP-v1.2.md#protocolo-proposto-para-ratificação-em-m4-05), [planejamento](M4-03-SCENES.md), [personagens](M4-03-CHARACTERS.md). | Antes de geração autorizada, explicitar ação, trajetória, câmera, duração, identidade, enquadramento, referências e direitos. Comparar programático, generativo e híbrido com a mesma intenção, critérios e limites; não escolher ferramenta pelo catálogo ou popularidade. |
| M4-06 | E21 — engenharia de prompts visuais, composição por referências e continuidade. | Registro de ativos, referências existentes e [auditoria de continuidade](../../vbp/continuity_audit.py). | Julgar o resultado observável e não só a semelhança entre prompts. Separar personagem, cenário, objeto, ação e câmera. Registrar aceitos/rejeitados, motivo, parâmetros e custo/tempo observado de refazer; se não houver licença ou evidência, bloquear adoção afetada. |
| M4-07–M4-10 (G1–G4) | D08/E21 — aprender com falhas entre cenas e na ampliação de duração. | Montagem, áudio, legenda, QA, rastreabilidade e retomada já previstos no escopo. | Usar os mesmos critérios aprovados de cada gate. Distinguir prova isolada de sequência completa, qualidade, sincronismo, recuperação, tempo e custo por minuto aceito, inclusive rejeições. Reabrir uma ideia somente quando a evidência mudar a decisão. |
| M4-11 e entrada MVP5 | D08/E21 — transferir o aprendizado cinematográfico. | Checkpoint e handoff existentes, histórico AVP e benchmarks positivos/negativos de todos os projetos. | Retomar decisões anteriores, limitações, direitos e falhas; comparar oportunidades antigas com novas referências. Se persistir uma lacuna, recomendar o menor ensaio informativo no escopo futuro autorizado. MVP5 permanece condicional. |

## Caso de referência recuperado — Wan004

Fonte: [OI, checkpoint de 25/12/2026](https://github.com/Mayerikson/oi/blob/e833ecc36ae0ed3384c4a8ba6b4d36f42569c1b4/CHECKPOINT-ORGANIZADOR-MVP4-2026-12-25.md). Em 26/12, na análise que originou AVP #104, o Founder forneceu três MP4 e relatório JSON. Os hashes dos três MP4 conferiram com o histórico e com o JSON. A inspeção amostral mostrou clipes de 2,708 s, 832×480, 24 fps, sem áudio. O resultado histórico de decodificação/validade técnica foi 3/3; aceite integral do movimento foi 0/3. O briefing exigia barco vermelho indo da esquerda para a direita, câmera fixa.

| Seed | Observação visual da amostra | Aceite histórico do briefing |
|---|---|---|
| 22 | Deslocamento horizontal insuficiente; água e fundo variam. | REPROVADO |
| 23 | Deslocamento observado no sentido contrário. | REPROVADO |
| 24 | Deslocamento horizontal insuficiente. | REPROVADO |

A câmera permanece inconclusiva. Não há inferência estatística para outros vídeos. O arquivo de verificação adicional não foi recuperado, e a mídia permanece fora do Git. Disponibilidade futura local deve ser confirmada; não se presume que esta PR transporte os vídeos. Nenhuma execução ou qualificação independente foi feita nesta sessão documental.

O [lote #381](https://github.com/Mayerikson/Biblr/pull/381) resume indicadores temporais e vetores globais a partir de relatórios. Não distingue movimento da câmera e do sujeito por si só. O [lote de mídia](M4-03-MEDIA-QC.md) exige dois relatórios confiáveis de origem e saída e testa presença de vídeo/áudio e diferença de duração. Wan004 é silencioso e as três seeds não são pares de origem e saída. Essa evidência não valida a comparação de streams de ponta a ponta. Preservar o resultado negativo para revisar G0/gates autorizados sem repetir geração por rotina. Nenhum G0/G1 é aprovado por esta captura.

## Recuperação cíclica durante o trabalho

Em cada sessão autorizada do MVP4 e antes de fechar um marco, conforme escopo e ciclo existentes:

1. Revalidar FD-017, main, checkpoint CURRENT, PRs abertas, CI e saldo. Consultar esta matriz pelo marco em curso e a captura AVP #104; verificar somente deltas relevantes do registro central desde o checkpoint anterior, incluindo ideias descobertas no meio do desenvolvimento.
2. Para cada ideia pertinente, identificar a lacuna real e a capacidade já disponível. Registrar em handoff: referência da ideia, evidência atual, contraprova/falha, decisão REUSE/ADAPT/VALIDATE/HOLD/REJECT e motivo, limites/direitos, e condição concreta para reconsiderar. Não repetir discovery aprovado nem instalar serviço automaticamente.
3. Se não houver mudança material, anotar que as referências foram consultadas e seguir o próximo passo autorizado. Se houver uma nova hipótese ou falha, preservar a captura central quando autorizado, vinculando ao marco, sem criar tarefa ou mudar a fila. Se indisponível, marcar NOT_PERSISTED e conservar o prompt.
4. Em M4-11, levar ao handoff de MVP5 as ideias testadas, aceitas, recusadas ou ainda incertas, com versões, evidências e custos reais ou UNKNOWN. Na abertura de MVP5, repetir a recuperação ampla e aprofundar deltas e lacunas pertinentes; não promover automaticamente a proposta antiga.

## Ideias mantidas no AVP para depois

Triagem editorial, títulos e capas (MVP3 pausado; só hipótese de empacotamento delimitada se exigida pelos gates e autorizada); roteiro longo/fidelidade (MVP6), cortes/carrosséis de originais autorizados (MVP7), sinais internacionais e distribuição (MVP8), automações comerciais (ICS pausado), operações de PIA (congelado). Não importar n8n, credenciais, mídia de terceiros, dados brutos, modelos ou skills. Licenças variam por arquivo; material de carrossel tem restrições e direitos dos modelos ainda exigem comprovação. O catálogo DobraLabs apresenta capacidades alegadas; não prova economia, direitos, operação ou demanda. Não houve novo levantamento externo nesta sessão. Nenhuma oportunidade nova qualificada além da recuperação já analisada na #104.

## Continuidade, limites e aceite desta PR

- AVP `17bb7f327abdb05295e582b5c9c54fdf0f5bca88` #104 integrada, governança CI verde; Biblr `96dfc10a7db02b03a5429e15a7bdb484cc085065` #381 integrada, CI verde; ICS 630b2f8 #226 última integração, pausado (sem novo run da main localizado); PIA 76daf48 #55 integrado, CI verde, congelado; OI e833ecc #3 integrado, sem CI localizado. O YAML conserva referências históricas anteriores ao progresso Biblr/OI. Sem alteração administrativa.
- WIP 1/1, R$0 incremental, janela até 30/12/2026 ou cinco horas acumuladas do Founder, o que chegar primeiro; saldo atual das horas e créditos UNKNOWN. Autorização atual é apenas para esta PR documental. MVP3 pausado, G0 pendente; 28 candidatos ADAPT ainda não abordados conforme #381, sem alegar percentual. Sem nova GPU, Benchmark005, mudança de runtime, instalação, publicação, gasto ou merge.
- Parecer consultivo: aproveitar a evidência já recuperada no momento pertinente evita repetir geração e reduz risco de falso aceite; comparar com manter o plano sem novo recorte, repetir geração (vedado agora) e adiar automações/futuras ideias. Confiança média na utilidade operacional; probabilidade INDETERMINATE e retorno não medido. Scorecard parcial da #104 preservado, sem nova pontuação nem ranking. Relatórios privados não reabertos. Revisão própria, não independente.
- Alterações previstas: este Markdown, referência no roadmap, CURRENT, HANDOFF, BIBLR_AI_HANDOFF e CHANGELOG. Verificação documental de links locais, diff e escopo; CI no head a confirmar. Testes locais de runtime NOT_RUN, nenhuma nova mídia ou aceite operacional/comercial. Reversão por não integrar ou reverter o diff documental autorizado.
- **Próxima ação única:** Founder revisar esta PR e seu CI e decidir o merge. Após integração, a sessão de desenvolvimento recupera a matriz e revalida o lote corrente de M4-03 antes de qualquer alteração. Aceitar a documentação se cada marco recuperar sua evidência, se as falhas e direitos forem preservados e se não houver nova obrigação de implementação ou mudança de estado.

### Prompt portátil de retomada

> Leia esta PR documental do Biblr (branch docs/mvp4-evidencia-movimento-20261226) e https://github.com/Mayerikson/Biblr/blob/main/video-biblico-pipeline/docs/mvp4/M4-03-REUSO-E-EVIDENCIAS.md. Revalide main, PR, checks e aceite do Founder; base conhecida 96dfc10a7db02b03a5429e15a7bdb484cc085065. Recupere FD-017 em https://github.com/Mayerikson/ai-venture-powerhouse e PR #104 do AVP (integrada na base 17bb7f327abdb05295e582b5c9c54fdf0f5bca88), WIP, autorização, saldo, prazo, CURRENT e roadmap v1.2. Na etapa atual, consulte a matriz deste documento, identifique lacunas e compare evidências antigas e novas com a capacidade existente. Registre decisão, fonte, contraprova, resultado e próximo passo no handoff. Se for M4-11, preserve os aprendizados para a entrada do MVP5. Nenhuma ideia é tarefa automaticamente. Não altere o escopo, execute geração ou gaste recursos sem autorização vigente; sem merge automático. Se houver bloqueio, registre e pare a ação afetada. Este prompt não concede autorização.

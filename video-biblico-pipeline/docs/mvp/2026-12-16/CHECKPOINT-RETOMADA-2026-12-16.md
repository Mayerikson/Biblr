# Biblr — checkpoint de retomada e auditoria DSS001

**Data:** 16/12/2026  
**Repositório:** Mayerikson/Biblr  
**Módulo:** video-biblico-pipeline  
**Episódio:** DSS001 — Manuscritos do Mar Morto  
**Branch:** docs/dss001-editorial-reconciliation-2026-12-16  
**PR:** https://github.com/Mayerikson/Biblr/pull/92  
**Base:** main em 6aa547db4107da3ed92d1ce5971593d24c028212  
**Estado no momento do checkpoint:** PR #92 aberta em Draft; sem merge.

## 1. Resumo

Retomada executada a partir de CHECKPOINT-FIM-DE-SESSAO.md. A sessão fechou a primeira rodada de auditoria factual e visual do storyboard oficial, iniciou uma matriz de evidências por afirmação e preparou uma nova versão de trabalho do recorte CVI-19.

**Resultado atual do storyboard oficial:** 27 PASS, 0 WARN, 0 FAIL na revisão documental e de direção de arte. Isso não significa que imagens já tenham sido geradas ou aprovadas: os prompts ainda precisam de revisão humana antes do gate de mídia.

**O CVI-19 V2 continua pendente de aprovação humana.** A V1 e DEC-002 foram preservadas.

## 2. Artefatos criados/atualizados

1. AUDITORIA-HISTORICA-VISUAL-27-CENAS.md — revisão histórica e visual por cena, com fontes e limites.
2. MATRIZ-EVIDENCIAS-DSS001-27-CENAS.md — 27 linhas, uma por cena, com afirmações centrais, localizadores e ressalvas.
3. cvi-19/storyboard-revisado-v2.json — nova cópia de trabalho do recorte CVI-19.
4. roteiro.json e roteiro.md — cena textual de Isaías atualizada e referências de seção refinadas.
5. storyboard.json — cena 12 sincronizada, referências por cena refinadas e prompts das cenas 4, 9 e 15 tornados conceituais/arquivísticos.
6. HANDOFF.md e docs/ROADMAP-MVP.md — estado de continuidade atualizado.
7. AUDITORIA-FACTUAL-DOCUMENTAL.md e MATRIZ-RASTREABILIDADE-CVI19.md — preservadas como registros preliminares, com indicação de que a auditoria nova é a referência atual.

## 3. Correções factuais e editoriais

- Cena 12 do storyboard oficial: Isaías 53:11 especificado com a variante “luz”; Isaías 2:9b–10 especificado como ausência no 1QIsaᵃ, com outros testemunhos e interpretação debatida. O texto evita afirmar qual forma é original.
- Referências da cena 12 substituídas por fontes de crítica textual e acervo do Israel Museum.
- Cena 18 do storyboard oficial: removida referência do Metropolitan Museum que não sustentava a afirmação climática; mantida a fonte canônica de conservação da IAA.
- Prompts oficiais das cenas 4, 9 e 15 revisados para remover reunião comunitária, prática social ou procedimento específico sem fonte.
- Referências das cenas 2, 3, 8, 9, 10, 11, 13, 16, 22, 26 e 27 refinadas para alinhar afirmações e fontes.

## 4. CVI-19 V2

- 19 cenas, IDs únicos e ordenados.
- Referências preenchidas nas 19 cenas.
- Prompts ajustados nas cenas 3, 4, 5, 6, 7, 9, 12, 13, 15, 16, 17 e 18.
- Cena 5 qualifica o episódio da pedra como relato tradicional e não encena o arremesso.
- Materiais não identificados não são presumidos como papiro ou pergaminho.
- Removidas cenas inventadas de pastores/estudiosos em fogueira, prateleiras dentro de cavernas, procedimentos de conservação sem fonte e exposição museológica que sugeria o rolo completo permanentemente exposto.
- Descrições e prompts das cenas 1, 8, 10, 11 e 19 preservados literalmente em relação à V1.
- V1 permanece intacta; blob GitHub V1: c83f62c2f0a1376bd64c4a90ab289c38118f0ef9.
- SHA-256 do conteúdo JSON UTF-8 com newline final da V2: 3667b78b552b471f33abc5a748eb9805b4bf6f3947d93f1c8885fe8cf271d372.
- DEC-002 não é transferida para a V2; nova revisão humana e novo selo são obrigatórios.

## 4.1 Refinamento adicional da seção 4

- “Documentos relacionados à vida religiosa e jurídica” foi substituído por “regras e normas comunitárias e outros textos relacionados à vida religiosa”, evitando sugerir um conjunto de registros legais não demonstrado pelas fontes citadas.
- A Regra da Comunidade passou a ser descrita como texto que apresenta normas para o grupo chamado yahad; o Rolo da Guerra como confronto escatológico entre os Filhos da Luz e os Filhos das Trevas.
- Referências diretas do Israel Museum, da tradução da Library of Congress e de estudo acadêmico Oxford foram adicionadas ao roteiro, storyboard e matriz de evidências.

## 5. Validações

- Parsing JSON: PASS para roteiro, storyboard oficial, CVI-19 V1 e V2.
- Storyboard oficial: 27 IDs únicos e ordenados; todas as cenas têm referências.
- CVI-19 V2: 19 IDs únicos e ordenados; todas as cenas têm referências.
- Cinco prompts previamente aprovados preservados literalmente.
- Roteiro JSON/Markdown e texto da cena 12 do storyboard sincronizados.
- Matriz de evidências: 27 IDs de cena, sem lacunas.
- SHA-256 da V2 calculado e registrado.
- CI #625/#626: 586 testes aprovados em HEAD anterior; não atribuir esse resultado aos novos commits.
- CI do HEAD atual: run #698 está queued na última consulta; não há resultado novo a registrar ainda.

## 6. Limites preservados

- Sem merge na main, deploy, alteração de runtime, dependências, segredos ou configuração de produção.
- Sem geração de imagens, TTS real, chamadas pagas, render real do DSS001 ou publicação.
- Revisão acadêmica independente e revisão teológica permanecem NOT_RUN.
- Nenhum gate de mídia foi aberto.

## 7. Governança e prioridade

Esta sessão é continuação editorial/documental delimitada autorizada pelo proprietário. O controle central AVP continua registrando ICS-AFFILIATE-001 como entrega principal ativa e Biblr como queued. Não houve transferência de WIP nem declaração de pausa do ICS.

## 8. Próximas ações

1. Revisão humana do relatório AUDITORIA-HISTORICA-VISUAL-27-CENAS.md e da MATRIZ-EVIDENCIAS-DSS001-27-CENAS.md.
2. Revisão humana do CVI-19 V2 e registro de nova decisão; não reutilizar DEC-002 da V1.
3. Congelar a versão editorial do roteiro e storyboard somente após a revisão.
4. Depois da aprovação editorial, homologar provedor de imagem e Voice Lab com licenças, qualidade e custos verificados.
5. Produzir uma amostra real de 60–120 segundos; avaliar sincronização audiovisual e só então liberar o documentário completo.

**Estado ao encerrar esta retomada:** auditoria documental de 27 cenas e matriz claim-level registradas; CVI-19 V2 preparada; revisão humana ainda pendente; produção audiovisual real bloqueada.

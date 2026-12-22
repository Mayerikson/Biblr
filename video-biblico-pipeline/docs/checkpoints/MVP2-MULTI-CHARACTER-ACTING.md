# MVP2 - Multi Character Acting

- Baseline: d993aae, PR 221 MERGED, CI 9/9 PASS.
- Branch: feat/m2-multi-character-acting.
- Reuso: character_rigging, character_motion, FFmpeg e contratos existentes.
- Validacao de dois rigs independentes, timeline compartilhada e ordem de composicao implementadas.
- 91 testes PASS em 6.56 segundos.
- Codificador compartilhado em validacao.
- Assets, limites globais, cache e integracao oficial pendentes.
- Auditoria transversal complementar pendente; sem nova dependencia externa.
- Homologacao artistica NOT_ASSESSED; independent: false.
- Rollback: revert da futura PR, sem migracao de dados.
- WIP=1, R$0, MVP1 preservado, tema comercial indefinido.

## Validacao do codificador

- 92 testes PASS em 6.70 segundos.
- FFV1 BGRA com dois personagens e transparencia validada por pixels.
- Reuso integral do codificador existente.
- Contrato multi_character_rigging com assets identificados por personagem e parte.
- Limite global de 32 megapixels preservado.
- Carregador multi-rig e identidade de cache em validacao.

## Protecoes operacionais e integracao

- 93 testes PASS em 6.49 segundos: assets e identidade de cache.
- 122 testes PASS em 15.00 segundos: regressao consolidada.
- Colisoes de identificadores compostos bloqueadas.
- Limite global de 32 megapixels validado entre dois rigs.
- Tipos invalidos de frames rejeitados antes da codificacao.
- OpenRouter e autoridade de voz preservados.
- Integracao ao renderer oficial em validacao.
- Modos de animacao mutuamente exclusivos.
- Sem novas dependencias ou chamadas externas.

## Integracao oficial validada

- Teste ponta a ponta PASS em 2.30 segundos.
- Regressao consolidada: 123 PASS em 17.63 segundos.
- Dois personagens articulados no renderer oficial.
- Video, audio, legendas, oclusao e cache validados.
- Modos incompatíveis, ausencia de camadas e assets ausentes bloqueados.
- Git diff check limpo.
- Cinco de oito marcos concluidos.
- Piloto Full HD e homologacao artistica pendentes.

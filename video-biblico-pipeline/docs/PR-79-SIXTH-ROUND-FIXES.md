# PR #79 — Sexta rodada de correções

Base `069e802f915a1f89d579cc1b7b34e53be5e0ed64`, branch local `codex/pr79-high-fixes`. **independent: false**. A autoridade real permanece indisponível. O commit entrega o contrato, a integração com bloqueio por padrão e os ensaios com autoridade sintética fora dos diretórios restaurados.

## Reprodução na base

- **Fish/Chirp:** após importar dois IDs diferentes, restaurei um par SQLite/autoridade anterior ao segundo ID. O verificador aceitou o par antigo e uma nova captura com o segundo ID e bytes distintos.
- **Charon:** a configuração aprovada preparou a voz, a revogação no TOML bloqueou e a restauração do TOML anterior voltou a autorizar um despacho simulado.

As duas reproduções usaram arquivos sintéticos e seccomp. O log fica em `/workspace/scratch/pr79-sixth/baseline.txt`. Nenhum arquivo original foi aberto para escrita.

## Autoridade fora do domínio de restauração

`vbp/voice_authority.py` define leitura autenticada do head mais recente e append atômico por comparação do head anterior (CAS). A resposta contém a sequência, o digest anterior, o ator autenticado e a operação. O consumidor verifica a cadeia e a correspondência com o head retornado. O backend precisa impedir rollback do próprio histórico, controlar autorização por tipo de operação e servir leituras consistentes entre clientes. A identidade do domínio depende do provisionamento e não pode ser escolhida pelo TOML ou backup restaurado.

Foram consideradas três opções. Um serviço append-only com controle de acesso e armazenamento protegido se ajusta ao contrato de CAS, mas exige operação externa. Armazenamento com retenção imutável também pode servir desde que exponha um head autoritativo e compare-e-troque consistentes. Um contador protegido por hardware exige uma autoridade adicional para guardar o histórico e autenticar atores. Nenhuma opção real foi provisionada. **O resolver padrão recusa operação.** A única implementação em memória está nos testes e não é distribuída no wheel.

## Fish/Chirp

O stream `voice:capture` registra provisionamento, adoção, novas identidades e tentativas/resultados de restauração. Os eventos de captura vinculam ID, SHA do áudio, recibo, evidência e identidade do provedor ao digest anterior e ao novo digest do histórico. O SQLite e o JSON local são projeções restauráveis. As novas capturas exigem correspondência entre ambos e o último checkpoint externo. Clientes concorrentes que partem do mesmo backup não conseguem confirmar operações conflitantes, porque apenas um CAS pode vencer.

O fluxo atualiza o SQLite antes de ancorar as novas linhas. Uma interrupção entre as duas etapas deixa o aplicativo bloqueado por divergência. Se o evento externo foi confirmado e só o marcador local não foi atualizado, a recuperação pode reconstruir o marcador a partir de um SQLite que corresponda ao digest externo. Se o evento não foi confirmado, preserve os arquivos divergentes e restaure o backup que corresponda ao head externo. Não trate um timeout como rejeição definitiva. Consulte o head antes de decidir qual cópia restaurar.

Com um backend efetivamente provisionado, use as operações `voice capture-ledger initialize` ou `adopt` somente para um stream ainda sem checkpoint. Use `voice capture-ledger verify-restored --reviewer <responsável> --reference <backup>` para recuperação explícita. A operação registra tentativa e, para cópia correspondente, confirmação. A restauração antiga, a restauração sem autoridade disponível e a restauração sem evidência suficiente permanecem bloqueadas. A autoridade valida continuidade. A comprovação da origem externa continua no fluxo de evidências da quinta rodada.

## Charon

O stream `voice:charon` guarda o pin do registro de aprovação e as decisões de aprovação e revogação em ordem, com o ator autenticado. O registro aprovado contém a voz, modelo, referência, finalidade, textos e revisor. O auditor compara esse revisor com o ator informado pelo backend. Fichas, TOML, journal e arquivos de licença continuam necessários conforme os gates existentes, mas só permitem uso quando a autoridade confirma a aprovação ativa do pin. Revogação desse pin é terminal; uma nova decisão válida precisa de outro registro revisado. Tentativas de reutilização sem decisão ativa são registradas quando a autoridade está disponível.

A aprovação é verificada na preparação e novamente no despacho sob o lock existente. A restauração do TOML ou da biblioteca não substitui a decisão externa. Com o backend provisionado, o responsável deve registrar decisões por `voice charon-decision approve|revoke --sha256 <pin> --reference <decisão>`. A mudança local para `revoked` bloqueia imediatamente no próprio checkout; a revogação durável contra restauração exige gravar a decisão externa. Nenhuma autorização real foi criada. O contrato atual revalida antes do despacho; o cancelamento de uma solicitação já entregue ao provedor fica fora desse contrato e a síntese real continua bloqueada.

## Arquivos e testes

**PASS** — 528 testes em 17,51 s. Foram preservados os 514 IDs da base, com 14 novos e zero removidos. Build e verificação do wheel offline: **PASS**.

- Contrato e integração — `vbp/voice_authority.py`, `vbp/voice_capture.py`, `vbp/voices.py` e `vbp/cli.py`.
- Testes — `tests/test_pr79_sixth_round.py` e fixtures ajustadas nas suítes anteriores. Casos novos cobrem restaurações separadas e conjuntas, ausência e truncamento da autoridade, sequência regressiva, interrupção entre gravações, concorrência CAS, revogação definitiva, contexto preparado, ator incompatível e backend padrão indisponível.
- Operação — CHANGELOG, HANDOFF, DECISIONS e este relatório. Os relatórios anteriores foram preservados.

Suíte executada com `python -B -m pytest -o addopts='' -p no:cacheprovider -q`, com seccomp negando `socket` e `connect`. IDs comparados por coleta contra `git archive 069e802`. Build em cópia temporária com `pip wheel --no-build-isolation --no-deps --no-index` e verificação do ZIP interno.

**NOT_RUN:** adapter e infraestrutura reais da autoridade, CI do commit local, Windows nativo, capturas e faturas reais, licenciamento externo e auditoria por terceiro. O contrato não autentica nem torna monotônica uma implementação que não cumpra suas garantias. Nenhum push, merge, síntese ou consumo de crédito ocorreu. A entrega está pronta para revisão técnica do contrato e das regressões, sem homologação operacional.

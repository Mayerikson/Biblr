# PR #79 — Quinta rodada de correções

Base `00200016769c346305b6add26970a2c2efde4ac4`, branch local `codex/pr79-high-fixes`. **independent: false**. Escopo limitado aos dois HIGH da auditoria final. Os relatórios anteriores foram preservados.

## Reprodução na base

Antes de alterar a implementação, executei três casos adversariais offline. Os três falharam na base. A perda do SQLite permitiu reciclar um ID com áudio diferente. Journals com e sem declaração de aprovação interna promoveram os direitos pendentes do Charon. Os ensaios usaram PCM, fichas e comprovantes sintéticos. O log original está em `/workspace/scratch/pr79-fifth/baseline.txt`.

## HIGH-01 — Continuidade do ledger Fish/Chirp

A importação só aceita novas capturas quando o ledger e a autoridade da biblioteca estão presentes e coerentes. A autoridade persistida fora do SQLite guarda o digest da série ordenada de relações entre ID, SHA do áudio, recibo e evidência externa. Sob o lock da biblioteca, o aplicativo verifica o banco em modo somente leitura, compara o digest e só então aplica a regra de unicidade existente. A mesma evidência permanece idempotente. Perda, inconsistência ou corrupção gera erro de procedência; depois de detectada, a falha mantém a importação bloqueada até verificação explícita. O benchmark mantém o diagnóstico por captura, inclusive quando outras capturas são processáveis.

### Operação do ledger

- Em biblioteca nova, antes de copiar evidências ou capturas, execute `python scripts/vbp.py voice capture-ledger initialize --reviewer "Responsável" --reference "Registro de provisionamento"`.
- Em biblioteca existente, valide um histórico preservado sob autoridade externa e use `python scripts/vbp.py voice capture-ledger adopt --reviewer "Responsável" --reference "Registro de migração" --history-sha256 <digest autorizado>`. O digest é o SHA-256 do JSON UTF-8 compacto das quatro colunas `capture_id`, `audio_sha256`, `receipt_sha256`, `external_sha256`, nessa ordem, com linhas ordenadas por `capture_id`. O digest deve vir de uma verificação independente do backup que será adotado.
- Para recuperar, preserve o banco suspeito. Restaure uma cópia SQLite consistente que corresponda à última autoridade preservada e execute `python scripts/vbp.py voice capture-ledger verify-restored --reviewer "Responsável" --reference "Identificação do backup"`. A operação exige correspondência do histórico e registra responsável, data, referência e digest. Uma cópia antiga ou vazia continua bloqueada.
- Proteja `.capture-ledger-authority.json` separadamente dos backups do banco e dos documentos de captura. Uma interrupção entre o commit SQLite e a atualização do digest pode exigir restauração manual. A aplicação não reconstrói o banco nem aceita divergência automaticamente. Se a autoridade e o banco forem restaurados juntos para uma versão antiga, é necessária uma cópia mais recente mantida sob controle do responsável para detectar o rollback.

## HIGH-02 — Aprovação humana separada para Charon

O replay de journal não pode promover nem substituir direitos confirmados do Charon. A recusa antecede a escrita do JSON ou YAML, mantendo o journal para revisão. Journals que apenas alteram metadados compatíveis continuam recuperáveis.

A preparação exige a ficha existente e uma aprovação humana ativa, guardada no diretório de configuração do responsável, separado da biblioteca importada. O responsável conserva cada decisão histórica e a evidência correspondente. O despacho volta a carregar a aprovação sob o lock da ficha. Alteração de voz, modelo, referência, finalidade, conteúdo, pin, vigência ou direitos bloqueia o uso incompatível. O escopo dos textos também é verificado no planejamento da narração antes de consultar o cache ou reservar. Nenhuma aprovação real foi criada nesta rodada.

### Registro de autorização

1. A pessoa responsável verifica a licença e aprova escopo e textos. Guarde a evidência em `config/charon-authorizations/<sha256 da evidência>.evidence`, fora do Git.
2. Crie o registro JSON com `profile` = `m-documentario-charon`, `provider` = `gemini`, `voice` = `Charon`, `model` = modelo registrado, `purpose` = `episode_narration`, `reference_sha256`, `reviewer` (igual ao da ficha), `approved_at` e `expires_at` (ISO 8601 com fuso), `evidence_reference`, `evidence_sha256` e uma lista `text_sha256`. Calcule cada digest sobre os bytes UTF-8 exatos que serão narrados, após o processamento do pipeline.
3. Salve o registro em `config/charon-authorizations/<sha256 do JSON>.json`. No `config/voices.toml` local, o responsável define `[charon_authorization]` com `status = "approved"` e `sha256 = "<digest do registro>"`. Para revogar, altere o status para `revoked` ou retire o pin. Conserve o registro anterior e a decisão de revogação separadamente para auditoria.
4. Restrinja o acesso à configuração e aos documentos ao responsável pela autorização. O sistema confere a seleção e a integridade locais; a verificação da identidade do responsável e do licenciamento externo permanece no processo humano.

## Arquivos e regressão

**PASS** — 514 testes em 17,09 s. Os 498 IDs da base foram preservados, com 16 novos e zero removidos. Build offline e verificação do wheel: **PASS**.

- Implementação — `vbp/voice_capture.py`, `vbp/voices.py`, `vbp/media.py`, `vbp/cli.py` e exemplo de configuração.
- Testes — `tests/test_pr79_fifth_round.py` e adaptação de fixtures de procedência, recuperação e Charon nos testes existentes.
- Documentação — este relatório, HANDOFF e CHANGELOG.
- Os ensaios cobrem restauração completa e incompleta, unicidade após reinício, evidência indisponível, journal com aprovação declarada, aprovação válida, divergências de escopo e revogação antes do despacho. A regressão inclui os cinco grupos da segunda rodada, os achados da terceira e a quarta rodada.
- Suíte e coleta com `python -B -m pytest -o addopts='' -p no:cacheprovider -q`, sob seccomp que nega `socket` e `connect`. IDs comparados contra `git archive 0020001`. Build em cópia temporária com `pip wheel --no-build-isolation --no-deps --no-index` e inspeção do ZIP do wheel.

**NOT_RUN:** CI do commit local, Windows nativo, capturas e faturas reais, licenciamento externo e auditoria independente por terceiro. Nenhum original Charon ou DSS001 mudou. Nenhum push, merge, síntese ou consumo de créditos ocorreu. O PR ainda não está homologado.

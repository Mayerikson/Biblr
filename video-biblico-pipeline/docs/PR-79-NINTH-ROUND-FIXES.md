# PR #79 — Correções de concorrência e integridade WAV

Base `580396c1e7213989d1daac46ddb941823876373e`, branch `codex/pr79-high-fixes`. **independent: false**. Esta rodada corrige os dois achados da auditoria do pacote. O backend real e a revisão por terceiro permanecem pendentes.

## Reprodução antes da correção

Executei três casos adversariais no checkout do commit-base, com rede bloqueada e dados sintéticos. Os três falharam. Duas instâncias abertas sobre o mesmo SQLite enviaram o mesmo ticket. Uma instância aberta antes da revogação tentou consumir o ticket depois de a decisão ser confirmada. Um WAV com 24.000 quadros de PCM, cabeçalho declarando 48.000 quadros e sem `Content-Length` passou pela narração. O log está em `/workspace/scratch/pr79-ninth/baseline.txt`.

## Concorrência, revogação e idempotência

O gateway sintético recarrega o estado do banco dentro da transação de cada ação. Operações de escrita usam `BEGIN IMMEDIATE`, de modo que a mesma fronteira SQLite protege a comparação de head, emissão de ticket, revogação e consumo. A decisão de iniciar lê o estado atual, revalida o escopo e a revogação, consome o ticket e registra STARTED na mesma transação. A chamada ao transporte sintético só ocorre após o commit desse início. A conclusão abre outra transação e preserva decisões gravadas nesse intervalo. As leituras também consultam o banco atual.

Se a revogação confirma primeiro, uma instância antiga recusa o despacho. Se STARTED confirma primeiro, a revogação vale para operações futuras, preservando o contrato de não retroatividade. Após interrupção, o registro STARTED impede reenvio e conserva a incerteza. A implementação continua restrita às fixtures. O wheel não inclui esse gateway.

As regressões exercitam duas instâncias simultâneas com conexões SQLite independentes, consumo único, revogação anterior ao início, CAS com head antigo, conclusão após revogação e reinício abrupto em subprocessos. Nenhum teste usa credenciais ou rede.

## Integridade do WAV Charon

O pipeline valida a estrutura completa do RIFF/WAVE PCM antes de gravar a origem. Conferimos a correspondência entre o tamanho do RIFF e os bytes reais, as fronteiras e o padding dos chunks, o formato PCM suportado, o alinhamento dos quadros, a taxa e um único bloco de dados não vazio. Formato PCM extensível só é aceito com subtipo PCM válido. Chunks de metadados são limitados pelas próprias fronteiras, e listas são verificadas estruturalmente. PCM sem container deve conter quadros completos antes de encapsular.

O master é conferido novamente antes de publicar. Sua duração, derivada dos quadros completos, deve corresponder à da origem com tolerância de 20 ms para normalização. O teto de 30.000.000 bytes permanece no transporte, no arquivo temporário, no cache e no render. Um WAV inválido recebido após início deixa STARTED para reconciliação e não produz master ou sidecar. Um master rejeitado após recepção válida mantém a operação contabilizada e os temporários são removidos.

Os novos casos cobrem RIFF e dados com comprimentos diferentes dos bytes entregues, sintaxe de blocos, tamanho no teto, ausência de `Content-Length`, sucesso com WAV completo e falha antes de publicar quando o EOF entrega um WAV parcial. O ensaio positivo usa FFmpeg local em arquivos de teste.

## Arquivos e validação

**PASS** — 580 testes em 19,37 s. A coleta preservou os 567 testes anteriores, adicionou 13 e não removeu nenhum. Build e integridade do wheel offline: **PASS**.

- `vbp/voice_authority.py` e `vbp/media.py` — validação estrutural, duração e publicação.
- `tests/synthetic_voice_gateway.py` e `tests/test_pr79_ninth_round.py` — transações compartilhadas e testes adversariais.
- `CHANGELOG.md`, `HANDOFF.md` e este relatório. Os relatórios anteriores, Charon e DSS001 foram preservados.

Comandos principais: `python -B -m pytest -o addopts='' -p no:cacheprovider -q` sob launcher seccomp que bloqueia `socket` e `connect`; comparação da coleta com `git archive 580396c`; build via `pip wheel --no-build-isolation --no-deps --no-index` em cópia descartável; `git diff --check`. Saídas de suíte, casos individuais e build estão sob `/workspace/scratch/pr79-ninth/`.

**NOT_RUN:** backend/gateway reais, CI do commit local, Windows nativo, originais externos, capturas e faturas reais, licenciamento e revisão independente. A idempotência simulada não comprova entrega exatamente uma vez em provedor externo após perda de resposta. Nenhum push, merge, consumo de créditos ou síntese real foi realizado.

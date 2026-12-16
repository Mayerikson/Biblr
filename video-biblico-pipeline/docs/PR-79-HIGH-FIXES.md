# PR #79 — Correções dos achados HIGH

**Base auditada** `31512af44156f9e8239b5028ec1e6aacaa2a3fb8`

**Branch local** `codex/pr79-high-fixes`

**independent: false** — a implementação e a verificação local foram feitas pelo mesmo agente. A segunda auditoria está pendente.

## Evidências e correções

| Achado | Reprodução offline na base | Correção e regressão |
|---|---|---|
| HIGH-01 — tarifa Fish | Mil bytes no modelo Drama 3 obtiveram US$ 0,015 com a taxa de S3 Pro. | O modelo efetivo indexa a tabela vigente. O teste troca S3 Pro → Drama 3 → S3 Pro lendo TOML real e confirma US$ 0,015 → 0,050 → 0,015. O pipeline registra reserva bloqueada de 50.000 microdólares sob teto de 30.000. Tarifa genérica, desconhecida, inválida ou vencida não é reaproveitada. |
| HIGH-02 — identidade Fish e Chirp | O score aceitou um WAV gerado pela fixture, sem evidência de captura, e registrou a voz Fish configurada. | Score e seleção conferem registro separado e atestação humana, identidade, digest e ID de captura. Os testes cobrem ausência, voz diferente, mudança posterior da configuração, troca dos bytes e reaproveitamento de evidência de outra execução. A preparação exige que revisão e direitos apontem para a mesma procedência. |
| HIGH-03 — m-documentario-45 | Uma ficha legada aprovada e sem vínculo preparou a segunda voz e o segundo modelo. | Auditoria e direitos são vinculados ao hash do WAV e à configuração efetiva. Troca direta de voz, modelo ou ambos bloqueia a preparação até a nova revisão. Score e seleção preservam versões anteriores e a nova seleção deixa direitos pendentes. Charon mantém o gate e a referência próprios. |

## Migração dos dados locais

Para Fish, configure `[providers.fish.tariffs.<modelo>]` no TOML local. Cada entrada exige `estimated_usd_per_1k_units` positivo, por mil bytes UTF-8, e `pricing_valid_before` com data UTC exclusiva. Confirme a tabela antes de renovar. O template usa preços de tabela, sem descontos temporários. [Tabela oficial Fish](https://github.com/fishaudio/docs/blob/5e76ddb42fa2cc0f7e0cf1989f253ddf31053e93/developer-guide/models-pricing/pricing-and-rate-limits.mdx)

Para uma ficha antiga de `m-documentario-45`, preserve os originais e revise o WAV autorizado no diretório `amostras`. Use `voice score --source` para vinculá-lo à configuração atual e `voice select --source` para selecioná-lo. Para amostras antigas disponíveis só em MP3, preserve o MP3 e prepare uma cópia WAV local antes da revisão. A nova seleção precisa de verificação humana separada dos direitos. As fichas incompatíveis permanecem disponíveis e falham no gate. Nenhuma migração automática confirma direitos.

### Capturas Fish e Chirp

Para `amostra.wav`, apresente os seguintes documentos junto ao WAV. A mesma convenção de nomes vale para o benchmark, com a extensão original da captura.

- `amostra.wav.receipt.json` registra `capture_id` (identificador da execução), `captured_at` (ISO 8601 com fuso), `context` (como localizar a evidência original), `identity` (configuração efetivamente usada na captura) e `audio_sha256`. Para o benchmark, inclui também `text_sha256`.
- `amostra.wav.origin.json` registra `status: "verified_by_reviewer"`, `reviewer` e `receipt_sha256` dos bytes do registro acima. Preencha a atestação após conferir a origem e conservar a evidência externa. Não inclua tokens, chaves ou dados desnecessários.

A comparação local confere a correspondência dos documentos e do conteúdo. Ela não autentica o revisor nem verifica o recibo diretamente com o provedor. Origem desconhecida não qualifica score/seleção Fish ou Chirp. No benchmark, uma cópia com origem UNKNOWN continua disponível para inspeção técnica, com falha do comando de homologação. Nenhuma nota é automática. Comprovação da fala e da licença continua humana.

### Reconciliação financeira offline

Após revisão documental, exporte localmente um JSON com `run_id`, `scene` (ex. `cena_001`), `provider`, `model`, `receipt_id` e `effective_microusd` (inteiro, inclusive zero quando comprovado). Use um ID distinto para cada item faturado. Conserve a evidência original sob controle do operador.

```sh
python scripts/vbp.py voice reconcile --evidence /caminho/comprovante-revisado.json
```

O comando confere a tentativa encerrada, registra hash e diferença contra a estimativa e é idempotente para o mesmo comprovante. O SQLite rejeita recibo ou hash repetido em outra tentativa e conflito com recibo já gravado. Em `tts_job_costs`, custo desconhecido é NULL e custo zero comprovado é 0. A reserva futura considera o maior valor entre estimativa e cobrança observada. Uma cena com tentativa incerta sem comprovante permanece bloqueada mesmo quando o hash da entrada muda. A importação não carrega nem consulta provedores, não modifica sidecars históricos e não corrige automaticamente uma execução que ainda aparece ativa. Registros antigos sem modelo permanecem legíveis, com reconciliação pendente.

## Arquivos e revisão

- Tarifas e contratos — `config/voices.example.toml`, `vbp/tts_providers.py`, `vbp/voices.py`.
- Procedência, limites e cópias do benchmark — `vbp/voice_capture.py`, `vbp/voice_benchmark.py`, `vbp/local_files.py`.
- Reserva, recibos e interface — `vbp/state.py`, `vbp/media.py`, `vbp/cli.py`.
- Testes — `tests/test_pr79_high_fixes.py` e atualização das fixtures em `tests/test_governance_voice.py`, `tests/test_voice_integrity.py`, `tests/test_voice_multiprovider.py` e `tests/test_voice_pipeline_integration.py`.
- Documentação — este relatório, `HANDOFF.md`, `CHANGELOG.md`, `docs/VOICE-LAB-BENCHMARK.md` e `docs/VOICE-LAB-MULTIPROVIDER.md`.

## Validação

- Reprodução das três falhas em cópia do commit da auditoria, extraída com `git archive`. Os dados transitórios foram produzidos por fixtures e o launcher seccomp recusou `socket` e `connect`.
- **PASS — 449 testes** em 15,72 s, incluindo 430 anteriores e 19 novos casos. Testes Linux sem rede, usando `python -B -m pytest -o addopts='' -p no:cacheprovider -q` pelo mesmo launcher.
- **PASS — build de wheel** com `python -B -m pip wheel --no-build-isolation --no-deps --no-index`, em cópia temporária, com rede bloqueada.
- **PASS — integridade de diff e escopo** conferida com `git diff --check`, `git diff --name-only` e `git status`.
- NOT_RUN — CI do novo commit, Windows nativo, autenticação e serviço real, fatura real, homologação auditiva/comercial e segunda auditoria independente.

A principal limitação de procedência é a confiança no revisor e no registro externo referenciado. O benchmark reporta alvos de normalização e não mede a comparabilidade do material real. Recibos locais preservam o custo observado informado pelo operador, sem validar a cobrança junto ao fornecedor. O PR deve permanecer aberto para segunda revisão.

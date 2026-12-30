# PR #79 — Segunda rodada de correções

Base `b1a671321422efd9d446202171bf630f9656823f`. Branch local `codex/pr79-high-fixes`. **independent: false**. A segunda auditoria e os relatórios anteriores foram preservados. A entrega está pronta para revisão técnica por terceiro, com transporte remoto bloqueado.

## Reprodução e correções

| Grupo | Evidência no commit-base, com fixtures offline | Correção |
|---|---|---|
| Tarifa Fish | Drama 3 aceitou US$ 0,015 por mil bytes da tarifa anterior. | Exige modelo conhecido, fonte e versão fixadas, janela UTC e piso de referência. Revalida a configuração e a vigência após começar a transação SQLite, persiste a cotação e confere a mesma versão no despacho. |
| Procedência Fish/Chirp | Dois conteúdos receberam `verified_by_reviewer` sob o mesmo ID, com atestações somente locais. | Diferencia `UNKNOWN`, `ATTESTED_LOCAL` e `verified_external`. Confere evidência externa aprovada e vincula ID, áudio, identidade e evidência em um registro transacional append-only. Reimportação idêntica é idempotente. |
| Contexto de voz | O contexto preparado conservou a voz A depois de o bind invalidar a ficha. | Versão da ficha, revisão do TOML, settings e referência são conferidos por uso. O lock da ficha cobre a validação e o despacho. A revisão persistida muda nas edições feitas pelo Voice Lab, inclusive quando os campos voltam aos valores anteriores. O journal também cobre WAV e transcrição nas seleções com vínculo, preservando o histórico. |
| Benchmark | Um inteiro de 401 dígitos provocou `OverflowError` antes da classificação individual. | Verifica tipo e faixa antes da conversão, trata ausências como `null`, isola falhas por captura e preserva os originais. |
| Reserva interrompida | Depois de reabrir o SQLite, tentativa `STARTED` em execução `RESERVED` recusou reconciliação e bloqueou uma nova reserva. | Recuperação explícita sob o lock do episódio. Libera somente jobs ainda `RESERVED`, mantém estimativa de jobs incertos e registra transições append-only. A inserção do comprovante e a resolução final são atômicas. |

## Operação local

### Tarifas

O exemplo usa os preços de tabela de US$ 0,015/mil bytes para S3 Pro e US$ 0,050/mil bytes para Drama 3. A versão `fish-list-5e76ddb-2026-12` está habilitada na política local de 11/12/2026 até 01/01/2027 UTC, com limite final exclusivo. É uma janela de revisão do Biblr, sem desconto promocional nem inferência sobre a vigência contratual do provedor. A configuração pode adotar margem maior ou expirar antes. Qualquer renovação da versão, fonte ou catálogo exige revisar a tabela e atualizar a política. A cotação fica em `tts_run_tariffs`, junto ao identificador da execução. [Tabela Fish versionada](https://github.com/fishaudio/docs/blob/5e76ddb42fa2cc0f7e0cf1989f253ddf31053e93/developer-guide/models-pricing/pricing-and-rate-limits.mdx)

### Procedência

1. Preserve a captura, o recibo local, a atestação e a fonte externa que vincula a requisição ao áudio. Para áudio convertido, verifique e preserve a origem e a relação da conversão antes de aprovar o registro externo.
2. O registro externo JSON contém `capture_id`, `identity` (provedor, modelo, voz, idioma, formato e velocidade quando aplicável), `audio_sha256`, `receipt_sha256` e `source`, que identifica o registro original da requisição. Guarde-o na biblioteca em `capture-evidence/<sha256 dos bytes do registro externo>.json`.
3. A pessoa responsável verifica a origem fora do aplicativo e cadastra em `config/voices.toml`, na seção `[capture_trust.receipts]`, o SHA-256 do recibo local como chave e o SHA-256 do registro externo como valor. Mantenha esse TOML e a pasta de confiança sob controle separado da importação de amostras.
4. Conserve juntos o registro externo e `capture-evidence/capture-ledger.sqlite3` nos backups da biblioteca. O escopo de unicidade é essa biblioteca. Para capturas de provedores distintos com IDs locais coincidentes, use IDs de execução globalmente identificáveis no registro original.

`verified_external` identifica correspondência com evidência pré-aprovada e vinculada ao conteúdo. A aplicação verifica os bytes e a associação local sem consultar o fornecedor ou autenticar a assinatura do documento. Direitos, consentimento, auditoria auditiva e autorização de produção seguem separados. Fichas Fish/Chirp que só possuam a antiga atestação local exigem reauditoria e nova seleção.

O benchmark aceita inspeção técnica com origem desconhecida quando não há documentos de procedência. Uma captura com documentos de procedência incompletos ou divergentes falha individualmente. Latência aceita de 0 a 300.000 ms. Custo efetivo informado pelo operador aceita 0 a 100 USD por amostra. NaN, Infinity, números negativos, valores booleanos e strings numéricas são rejeitados. O resultado declara metas de loudness; a qualidade auditiva depende de validação humana com capturas reais.

### Recuperação financeira

```sh
python scripts/vbp.py voice recover-reservation <run_id> --reviewer <responsável>
python scripts/vbp.py voice reconcile --evidence <comprovante-revisado.json>
```

Execute a recuperação somente após identificar a execução interrompida. O comando verifica que o lock do episódio está disponível. `RECOVERY_REQUIRED` mantém tentativas iniciadas ou confirmadas sem comprovante. Uma cena iniciada sem comprovante continua bloqueada até a reconciliação, inclusive sob novo hash. `RECOVERED` conclui a recuperação. O custo cumulativo conserva o maior valor entre estimativa e confirmado. O fluxo só libera os jobs que não ultrapassaram o estado `RESERVED`. Comprovantes continuam restritos a uma tentativa e a importação usa JSON sem chaves repetidas. Execuções antigas sem modelo persistido seguem indisponíveis para reconciliação automática, com orçamento preservado.

## Validação e arquivos

**PASS** — 480 testes em 17,22 s, com os 449 casos anteriores preservados e 31 novos. A comparação dos IDs coletados encontrou zero remoções. Build e verificação de integridade do wheel: **PASS**.

- Reproduções executadas no checkout original `b1a6713`, com dados sintéticos, em `/workspace/scratch/pr79-second-round/baseline.txt`.
- Testes executados com `python -B -m pytest -o addopts='' -p no:cacheprovider -q` e comparação dos IDs via `--collect-only`. O launcher seccomp bloqueou `socket` e `connect`, com ambiente de teste sem credenciais.
- Build com `pip wheel --no-build-isolation --no-deps --no-index` em cópia temporária e verificação de abertura e integridade do ZIP do wheel.
- `git diff --check` executado no checkout. Nenhum ativo Charon ou DSS001 está no delta.
- Código — `config/voices.example.toml`, `vbp/voices.py`, `voice_capture.py`, `voice_benchmark.py`, `media.py`, `local_files.py`, `pipeline.py`, `state.py` e `cli.py`.
- Testes — `tests/test_pr79_second_round.py`, além de fixtures e contratos em `tests/conftest.py`, `test_pr79_high_fixes.py`, `test_voice_multiprovider.py` e `test_governance_voice.py`.
- Docs — este relatório, HANDOFF, CHANGELOG e manuais de benchmark e Voice Lab multiprovedor.

**NOT_RUN:** Windows nativo, CI do commit local, provedores, capturas, faturas e licenciamento reais. Nenhum crédito foi consumido. Os limites de confiança do operador e as intervenções financeiras devem ser conferidos em nova revisão independente. Nenhum push ou merge foi executado.

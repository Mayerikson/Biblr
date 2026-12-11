# Biblr — Segunda revisão técnica do PR #79

**Veredito: CHANGES REQUIRED**

**independent: false.** Esta revisão examinou código, repetiu testes e executou ensaios próprios. O agente participou da implementação das correções. A revisão independente por terceiro continua pendente.

## Integridade e escopo

| Controle | Resultado | Evidência |
|---|---|---|
| Commit e checkout | PASS | Branch `codex/pr79-high-fixes`, HEAD `b1a671321422efd9d446202171bf630f9656823f`. `git status --porcelain` vazio e `git diff --check 31512af..HEAD` sem diagnóstico. |
| Diff contra `31512af` | PASS | 19 arquivos, 695 inserções e 73 remoções. Mudanças em contratos de voz, tarifa, benchmark, estado, comandos e documentação/testes correspondentes. A alteração compartilhada em `local_files.py` adiciona um limite opcional de leitura; o comportamento padrão permanece. |
| Charon e DSS001 | PASS quanto ao diff | Nenhum original ou arquivo editorial foi alterado no diff. Leitura e validação dos originais externos seguem NOT_RUN. |
| PR remoto | PASS | PR aberto com head `31512af44156f9e8239b5028ec1e6aacaa2a3fb8`. O GitHub retornou HTTP 422 com “No commit found” ao consultar checks do SHA local. |

Arquivos revisados no delta, sob `video-biblico-pipeline/`:

- Código — `vbp/cli.py`, `local_files.py`, `media.py`, `state.py`, `tts_providers.py`, `voice_benchmark.py`, `voice_capture.py`, `voices.py` em `vbp/` e `config/voices.example.toml`.
- Testes — `tests/test_governance_voice.py`, `test_pr79_high_fixes.py`, `test_voice_integrity.py`, `test_voice_multiprovider.py` e `test_voice_pipeline_integration.py` em `tests/`.
- Documentação — `CHANGELOG.md`, `HANDOFF.md`, `docs/PR-79-HIGH-FIXES.md`, `docs/VOICE-LAB-BENCHMARK.md` e `docs/VOICE-LAB-MULTIPROVIDER.md`. A primeira auditoria foi consultada na cópia externa ao checkout.

## HIGH-01 — Tarifa Fish | PARTIAL

**Local:** `vbp/voices.py:731–759`, `vbp/media.py:425–469`, `vbp/state.py:223–273`, `config/voices.example.toml:18–32`.

**Evidência:** o modelo efetivo seleciona a entrada de tarifa e o código verifica data exclusiva, unidade UTF-8 e valor positivo. O override do perfil não substitui a tabela. Alterar o modelo sem entrada válida bloqueia a estimativa. O template usa US$0,015/mil bytes para S3 Pro e US$0,050 para Drama 3. Em ensaio offline, cadastrar a antiga tarifa de US$0,015 sob a chave Drama 3 e informar uma data futura produziu exatamente US$0,015 para mil bytes. O caso dá 70% abaixo do preço de tabela de US$0,050 usados no projeto após a promoção. O modelo fica registrado na reserva, mas a versão da tarifa, sua fonte e a validade aplicada não ficam registradas como tais.

**Conclusão e risco:** o reaproveitamento implícito foi corrigido. A reserva ainda depende de um valor local sem garantia de piso ou verificação documental. Antes de homologar, exigir cadastro revisado com fonte, vigência e identificador da tarifa, persistir esse vínculo na reserva e testar migração/atualização com valores antigos. A cobrança real continua NOT_RUN.

## HIGH-02 — Identidade e procedência Fish/Chirp | FAIL

**Local:** `vbp/voice_capture.py:21–49`, `vbp/voices.py:704–718,830–861,883–887,923–929`.

**Evidência:** há correspondência entre dois JSONs locais, SHA-256 do áudio e identidade configurada. Quando os dois documentos faltam, score de Fish/Chirp rejeita a amostra. A função de procedência aceitou dois conteúdos sintéticos diferentes sob o mesmo ID de execução, cada um acompanhado de seus JSONs locais coerentes e do mesmo nome de revisor. Não havia evidência externa em nenhum dos dois casos. A função retornou `verified_by_reviewer` para ambos. O controle de ID duplicado do benchmark atua apenas no lote corrente. A preparação lê o estado declarado e os vínculos na ficha, sem autenticar a atestação ou verificar novamente o registro externo.

**Conclusão e risco:** a alteração protege contra divergência acidental entre arquivos. A consistência de declarações locais e hashes não comprova quem produziu o WAV ou quem atestou. O contrato deve distinguir origem declarada de verificação confiável, manter uma trilha de captura/atestação controlada com unicidade no escopo correto e ligar um WAV convertido ao original capturado. O ensaio usou somente bytes de fixture.

## HIGH-03 — Direitos e auditoria de m-documentario-45 | PARTIAL

**Local:** `vbp/voices.py:643–724,782–812,819–827,923–929,970–1000`; `vbp/media.py:395–401,473–478,502–519`.

**Evidência:** com uma ficha sintética aprovada para voz/modelo A, a configuração B foi bloqueada. A restauração do TOML para A voltou a aceitar a ficha anterior sem revisão. Isso é coerente com um selo de identidade, mas a troca direta não registra invalidação permanente ou evento de histórico. Em ensaio separado, após preparar a voz A, `voice bind` trocou a identidade para B e invalidou a ficha; o contexto já preparado conservou a voz A. O código usa o mesmo contexto em todos os jobs, sem revalidar a ficha entre preparo, reserva e síntese.

**Conclusão e risco:** a reutilização sequencial de uma aprovação A para uma configuração B foi corrigida. A regra temporal de revogação segue incompleta. Uma alteração concorrente pode deixar jobs preparados usando evidência que já foi invalidada. Isso é verificável no contexto local; nenhuma chamada saiu, pois o transporte está bloqueado. Definir quando a revogação deve atingir jobs em andamento, revalidar uma revisão da ficha no início de cada job ou coordenar a invalidação com a autorização. A migração de fichas sem vínculo falha de forma segura e requer revisão; a conversão de MP3 legado para WAV é explícita.

## Benchmark | PARTIAL

**Local:** `vbp/voice_benchmark.py:24–38,40–105,108–153`, `vbp/cli.py:342–352`.

**Evidência:** até quatro entradas fixas, limites de 30 MB/45 s por captura e 60 MB/120 s no lote aceito, diretório de resultados separado, controle de SHA dos originais e das cópias, rejeição de duplicatas no lote e conversão para PCM24 mono/48 kHz. O FFmpeg aplica alvo de -23 LUFS e -2 dBTP, mas o relatório não mede os níveis atingidos. A igualdade do texto e a identidade declarada não demonstram que o texto foi falado naquele áudio. O ensaio de métricas com um inteiro de 401 dígitos, válido dentro do limite de tamanho do JSON, produziu `OverflowError` em `_metric`; o tratamento por captura não inclui essa exceção.

**Conclusão e risco:** a proteção de arquivos e a normalização de formato têm cobertura. Ainda é possível apresentar um áudio não comparável por conteúdo ou origem, e uma métrica inválida pode interromper o relatório. Rejeitar métricas fora de faixas explícitas, verificar loudness e pico resultantes e submeter texto/voz à revisão de captura verificável. A comparação com capturas reais é NOT_RUN.

## Reconciliação e recuperação financeira | PARTIAL

**Local:** `vbp/state.py:141–166,223–310`, `vbp/cli.py:354–370`, `vbp/voices.py:249–264,923–929`.

**Evidência:** as transações serializam importações, distinguem zero de desconhecido, rejeitam comprovante duplicado por provedor e preservam o maior custo entre estimativa e efetivo para o teto cumulativo. Em SQLite temporário, uma tentativa ficou `STARTED` e sua execução `RESERVED`. Depois de reabrir o banco como numa interrupção abrupta, a reconciliação recusou o comprovante e uma nova reserva também foi recusada. O teste de concorrência existente chama `finish_tts` antes de importar, portanto não demonstra recuperação de processo interrompido nessa janela. A CLI também usa `json.loads` simples, que aceita campos repetidos com prevalência do último valor, e só valida a forma do comprovante local.

**Conclusão e risco:** a repetição é bloqueada de forma segura, mas não há caminho normal de recuperação para o caso interrompido observado. Definir encerramento auditado da reserva após comprovar que o processo anterior terminou e tratar casos legados sem modelo separadamente. Rejeitar campos ambíguos e explicitar autoridade documental do importador. O journal de fichas cobre o par JSON/YAML; a troca do WAV antes do commit das fichas pode deixar o perfil bloqueado por hash após interrupção. A recuperação das fichas não restaura automaticamente o WAV anterior.

## Validação executada

| Verificação | Resultado |
|---|---|
| Suíte original em cópia de `git archive 31512af` | PASS — 430 em 15,30 s |
| Suíte no commit corrigido | PASS — 449 em 15,85 s |
| Comparação por ID com `pytest --collect-only` | PASS — 0 IDs removidos, 19 adicionados |
| Rede em testes e ensaios | PASS — seccomp negou `socket` e `connect`; variáveis de credenciais ausentes do ambiente de execução |
| Windows nativo | NOT_RUN |
| Provedores, capturas e faturas reais | NOT_RUN |
| Licenciamento externo e originais Windows | NOT_RUN |
| CI do commit corrigido | NOT_RUN |
| Revisão por terceiro independente | NOT_RUN |

Comando da suíte executado pelo launcher seccomp `/tmp/biblr-ci-offline.py`: `python -B -m pytest -o addopts='' -p no:cacheprovider -q`. A coleta usou `--collect-only -q` e os IDs foram comparados com `comm`. Os testes exercitam tarifa por modelo/expiração, procedência ausente ou divergente, troca de voz/modelo, SQLite concorrente e limites em fixture. O teste nominal de benchmark usa PCM de silêncio e confirma formato, sem medir comparabilidade acústica. Os ensaios adicionais verificaram taxa copiada, duplicação de ID de captura, rollback de configuração, contexto preparado após invalidação, inteiro excessivo e interrupção antes de `finish_tts`.

## Decisão

**CHANGES REQUIRED.** A suíte confirma os fluxos cobertos, mas os ensaios adicionais deixam a procedência sem garantia suficiente e identificam lacunas de orçamento, revogação e recuperação. Mantenha o PR aberto, com transporte bloqueado, até correção e revisão independente por terceiro. O relatório está fora do checkout. Nenhum código, ativo, branch ou PR foi alterado.

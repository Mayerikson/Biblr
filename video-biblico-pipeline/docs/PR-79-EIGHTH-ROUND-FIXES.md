# PR #79 — Oitava rodada de correções

Base `21c94046d879aa6dcc737c3ea23d6a3e5e5458fd`, branch `codex/pr79-high-fixes`. **independent: false**. A validação usa gateway sintético. O backend real continua indisponível.

## Reprodução na base

Um pedido com voz, modelo, finalidade e texto divergentes recebeu ticket novo e alcançou o transporte sintético. O cliente também aceitou 30.000.001 bytes. Reproduzi ambos antes das alterações, com rede bloqueada. O log está em `/workspace/scratch/pr79-eighth/baseline.txt`.

## HIGH — Escopo verificado no gateway

O validador de gateway recebe o registro aprovado e o evento vigente da autoridade. Ele confere o SHA-256 dos bytes do registro com o pin, o ator autenticado com o revisor, a finalidade, a voz, o modelo, a referência, a vigência e o SHA-256 do texto. O gateway sintético usa esse validador sob o mesmo lock na emissão e no consumo. O contrato exige que um futuro adapter obtenha os documentos de suas próprias fontes confiáveis.

O ticket é ligado ao digest do pedido, à versão do evento e ao identificador da operação. Uma nova solicitação com o mesmo identificador e escopo diferente é recusada. O ticket pendente de um pedido idêntico pode ser reapresentado; depois de iniciado, o identificador deixa de aceitar outro envio. As fixtures exercitam identidade e hash incompatíveis, revogação, expiração, indisponibilidade, concorrência na emissão e reúso.

## HIGH — Limite de áudio em bytes

O limite é **30.000.000 bytes**. O leitor limitado é usado pelo gateway sintético ao receber do transporte e pelo cliente ao receber do gateway. O protocolo permite stream com leitura limitada por bloco. A rotina contabiliza bytes reais, rejeita comprimento declarado inválido ou divergente, fecha o stream em caso de erro e não descarta excedentes para publicar uma versão parcial. Uma resposta inválida após o despacho mantém o resultado financeiro incerto.

A mídia repete a verificação antes de gravar a origem, contabiliza o cabeçalho WAV quando o PCM chega sem container e verifica o tamanho estimado do master antes de chamar FFmpeg. Também mede o tamanho real do master antes de publicar, limpa temporários em caso de rejeição e limita os caminhos de cache e render. Há testes abaixo, exatamente no teto e acima dele, com e sem `Content-Length`, metadados divergentes e stream interrompido. O teste de mídia força um master temporário maior e verifica que ele é removido e não publicado.

## Reinicialização da autoridade sintética

O teste inicia três processos separados. O primeiro persiste os tickets, registra uma operação concluída e encerra abruptamente com `os._exit(73)` após gravar STARTED e registrar um envio incerto. O segundo abre o mesmo SQLite em uma instância nova, retoma apenas a operação pendente autorizada e grava uma revogação. O terceiro verifica que a revogação sobreviveu e impede usar o ticket restante. Operações concluída e incerta não são reenviadas. O histórico de envios contém exatamente uma entrada de cada operação iniciada. No fluxo financeiro, a resposta incerta conserva o estado STARTED, mesmo quando o conteúdo ultrapassa o limite.

Esta é persistência comprovada **para o simulador SQLite**, com processos sequenciais e encerramento abrupto real do processo de teste. O simulador não é distribuído no wheel. A concorrência é exercitada no gateway sintético sob lock. Persistência distribuída, autenticação, isolamento e reconciliação de cobrança reais continuam NOT_RUN. O resolver padrão permanece fechado.

## Arquivos e validação

**PASS** — 567 testes em 19,12 s. Foram preservados os 545 IDs da base, com 22 novos e zero removidos. Build e integridade do wheel offline: **PASS**.

- Código — `vbp/voice_authority.py` e `vbp/media.py`.
- Testes — `tests/test_pr79_eighth_round.py`, `tests/synthetic_voice_gateway.py` e fixtures em `tests/conftest.py`, `test_charon_homologation.py` e `test_voice_pipeline_integration.py`.
- Documentação — este relatório, HANDOFF e CHANGELOG. Os relatórios anteriores foram preservados.
- Suíte rodada com `python -B -m pytest -o addopts='' -p no:cacheprovider -q` sob seccomp, com `socket` e `connect` negados. IDs comparados com o commit-base via `git archive` e `--collect-only`.
- Build em cópia temporária com `pip wheel --no-build-isolation --no-deps --no-index`. O ZIP foi verificado, incluindo a ausência do simulador no wheel.

**NOT_RUN:** adapter e backend reais, CI do commit local, Windows nativo, capturas e faturas reais, licenciamento externo e auditoria por terceiro. Charon e DSS001 foram preservados. Sem push, merge, síntese real ou consumo de créditos. A entrega não constitui homologação.

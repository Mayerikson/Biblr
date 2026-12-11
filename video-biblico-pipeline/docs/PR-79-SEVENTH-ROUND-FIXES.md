# PR #79 — Sétima rodada de correções

Base `afbd9d6002feac73fd4881c6cb5e62b2fbab6ff6`, branch local `codex/pr79-high-fixes`. **independent: false**. O backend e o transporte reais continuam indisponíveis.

## Causa e reprodução

Na base, a revalidação do pin consultava a autoridade e depois entregava a chamada ao adapter local. O lock da ficha não coordenava a revogação externa. No ensaio offline, pausei a tentativa depois da validação do texto e antes da entrada no adapter. Confirmei a revogação e liberei a tentativa. O adapter simulado foi chamado. A evidência está em `/workspace/scratch/pr79-seventh/baseline.txt`. O teste de regressão repete essa ordem e verifica que o gateway não envia.

## Autorização e início no gateway

A preparação e a revalidação da ficha continuam vigentes. Charon usa exclusivamente o contrato de despacho da autoridade:

1. `issue_charon_dispatch` gera ticket pendente de curta duração. O ticket vincula a operação, o pin da autorização, o revisor, provedor, voz, modelo, referência, finalidade, texto e direção. O SHA-256 do escopo cobre todos esses campos. Emitir o ticket não inicia transporte.
2. `dispatch_charon` consome o ticket e inicia a operação na mesma ordem linearizável que as revogações. O gateway deve autenticar o solicitante, conferir a aprovação ativa e sua versão no histórico atual, validar o escopo autorizado e a expiração, consumir o ticket uma única vez e registrar o início de forma durável. O gateway é o único que pode enviar ao provedor. O cliente recebe o resultado do gateway. A chave Gemini local não é usada pelo Charon.
3. Se a revogação foi confirmada **antes** do início atômico, o gateway recusa. Se o início ocorreu **primeiro**, a revogação bloqueia operações posteriores e não cancela a operação iniciada. O teste de precedência posterior pausa o transporte sintético depois da transição a STARTED.

O backend precisa usar a mesma fronteira de serialização para revogação e autorização/início. Uma fila que só checa a revogação quando entra na fila, com envio posterior por um consumidor que ignora essa ordem, não implementa o contrato. Se houver fronteira entre a decisão persistida e a entrega ao transportador, o backend deve definir e aplicar o início dentro de sua fronteira de controle. Nenhuma permissão do gateway pode ser convertida em uma chamada local. Aquele transporte passou a recusar explicitamente o perfil Charon.

## Idempotência, persistência e recuperação

- A narração identifica a tentativa por episódio, cena e hash da entrada. O gateway mantém exclusividade da operação e vincula o ticket também à versão da aprovação. Uma repetição pode consultar ou retornar um resultado já registrado de acordo com a implementação futura. Nunca provoca um segundo envio. O stub desta rodada recusa operações já reivindicadas.
- Os estados são pendente (ticket), bloqueado (revogação/recusa), STARTED (reivindicação única) e COMPLETED. Uma falha após STARTED pode deixar resultado incerto. O registro externo deve sobreviver ao reinício de clientes e do gateway. Reconciliar uma operação iniciada exige comprovação do resultado e eventual fatura. O cliente não tenta enviar novamente.
- Falha ao emitir ticket impede chamar o gateway de transporte. Uma recusa definitiva na operação atômica só pode ser usada quando o backend comprovar que aquele ID não iniciou. A reserva local pode então ser liberada. Timeout ou resposta inválida após invocar o despacho deixa o job STARTED para reconciliação. Não se deve inferir ausência de cobrança.
- O backend precisa de autenticação forte de quem revoga, de quem solicita e da identidade do gateway. O ticket é temporário, de uso único e só circula entre cliente autenticado e gateway. O backend deve validar o vínculo ao registro de aprovação e sua vigência, sem confiar somente no hash apresentado pelo cliente. As credenciais de provedor pertencem ao gateway. O contrato padrão continua indisponível e não oferece fallback.

## Evidências de regressão

**PASS** — 545 testes em 18,43 s. A coleta confirmou 528 IDs anteriores preservados, 17 novos e zero removidos. Build offline e integridade do wheel: **PASS**.

Os novos casos abrangem revogação antes do envio, durante o preparo, após emissão do ticket e após STARTED, mudança de escopo, expiração, reutilização, concorrência, quebra de comunicação, reconstrução do contexto e conservação da reserva em resultado incerto. Os ensaios usaram transporte sintético e rede bloqueada pelo launcher seccomp. Os IDs da suíte foram comparados com a coleta de `git archive afbd9d6`.

Arquivos de código: `vbp/voice_authority.py`, `vbp/voices.py` e `vbp/media.py`. Testes: `tests/test_pr79_seventh_round.py`, fixture sintética em `tests/conftest.py` e adaptação do teste de escopo da quinta rodada. Documentação: este relatório, HANDOFF, CHANGELOG e o contrato no ADR-023. Os relatórios anteriores e os originais Charon/DSS001 foram preservados.

Validação executada com `python -B -m pytest -o addopts='' -p no:cacheprovider -q`. Wheel construído em cópia temporária com `pip wheel --no-build-isolation --no-deps --no-index` e verificado com `ZipFile.testzip()`.

**NOT_RUN:** adapter e backend real, autenticação operacional, persistência real após crash do gateway, integração de faturamento, CI do SHA local, Windows nativo e revisão por terceiro. A linearização foi demonstrada com o gateway sintético. Nenhum provedor foi chamado e nenhum crédito foi consumido. Não houve push ou merge. A entrega não constitui homologação.

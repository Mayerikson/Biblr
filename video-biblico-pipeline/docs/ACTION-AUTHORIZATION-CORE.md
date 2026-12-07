# Action Authorization Core — contrato e limites

## Objetivo

Persistir autorizações humanas de uso único para ações externas, vinculadas a um digest determinístico dos parâmetros da ação. Esta entrega fornece o núcleo de domínio e persistência; não declara autenticação humana nem publicação LIVE homologadas.

## Contrato da ação

Uma autorização vincula:
- episódio;
- ferramenta (por exemplo, `youtube.publish`);
- destino lógico (identificador da conta/canal, nunca um segredo);
- payload JSON canônico, incluindo metadados, visibilidade, agendamento e hashes SHA-256 dos arquivos efetivamente publicados.

O digest é SHA-256 sobre `tool_id`, `target` e a representação JSON canônica do payload. A ordenação de chaves é estável; NaN/Infinity e objetos não JSON são rejeitados.

## Ciclo de vida

`APPROVED → CONSUMED` ou `APPROVED → REVOKED` ou `APPROVED → EXPIRED`.

- Validade padrão: 10 minutos; máximo: 24 horas.
- O consumo usa um único UPDATE condicional em SQLite, exigindo status APPROVED, validade temporal e igualdade de episódio, ferramenta, destino e digest.
- O UPDATE condicional torna o consumo de uso único atômico: duas tentativas concorrentes não podem consumir a mesma autorização.
- Alteração de qualquer parâmetro coberto pelo payload invalida o digest.
- Revogação só altera uma autorização ainda APPROVED e não expirada.

## Fronteira de identidade — limitação deliberada

`HumanPrincipal` representa uma afirmação de identidade emitida por um adaptador confiável. A classe Python, isoladamente, NÃO autentica ninguém. Não se deve construir esse objeto a partir de nome digitado, variável de ambiente controlada pelo operador, texto de LLM ou campo livre de CLI.

Antes de permitir a emissão em produção, integrar um provedor de identidade autenticado (OIDC/SSO ou equivalente), validar assinatura/emissor/audiência/expiração e mapear o subject para papéis autorizados. Separar solicitante, aprovador e executor conforme a política operacional. Registrar evidências de autenticação e aplicar MFA conforme risco.

## Limite de integração nesta entrega

Esta entrega ainda não conecta o ciclo de autorização ao executor LIVE do YouTube. O fluxo atual de publicação continua usando a aprovação editorial e Policy Core existentes. Não usar este módulo como se já estivesse impondo a barreira LIVE.

Próxima etapa obrigatória:
1. integrar a autorização a uma sessão/principal autenticada;
2. construir o payload final depois de gerar o plano e calcular hashes dos artefatos;
3. exigir ID da autorização no executor LIVE;
4. consumir atomicamente imediatamente antes do primeiro efeito externo;
5. lidar com resultado ambíguo após upload (reconciliação por idempotency key/registro de operação), sem reexecutar cegamente;
6. testar que nenhuma rota alternativa chama o publicador sem passar pelo enforcement.

## Testes

`tests/test_action_authorization.py` cobre canonicalização, alteração de payload, divergência de episódio/ferramenta/destino, expiração, revogação, consumo único, concorrência e rejeição de payload não JSON.

Mocks e testes locais não equivalem a homologação de OAuth ou upload real no YouTube.

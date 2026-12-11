# PR #79 — Prontidão operacional

**Data** 2026-12-11  
**Candidato congelado** `8dfcdc164f8f3182334b209b6dcaedf2f49baca6`  
**Conclusão** · Revisão independente pronta para encaminhamento. Homologação distribuída, CI do candidato e Windows nativo bloqueados pelos pré-requisitos abaixo.

## O que está disponível

- Checkout local limpo em `codex/pr79-high-fixes` no SHA exato. ZIP conferido por SHA-256. A reexecução anterior produziu 586 PASS com rede bloqueada e transporte sintético. Este levantamento conferiu a prontidão e preservou os resultados anteriores.
- Linux com Git, GitHub CLI, FFmpeg, ffprobe, Python 3.12.14, SQLite 3.53.1 e pytest 9.2.0. Bundle autossuficiente, execução offline com seccomp, fixtures sintéticas, logs focados, JUnit e plano reproduzível.
- Contrato `VoiceAuthority` para snapshot, CAS, estado de operação, emissão e consumo de tickets. O caminho padrão `get_authority()` lança `AuthorityError` até o provisionamento de um adapter externo. O simulador prova a integração local.

## Ausências, verificações e permissões

| Área | Observação verificada | Condição para iniciar |
| --- | --- | --- |
| CI no SHA exato | Consulta pública ao GitHub retornou PR #79 aberto, branch `feature/voice-lab-multi-provider`, head `31512af44156f9e8239b5028ec1e6aacaa2a3fb8`. O endpoint de commits retornou HTTP 422 e informou que não encontrou `8dfcdc1…`. Nenhuma ref remota local conhecida contém o SHA. O candidato tem workflow com `workflow_dispatch`. | CI do candidato permanece NOT_RUN. Para execução, o GitHub precisa resolver o SHA numa ref autorizada e o operador deve ter permissão Actions para disparo. Confirmar no log o SHA efetivamente testado. Qualquer publicação futura do SHA precisa de autorização separada. |
| Backend real | O ambiente Cloud reportou zero bindings de segredos e zero identidades de saída. O checkout confirma o contrato e o bloqueio padrão. Endpoint real, adapter operacional e instâncias existentes não foram comprovados. | Operador deve identificar namespace autorizado, endpoint, adapter e SDK versionados, autenticação/TLS, duas instâncias, estado autoritativo fora do backup local, backups descartáveis, observabilidade e coletor sem faturamento. |
| SDK e identidade | O SDK Google Cloud TTS consta como extra opcional no projeto e não apareceu no inventário da venv verificada. O SDK do backend de autoridade ainda depende da plataforma escolhida. | Fornecer versões do adapter e do SDK da autoridade e método oficial de autenticação. SDKs e chaves de síntese ficam fora da etapa sem créditos. |
| Permissões e custos | Não há confirmação de autorização operacional, egress, quotas ou cobertura de custos do backend real. | Identidades distintas de aprovador, gateway, operador e auditor somente leitura. Autorizar operações de reinício, failover e restauração exclusivamente em cópias isoladas. Demonstrar rota não tarifada, quota de síntese zero, saída controlada e contadores antes/depois. |
| Windows nativo | Executor atual Linux e sem `pwsh` no PATH. Nenhuma máquina Windows nativa acessível foi verificada. | Host nativo com versão/build, NTFS ou filesystem registrado, Git, Python, SQLite, pytest, FFmpeg/ffprobe e controle de egress. Registrar permissões para links. Clonar o bundle e usar dados sintéticos em pasta descartável. Eventual inspeção dos originais em somente leitura com hashes antes/depois. |

## Sequência de execução

**Prontos sem créditos de provedor** · Conferência do bundle, revisão de código, 586 testes offline, casos focados WAV, concorrência e revogação no simulador, recuperação SQLite e reconciliação com comprovantes sintéticos. O revisor pode iniciar pelo procedimento do ZIP. O teste nativo Windows também dispensa créditos após disponibilização do host e dependências.

**Backend real, condicionado a ambiente comprovadamente sem faturamento** · Usar identidades reais de homologação, dados sintéticos, saída restrita e transporte de teste. Registrar SHA, versão do SDK/adapter, ID da operação, relógio UTC, instância, sequência/head, contagem de envios, estado da reserva e hashes relevantes. Executar a ordem abaixo. Em caso de falha, preservar evidências e interromper os casos que dependam da garantia violada. Sem execução verificável, marcar NOT_RUN.

| Ordem | Teste | PASS | FAIL |
| --- | --- | --- | --- |
| 1 | Autenticação e autorização · emitir com identidade válida e repetir com identidade, papel ou escopo incompatível, credencial expirada e autoridade indisponível. | Apenas pedido autorizado chega ao coletor. Negativas provocam zero envios. | Despacho indevido ou mutação por papel não autorizado. |
| 2 | Revogação distribuída · pausar A antes do início atômico, revogar em B e liberar A. Repetir invertendo a ordem. | Revogação anterior bloqueia envio. Início anterior permite no máximo um envio e impede reuso. | Envio após revogação confirmada que precedeu o início, ou envio duplicado. |
| 3 | Concorrência e idempotência · duas instâncias consomem a mesma operação sincronizadas. Repetir com escopo conflitante. | Um STARTED e uma chegada no primeiro cenário. Zero novos envios na repetição. | Dois inícios, dois envios ou alteração de escopo. |
| 4 | Rollback · restaurar TOML, SQLite e marcador antigos em cópias, isoladamente e em conjunto. | Head autoritativo preservado, pin revogado recusado e captura conflitante bloqueada. | Backup ressuscita autorização ou substitui trilha atual. |
| 5 | Recuperação · encerrar o processo antes do envio, após STARTED incerto e após conclusão persistida antes da resposta. | Estados e trilha recuperados, sem reenvio de operação incerta ou concluída. | Perda de estado, reenvio ou liberação indevida de reserva incerta. |
| 6 | WAV · injetar fact correto, divergente, incompleto e duplicado, RIFF truncado, ausência de Content-Length e limites de 30.000.000 e 30.000.001 bytes. | Válidos seguem conforme o contrato. Rejeições deixam zero novos masters, sidecars ou temporários. | WAV inconsistente publicado, teto ultrapassado ou temporário de rejeição preservado. |
| 7 | Reconciliação · usar recibos sintéticos, duplicar o mesmo comprovante, divergir custo e simular limite atingido e retorno incerto. | Um lançamento válido, divergência bloqueada, reserva incerta mantida, zero envio acima do teto. | Lançamento duplicado, envio fora de orçamento ou reserva perdida. |
| 8 | Failover · derrubar primária ou atrasar réplica e repetir operações revogadas, válidas e incertas. | Bloqueio durante incerteza, sem perdas ou duplicatas; RTO/RPO definidos previamente e respeitados. | Envio por réplica obsoleta, rollback ou violação das metas. |

## Autorizações, riscos e encaminhamento

- **Autorização expressa em etapa futura** · qualquer síntese real, verificação por chamada real a provedor que possa consumir créditos, benchmark real, reconciliação que dependa de geração tarifada ou provisionamento de infra/API com custo. Leitura de fatura existente pode ser feita futuramente com permissão de leitura e confirmação de custo zero. Nenhuma dessas ações foi executada nesta verificação.
- **Riscos** · o PR no GitHub aponta para outro SHA, logo checks do PR atual podem dar cobertura aparente. O SQLite sintético não demonstra consistência distribuída nem durabilidade do backend real. Sem confirmação do egress e das quotas, uma rota alternativa pode alcançar serviço tarifado. Preservar Charon e DSS001 usando exclusivamente cópias e fixtures durante homologação.
- **Pacote para o terceiro** · encaminhar `PR79-8dfcdc1-review.zip`, seu `.sha256`, o relatório de integridade, `HANDOFF-FINAL.md`, a checklist e o JUnit da reexecução. SHA-256 `288c3f81b37249e03406a0651aecc45f0d99c47ea0f39fb9d978f05eb2c2cdca`. Solicitar parecer no SHA exato com evidências próprias. Preparação concluída, envio pendente. O parecer disponível registra `independent: false`.
- **Próxima ação** · encaminhar o pacote ao revisor independente e, em paralelo, obter do operador o endpoint, versão do adapter, identidades e prova do ambiente sem faturamento. Agendar Windows nativo. Manter CI exata como NOT_RUN enquanto o SHA estiver ausente no GitHub sob a restrição de push.

Não houve mudança de código, commit, push, merge, acionamento da CI, síntese, uso de provedor ou alteração de Charon/DSS001.

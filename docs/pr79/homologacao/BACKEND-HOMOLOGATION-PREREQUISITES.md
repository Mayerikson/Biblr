# Pré-requisitos de homologação do backend — Biblr PR #79

**Candidato congelado** `8dfcdc164f8f3182334b209b6dcaedf2f49baca6`  
**Estado** · Levantamento concluído. Adapter, sandbox real, CI no SHA e Windows nativo permanecem NOT_RUN.

## Adapter, endpoint e SDK

A dependência faltante é a implementação de produção de `VoiceAuthority` em `video-biblico-pipeline/vbp/voice_authority.py:208–250`. O ponto de entrada `get_authority()` retorna erro até o provisionamento. O gateway sintético SQLite em `tests/synthetic_voice_gateway.py` serve de referência comportamental. As credenciais dos provedores de TTS não fornecem essa autoridade.

| Componente | Dependência | Responsável | Evidência para liberar |
| --- | --- | --- | --- |
| Cliente da autoridade | Adapter que implementa `snapshot`, `append` com CAS, `charon_operation_status`, `issue_charon_dispatch` e `dispatch_charon`. | Engenharia Biblr e plataforma | Versão do cliente, contrato versionado, mapeamento de erros e teste contratual. |
| Endpoint | URL HTTPS do **gateway da autoridade de homologação**, com TLS, namespace fixado pelo provisionamento, identidade autenticada e acesso pelas duas instâncias. URL e rotas reais ainda não foram identificadas. | Plataforma | Ficha com URL, versão do contrato, CA, audiência ou identidade do serviço, timeout e rotas disponíveis. Sem segredos. |
| SDK do cliente | Cliente oficial do gateway ou biblioteca compatível com seu contrato HTTPS e método de identidade. Nome e versão dependem da plataforma. | Plataforma e engenharia | Dependências fixadas, documentação oficial e comprovação de TLS/autenticação. O SDK de Google Cloud TTS é para mídia e fica fora desse ensaio. |
| Persistência | Armazenamento durável em domínio independente do backup local, leitura consistente, CAS, trilha append-only, proteção do head contra restauração e claim único da operação ordenado com a revogação. | Plataforma | Diagrama de domínios, política de backup/restore, limites de RTO/RPO e prova de que uma réplica atrasada não autoriza despacho. |
| Transporte | Coletor sintético com contagem por ID, respostas determinísticas e injeção autorizada de falhas. O gateway detém o transporte e impõe 30.000.000 bytes. | Plataforma e QA | Regra de egress, URL interna, prova de ausência de encaminhamento a provedor e logs do coletor. |

Uma opção de desenho a avaliar é gateway HTTPS com autenticação de workload e armazenamento transacional administrado pela plataforma. A escolha do banco, driver e SDK depende do serviço disponível e da capacidade comprovada de preservar a autoridade fora do domínio de restauração local. Este levantamento não seleciona nem provisiona infraestrutura.

## Identidades e permissões

| Identidade | Permissão mínima | Responsável |
| --- | --- | --- |
| Aprovador humano | Registrar aprovação e revogação no namespace de homologação. Identidade do ator derivada pelo servidor. | Governança |
| Cliente do pipeline | Consultar estado, emitir e consumir ticket do escopo autorizado. Sem concessão de direitos. | Engenharia |
| Gateway | Consultar dados vigentes, persistir operações e alcançar somente o coletor de teste. | Plataforma |
| Operador de falhas | Reiniciar instâncias, isolar réplica e restaurar cópias descartáveis, com auditoria. | Plataforma/SRE |
| Auditor | Leitura de relatórios, trilha e contadores, sem mutação nem despacho. | Revisão independente |
| Responsável financeiro | Leitura de medição e fatura existentes e aprovação de qualquer ensaio com custo. | Proprietário/Finanças |

Entregar credenciais via cofre ou identidade de workload com TTL curto, escopo e audiência definidos. Registrar apenas identificadores, horários e resultados. Nenhuma chave de provedor de síntese é necessária para a homologação sem créditos.

## Sandbox e prova de custo zero

**Disponível** · O transporte simulado do pacote roda offline e sem credenciais de provedor. **Não comprovado** · Sandbox operacional externo ou transporte real sem faturamento. A verificação anterior do Cloud registrou zero bindings de segredos e de identidades de saída. Isso descreve o executor observado.

- **Pode ser executado sem créditos** · Verificação do bundle, suíte offline, CI local isolada, Windows nativo com dependências já disponíveis, ensaios com recibos sintéticos. Um gateway real pode entrar nesta categoria depois de demonstrar custo zero do ambiente e egress exclusivo ao coletor.
- **Evidência prévia obrigatória para o gateway real** · Proprietário da conta confirma cobertura do ambiente, inclusive computação, armazenamento, logs, rede e API. Segregar a conta ou namespace, impedir saída para provedores, manter quota de síntese zero e registrar contadores iniciais. Se a medição tiver atraso, conciliar após a janela relevante antes de declarar custo zero.
- **PASS financeiro** · Zero chamadas a endpoints de síntese, trilha de egress restrita ao coletor e serviços autorizados, zero débito nos medidores aplicáveis e conferência por Finanças. Mock, ausência de chave e estimativa isolados não comprovam custo zero da infraestrutura.
- **Autorização financeira expressa** · Qualquer provisionamento ou consumo cujo custo não tenha sido excluído com evidência, CI hospedada que possa consumir minutos pagos, síntese real, benchmark com créditos ou teste de cobrança/reconciliação que exija gerar um débito. Registrar escopo, conta, teto e responsável antes de iniciar. A homologação desta fase usa comprovantes sintéticos.

## Testes preparados

Todos os casos abaixo estão **NOT_RUN no backend real**. Executar sequencialmente após aprovar os pré-requisitos, com duas instâncias distintas. Registrar SHA, versão do adapter/SDK, IDs, sequência/head, relógio UTC, estado persistido, contagem no coletor e medição financeira. QA executa, Plataforma injeta falhas e o revisor valida as evidências.

| Ordem e caso | Procedimento | PASS | FAIL |
| --- | --- | --- | --- |
| 1. Autenticação | Comparar papéis válidos e inválidos, credencial expirada, audiência incorreta e ator informado no payload. Indisponibilizar autoridade. | Só o ator autenticado e autorizado altera estado. Negativas e indisponibilidade produzem zero envios. | Identidade ou privilégio indevido aceito, ou despacho sem autoridade. |
| 2. Escopo e revogação | Pausar A antes do STARTED, revogar em B e liberar A. Repetir com STARTED primeiro e variar voz, modelo, finalidade, referência e texto. | Revogação anterior produz zero envios. STARTED anterior permite no máximo o envio iniciado. Escopos divergentes e usos posteriores recusados. | Envio após revogação anterior, reuso ou troca de escopo. |
| 3. Concorrência e idempotência | Sincronizar A e B no mesmo ID e ticket. Repetir o consumo com escopo idêntico e depois divergente. | Um STARTED durável e uma chegada ao coletor. Zero novos envios nas repetições. | Duplicata, sobrescrita de trilha ou operação associada a outro escopo. |
| 4. Rollback | Restaurar TOML, SQLite e marcador antigos isoladamente e em conjunto. Tentar usar pin revogado, ID de captura repetido e CAS com head antigo. Simular réplica externa atrás do head. | Estado revogado prevalece e operações conflitantes são bloqueadas. Head atual verificável independentemente do backup local. | Aceitação de estado antigo ou perda de continuidade. |
| 5. Recuperação e failover | Encerrar a primária antes do envio, após STARTED incerto e após conclusão persistida. Reiniciar ou promover réplica e consultar o mesmo ID. | Sem reenvio de operações incertas/concluídas, revogação preservada e metas RTO/RPO definidas respeitadas. | Reenvio, perda de reserva, autorização por estado obsoleto ou metas excedidas. |
| 6. WAV e reconciliação | Injetar WAV válido, fact divergente, truncamento e bytes acima do teto. Repetir comprovante sintético e submeter custo divergente. | Rejeições não gravam master ou sidecar. Comprovante válido gera um registro e reserva incerta continua rastreável. | Publicação inconsistente, teto excedido ou registro financeiro duplicado. |

## Alternativas de CI para o SHA congelado

1. **Permitida agora.** Clone o bundle em runner local isolado e execute os comandos do workflow com o SHA conferido antes e depois. Emita JUnit, logs, versão do runner e relatório de equivalência. Esse resultado é evidência local.
2. **Runner externo já autorizado com ingestão de bundle.** Carregar o bundle como entrada, conferir digest, clonar o SHA exato e rodar a matriz. Exige permissão da plataforma e confirmação de custo. Relatar se o check pertence ao sistema externo ou a um workflow auxiliar.
3. **GitHub Actions na ref do candidato.** Só é viável quando o GitHub resolve o SHA em ref autorizada e o operador tem permissão Actions. A verificação anterior encontrou o PR em `31512af…` e o endpoint de commits não encontrou `8dfcdc1…`. Uma ref apontando para o objeto original manteria seu conteúdo e SHA, mas criá-la remotamente está fora da autorização atual. Registrar `HEAD` testado, inclusive se o workflow usa merge sintético. Até lá, CI GitHub no SHA exato fica NOT_RUN.

## Windows nativo

Responsável pela estação deve confirmar Windows nativo, build registrado, volume NTFS para os testes de links, permissões de symlink (Modo Desenvolvedor ou privilégio equivalente), suporte a hard links no mesmo volume, Git, Python 3.12 compatível com o projeto, pytest, SQLite, FFmpeg e ffprobe. Use o bundle em clone descartável, diretório temporário separado e bloqueio de rede no host ou política equivalente. O launcher seccomp do pacote é Linux.

**PASS** · Registre SHA, versões, filesystem e outputs das asserções. Execute suíte e casos de links, concorrência SQLite, recuperação, cache e WAV com fixtures sintéticas. Teste obrigatório pulado por falta de privilégio fica NOT_RUN. A inspeção do Charon original, se aplicável e autorizada, usa leitura e SHA-256 antes/depois. DSS001 permanece fora das áreas escritas.

## Próxima ação

Plataforma deve devolver a ficha do gateway e do sandbox, a matriz de identidades, o mecanismo de integração do adapter com o candidato congelado e evidência prévia de custo zero. Em paralelo, o revisor pode usar o bundle e o operador Windows pode preparar a estação. O gate segue fechado enquanto faltarem as validações obrigatórias. Nenhum adapter foi implementado nem houve ação tarifada, alteração, push ou merge.

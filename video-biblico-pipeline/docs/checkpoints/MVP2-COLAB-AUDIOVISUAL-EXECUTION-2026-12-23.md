# MVP2 — Execução audiovisual integrada Windows–Colab

Data: 2026-12-23  
Branch: feat/mvp2-audiovisual-execution  
PR prevista: #337  
Status: EXPERIMENTAL_INTEGRATION_TECHNICAL_PASS

## 1. Objetivo

Transformar os experimentos audiovisuais realizados no Colab em funcionalidades reutilizáveis do motor Biblr MVP2, preservando o MVP1 e o limite de custo incremental autorizado de R$0.

Escopo: roadmap 09.07 e 05.13, com integração experimental T2V e preparação para I2V.

## 2. Commits implementados

| Commit | Entrega |
|---|---|
| 7098ccd | Execução audiovisual controlada |
| 1712e1a | Contrato experimental Windows–Colab |
| 9680ee7 | Validação técnica local dos vídeos |
| 4e64599 | Roadmap orientado por imagens, LTX e Wan |
| 1e022dc | Executor reutilizável com processos isolados |

## 3. Componentes implementados

- vbp/audiovisual_execution.py
- vbp/colab_bridge.py
- vbp/colab_probe.py
- scripts/colab_execute.py
- scripts/colab_t5_worker.py
- scripts/colab_ltx_worker.py
- tests/test_audiovisual_execution.py
- tests/test_colab_bridge.py
- tests/test_colab_probe.py
- tests/test_colab_executor.py

## 4. Evidências de execução real

Solicitação: PR337-T2V-003

Request SHA-256:
eaf49543eebdbfd450a2c4b2f84a364b1749bad00076cd6eb5ee3c0cb2513e13

Video SHA-256:
8a25a708b3c9037839a1e8f89ec2ba68b81150273017ec37e834ff925464e689

| Indicador | Resultado |
|---|---|
| Modelo | LTXV 2B 0.9.8 distilled |
| GPU | Tesla T4 |
| Seed | 42 |
| Resolução | 768 × 448 |
| Quadros | 121 |
| FPS | 24 |
| Duração | 5,041667 segundos |
| Codec | H.264 |
| Pixel format | yuv420p |
| Tamanho | 251.635 bytes |
| Geração LTX | 21,07 segundos |
| Pico GPU reportado | 8,53 GiB |
| Tempo integrado | 352,61 segundos |
| Decodificação integral | PASS |
| Código de saída | 0 |
| Validação Windows | LOCAL_TECHNICAL_PASS |
| Avaliação artística | NOT_ASSESSED |
| Direitos comerciais | PENDING_FULL_VERIFICATION |
| Autorização de produção | false |
| Elegibilidade de publicação | false |

## 5. Reprodutibilidade

O resultado PR337-T2V-003 apresentou SHA-256 idêntico ao resultado PR337-T2V-002, produzido anteriormente pelo workflow manual.

A geração manual anterior levou 25,26 segundos. A execução integrada registrou 21,07 segundos de geração, uma redução observada de aproximadamente 16,6%.

Essa diferença não comprova isoladamente uma otimização do modelo. A igualdade binária demonstra repetibilidade nas condições experimentais observadas, não determinismo universal.

## 6. Persistência dos modelos

Nove arquivos preservados no Google Drive, totalizando 23,647 GiB, com manifesto de integridade SHA-256.

Diretórios operacionais:

- Biblr-MVP2/models
- Biblr-MVP2/workflows
- Biblr-MVP2/requests
- Biblr-MVP2/outputs
- Biblr-MVP2/reports
- Biblr-MVP2/checkpoints
- Biblr-MVP2/returns

Os pesos não integram o repositório Git.

A recuperação integral em ambiente completamente novo permanece pendente de qualificação.

## 7. Testes

Regressão direcionada Windows: 61 testes aprovados em 6,20 segundos.

- Execução audiovisual: 10.
- Bridge Colab: 18.
- Validação técnica: 21.
- Executor: 12.

Execução integrada real Colab: PASS.

Validação independente do retorno Windows: PASS.

Regressão completa e CI: pendentes no momento deste checkpoint.

## 8. Reutilização transversal

Reutilizados os contratos multimodais, seleção audiovisual, mecanismos de controle de execução, validação de ativos, FFmpeg, FFprobe, evidências dos benchmarks anteriores e infraestrutura Windows–Colab.

Não foi criado um pipeline de produção paralelo.

## 9. Limitações e riscos

- Execução manual experimental, não serviço de produção.
- Ausência de bloqueio distribuído garantido entre múltiplas sessões Colab.
- Sem repetição automática.
- Integração automática do bridge ao dispatcher de produção ainda pendente.
- Autorização humana autenticada de geração ainda pendente.
- Direitos comerciais do conjunto de modelos e dependências ainda não integralmente verificados.
- Integridade dos pesos preservados não constitui certificação independente de proveniência.
- Qualidade artística e continuidade narrativa não homologadas.
- Custo incremental autorizado de R$0; custo efetivo integral ainda não auditado.
- Tempo de recuperação, hashing, T5 e demais etapas ainda não individualizado integralmente.
- Configurações auxiliares necessárias ao funcionamento offline em sessão completamente nova ainda não homologadas.

## 10. Próxima ação

Encerrar a integração experimental T2V após regressão completa, revisão e CI.

Prosseguir para LTX I2V, reutilizando o executor, os contratos e a infraestrutura existentes.

Posteriormente qualificar Wan 2.2 I2V e integrar referências consistentes provenientes da Visual Bible e Character Sheet.

O objetivo permanece o piloto cinematográfico integrado de 60–120 segundos, com narração real, continuidade narrativa, qualidade artística, direitos e viabilidade econômica avaliados.

WIP=1. MVP1 preservado. Tema comercial indefinido. Nenhuma publicação autorizada.
# ADR-027 — Inventário P0 de capacidades multimodais

**Data:** 2026-12-17
**Base observada:** `main` após PR #145, commit `ce210418588f3b513629f45bcadf216054740a1a`.
**Natureza:** auditoria de código e configuração; não é declaração de prontidão de produção.

## 1. Resumo executivo

O Biblr já possui um núcleo multimodal implementado em `vbp/multimodal/`: contratos versionados, registry, catálogo de configuração, roteador determinístico, ledger SQLite de autorizações/reservas, dispatcher com idempotência e cliente LLM governado. A inspeção da árvore e dos módulos no commit `ce210418` confirmou que essa implementação já está na `main`; a auditoria inicial deste documento havia deixado de localizar o subdiretório e, portanto, classificou incorretamente o núcleo como ausente.

O estado correto é: **control plane multimodal implementado e testado; adapters operacionais ainda parciais por modalidade**. O `GovernedLLMClient` é opt-in e não substitui automaticamente o pipeline legado. A configuração de exemplo mantém os provedores desativados. Nenhuma ativação remota, chamada paga, migração ou publicação é autorizada por este inventário.

## 2. Matriz de capacidades observadas

| Capacidade | Base de código observada | Estado técnico atual | Lacuna P0/P1 |
|---|---|---|---|
| Text Intelligence | `vbp/llm.py` e `vbp/multimodal/llm.py`: `GovernedLLMClient`, adaptador OpenAI-compatible, `LLMClient` legado | Núcleo de roteamento e execução governada implementado; cliente governado opt-in, sem fallback/retry | Integrar gradualmente o cliente governado aos fluxos reais, sem alterar o legado até testes de caracterização; configurar modelo/preço/termos verificados antes de habilitar OpenRouter |
| Image Generation | `vbp/media.py`, `vbp/assets.py` e contratos `Capability.IMAGE_GENERATION` | Adaptadores de imagem existentes; dispatcher multimodal fornece a fronteira comum de autorização, reserva e auditoria, mas integração end-to-end do adapter precisa ser verificada | Adaptar cada provider ao dispatcher sem duplicar ledger; validar preço, direitos, dimensões, limites e hashes antes de execução |
| Image Understanding | `Capability.IMAGE_UNDERSTANDING` e operação declarativa no registry | Capacidade representada nos contratos; adapter de execução independente não foi identificado | Implementar adapter especializado, validação de mídia/OCR e proveniência; saídas do modelo permanecem análise, nunca evidência factual sem fonte |
| Voice Intelligence | `vbp/voices.py`, `vbp/tts_providers.py`, `vbp/voice_authority.py` e `Capability.VOICE` | Voice Library, adaptadores TTS e autoridade Charon existem; a integração com o dispatcher multimodal comum ainda precisa ser comprovada para cada provider | Manter autoridade externa, identidade, direitos, consentimento, aprovação e reconciliação; nunca contornar o gate Charon |
| Audio Intelligence | `Capability.AUDIO`, FFmpeg, validação WAV e utilitários de áudio | Capacidade declarada; pós-produção parcial existe, mas adapters independentes de STT/análise não foram identificados | Criar STT/análise como adapters separados e conectá-los ao dispatcher, com preservação do original, hashes e alinhamento temporal |
| Video Intelligence | `Capability.VIDEO_INTELLIGENCE`, storyboard, CVI, revisão visual e ferramentas de mídia | Capacidade declarada no núcleo; pipeline integrado de entendimento de vídeo não foi identificado | Compor extração de frames, OCR/visão, STT e alinhamento temporal como adapters governados; resultados não substituem evidência editorial |
| Video Production | `vbp/renderers/ffmpeg.py`, storyboard, manifests e `Capability.VIDEO_PRODUCTION` | Renderer FFmpeg determinístico integrado; geração de clips por IA não foi identificada como adapter ativo | Manter FFmpeg como montagem final; qualquer gerador de clips será upstream e deverá passar pelo dispatcher, orçamento, direitos e proveniência |

## 3. Componentes transversais existentes

- **Contratos:** `vbp/multimodal/contracts.py` define `CapabilityRequest`, `ProviderCapability`, `PriceQuote`, `AuthorizationGrant`, `RouteDecision` e estados de reserva, com validação de valores, moedas e timestamps.
- **Registry/catálogo:** `vbp/multimodal/registry.py` rejeita duplicidades e `catalog.py` carrega metadados sem receber segredos.
- **Policy/router:** `vbp/multimodal/router.py` aplica capability, operação, privacidade, qualidade, preço vigente, termos comerciais e grant. A decisão é metadata; não executa rede.
- **Ledger/dispatcher:** `vbp/multimodal/ledger.py` reserva custo e chamadas atomicamente em SQLite, com idempotência e estados UNKNOWN/OVERRUN; `dispatcher.py` exige marcação explícita imediatamente antes do efeito externo e não repete operações incertas.
- **LLM governado:** `vbp/multimodal/llm.py` integra um único provider selecionado sem fallback/retry automático. O pipeline legado permanece intacto.
- **Budget legado:** `vbp/budget.py` continua limitando chamadas/tokens/custo por execução e deve coexistir com o ledger compartilhado, sem ser tratado como substituto dele.
- **Estado legado:** `vbp/state.py` fornece eventos, cache e ledger persistente de TTS; as tabelas multimodais usam arquivo SQLite próprio por `AuthorizationLedger`.
- **Observabilidade:** `vbp/obs.py` registra spans, eventos, métricas e redaction. Os novos contratos devem reutilizar run_id e Observer.
- **Proveniência de mídia:** `vbp/assets.py` guarda hash de entrada/arquivo e reuso; licenças são verificadas por funções dedicadas.
- **Voz/Charon:** `vbp/voice_authority.py` define protocolo externo e despacho com tickets; o adaptador Cloudflare integrado falha fechado sem configuração. Deployment, secrets, OAuth, TTS real e direitos permanecem NOT_RUN/BLOCKED até evidência e autorização próprias.
- **Renderização:** `vbp/renderers/ffmpeg.py` preserva a composição determinística e a validação independente do artefato final.

## 4. Configuração multimodal atual

Em `config/pipeline.example.toml`:
- `multimodal.enabled = false`;
- `routing_mode = "manual"`;
- `allow_verified_zero_cost = false`;
- OpenRouter está desativado, com model ID placeholder e capability `text`;
- o comentário exige preço verificado antes de criar configuração de preço.

Essa seção é metadado de ativação e catálogo. O código executável correspondente existe em `vbp/multimodal/catalog.py`, `registry.py` e `router.py`. A configuração de exemplo continua desativada e sem preço/termos verificados; logo, OpenRouter não está pronto para execução real apenas por constar no catálogo.

## 5. Lacunas de arquitetura a fechar em P1

1. **Integração dos adapters:** a fronteira comum existe, mas é necessário demonstrar que imagem, TTS, STT e vídeo chamam o dispatcher/ledger antes de efeitos externos.
2. **Persistência e ciclo de vida de grants:** revisar rotação, revogação, recuperação, retenção e auditoria de grants fora do processo local; confirmar que o armazenamento do ledger tem backup e proteção adequados.
3. **Preço/termos comerciais:** definir processo operacional para verificação e expiração das cotações e termos de cada modelo, sem presumir preço zero.
4. **Perfil/editorial e dados:** ampliar testes de isolamento, classificação de privacidade, redaction de prompts/retornos e limites de payload para cada modalidade.
5. **OpenRouter real:** validar adapter governado com modelo específico, endpoint, tarifa e termos atuais, primeiro em mock e só depois mediante autorização separada; manter provider desativado até então.
6. **Observabilidade unificada:** correlacionar run_id, reservation_id, provider/model, custos estimados/reais e asset hashes em todos os adapters.
7. **Imagem/áudio/vídeo:** implementar Image Understanding e STT/Audio Intelligence; Video Intelligence e geração de clips permanecem capacidades declarativas sem adapter end-to-end comprovado.
8. **Testes adicionais:** falhas pré/pós-dispatch, concorrência, reinício, revogação, status UNKNOWN, overrun, grants expirados e mismatch entre registry e transport.

## 6. Plano de execução recomendado

| Fase | Entrega | Critério de saída |
|---|---|---|
| P0 — Baseline | Esta matriz, inventário dos contratos atuais e riscos de compatibilidade | Revisão do inventário concluída; arquivos e limites identificados |
| P0 — Baseline | Baseline Windows e inventário correto dos módulos existentes | PR #146 homologada e documentação reconciliada com o código |
| P1 — Adapter integration | Adaptar imagem e TTS ao dispatcher/ledger, sem duplicar controles | Testes sintéticos comprovam reserva antes de side effect, idempotência e UNKNOWN por adapter |
| P1 — OpenRouter governed | Configuração versionada de modelo, preço, termos e transporte | Mock/contract tests aprovados; provider continua desativado até autorização para chamada real |
| P2 — Audio/Image Understanding | STT, análise de áudio e inspeção visual | Adapters isolados, offline tests e proveniência por asset |
| P3 — Video Intelligence | Frames, OCR/visão, transcrição e sincronização | Pipeline temporal com resultados revisáveis e sem promoção automática a evidência |
| P4 — Video Production | Clip generation opcional e montagem FFmpeg | QA audiovisual, direitos e orçamento aprovados por ativo |

## 7. Caracterização e baseline de regressão

Baseline local do commit indicado:
- Windows 10 build `10.0.19045`, AMD64, Python 3.15.0, FFmpeg/FFprobe 9.1.
- Suíte completa: 953 passed; Research: 220 passed.
- `compileall`: PASS; Doctor requisitos obrigatórios: PASS; demo sintética: PASS após gate humano.
- Integridade do corpus e regressão Windows CRLF/LF: PASS.

A suíte existente inclui `test_multimodal_catalog.py`, `test_multimodal_policy.py`, `test_multimodal_ledger.py`, `test_multimodal_dispatcher.py` e `test_openrouter_adapter.py`, além dos testes legados de LLM, orçamento, estado, voz, WAV, proveniência e renderer. O baseline de 953 testes precede a documentação desta PR e não é uma contagem de CI para o HEAD desta branch. O novo CI precisa validar o diff e os módulos no SHA atual.

## 8. Fora do escopo desta entrega

- Ativar OpenRouter, Cloudflare, Gemini, ElevenLabs, Fish Audio ou qualquer endpoint remoto.
- Executar TTS, STT, geração de imagem/vídeo ou publicar mídia.
- Provisionar contas, secrets, workers, subscriptions ou infraestrutura paga.
- Alterar o repositório ICS, reutilizar dados/credenciais/vozes dele ou criar dependência operacional.
- Substituir FFmpeg, Voice Library, Budget, State ou manifests existentes.
- Liberar produção de DSS001 sem revisão factual/teológica, direitos, aprovação humana e QA audiovisual.

# ADR-027 — Inventário P0 de capacidades multimodais

**Data:** 2026-12-17  
**Base observada:** `main` após PR #145, commit `ce210418588f3b513629f45bcadf216054740a1a`.  
**Natureza:** auditoria de código e configuração; não é declaração de prontidão de produção.

## 1. Resumo executivo

O Biblr já possui componentes reais por modalidade, mas ainda não possui um orquestrador multimodal central executável. O arquivo de configuração contém um bloco `[multimodal]` desativado e metadados iniciais de OpenRouter; isso não equivale a registry, policy engine ou router implementados.

A implementação deve preservar os subsistemas atuais e integrá-los por contratos/adaptadores. O primeiro corte P1 deve ser determinístico e offline. Nenhuma ativação remota, chamada paga, mudança de provedor, migração de banco ou publicação é autorizada por este inventário.

## 2. Matriz de capacidades observadas

| Capacidade | Base de código observada | Estado técnico atual | Lacuna P0/P1 |
|---|---|---|---|
| Text Intelligence | `vbp/llm.py`: `OpenAICompat`, `Gemini`, `FakeProvider`, cache, observabilidade e Budget | Implementado para chamadas textuais; OpenRouter pode ser usado pelo endpoint compatível e pela configuração | Não há contrato multimodal central, registro verificável de capacidades nem decisão de rota auditável. A cadeia `llm.cadeia` ainda oferece fallback tradicional e precisa ser subordinada à autorização explícita antes de qualquer alternativa remota |
| Image Generation | `vbp/media.py`: placeholder, externo, A1111/Forge e Cloudflare; `vbp/assets.py`: manifesto, hash e reuso | Implementado com provedores específicos e proveniência local; placeholder é usado em testes/demo | Falta contrato comum de operação/custo/autorização e separação formal entre geração e entendimento de imagem |
| Image Understanding | Nenhum adapter de análise visual multimodal foi identificado na inspeção | Não implementado como capacidade independente | Criar contrato de operação e proveniência; análise gerada por modelo não pode ser promovida a evidência factual |
| Voice Intelligence | `vbp/voices.py`, `vbp/tts_providers.py`, perfis versionados, checks de direitos/consentimento e seleção | Voice Library e adaptadores TTS existentes; execução real continua condicionada a direitos, aprovação e autorização de transporte | Integrar ao router sem criar catálogo paralelo; manter identidade, perfil, hash, direitos e política Charon |
| Audio Intelligence | FFmpeg e utilitários de áudio existentes; especificação Audio Post-Production Engine documentada | Pós-produção parcial por presets/FFmpeg; STT e análise de áudio não foram identificados como adapters independentes | Definir contratos separados para STT, análise e pós-produção; preservar áudio original e hashes |
| Video Intelligence | Extração de frames/artefatos pode ser composta a partir das ferramentas existentes; storyboard, CVI e revisão visual já existem | Não foi identificado um serviço/orquestrador de entendimento de vídeo | Definir pipeline de frames, OCR/visão, STT e alinhamento temporal; toda descrição de modelo permanece análise, não fonte verificada |
| Video Production | `vbp/renderers/ffmpeg.py`, storyboard, manifests, áudio, legendas e validação com FFprobe | FFmpeg é o renderer determinístico integrado | Vídeo/clip gerado por IA é opcional e upstream; não substituir montagem final FFmpeg. Exigir orçamento, direitos e proveniência por ativo |

## 3. Componentes transversais existentes

- **Budget:** `vbp/budget.py` reserva chamadas, tokens e custo estimado antes de chamadas LLM, com limites por execução. Não é, por si só, um grant persistente por provedor/modelo/operação nem um ledger global de autorização multimodal.
- **Estado:** `vbp/state.py` fornece SQLite, eventos append-only, cache e ledger persistente de reservas/recibos de TTS. Não alterar tabelas existentes incidentalmente.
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

Essa seção é apenas metadado/configuração inicial. Não foi identificado código executável que transforme esse bloco em provider registry, capability router, policy engine ou RouteDecision.

## 5. Lacunas de arquitetura a fechar em P1

1. Contratos versionados para `CapabilityRequest`, `ProviderCapability`, `RouteDecision`, `UsageEstimate`, `ExecutionResult`, `AuthorizationGrant` e `AssetProvenance`.
2. Registry validado: IDs únicos, capacidades/operações explícitas, limites de formato/tamanho/idioma, preço com fonte/validade, privacidade, direitos e estado de ativação.
3. Policy engine determinístico: seleção manual e automática apenas entre provedores elegíveis; registrar candidatos rejeitados e reason codes.
4. Autorização independente da disponibilidade de credenciais. Custo desconhecido ou preço vencido deve bloquear; zero não pode significar desconhecido.
5. Fallback explícito: nunca migrar silenciosamente para provedor alternativo pago, de quota paga ou custo incerto.
6. Idempotência, status UNKNOWN e reconciliação para operações remotas potencialmente faturáveis.
7. Testes negativos de isolamento de perfil, redaction, limites, preço, grants expirados/revogados, fallback e provider capability mismatch.

## 6. Plano de execução recomendado

| Fase | Entrega | Critério de saída |
|---|---|---|
| P0 — Baseline | Esta matriz, inventário dos contratos atuais e riscos de compatibilidade | Revisão do inventário concluída; arquivos e limites identificados |
| P1 — Contracts/Registry | Tipos versionados, validação de schema e registry sem rede | Testes determinísticos para schema, duplicidade, provider desabilitado e capability mismatch |
| P1 — Policy | Decisão manual/automática pura, reason codes e bloqueio por preço/grant | Nenhuma chamada externa nos testes; nenhuma rota paga sem autorização correspondente |
| P2 — Text | Adaptador OpenRouter e fallback compatível com grants | Regressões LLM preservadas; teste de fallback pago bloqueado |
| P3–P5 | Imagem, voz/áudio e vídeo | Cada modalidade em PR separada, mantendo os gates e os contratos existentes |

## 7. Caracterização e baseline de regressão

Baseline local do commit indicado:
- Windows 10 build `10.0.19045`, AMD64, Python 3.15.0, FFmpeg/FFprobe 9.1.
- Suíte completa: 953 passed; Research: 220 passed.
- `compileall`: PASS; Doctor requisitos obrigatórios: PASS; demo sintética: PASS após gate humano.
- Integridade do corpus e regressão Windows CRLF/LF: PASS.

A suíte existente cobre componentes de LLM, orçamento, estado, voz, integridade WAV, proveniência e renderer. Os novos contratos e o router ainda precisam de seus próprios testes de caracterização e negativos em P1. O baseline acima não substitui CI do commit desta documentação.

## 8. Fora do escopo desta entrega

- Ativar OpenRouter, Cloudflare, Gemini, ElevenLabs, Fish Audio ou qualquer endpoint remoto.
- Executar TTS, STT, geração de imagem/vídeo ou publicar mídia.
- Provisionar contas, secrets, workers, subscriptions ou infraestrutura paga.
- Alterar o repositório ICS, reutilizar dados/credenciais/vozes dele ou criar dependência operacional.
- Substituir FFmpeg, Voice Library, Budget, State ou manifests existentes.
- Liberar produção de DSS001 sem revisão factual/teológica, direitos, aprovação humana e QA audiovisual.

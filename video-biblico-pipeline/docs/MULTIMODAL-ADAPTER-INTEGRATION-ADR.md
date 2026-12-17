# ADR-028 — Integração governada dos adapters multimodais

**Data:** 2026-12-17  
**Base:** `main` (núcleo multimodal existente)  
**Status:** proposta técnica para implementação incremental  
**Escopo:** integração de adapters existentes; não habilita provedores nem autoriza chamadas externas.

## 1. Decisão arquitetural

O núcleo `vbp/multimodal/` será a fronteira comum de decisão, autorização, reserva e auditoria para novas operações multimodais. Os subsistemas existentes não serão substituídos em bloco.

Cada adapter deve declarar capacidade/operação, provider/model, perfil editorial, classe de privacidade, chave de idempotência e estimativa de custo com fonte e validade. O adapter só executa o efeito externo depois de receber uma decisão PASS e uma reserva válida. A callback `mark_started()` deve ser chamada imediatamente antes do primeiro efeito externo/faturável.

Falha antes de `mark_started()`: liberar a reserva. Falha depois do início: registrar UNKNOWN; nunca repetir automaticamente. Resposta concluída: liquidar custo real quando houver medição confiável; caso contrário, SETTLED_ESTIMATED e reconciliação posterior.

## 2. Inventário por subsistema e fronteira correta

| Subsistema atual | Gate já existente | Lacuna de integração | Decisão |
|---|---|---|---|
| Imagens placeholder | Execução local determinística | Nenhuma chamada externa; precisa preservar cache/manifests | Não criar reserva remota; manter offline |
| Imagens A1111/Forge | Endpoint local configurável | Não há prova de que o endpoint seja local confiável nem de que não haja cobrança indireta | Classificar como transporte local; exigir allowlist de loopback/host aprovado e política zero-cost explícita antes de qualquer chamada |
| Imagens Cloudflare | `allow_paid`, credenciais, limites diário/episódio e contador local | Não usa o ledger multimodal; contador JSON read/modify/write não é uma reserva transacional global | Integrar ao dispatcher antes de `_cloudflare_generate`; migrar a reserva de quota para transação atômica e manter o limite de segurança como teto adicional |
| TTS Gemini/ElevenLabs/Fish/Google Cloud | Voice Lab, estimativa, `State.plan_tts`, teto por episódio, cache e recibos | Não usa o ledger multimodal comum | Adotar integração em duas camadas: ledger multimodal autoriza provider/model/operação e o ledger TTS continua sendo o diário operacional por cena. Evitar contabilizar a mesma tarifa duas vezes no mesmo orçamento |
| Charon | Aprovação humana, texto autorizado, perfil bloqueado, autoridade externa e operação idempotente | Nenhuma integração pode contornar a autoridade ou substituir seu recibo | Charon permanece gate obrigatório e independente. Dispatcher multimodal será gate adicional antes do despacho, nunca alternativa ao Charon |
| FFmpeg/render | Renderer determinístico e validação FFprobe | Não é chamada de modelo | Não rotear FFmpeg por provedor multimodal. Manter proveniência e hashes de assets |
| Image Understanding / STT / Video Intelligence | Contratos de capacidade já declarados | Adapters de execução independentes ainda não comprovados | Implementar em módulos separados, começando por contratos de entrada/saída, limites de payload e testes offline |

## 3. Sequência de implementação

### P1-A — Imagem Cloudflare

1. Criar adapter isolado que recebe somente bytes/resultado validados e configuração já resolvida; não recebe nem registra secrets.
2. Antes da primeira requisição, validar registry, capability `image_generation`, operação, modelo, preço vigente, termos comerciais, perfil e grant exato.
3. Fazer reserva no ledger antes de abrir conexão.
4. Chamar `mark_started()` imediatamente antes de `urlopen`.
5. Em erro após início, manter UNKNOWN e bloquear retry automático; a quota local não pode ser liberada sem reconciliação.
6. Preservar limites diário/episódio como segunda barreira, mas tornar a reserva atômica entre processos.
7. Validar MIME, assinatura, dimensões, tamanho máximo, integridade e SHA-256 antes de gravar o asset/sidecar.
8. Testar somente com transporte fake; não chamar Cloudflare nos testes.

### P1-B — TTS governado

1. Resolver provider/model a partir da ficha versionada e comparar com o registry.
2. Revalidar consentimento, direitos, referência e perfil Charon sob os locks já existentes.
3. Criar uma autorização multimodal por operação/cena, com chave idempotente estável derivada de episódio, cena, hash do texto e identidade da voz.
4. Manter `State.plan_tts` como ledger de execução, teto por episódio, cache e status de cada cena.
5. Não marcar início no ledger multimodal antes de o controle Charon e as validações locais terminarem; marcar imediatamente antes do transporte real.
6. Falha de autoridade antes do transporte libera apenas a reserva multimodal; falha depois do início fica UNKNOWN e exige reconciliação.
7. Não duplicar a cobrança: definir um único ledger como fonte do teto monetário por operação, mantendo o outro com finalidade explícita de auditoria/execução.
8. Testar Gemini, ElevenLabs, Fish e Google Cloud com transporte fake; Charon com autoridade sintética e negativa.

### P2 — Image Understanding e Audio Intelligence

- Image Understanding: validar formato, dimensões, bytes, EXIF e classificação de privacidade; limitar imagens por tarefa; guardar hash do original e do derivado; separar OCR de interpretação semântica.
- Audio Intelligence: separar STT, diarização e análise semântica; validar duração, codec, canais, sample rate e limite de bytes; manter timestamp e hash do áudio original.
- Saídas de modelos são anotações não verificadas. Não podem ser promovidas a evidência factual, transcrição oficial ou citação sem revisão e fonte.

### P3 — Video Intelligence

- Extrair frames com FFmpeg determinístico; limitar quantidade, resolução e intervalo.
- Executar OCR/visão/STT por adapters separados e governados.
- Correlacionar timecodes, hashes de frame, áudio de origem e versão do modelo.
- Manter revisão humana e trilha de proveniência; não alterar o renderer final.

## 4. Invariantes de segurança

- Nenhuma chamada remota se `multimodal.enabled=false`, provider desativado, preço desconhecido/vencido, termos comerciais vencidos, grant ausente/revogado/expirado ou escopo divergente.
- Segredos são lidos no limite de transporte e nunca entram no registry, logs, exceptions, sidecars, manifests ou prompts de diagnóstico.
- Nenhum fallback para outro provider/model sem nova decisão e grant explícitos.
- Nenhum retry automático depois de início externo ou status UNKNOWN.
- Idempotência deve cobrir concorrência e reinício do processo; a chave não pode ser reutilizada para payload/escopo diferente.
- Arquivos temporários são removidos em falha; assets finais só são publicados após validação integral.
- Preço zero só é permitido quando verificado e explicitamente habilitado; ausência de preço nunca equivale a zero.
- Dados classificados como local-only não podem ser enviados a provider remoto.
- Direitos, consentimento e autorização editorial são gates independentes da autorização financeira.

## 5. Matriz mínima de testes

| Área | Casos obrigatórios | Resultado esperado |
|---|---|---|
| Registry/policy | provider disabled, capability mismatch, preço ausente/vencido, termos vencidos | BLOCKED sem transporte |
| Grant | ausente, escopo divergente, expirado, revogado, teto excedido | BLOCKED sem transporte |
| Dispatcher | cache hit, falha pré-início, falha pós-início, replay concorrente | RELEASED, RELEASED, UNKNOWN, uma única execução |
| Cloudflare | limite concorrente, timeout após envio, resposta Base64/MIME inválida, imagem truncada | quota atômica, UNKNOWN quando incerto, asset não publicado |
| TTS | provider/model mismatch, cache hit, texto fora da aprovação Charon, revogação, interrupção | nenhum bypass de gate; estado consistente nos dois ledgers |
| Privacidade | local-only com provider remoto, payload excessivo, metadata/secret em logs | bloqueio e redaction |
| Regressão | placeholders, Piper local, Voice Library, render FFmpeg, manifesto/hash | comportamento legado preservado |

## 6. Critérios de aceite e rollout

1. Cada adapter é entregue em PR separada, com testes unitários e integração fake/offline.
2. CI Linux e Windows aprovados no SHA exato; suíte offline sem credenciais e sem rede.
3. Revisão de segurança verifica o ponto exato de `mark_started()`, concorrência, idempotência, redaction e ausência de fallback.
4. Provedores permanecem desativados por padrão.
5. Habilitação de provider, chamada real, quota ou orçamento requer autorização específica posterior; autorização geral de desenvolvimento não equivale a autorização de consumo pago.
6. Nenhuma mudança em `main` por push direto; integrar somente PR homologada.

## 7. Fora do escopo

- Ativar Cloudflare, OpenRouter, Gemini, ElevenLabs, Fish Audio, Google Cloud TTS ou endpoints externos.
- Criar ou modificar credenciais, contas, subscriptions ou infraestrutura paga.
- Remover o ledger TTS, a autoridade Charon, os controles de direitos ou a revisão humana.
- Trocar FFmpeg como renderer final.
- Publicar vídeos, imagens, áudio ou conteúdo gerado.

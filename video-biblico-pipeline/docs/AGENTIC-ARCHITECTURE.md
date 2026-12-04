# Arquitetura Agêntica do Biblr

**Versão:** 1.0
**Status:** proposta arquitetural — documentação, ainda não implementada
**Direção aprovada:** autonomia supervisionada (*Supervised*)
**Mercado-alvo:** multiplataforma (*Platform*)
**Base:** Biblr 0.3.0

## 1. Objetivo

Evoluir o Biblr de um pipeline de produção assistido por IA para um sistema agêntico supervisionado que planeja, executa etapas permitidas, valida resultados, registra evidências e solicita aprovação humana antes de decisões editoriais ou ações externas de maior risco.

O objetivo de produto é transformar uma pauta em um pacote audiovisual reutilizável:
- vídeo longo, com narrativa completa;
- Shorts derivados, mas editados como peças próprias;
- versões verticais e metadados adaptados às plataformas;
- evidências, direitos de uso, decisões e aprovações rastreáveis;
- futuramente, métricas de desempenho, descoberta de públicos e monetização por afiliados.

**Esta documentação não afirma que essas capacidades já estejam implementadas.** Ela descreve a arquitetura-alvo e a sequência de implementação.

## 2. Princípios arquiteturais

1. **Supervisão humana por risco:** a IA pode preparar e executar tarefas locais permitidas; não pode publicar, comprar, contratar, enviar mensagens ou assumir compromissos externos sem autorização explícita.
2. **Orquestração determinística:** o estado do episódio, as transições, os limites e os gates são controlados por código. O LLM propõe planos e conteúdo; não é dono do estado do sistema.
3. **Skills antes de enxames:** começar com um orquestrador e capacidades especializadas invocadas por contratos. Não criar vários agentes autônomos independentes no MVP.
4. **Ferramentas permitidas por lista:** cada ferramenta tem esquema, permissões, limite de chamadas, timeout e classificação de risco.
5. **Rastreabilidade:** cada afirmação factual, mídia, decisão, custo, aprovação e artefato deve ter origem registrada.
6. **Retomada segura:** checkpoints persistentes permitem interromper e retomar sem refazer etapas válidas nem duplicar efeitos.
7. **Local-first:** renderização, estado e artefatos permanecem locais por padrão. Serviços externos são opcionais e limitados.
8. **Separação entre produção e publicação:** gerar arquivos prontos para cada plataforma não significa publicá-los automaticamente.
9. **Neutralidade de público:** o primeiro perfil editorial pode ser evangélico, mas o sistema deve aceitar perfis distintos, inclusive católico, sem misturar premissas doutrinárias.
10. **Monetização subordinada à confiança:** afiliados e comércio não podem alterar a precisão histórica, bíblica ou editorial do conteúdo.

## 3. Arquitetura lógica

```text
                         OPERADOR HUMANO
                 briefing / aprovação / bloqueio
                               |
                               v
+----------------------------------------------------------------+
|                         BIBLR APP                              |
|                                                                |
|  +---------------------+      +-----------------------------+  |
|  | CLI / futura UI     |----->| Orquestrador supervisionado |  |
|  +---------------------+      +--------------+--------------+  |
|                                             |                  |
|                           plano estruturado |                  |
|                                             v                  |
|  +-------------------- POLÍTICAS E GATES --------------------+ |
|  | permissões | orçamento | direitos | evidências | aprovação| |
|  +-------------------------------+---------------------------+ |
|                                  |                              |
|                                  v                              |
|  +--------------------- CAPACIDADES -------------------------+ |
|  | Pesquisa | Roteiro | Storyboard | Assets | Voz | QA        | |
|  | Adaptação de formato | Metadados | Pacote de exportação     | |
|  +-------------------------------+---------------------------+ |
|                                  |                              |
|                                  v                              |
|  +--------------------- FERRAMENTAS -------------------------+ |
|  | LLM | busca/fontes | TTS | FFmpeg | filesystem | APIs      | |
|  +-------------------------------+---------------------------+ |
|                                  |                              |
|                                  v                              |
|  +--------------------- ESTADO E EVIDÊNCIAS -----------------+ |
|  | episódio | checkpoints | contratos | logs | artefatos     | |
|  +-----------------------------------------------------------+ |
+----------------------------------------------------------------+
```

O diagrama representa separação lógica. Não exige processos ou serviços distribuídos no MVP.

## 4. Componentes

### 4.1 Orquestrador

Responsabilidades:
- receber briefing e objetivo;
- consultar estado atual do episódio;
- selecionar a próxima etapa permitida;
- pedir ao modelo um plano estruturado quando necessário;
- validar o plano contra políticas, orçamento e estado;
- invocar uma capacidade registrada;
- validar a saída;
- gravar checkpoint e observabilidade;
- interromper no gate humano aplicável;
- retomar a execução após aprovação.

O orquestrador não deve executar texto arbitrário gerado pelo modelo como comando de shell ou código Python.

### 4.2 Capacidades especializadas

No MVP, são módulos/skills com contratos definidos, não necessariamente agentes independentes:

| Capacidade | Responsabilidade | Saída principal |
|---|---|---|
| Planejamento editorial | Converter pauta em plano de produção | Plano do episódio |
| Pesquisa e evidências | Reunir fontes, datas, citações e incertezas | Pacote de evidências |
| Roteiro | Criar narrativa longa e estrutura de Shorts | Roteiro versionado |
| Storyboard | Mapear cenas, mídia, duração e enquadramento | Lista de cenas |
| Curadoria de mídia | Encontrar/selecionar assets e registrar direitos | Manifesto de assets |
| Direção de voz | Selecionar voz, pronúncia e parâmetros TTS | Plano de narração |
| Renderização | Produzir arquivos por perfil técnico | Vídeos renderizados |
| Auditoria de qualidade | Verificar conteúdo, mídia, áudio, vídeo e conformidade | Relatório QA |
| Adaptação multiplataforma | Adaptar gancho, ritmo, CTA, legenda e metadados | Pacote por plataforma |

Capacidades podem ser promovidas a agentes separados somente quando houver necessidade demonstrada de contexto, ferramentas, execução ou avaliação independente.

### 4.3 Registro de ferramentas

Cada ferramenta deve declarar:
- `tool_id` e `version`;
- descrição e schema de entrada/saída;
- categoria de risco;
- permissões necessárias;
- timeout e limite de chamadas;
- custo estimado ou limite;
- comportamento de retry;
- idempotência;
- se exige aprovação humana.

Ferramentas iniciais: chamadas LLM existentes, FFmpeg renderer, TTS configurado, leitura/gravação no workspace do episódio e validadores internos.

### 4.4 Estado e memória

A memória operacional é explícita e versionada:
- estado do episódio;
- decisões e aprovações;
- fontes e evidências;
- manifestos de mídia e licenças;
- versões de roteiro/storyboard;
- custos e tentativas;
- caminhos e hashes dos artefatos.

Não depender de histórico de conversa como banco de dados. Não armazenar chaves de API, tokens ou credenciais em memória editorial, logs ou handoffs.

## 5. Loop de execução supervisionado

1. **Observe:** ler briefing, estado, artefatos e restrições.
2. **Plan:** propor uma sequência curta de ações estruturadas.
3. **Validate plan:** validar schema, ferramentas permitidas, orçamento, risco e transições.
4. **Execute:** executar uma única etapa permitida por vez.
5. **Validate result:** validar a saída com regras determinísticas e, quando útil, auditoria por modelo.
6. **Checkpoint:** persistir saída, proveniência, custo e estado.
7. **Human gate:** pausar quando a política exigir aprovação.
8. **Continue or stop:** continuar, pedir correção, bloquear ou encerrar.

Limites obrigatórios:
- máximo de passos por execução;
- máximo de tentativas por etapa;
- timeout por ferramenta;
- orçamento máximo por episódio;
- cancelamento pelo operador;
- detecção de repetição de ação;
- nenhuma repetição automática de efeito externo não idempotente.

## 6. Estados sugeridos do episódio

`CREATED -> PLANNED -> RESEARCHED -> SCRIPT_DRAFT -> SCRIPT_REVIEW -> SCRIPT_APPROVED -> STORYBOARD_READY -> ASSETS_READY -> VOICE_READY -> RENDERED -> QA_PASSED -> PACKAGE_READY -> PUBLISH_PENDING`

Estados terminais ou de interrupção:
- `BLOCKED`: política, falta de evidência, direito ou aprovação;
- `NEEDS_REVISION`: resultado precisa de correção;
- `FAILED`: falha técnica após política de retry;
- `CANCELLED`: cancelado pelo operador.

`PUBLISHED` deve ser reservado para uma futura integração de publicação efetivamente confirmada pela plataforma. Exportar um MP4 não é publicar.

## 7. Gates humanos

| Gate | Quando | O que o humano decide |
|---|---|---|
| G1 — Direção | Antes do roteiro final | Tema, público, abordagem e limites editoriais |
| G2 — Conteúdo | Roteiro e storyboard prontos | Aprovar, solicitar revisão ou rejeitar |
| G3 — Direitos e fatos | Antes do render final | Resolver bloqueios de fonte, licença ou alegação |
| G4 — Pacote final | Após QA | Aprovar os arquivos e metadados de saída |
| G5 — Publicação | Futuro, por plataforma | Autorizar conta, destino, data e conteúdo exato |

O sistema pode executar renderização local após os gates definidos. Publicação, compra de mídia, contratação, mensagens externas e alterações em contas ficam fora do MVP e exigem autorização específica.

## 8. Vídeo longo e Shorts como um único produto editorial

O vídeo longo é a peça-mãe. Os Shorts são derivados de unidades narrativas identificadas no roteiro, não apenas cortes automáticos do vídeo.

Cada unidade reaproveitável deve conter:
- ideia central e objetivo;
- gancho inicial;
- trecho de roteiro e referências;
- cenas e assets relacionados;
- duração-alvo;
- CTA adequado;
- público/editorial profile;
- status de aprovação.

A adaptação para 9:16 deve prever reenquadramento, ritmo, legendas, safe areas, áudio e composição. A mesma história pode gerar versões diferentes para YouTube Shorts, TikTok, Instagram Reels e Facebook Reels, respeitando perfis de exportação versionados.

## 9. Mercado e perfis editoriais

Separar três conceitos:
- **Audience profile:** a quem o conteúdo se dirige;
- **Editorial profile:** regras de linguagem, referências e limites doutrinários;
- **Platform profile:** formato, duração, metadados e requisitos técnicos.

Perfis iniciais possíveis:
- evangélico;
- católico;
- público cristão amplo;
- público histórico/educativo.

Não presumir que perfis religiosos diferentes compartilham a mesma interpretação. O perfil selecionado deve ser explícito no briefing e nos artefatos.

## 10. Métricas e comércio — fora do núcleo inicial

### Analytics

Fase posterior: importar métricas próprias de cada plataforma, por API oficial quando disponível ou CSV/manual quando não. Normalizar definições e janelas temporais. Métricas candidatas:
- visualizações e alcance;
- retenção média e conclusão;
- compartilhamentos, salvamentos e comentários;
- cliques e CTR;
- conversões e receita atribuída, quando houver dados confiáveis.

Não comparar visualizações de plataformas diferentes sem registrar a definição de cada métrica.

### Afiliados e cross-sell

Fase posterior e independente da produção editorial:
- catálogo de produtos e links autorizados;
- correspondência contextual com o conteúdo;
- disclosure claro de relação de afiliado;
- rastreio de cliques e conversões permitido;
- auditoria de alegações e adequação do produto.

A recomendação comercial nunca pode ser apresentada como evidência histórica, bíblica, médica ou doutrinária. Não usar pressão religiosa ou promessas espirituais para induzir compra.

## 11. Mapeamento para a base 0.3.0

Reutilizar antes de criar módulos paralelos:

| Área existente | Papel na arquitetura-alvo |
|---|---|
| `vbp/pipeline.py` | Fluxo de produção existente; evoluir com transições e checkpoints |
| `vbp/state.py` | Persistência/estado; avaliar adequação para estado agêntico |
| `vbp/llm.py` | Adaptador de modelos; manter fora das regras de negócio |
| `vbp/contracts.py` | Base para schemas de entrada/saída e handoffs |
| `vbp/approval.py` | Gates humanos |
| `vbp/compliance.py` | Regras de conformidade |
| `vbp/evidence.py` | Proveniência e evidências |
| `vbp/budget.py` | Limites de custo |
| `vbp/obs.py` | Eventos e observabilidade |
| `vbp/assets.py` / `asset_registry.py` | Assets e registro de mídia |
| `vbp/voices.py` | TTS e direção de voz |
| `vbp/renderers/` | Renderização registrada |
| `vbp/publish.py` | Publicação/DRY_RUN; manter sem efeitos reais no MVP |

A existência desses módulos não prova que todos os contratos ou requisitos desta arquitetura já estejam cobertos. A implementação deve começar por uma auditoria de código e testes.

## 12. Critérios de aceite da arquitetura

- O estado do episódio é controlado por código, não pelo texto livre do modelo.
- Toda ação passa por um registro de ferramentas e política.
- Saídas de capacidades são validadas por schema.
- Aprovações são persistidas com ator, data, decisão e versão do artefato.
- Execuções podem ser retomadas sem duplicar etapas concluídas.
- Custos, tentativas, falhas e proveniência são observáveis.
- Não há publicação externa automática.
- Um episódio consegue produzir vídeo longo e Shorts derivados, com exportações separadas por plataforma.
- Perfis de público e plataforma são independentes.
- Falhas e bloqueios não são silenciosamente convertidos em sucesso.

## 13. Fora de escopo inicial

- enxame de agentes autônomos;
- autoaperfeiçoamento ou alteração autônoma do próprio código;
- publicação automática em contas sociais;
- gestão de anúncios e orçamento de mídia;
- compras ou contratação de serviços;
- dashboard avançado de analytics;
- otimização automática de afiliados;
- previsão garantida de viralização ou receita.

<!-- BIBLR-QUALITY-EXTENSION-2026-12 -->
## 14. Qualidade editorial e audiovisual como capacidades governadas

A arquitetura deve incorporar avaliação de qualidade como capacidade especializada invocada pelo orquestrador, sem criar um runtime paralelo.

### 14.1 Capacidades avaliadoras
- **Editorial:** especificidade, coerência, repetição, clichês, ritmo, adequação ao público e aderência ao briefing.
- **Factual/evidencial:** relação entre afirmações e fontes, grau de suporte, incerteza e ausência de evidência.
- **Visual:** aderência à Bíblia Visual, continuidade, composição, plausibilidade histórica e artefatos.
- **Cinematográfica:** relação entre intenção dramática, plano, movimento, iluminação e transição.
- **Técnica:** áudio, vídeo, sincronização, render, metadados e requisitos de plataforma.

### 14.2 Contrato de avaliação
Toda avaliação deve identificar `artifact_id`, versão/hash do artefato, `run_id`, avaliador e versão, dimensões avaliadas, status por dimensão, evidências observáveis, limitações, recomendações e necessidade de revisão humana. Saídas devem ser estruturadas e validadas por schema.

### 14.3 Separação de autoridade
Validadores determinísticos podem bloquear violações objetivas. Modelos podem apontar riscos e recomendar revisões, mas não devem inventar evidências nem aprovar sozinhos fatos controversos, direitos, decisões editoriais críticas ou publicação. A autoridade final permanece nos gates humanos definidos.

### 14.4 Anti-slop sem controle de pesos
A aplicação não depende de FTPO, alteração de logits ou backtracking interno de modelos hospedados. Pode detectar padrões repetidos nos artefatos, comparar com histórico disponível, pedir alternativas limitadas e registrar a escolha. Similaridade é um sinal para revisão, não reprovação automática.

### 14.5 Eficiência e observabilidade
Toda avaliação e tentativa adicional deve consumir o `Budget` existente e emitir eventos no `Observer` existente. Registrar modelo/provedor, tokens quando disponíveis, duração, custo estimado/real, tentativas, motivo de retry e resultado. Limites excedidos bloqueiam ou solicitam decisão; não desativam silenciosamente controles críticos.

### 14.6 Promoção de capacidade a agente
Uma capacidade só pode virar agente separado mediante ADR, problema demonstrado, benefício mensurável, fronteira de contexto/ferramentas clara, contrato, orçamento, política de permissões e testes. Não adotar enxame autônomo no MVP.

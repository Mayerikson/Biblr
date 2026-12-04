# Registro de Decisões Arquiteturais — Biblr Agêntico

**Versão:** 1.0
**Status:** decisões propostas/aprovadas pelo direcionamento do produto; implementação pendente.

Este arquivo registra decisões para reduzir retrabalho entre sessões e ferramentas de IA. Uma decisão documental não comprova que o código já a implementa.

## ADR-001 — Autonomia supervisionada

**Status:** APROVADA
**Decisão:** adotar autonomia *Supervised*.

A IA pode planejar, redigir, pesquisar e executar ferramentas locais explicitamente permitidas. O operador humano mantém autoridade sobre decisões editoriais críticas e ações externas.

**Consequências:**
- gates humanos são parte do fluxo, não um recurso opcional;
- aprovações ficam persistidas e ligadas à versão do artefato;
- publicar, comprar, contratar ou enviar mensagens externas não é permitido sem autorização específica;
- o sistema deve conseguir pausar e retomar.

## ADR-002 — Mercado multiplataforma

**Status:** APROVADA
**Decisão:** tratar o conteúdo como pacote editorial com derivados e perfis por plataforma.

Alvos iniciais: YouTube (vídeo longo e Shorts), TikTok, Instagram Reels e Facebook Reels.

**Consequências:**
- separar conteúdo, público e perfil técnico da plataforma;
- manter especificações de exportação versionadas;
- exportação não equivale a publicação;
- não depender de um único formato master.

## ADR-003 — Orquestrador determinístico com capacidades especializadas

**Status:** APROVADA
**Decisão:** começar com um orquestrador central e capacidades especializadas com contratos explícitos.

Não iniciar com um enxame de agentes autônomos.

**Justificativa:** equipe de uma pessoa + IA, limite de 10 horas semanais e necessidade de entregar MVP rapidamente. Um runtime multiagente distribuído adicionaria custo, observabilidade e depuração antes de provar o fluxo.

**Consequências:**
- papéis podem começar como módulos/skills;
- promover um papel a agente separado exige caso de uso, benefício mensurável e teste;
- transições e estado são controlados pelo código.

## ADR-004 — Reutilizar a base 0.3.0

**Status:** APROVADA
**Decisão:** auditar e estender módulos existentes antes de criar substitutos.

Áreas a auditar: pipeline, state, contracts, approval, llm, evidence, compliance, budget, obs, assets, voices, renderers e publish.

**Consequências:**
- primeiro entregável técnico é matriz de capacidades e lacunas;
- refatoração deve ser incremental;
- evitar duplicar máquina de estados, orçamento, aprovação ou registro de assets.

## ADR-005 — Publicação automática fora do MVP

**Status:** APROVADA
**Decisão:** o MVP produz arquivos e metadados prontos para publicação manual. Nenhuma publicação real é executada automaticamente.

**Consequências:**
- `DRY_RUN` permanece padrão;
- integração de publicação futura exige API oficial, permissões, autorização por conta e gate para cada publicação;
- nunca declarar publicação bem-sucedida sem confirmação da plataforma.

## ADR-006 — Vídeo longo como peça-mãe; Shorts como derivados editoriais

**Status:** APROVADA
**Decisão:** produzir o vídeo longo e planejar Shorts a partir de unidades narrativas identificadas, com gancho, contexto, conclusão e CTA próprios.

**Consequências:**
- Shorts não são apenas cortes por duração;
- manter ligação com fontes, cenas e versão do roteiro original;
- gerar composição vertical própria quando necessário.

## ADR-007 — Perfis editoriais independentes

**Status:** APROVADA
**Decisão:** suportar diferentes públicos por configuração, começando pelo perfil evangélico e permitindo perfis adicionais, como católico.

**Consequências:**
- audiência e regras editoriais/doutrinárias são campos separados;
- não misturar tradições ou interpretações por inferência;
- cada perfil deve ter regras, referências e revisão apropriadas.

## ADR-008 — Analytics após o fluxo de produção

**Status:** APROVADA
**Decisão:** não bloquear o MVP com dashboard ou integrações de analytics. Primeiro estabilizar o pacote de produção; depois importar dados por CSV/manual e avaliar APIs oficiais.

**Consequências:**
- métricas precisam de definição, origem, janela temporal e plataforma;
- comparações entre plataformas devem considerar diferenças de definição;
- não alegar causalidade entre conteúdo e vendas sem dados adequados.

## ADR-009 — Afiliados e cross-sell como módulo separado

**Status:** APROVADA
**Decisão:** tratar afiliados como expansão comercial posterior, separada da lógica editorial.

**Consequências:**
- divulgar claramente links e relações de afiliado;
- não usar alegações espirituais ou religiosas como pressão comercial;
- recomendações de produto não podem influenciar a verdade factual do conteúdo;
- rastreamento deve respeitar regras das plataformas e privacidade.

## ADR-010 — Segurança e limites de execução

**Status:** APROVADA
**Decisão:** ferramentas registradas, permissões mínimas, limites de chamadas, timeouts, orçamento, checkpoints e logs sem segredos.

**Consequências:**
- modelo não executa shell arbitrário;
- nenhuma ferramenta externa de alto impacto é liberada por padrão;
- efeitos não idempotentes exigem confirmação e não são repetidos automaticamente;
- falhas de política bloqueiam a etapa.

## ADR-011 — Framework agêntico

**Status:** ADIADA
**Decisão:** não escolher agora LangGraph, AutoGen, CrewAI ou outro framework.

**Critério para reabrir:** a auditoria demonstrar que a máquina de estados e os contratos atuais não atendem a requisitos concretos. Preferir a solução mais simples que passe nos testes.

## ADR-012 — Rute 1

**Status:** NÃO EXECUTADO
**Decisão:** manter o piloto Rute 1 como não executado até que haja execução real documentada, com aprovação, artefatos e QA.

Uma demo sintética bem-sucedida não substitui um piloto editorial real.

<!-- BIBLR-QUALITY-EXTENSION-2026-12 -->
## ADR-013 — Avaliação de qualidade multidimensional

**Status:** APROVADA COMO DIRETRIZ; implementação pendente.

**Decisão:** avaliar qualidade editorial, factual/evidencial, visual, cinematográfica e técnica em dimensões separadas. Um resultado agregado não pode ocultar uma falha crítica em uma dimensão.

**Consequências:**
- cada avaliação identifica artefato e versão;
- regras determinísticas, avaliação por modelo e aprovação humana são explicitamente diferenciadas;
- `WARN`, `FAIL` e `NOT_ASSESSED` não podem ser convertidos em `PASS` por ausência de erro técnico;
- os gates humanos existentes permanecem obrigatórios.

## ADR-014 — Design System e Bíblia Visual versionados

**Status:** APROVADA COMO DIRETRIZ; implementação pendente.

**Decisão:** separar identidade visual da marca, Bíblia Visual específica do episódio e requisitos técnicos de plataforma.

**Consequências:**
- tokens e referências aprovadas são versionados;
- consistência não significa repetir a mesma composição;
- nenhuma paleta, tipografia ou identidade nova será presumida sem aprovação do responsável;
- mudanças não alteram retroativamente episódios já aprovados.

## ADR-015 — Anti-slop por auditoria de artefatos

**Status:** APROVADA COMO DIRETRIZ; implementação pendente.

**Decisão:** detectar repetição e clichês por análise dos artefatos e histórico disponível, oferecendo alternativas limitadas e justificadas.

**Consequências:**
- similaridade é sinal de revisão, não reprovação automática;
- não implementar FTPO, alteração de logits ou controle interno de modelos externos;
- toda revisão registra motivo, alternativas e decisão;
- preservar voz editorial e especificidade histórica.

## ADR-016 — Direção cinematográfica estruturada

**Status:** APROVADA COMO DIRETRIZ; implementação pendente.

**Decisão:** o storyboard pode especificar intenção dramática, escala/ângulo de plano, composição, movimento de câmera, iluminação, duração e continuidade.

**Consequências:**
- movimentos de câmera devem ter motivação narrativa;
- imagem-base deve passar por revisão antes de consumir geração de vídeo quando o provedor permitir;
- continuidade é avaliada contra a Bíblia Visual do episódio;
- integração deve reutilizar contratos e pipeline existentes.

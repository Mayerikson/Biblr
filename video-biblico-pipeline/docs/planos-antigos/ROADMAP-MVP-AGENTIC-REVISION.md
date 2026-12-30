# Revisão Agêntica do Roadmap MVP — Biblr

**Versão:** 1.0
**Base:** `docs/ROADMAP-MVP.md`
**Disponibilidade:** 10 horas por semana
**Equipe:** proprietário do projeto + IA
**Autonomia:** supervisionada (*Supervised*)
**Mercado:** multiplataforma (*Platform*)
**Status:** proposta de revisão; não representa trabalho implementado.

## 1. Decisão de escopo

Manter o roadmap original como histórico e referência. Esta revisão adiciona a camada agêntica sem transformar o MVP em um projeto de plataforma complexo.

O MVP deve provar um fluxo confiável de ponta a ponta:
1. receber uma pauta e um perfil editorial;
2. pesquisar e registrar evidências;
3. produzir e aprovar roteiro;
4. produzir storyboard e registrar direitos dos assets;
5. gerar narração;
6. renderizar um vídeo longo;
7. derivar pelo menos três Shorts com edição e composição próprias;
8. exportar versões adequadas aos perfis técnicos selecionados;
9. executar QA e gerar um pacote final;
10. manter histórico, custos, checkpoints e aprovações.

**Não é requisito do MVP publicar diretamente nas redes sociais.** O produto entrega arquivos e metadados prontos para publicação manual.

## 2. Cronograma revisado

Estimativa de 8 semanas para o primeiro MVP funcional e até 12 semanas para estabilização e ampliação. A estimativa pressupõe uso dos módulos atuais e ausência de contratação. Dependências externas, falhas de serviços de IA e problemas de mídia podem ampliar o prazo.

| Semana | Horas | Marco | Entregável verificável |
|---|---:|---|---|
| 1 | 10h | Auditoria e contratos | Mapa do código atual, lacunas, schemas e decisões |
| 2 | 10h | Orquestrador mínimo | Loop limitado, registro de ferramentas, estado e checkpoints |
| 3 | 10h | Produção longa | Uma pauta chega a roteiro, storyboard e aprovação |
| 4 | 10h | Mídia, voz e render | Vídeo longo renderizado e validado localmente |
| 5 | 10h | Repurpose | Três Shorts derivados do episódio-mãe |
| 6 | 10h | Exportação multiplataforma | Perfis 16:9 e 9:16 e pacotes por plataforma |
| 7 | 10h | Qualidade e governança | QA, direitos, evidências, orçamento, retry e retomada |
| 8 | 10h | MVP demonstrável | Episódio completo reproduzível, documentação e release candidate |
| 9 | 10h | Usabilidade operacional | CLI/fluxo de operação mais claro e recuperação de erros |
| 10 | 10h | Segundo perfil editorial | Prova de configuração de público/editorial profile adicional |
| 11 | 10h | Preparação de analytics | Modelo de dados e importação manual de métricas de teste |
| 12 | 10h | Estabilização | Testes de regressão, documentação, backlog pós-MVP |

O marco de oito semanas é o alvo de MVP. Semanas 9–12 são hardening e expansão; não devem bloquear a primeira demonstração utilizável.

## 3. Alterações por fase

### Semana 1 — Auditoria antes de refatorar

- Executar a suíte de testes no estado atualizado da `main`.
- Revisar `pipeline.py`, `state.py`, `approval.py`, `contracts.py`, `llm.py`, `publish.py`, `budget.py`, `obs.py`, `evidence.py`, `compliance.py`, renderers e voice lab.
- Identificar quais recursos são reais, simulados, demo-only ou incompletos.
- Definir contrato de episódio, tarefa, ação, handoff e aprovação.
- Registrar lacunas sem reescrever módulos que já atendem aos critérios.

**Gate:** não iniciar a camada agêntica até haver inventário verificável.

### Semana 2 — Orquestrador supervisionado mínimo

- Criar um executor de etapas com estados explícitos.
- Usar o pipeline existente como base; não duplicar a máquina de estados.
- Adicionar um registro allowlist de ferramentas.
- Validar planos e argumentos antes da execução.
- Adicionar limite de passos, retries, timeout e orçamento.
- Persistir checkpoints e resultados.

**Gate:** o modelo não pode chamar funções arbitrárias nem alterar o estado diretamente.

### Semanas 3–4 — Um episódio longo de ponta a ponta

- Conectar briefing, pesquisa, roteiro, storyboard, aprovação, assets, voz e render.
- Persistir evidências e licenças.
- Manter aprovação humana para conteúdo e pontos de risco.
- Produzir um vídeo longo localmente.
- Verificar que o DRY_RUN de publicação continua ativo.

**Gate:** vídeo reproduzível e aprovado; nenhum efeito externo.

### Semanas 5–6 — Shorts e exportação multiplataforma

- Marcar segmentos narrativos candidatos no roteiro longo.
- Criar três Shorts com gancho, contexto, conclusão e CTA próprios.
- Gerar reenquadramento e composição vertical; não depender somente de crop automático.
- Separar o conteúdo editorial dos perfis técnicos de plataforma.
- Criar pacotes com vídeo, legenda, título, descrição e checklist de publicação manual.

Plataformas-alvo iniciais:
- YouTube: vídeo longo e Shorts;
- TikTok: vídeo vertical;
- Instagram: Reels;
- Facebook: Reels.

As especificações técnicas devem ser mantidas em perfis versionados e verificadas antes de cada release, em vez de embutidas em prompts.

### Semanas 7–8 — QA, governança e MVP

- Validar áudio, resolução, proporção, duração, legendas e arquivos.
- Bloquear assets sem proveniência/licença suficiente.
- Validar alegações factuais e referências.
- Medir custos por etapa e episódio.
- Testar retomada, falha parcial e idempotência.
- Gerar relatório final de execução.
- Executar um episódio completo com aprovação humana.

**Gate de MVP:** cumprir os critérios da seção 4.

### Semanas 9–12 — Pós-MVP

- Melhorar UX e operação.
- Adicionar segundo perfil editorial, por exemplo católico, sem misturar regras com o perfil evangélico.
- Preparar ingestão de métricas por CSV/manual antes de investir em integrações de API.
- Definir modelo de atribuição de cliques/conversões e regras de afiliados.
- Avaliar publicação por APIs oficiais apenas após análise de permissões, estabilidade e risco.

## 4. Definição de pronto do MVP

O MVP será considerado funcional quando:

- [ ] Uma pauta pode ser processada do briefing ao pacote final.
- [ ] Existe aprovação humana persistida para roteiro e pacote final.
- [ ] Evidências e proveniência de mídia são consultáveis.
- [ ] Um vídeo longo é renderizado e reproduzível.
- [ ] Pelo menos três Shorts são derivados e revisados.
- [ ] Exportações verticais e horizontais são geradas conforme perfis configurados.
- [ ] Cada plataforma recebe seus metadados e checklist próprios.
- [ ] Uma execução interrompida pode ser retomada.
- [ ] Falhas, custos, tentativas e decisões são registrados.
- [ ] O sistema não publica automaticamente nem executa ações comerciais.
- [ ] Testes automatizados e demo passam no ambiente documentado.

## 5. Dependências e riscos

| Dependência/risco | Impacto | Mitigação |
|---|---|---|
| APIs e custos de LLM/TTS | Atrasos e custo variável | Adapters, limites e modo demo |
| Disponibilidade/licença de mídia | Bloqueio do episódio | Manifesto de direitos e alternativas |
| Renderização FFmpeg | Falhas de saída | Testes de integração e perfis fixos |
| Mudança de requisitos das plataformas | Export inválido | Perfis versionados e revisão periódica |
| Escopo agêntico excessivo | Atraso do MVP | Um orquestrador, capacidades modulares |
| Métricas sem acesso oficial | Analytics incompleto | CSV/manual antes de APIs |
| Publicação externa | Risco de conta/conteúdo | Fora do MVP; gate humano obrigatório |

## 6. O que não entra no MVP

- múltiplos agentes autônomos em paralelo;
- publicação automática;
- dashboard de analytics em tempo real;
- otimização automática de campanhas;
- sistema de afiliados completo;
- recomendação automática de produtos;
- previsão de viralização;
- automodificação do sistema.

## 7. Relação com o roadmap original

Esta revisão complementa `ROADMAP-MVP.md`; não o apaga. Em caso de divergência:
1. os critérios de segurança e aprovação desta revisão prevalecem para a camada agêntica;
2. o roadmap original continua sendo referência para tarefas de pipeline que não foram substituídas;
3. decisões de mudança devem ser registradas em `AGENTIC-DECISIONS.md`;
4. a implementação real e os testes prevalecem sobre qualquer status documental.

## 8. Próxima ação técnica

Começar pela Semana 1: auditar o código atual e escrever uma matriz `recurso -> módulo -> teste -> lacuna -> próxima ação`. Não criar ainda um framework multiagente nem alterar o fluxo de publicação.

# Sessão 00 — BASELINE

Data: 25/12/2026. Marco: M0. Revisão 2. Versão pública: relatórios privados foram consultados, e o conteúdo deles não foi reproduzido aqui.

**Status: PASS proposto, com ressalvas.** O escopo da sessão foi cumprido: SHA fixado, auditorias e Oi reconciliados, requisitos mapeados e plano mínimo pronto. A revisão 1, com status PARTIAL, foi integrada pelo Founder na PR #354. Esta revisão 2 só vale como PASS aprovado quando o Founder a integrar. As ressalvas estão na seção 9.

| Item | Valor |
|---|---|
| SHA inicial do Biblr | `087f4dfa680b2377d53474a0fe654692a300b37b` |
| SHA final | Revisão 1: `f9e8772`. Revisão 2: o do merge, se o Founder integrar |
| SHA do AVP lido | `d6f476a` (`portfolio/active-delivery.yml`) |
| SHA do Oi lido | `ce16c98f3d3586bea90ddbfb312056511f21848e`, branch `feat/modeljutsu-lab`; não integrada |
| Entrega ativa | ICS-AFFILIATE-001, ACTIVE |
| Classificação | Preparação documental pedida pelo Founder. Não ativa o MVP3 nem ocupa o WIP |
| Independência | `independent: false`: o Claude também implementou partes do MVP2 |

## 1. Conclusão

1. **A nota de entrada pode ser dada agora, sem GPU e sem código.** Além do clipe citado no encerramento do MVP2, a [PR #316](https://github.com/Mayerikson/Biblr/pull/316) registra outros nove clipes com movimento real. Não há nota do Founder para nenhum.
2. **O Oi funcionou, mas não muda a rota principal.** O MiniMax H3 gerou dois clipes de 1 segundo numa GPU gratuita, com avaliação "Bom" do operador. A licença proíbe usar ou exibir as saídas nos EUA, na União Europeia, no Reino Unido e na Coreia do Sul, o que conflita com um canal aberto ao mundo.
3. **O motor monta clipes de vídeo, mas a `main` não os produz sozinha.** O render aceita `native_clip`. A ligação entre imagem, GPU, aprovação e render está na [PR #338](https://github.com/Mayerikson/Biblr/pull/338), aberta e com conflito.
4. **Quase tudo do MVP3 já tem uma base reutilizável.** As lacunas principais são movimento aceito, fidelidade do roteiro, dados reais de mercado e leitura de métricas da plataforma.
5. **A nota de entrada vem antes da sessão 01.** O guia não previa sessão para ela. O Founder aprovou essa ordem em 25/12/2026.

## 2. O que foi feito e o que não foi

Leitura de código, documentos, PRs e issues nos SHAs acima, inclusive do Oi; leitura dirigida de cinco relatórios privados anteriores, limitada ao que afeta o MVP3; análise estática de imports; simulação local do merge da PR #338, sem gravar nada no GitHub.

Entre a base da matriz preliminar (`92f7889`) e o SHA atual só mudaram oito documentos de `docs/mvp3`. O código é o mesmo do encerramento do MVP2.

**NOT_RUN:** testes, GPU, modelos, coleta de mercado, publicação. A especificação não autoriza testes nesta fase. O CI da PR #353 passou nos oito checks. Isso prova código, não qualidade artística.

## 3. Matriz de evidências

Níveis: **D** documentado, **I** implementado, **G** ligado ao pipeline, **R** executado com dados reais, **A** aceito pelo Founder. "Manual" quer dizer que existe comando, mas o pipeline não o chama. Caminhos a partir de `video-biblico-pipeline/`.

| # | Etapa da especificação | Interface a reutilizar | D | I | G | R | A | Lacuna comprovada | Sessão |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Configuração | `config/editorial_profiles`, `vbp/editorial_profiles.py`, `vbp/config.py` | sim | sim | sim | sim | não | Mercado, público, canal e meta comercial sem escolha do Founder | 02 |
| 2 | Pesquisa | `vbp/source_ingestion.py`, `vbp/source_pilot*.py`, `sources` na CLI | sim | sim | manual | parcial | não | Só uma resposta real da Wikimedia; nenhuma janela comparável por país | 02 |
| 3 | Oportunidade | `market_opportunities.review`, `editorial_opportunity.assess_topic` | sim | sim | manual | não | não | Faltam os dados da etapa 2 | 03 |
| 4 | Decisão | `sources market-opportunities`, `topics report` | sim | sim | manual | não | não | A oportunidade não vira episódio; `add` é manual | 03 |
| 5 | Embalagem | `vbp/packaging.py`, `vbp/thumbnail.py` | sim | sim | sim | sim | não | Título e capa saem depois do roteiro; a especificação pede antes | 04 |
| 6 | Roteiro | `vbp/script.py`, `prompts/ficcao_ideia.md` | sim | sim | sim | sim | não | `validate_script` não confere os fatos do tema; o prompt sempre pede três obstáculos e um sacrifício | 05 |
| 7 | Direção | `vbp/storyboard.py`, `vbp/visual_bible.py`, `vbp/character_sheet.py` | sim | sim | parcial | sim | não | `character_sheet` não é chamado por nenhum comando | 06 |
| 8 | Rotas | `vbp/multimodal/`, `vbp/llm.py` | sim | sim | parcial | parcial | não | Texto tem alternativa automática; o roteador multimodal não é chamado pelo pipeline | 01 |
| 9a | Imagens | Estúdio: FLUX.2 klein local, `vbp/asset_registry.py` | sim | sim | sim | sim | não | Identidade entre cenas depende de texto, não de imagem de referência | 07 |
| 9b | Movimento | `vbp/native_clip.py` na `main`; `gpu_queue.py` e `image_first.py` na #338 | sim | sim | parcial | parcial | não | Nenhum clipe aceito; rota integrada de imagem para vídeo nunca rodou em GPU | 01 e 08 |
| 9c | Voz | `vbp/local_tts.py`, `vbp/voices.py` | sim | sim | sim | sim | parcial | Kokoro nota 3; Charon nota 4, com direitos comerciais pendentes | 09 |
| 9d | Música e efeitos | `vbp/sound_bed.py` | sim | sim | sim | sim | não | Só som ambiente gerado; não há música qualificada | 09 |
| 10 | Pós-produção | `vbp/media.py`, `vbp/captions.py`, `vbp/shot_timeline.py` | sim | sim | sim | sim | não | Sem episódio vertical real nem episódio com clipes de IA | 10 |
| 11 | Qualidade | `vbp/episode_report.py`, `vbp/frame_inspector.py`, trava da #347 | sim | sim | sim | sim | não | Nota artística sempre humana; o inspetor não avalia movimento | 11 |
| 12 | Distribuição | `vbp/publish.py`, `vbp/localization.py` | sim | sim | sim | não | não | Envio fixo em pt-BR e só YouTube; nenhum envio real | 12 |
| 13 | Aprendizado | `editorial_opportunity.plan_performance_experiment` e `review_performance_result` | sim | sim | não | não | não | A revisão recusa qualquer fonte que não seja `synthetic-test`; não há leitor de métricas | 13 |

Contagem estática: 148 módulos em `vbp/`, 65 alcançados pelo pipeline e 33 sem caminho a partir de pipeline, CLI, autopilot ou Estúdio. A auditoria de 23/12 já havia encontrado 33. Um deles, `demo`, é carregado dinamicamente pela CLI; restam até 32 sem uso.

## 4. Movimento: o que já existe

| Clipe | Modelo e modo | Tempo | Resultado registrado |
|---|---|---:|---|
| K01 A a D | LTX 2B, texto para vídeo | 12,9 a 22,3 s | Entrega do objeto incompleta; em B o personagem aparece duplicado |
| K02-A | LTX 2B, imagem para vídeo | 25,4 s | Degradação grave depois do primeiro quadro |
| K02-B | LTX 2B, imagem para vídeo | 22,6 s | Identidade mantida; ação incompleta |
| K03-A | LTX 2B, primeiro e último quadro | 21,1 s | Coerente; movimento concentrado no fim |
| K04-A | Wan 2.2 5B Q6_K, texto para vídeo | 513 s | Melhor avaliação provisória (7,4/10); objeto sai do quadro |
| K04-B | Wan 2.2 5B Q6_K, imagem para vídeo | 475 s | Identidade mantida; o objeto se duplica e some: reprovado em persistência |
| PR337-T2V-003 | LTX 2B, texto para vídeo | 21 s; 353 s no total | PASS técnico; arte NOT_ASSESSED |

Os tempos de LTX são com o modelo já carregado. Os de Wan são do fluxo completo, com e sem cache. **Não são comparáveis entre si.** As notas sobre 10 vieram de quadros amostrados, não do Founder. Todos têm cerca de 4 ou 5 segundos.

**Contraevidência reconciliada.** O encerramento do MVP2 diz que imagem para vídeo nunca rodou em GPU. Isso vale para o código da PR #338. Fora dele, K02, K03 e K04-B rodaram à mão no Colab.

**O que isso indica.** Identidade e cenário se mantêm em clipes curtos. A falha repetida é a passagem de um objeto entre duas pessoas. O piloto deve evitar esse gesto em plano contínuo e resolvê-lo com corte, sem trocar vídeo por imagem parada.

**Clipes do Oi, à parte.** Os benchmarks 002 e 003 têm 1 segundo cada. O operador marcou "Bom" em seis critérios no 002 e empate no 003. Isso não é nota de 1 a 5, e 1 segundo não mostra se o movimento se sustenta. Eles não cumprem G0 sozinhos.

**Não verificado:** se os arquivos continuam disponíveis. Os registros apontam para o Google Drive, o notebook e conversas do Founder.

## 5. PR #338

- 31 arquivos e 4.113 linhas adicionadas; estado atual: conflito.
- A simulação de merge acusou quatro arquivos: `CHANGELOG.md`, `HANDOFF.md`, `CURRENT.md` e `vbp/pipeline.py`. Só o último é código.
- Traz fila de GPU, aprovação por clipe e montagem. É a peça que falta, e evita criar outro motor.
- Recomendação: manter aberta, sem integrar. Atualizar somente depois da nota de entrada e da ativação.

## 6. Fontes, direitos e referências externas

| Tema | Situação | Consequência |
|---|---|---|
| Oi | Localizado e lido. Detalhes abaixo | Fonte de conhecimento e reserva de benchmark |
| MiniMax H3 | [Licença oficial](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE): saídas proibidas fora do território aplicável (§V.4), que exclui EUA, União Europeia, Reino Unido e Coreia do Sul (§I.5). Uso comercial exige mostrar "MiniMax H3" na interface (§IV.2) | Não usar em publicação sem autorização por escrito ou revisão qualificada. O país dos servidores do Colab não foi verificado |
| Sandeco / Antares | Avaliação existente: usar padrões, não instalar. Só o PDF foi examinado, sem código nem licença | Referência conceitual |
| Sinfonia Oculta | Resumos enviados pelo Founder; as alegações de mercado não foram verificadas | Hipótese, nunca regra |
| LTX 2B 0.9.8 | Leitura documental na #338: uso permitido abaixo de US$ 10 milhões de receita anual, com restrições e aviso de conteúdo gerado | Falta o aceite do Founder |
| Wan 2.2 | Projeto declara Apache-2.0; os pesos quantizados usados não foram conferidos | Conferir antes de uso comercial |
| FLUX.2 pela Cloudflare | [Issue #160](https://github.com/Mayerikson/Biblr/issues/160) aberta | Não usar comercialmente; o Estúdio usa pesos locais |
| Charon | Avaliação interna; direitos pendentes | Não publicar com ela ainda |

Isto é leitura técnica, não parecer jurídico.

### Oi: o que serve ao MVP3

[Laboratório ModelJutsu](https://github.com/Mayerikson/oi/tree/ce16c98f3d3586bea90ddbfb312056511f21848e/modeljutsu-lab): troca o personagem de um vídeo já gravado, mantendo a atuação, o cenário e o som. **Não cria a atuação a partir de texto ou imagem.** O Biblr precisaria de um vídeo de origem autorizado.

| Benchmark | Resultado registrado pelo operador |
|---|---|
| 001, 3 s | Interrompido; causa não comprovada |
| 002, 1 s | Concluído em 749 s; pico amostrado de 14.655 MiB de GPU; "Bom" em seis critérios |
| 003, 1 s, com prompt estruturado | Concluído em 733 s; empate com o 002 |
| 004, 3 s | Aceito, sem resultado registrado. Conferir antes de reenviar |

Nesse ritmo, 60 segundos pediriam cerca de 12 horas de GPU. É conta linear sobre clipes de 1 segundo, não medição. A cota gratuita não garante isso.

| Componente do Oi | Decisão | Motivo |
|---|---|---|
| Medições, falhas e configuração do H3 | Reutilizar como conhecimento | Evita repetir testes |
| Contrato de prompt do H3 | Guardar | Só vale se o H3 for escolhido |
| `runner.py` e `orchestrator.py` | Não migrar | O executor do Wan na #338 já conversa com o ComfyUI |
| `media_qc.py`, `scenes.py`, `characters.py` | Não migrar | O Biblr já tem relatório, cenas e registro de ativos |
| `preserve_audio` | Avaliar na sessão 10, se necessário | Só interessa com vídeo de origem sonoro |

Os pesos usados não têm hash nem licença conferidos no próprio laboratório, que também registra pesos do InsightFace restritos a uso não comercial. O repositório não tem arquivo de licença. Vídeos com pessoas exigem autorização delas.

## 7. Plano mínimo de entrega

Ordem aprovada pelo Founder em 25/12/2026: G0 antes da sessão 01.

Objetivo: **um** episódio original de 60 a 120 s, com movimento real, aceito pelo Founder, antes de ampliar qualquer coisa. A numeração das sessões não muda.

| Passo | Entrega | Condição para seguir |
|---|---|---|
| **G0 — nota de entrada** | Founder assiste aos clipes de 4 a 5 s da seção 4 e dá nota de 1 a 5. Começar por K04-A, K02-B e PR337-T2V-003 | Um clipe com nota 4 ou mais |
| **Ativação** | Parecer Market-First, liberação do WIP pelo ICS e registro no AVP | Decisão explícita do Founder |
| **Sessão 01** | Atualizar a #338; qualificar só vídeo e roteiro; provar imagem → GPU → aprovação → render em uma cena | Cena montada pelo motor, com custo e direitos registrados |
| **Sessões 02 e 03** | Um mercado; coleta pequena com o piloto existente; uma pauta justificada | Sinais reais, datados e com limites declarados |
| **Sessões 04 a 06** | Título e capa antes do roteiro; roteiro que preserva os fatos; cenas com ação e duração | Founder aprova brief, roteiro e cenas |
| **Sessões 07 a 11** | Imagens, clipes, som, montagem e avaliação | Nota mínima 4 em cada dimensão artística, sem defeito crítico |
| **Sessões 12 e 13** | Uma publicação autorizada e uma leitura de métricas reais | Recibo do canal e uma hipótese medida |
| **Sessão 14** | Segundo ciclo e comparação | Aceite final do Founder |

**Se nenhum clipe chegar a 4:** parar. Um novo teste só depois que o ICS liberar o WIP, com autorização própria e os limites já aprovados em `docs/MVP2-BENCHMARK-FIRST-2026-12-23.md` (na raiz do repositório): até três tentativas, 30 minutos cada, sem repetição automática e R$ 0.

**Código novo que as evidências justificam:**

1. Conferência dos fatos obrigatórios do roteiro, com a história da garrafa como teste (sessão 05).
2. Embalagem antes do roteiro, reaproveitando `packaging` (sessão 04).
3. Leitor de métricas da plataforma e aceitação de fonte real (sessão 13).
4. Idioma configurável no envio, somente se o mercado escolhido não for o Brasil (sessão 12).

**Rotas de vídeo para a sessão 01:** Wan 2.2 e LTX 2B, já previstos na #338. H3 fica em reserva por licença, custo de GPU e dependência de vídeo de origem.

**Fora do plano:** novo motor, banco, painel ou agente; adaptador do ModelJutsu; Blender e HyperFrames; sincronismo labial; vários idiomas; limpeza de branches; ligação dos módulos órfãos sem necessidade demonstrada.

**Dependência entre passos:** começar por Brasil e pt-BR evita trabalho em voz, prompts e envio. É recomendação técnica, não prova de demanda.

## 8. Qualidade, custo e esforço

| Dimensão | Situação |
|---|---|
| Maturidade técnica | Curtas com imagem e câmera: PASS técnico em três episódios. Vídeo por IA integrado: NOT_RUN |
| Maturidade artística | Nenhum vídeo com nota do Founder |
| Maturidade operacional | Estúdio roda na nuvem; vídeo depende de Colab manual e cota não garantida |
| Maturidade comercial | R$ 0 de receita comprovada; nenhuma publicação localizada |
| Gasto incremental desta sessão | R$ 0 |
| Custo por segundo aceito | Indefinido: nenhum segundo aceito |
| Esforço humano | Não medido |

## 9. Riscos e bloqueios

| Risco ou bloqueio | Efeito | Tratamento |
|---|---|---|
| ICS ocupa o WIP | Sessão 01 não pode começar | Aguardar decisão do Founder no AVP |
| Nenhuma nota 4 em movimento | O MVP3 repetiria o resultado do MVP2 | G0 antes de qualquer código |
| Clipes perdidos | G0 exigiria GPU | Conferir o Drive primeiro |
| Cota gratuita do Colab | Já faltou GPU em 23/12 | Não prometer prazo; medir na sessão 01 |
| Licença do H3 | Publicação mundial violaria o território permitido | Não usar H3 no piloto publicável |
| Benchmark 004 sem resultado | Reenvio às cegas duplicaria trabalho | Conferir a sessão do Colab; se ela se perdeu, registrar como desconhecido |
| Restauração de cópia externa não demonstrada | Perda de modelos, clipes ou histórico | Guardar os clipes de G0 fora do Colab |
| Parecer Market-First do MVP3 não localizado no AVP | O AVP o exige antes de implementar | Fazer junto da ativação, sem nova auditoria |
| Quadro do AVP desatualizado | Lista ICS #224 e #225 como abertas; já foram integradas | Só registrado; o AVP não foi alterado |

## 10. Mudanças e aprovação

Mudanças: este relatório e o quadro `MVP3-EXECUTION-BOARD.md`. Nenhum código, estado do AVP, PR antiga ou issue foi alterado. O `HANDOFF.md` ficou de fora porque o pedido limita o registro a estes dois arquivos.

| Decisão do Founder | Situação em 25/12/2026 |
|---|---|
| G0 antes da sessão 01 | Aprovada |
| Localização do Oi | Informada; reconciliado |
| Relatórios privados | Fornecidos; reconciliados em suplemento privado |

Aprovação final: **PENDENTE**, até o Founder integrar a revisão 2.

**Próxima ação única:** o Founder revisa e, se concordar, integra a revisão 2. A nota G0 vem depois. A sessão 01 não foi iniciada e continua bloqueada enquanto o ICS ocupar o WIP.

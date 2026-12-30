# Biblr — encerramento do MVP 1 e direção do MVP 2

**Decisão do owner, 18/12/2026 (BRT):** encerrar a prova de conceito ilustrada do MVP 1, preservar código, testes, configurações de exemplo e aprendizado; priorizar o MVP 2 cinematográfico. A conclusão das 27 cenas do DSS001 deixa de ser o caminho crítico. O ICS não foi concluído: sua entrega de software fica proposta para pausa em favor do Biblr, sob reconciliação do controle central do portfólio (WIP = 1). Não é uma autorização de custos, publicação, merge das PRs existentes ou remoção de gates.

## 1. Checkpoint e evidências

- Main consultada no GitHub: `19b4ef4d7307ce6c906b99f9a522d2453ee33949`.
- [PR #164](https://github.com/Mayerikson/Biblr/pull/164), draft, HEAD `a2d93bca0b2ca0c33afbbce8bde6821fa472919b`, branch `feat/multimodal-signed-reviewer-verifier`, empilhada sobre [PR #147](https://github.com/Mayerikson/Biblr/pull/147), também draft. Não mesclar indiscriminadamente; conservar as duas branches.
- CI pull request #2226 no HEAD exato de #164: SUCCESS, [run 50395133867](https://github.com/Mayerikson/Biblr/actions/runs/50395133867). CI não equivale a homologação audiovisual ou de direitos.
- O relato abaixo separa evidência GitHub de logs operacionais e avaliação do proprietário, disponibilizados na sessão. Não foi realizada nova auditoria operacional nem inspecionado o MP4 local.

| Item | Resultado e limite |
|---|---|
| Pesquisa, evidências, revisão e rastreabilidade | Infraestrutura presente; homologação factual integral não declarada. |
| Roteiro/storyboard DSS001 | 27 cenas restauradas e aprovadas editorialmente pelo owner; aprovação local registrada com selo SHA-256 iniciado por 99a3395f2ed5e81a. |
| Charon / Gemini | Logs do operador: cenas 1–4 com PASS em NARRACAO; avaliação auditiva aprovada pelo owner. Experimento em branch, não afirmar liberação comercial geral. |
| FLUX / Cloudflare | Log inicial 3/4 imagens internas validadas. Owner relata ter assistido ao vídeo; não há inspeção independente dos arquivos finais nesta sessão. |
| FFmpeg, sincronização, legendas e composição | Amostra relatada assistida pelo proprietário; imagem/voz agradaram. A qualidade cinematográfica final não atingiu o objetivo. |
| Transições, continuidade, movimento e atuação | Imagens estáticas, cortes perceptíveis, sem personagem atuando; limitação identificada na amostra. |
| Documentário integral (27 cenas) | NOT_RUN/conclusão não comprovada; encerrado no nível de prova de conceito por decisão de produto, não de homologação integral. |
| Publicação externa | Não homologada. Direitos comerciais FLUX permanecem pendentes ([issue #160](https://github.com/Mayerikson/Biblr/issues/160), aberta). |
| Gastos e mídia nesta PR | NOT_RUN: nenhuma chamada externa de geração, nova renderização, ativação de serviço ou publicação. |

### Aprendizados

Uma pipeline ilustrada com boa imagem e narração não é uma produção cinematográfica com atuação. Imagens isoladas de qualidade não garantem identidade, ritmo, movimento ou continuidade; zoom/pan e transições não substituem animação real. Integrações gratuitas podem impor limites técnicos, cotas e dependência de credenciais; gratuidade não equivale a direitos comerciais. Reutilizar governança e evidências reduz retrabalho; a estimativa de ~70% de reaproveitamento é hipótese do owner, não medição de código ou esforço.

### Preservação e portfólio

Congelamento de escopo: manter main, checkpoints e PRs existentes; não apagar branches, regenerar mídias nem reabrir auditorias do DSS001. Não há tag ou release nova nesta PR. Preservar arquivos locais aprovados e seus manifestos em backup privado; não versionar .env, segredos, dados privados ou assets sem direitos. Demonstrar no portfólio o fluxo de engenharia com materiais próprios/autorizados e explicitar o que não foi homologado. O README e o runbook descrevem operação de demonstração existente; não apresentar o MVP 1 como filme completo ou integração comercial pronta.

## 2. Motores editoriais — verificação direta em main/GitHub

| Motor | Estado observado | Uso |
|---|---|---|
| Research Intelligence [#93](https://github.com/Mayerikson/Biblr/pull/93) | MERGED | Perfil ativo, pesquisa, fontes/evidências/claims, revisão humana. |
| Trend Intelligence [#94](https://github.com/Mayerikson/Biblr/pull/94) | MERGED; [#56](https://github.com/Mayerikson/Biblr/pull/56) permanece draft e não é a rota de integração | RSS atual e histórico CSV importado; ranking preliminar. |
| Alerts Intelligence [#95](https://github.com/Mayerikson/Biblr/pull/95) | MERGED | Feeds RSS/Atom fornecidos pelo operador; sinais não equivalem a fatos verificados. |
| Global Topic Intelligence [#97](https://github.com/Mayerikson/Biblr/pull/97) | MERGED | Cruza Trends, Alerts e Research Store para triagem determinística sem LLM/rede. |
| Localization [#98](https://github.com/Mayerikson/Biblr/pull/98) | MERGED | Contratos e planejamento de localização; não tradução real automática. |
| Editorial e Visual Bible | CLI presente em main | Avaliações e checagem de continuidade declarada; não inspeção real de pixels ou aprovação automática. |
| Audience/Strategy Intelligence | Planejamento; não homologado | Aprender com métricas observadas e decidir experimentos posteriores. |

Referências no código: `vbp/trend_intelligence.py`, `vbp/global_topic_intelligence.py`, `vbp/cli.py`. Reutilizar o perfil `biblr-biblical` ativo; History/Science são draft. O guia editorial está em [prompts/editorial.md](../../prompts/editorial.md). O motor não comprova demanda comercial, nem dispõe automaticamente de 15 anos de histórico: a série histórica depende de CSV exportado pelo operador, com cobertura/lacunas explícitas.

Comandos existentes conferidos no parser CLI; **não executados nesta PR**, destinados à futura reconciliação local em workspace isolado:

```cmd
python scripts\vbp.py research profiles
python scripts\vbp.py trends status
python scripts\vbp.py trends report --target-month 2027-01 --limit 10
python scripts\vbp.py alerts list
python scripts\vbp.py topics report --profile biblr-biblical --target-month 2027-01 --limit 10
```

Não coletar redes, importar dados sem procedência ou criar episódios automaticamente a partir do ranking. Os pesos e critérios existentes permanecem intactos. Para selecionar o piloto, comparar adequação editorial, fontes verificáveis, narrativa, complexidade de personagens/planos, custo incremental zero e demanda observada quando disponível. Lacunas são UNKNOWN, não zero; a escolha é humana e não pode substituir a verificação factual.

### 2.1 Audience Intelligence — decisão aceita pelo owner em 18/12/2026

**Direção do produto:** Biblr é um estúdio automatizado de produção audiovisual orientado por inteligência de mercado e aprendizado; o conteúdo bíblico é uma linha editorial inicial, não uma restrição do produto. O ICS permanece responsável por inteligência comercial/afiliados e pode futuramente consumir a capacidade audiovisual do Biblr através de um contrato de produção existente/evoluído, sem duplicar o motor; integração real não implementada e fora desta entrega documental.

A seleção de pauta comercial precede investimento de tempo na produção. O objetivo não é maximizar cliques a qualquer custo: combinar interesse real, qualidade narrativa, retenção, satisfação e distribuição. Nenhuma ferramenta garante viralização. Separar piloto técnico privado (Rute/Noemi ou personagens fictícios autorizados) da primeira produção destinada ao público; nenhum tema foi escolhido comercialmente.

**Protocolo de oportunidade (M2-01):**

1. Definir público, idioma, plataforma, duração/formato, data-alvo, data-limite de produção, margem para correções e orçamento incremental R$ 0.
2. Recuperar sinais com Research, Trends, Alerts e Topics existentes; comparar dados históricos, atuais e sazonalidade por região/idioma. Fontes candidatas: Google Trends (incluindo pesquisa YouTube), API YouTube, YouTube Analytics autorizado, vidIQ apenas quando gratuito e comentários públicos de concorrentes. Não presumir integrações, acesso, volume, cotas ou cobrança favoráveis; usar exportações/manifests autorizados antes de novos adaptadores. Sem scraping não autorizado.
3. Comparar temas sazonais, tendências e evergreen. Registrar exemplos independentes comparáveis por formato, idade e público; identificar desempenho relativo ao canal, em vez de apenas views totais. Views/inscritos é proxy aproximado, não causal; velocidade exige observações temporais comparáveis. Não usar números inventados ou confundir pico já passado com demanda futura.
4. Gerar shortlist com título/ângulo e proposta de thumbnail, evidências (fonte, data, janela, região, formato, amostra, limitações), concorrência, prazo, estimativa de esforço, riscos, direitos, possibilidade de diferenciação e próxima data de reavaliação. Aprovação humana seleciona o tema, não o algoritmo.
5. Se prazo de produção + revisão exceder janela de interesse, adiar ou substituir pela alternativa evergreen; não sacrificar qualidade nem ativar serviços pagos para cumprir uma data.

Pesos iniciais aprovados como **hipótese de planejamento, não calibrados e não aplicados ao código atual**:

| Dimensão | Peso |
|---|---:|
| Demanda | 25% |
| Crescimento do interesse | 15% |
| Sazonalidade na data de publicação | 15% |
| Oportunidade frente à concorrência | 15% |
| Potencial narrativo de retenção/compartilhamento | 15% |
| Viabilidade de produção | 10% |
| Longevidade | 5% |

Registrar cada dimensão 0–100 com evidência e natureza medida/estimada/UNKNOWN. Não imputar zero nem renormalizar ausência silenciosamente: quando faltarem dados obrigatórios, resultado PROVISÓRIO/INSUFFICIENT_EVIDENCE e solicitar evidência; não promover automaticamente. Direitos, segurança, fidelidade factual, R$ 0, prazo realista e revisão humana são gates eliminatórios, não pesos compensáveis. Calibrar somente depois de resultados observados, versionando pesos e preservando baseline.

### 2.2 Calendário experimental — não é compromisso de entrega

Considerando 18/12/2026 (BRT), candidatos **não validados por demanda**:

| Evento | Data | Janela/ângulo candidato |
|---|---|---|
| Natal | 25/12/2026 | Nascimento de Jesus, 20–24/12; prazo muito curto se motion não estiver pronto. |
| Ano-Novo | 01/01/2027 | História dos calendários e tradições. |
| Dia de Reis | 06/01/2027 | Reis Magos. |
| São Sebastião | 20/01/2027 | Por que se tornou padroeiro do Rio? 10–19/01; candidato a pesquisar. |
| Carnaval | 08–09/02/2027 | Origem do Carnaval e do samba; fim de janeiro/início de fevereiro. |
| Aniversário do Rio | 01/03/2027 | Fundação e história da cidade. |
| Páscoa | 28/03/2027 | História do cristianismo. |
| Evergreen | Sem data fixa | Como as pirâmides do Egito foram construídas? |

Referências de calendário: [Lei Orgânica do Rio, art. 26–27](https://educacao.prefeitura.rio/wp-content/uploads/sites/42/2022/06/Lei_Organica_MRJ_comaltdo205.pdf), [Riotur 2027](https://riotur.rio/editorial/confira-os-feriados-2027/). Planejar retroativamente com margem; exemplo de meta hipotética 10/01: 18–23/12 pesquisa; 24–27/12 prova de motion; 28–30/12 pré-produção; 31/12–04/01 produção; 05–07/01 revisão externa/correções; 08–09/01 pacote editorial; 10/01 publicação somente se gates liberados. Não é prazo aprovado de conclusão nem evidência de viabilidade.

### 2.3 Validação externa e aprendizagem

- Antes de produzir, testar interesse no tema, título e thumbnail com público-alvo externo; depois avaliar o vídeo integral. Proposta de 10–20 pessoas independentes, recrutadas voluntariamente com consentimento e respeito às regras das comunidades. Família/owner e agentes de IA podem contribuir, mas não contam como validação independente de mercado. Não comprar engajamento ou avaliações; não inventar respostas; evitar perguntas indutivas, registrar amostra e viés.
- Instrumento de avaliação: clicaria espontaneamente? Em qual trecho perdeu interesse? O que pareceu artificial? A fala, movimento e continuidade foram naturais? Assistiria a versão maior? Compartilharia? Qual o pior defeito? Qual trecho abandonaria? Registrar respostas anonimizadas, versão/hash do material, padrões, crítica divergente, decisão/correção e ressalvas; privacidade e direitos precedem distribuição de uma prévia.
- Owner editorial, especialistas quando necessários e público externo têm funções diferentes. A revisão técnica/factual/direitos continua obrigatória; feedback não concede direitos, não fabrica revisão independente nem substitui gate humano de publicação.
- Após publicação expressamente autorizada, medir em janelas comparáveis (por exemplo 24h, 48h, 7d, 28d, se disponíveis): impressões, CTR por fonte de tráfego, views, tempo de exibição, retenção por trecho, conclusão, curtidas, comentários, compartilhamentos, inscritos e retorno de espectadores, distinguindo formatos. Registrar denominadores, data, fonte, versão e tamanho da amostra; ausência de acesso = NOT_RUN/UNKNOWN, não zero. Com pouca exposição declarar INSUFFICIENT_EVIDENCE, não flop comprovado.
- Diagnosticar hipóteses (poucas impressões: distribuição/demanda; CTR baixo: embalagem; saída inicial: promessa/abertura; perda no meio: ritmo/qualidade), testar uma alteração por vez quando possível, registrar comparativo e decisão humana. Não alterar automaticamente pesos, títulos, publicação ou permissões. Referências: [recomendações YouTube](https://support.google.com/youtube/answer/16533387), [retenção](https://support.google.com/youtube/answer/9314415), [impressões e CTR](https://support.google.com/youtube/answer/7628154).
- MVP inicial: relatório manual/versionado ou import autorizado no estado existente antes de automatizar analytics. Nenhuma nova plataforma, canal, conta ou assinatura obrigatória; sem publicação/autorização implícita nesta decisão.

## 3. Tema do piloto de movimento

Candidato técnico recomendado (não ranking de demanda): **Rute e Noemi — uma promessa de lealdade**, Rute 1:16–17. Retoma uma linha de pesquisa já documentada em [PILOTO-RENDER-RUTE.md](../historico/PILOTO-RENDER-RUTE.md), sem reaproveitar materiais sem autorização ou confundir o antigo ensaio de render com motion. Duas personagens, ambiente controlado e sequência de 4–6 planos; oportunidade de demonstrar continuidade, atuação e diálogo fundamentado. Alternativas: José e seus irmãos (reconciliação) e o Bom Samaritano (compaixão), com complexidades diferentes. Nenhum tema declarado vencedor de tendências sem execução e evidência dos motores.

**Fidelidade:** não inventar falas de personagens bíblicos ou apresentar uma reconstrução visual como registro histórico. Basear fala/paráfrase na passagem, identificar interpretação, respeitar tradução/licença e revisão teológica humana. Se o piloto estritamente técnico exigir falas originais para testar lip-sync, usar personagens fictícios neutros, claramente identificados como teste independente, sem inventá-las para os personagens bíblicos.

## 4. Pesquisa recuperada e arquitetura-alvo

A [PR #66](https://github.com/Mayerikson/Biblr/pull/66) foi merged; [registro audiovisual de dezembro](POST-MVP-AI-MEDIA-OPPORTUNITIES-2026-12.md) e [avaliação Antares de Sandeco Macedo](../modelos/ANTARES-INTEGRATION-ASSESSMENT.md) já existem. Recuperar seus padrões em vez de duplicar o runtime. O Framework Antares (galeria: https://sandeco.com.br/antares/styles) é referência metodológica; Mira/D3.js é candidato a estudar para mapas e motion, com acesso/licença ainda a verificar. Não distribuir o livro privado nem copiar seu código, design ou assets. Templates históricos VEO3, Fusion, Infantil, Podcast Bebê, Bíblico e Histórias de amor/FFmpeg são referências conceituais; não importar workflows, credenciais ou criar dependência obrigatória de n8n.

| Candidato | Experimento posterior |
|---|---|
| Blender | Animação 2D/3D, rigging, câmera e exportação; API Python. |
| HyperFrames | Composição programática HTML/JS; comparar com FFmpeg/registry existente. |
| FFmpeg | Renderer/exportação padrão preservado; montagem, mux e validação ffprobe. |
| Rhubarb Lip Sync | Movimento de boca 2D; testar PT-BR, sincronismo e naturalidade. |
| Mira/D3.js | Mapas/gráficos animados; validar disponibilidade, licença e integração. |
| ComfyUI, Wan, LTX | Geração opcional de movimento; verificar modelos leves, memória/RAM/VRAM e licenças; não presumir viabilidade em GPU de 6 GB. |
| Veo, Kling, PhAI-M1, Hedra, Voicebox, Remotion, Shotstack, Creatomate, Upload-Post | Pesquisa comparativa; não aprovar provedor, custo ou serviço; Remotion alternativa, não duplicar HyperFrames. |

Fluxo alvo: sinais → pauta → fontes/claims → roteiro e revisão → Bíblia Visual/personagens → planos e diálogo → voz → animação/composição → FFmpeg e controle de qualidade → MP4 → crítica externa → publicação autorizada → métricas → aprendizado → próxima pauta.

Núcleo Python, SQLite, research, evidências, aprovação selada, Budget, Observer, registry, contratos, voz e render preservados. Adicionar somente as lacunas de direção por plano, atuação facial/corporal, sincronismo labial, continuidade de personagens/ambiente, sound design e QA de movimento. A arquitetura-alvo não está implementada. PEA preservada: contratos substituíveis, experimento isolado, evidência, orçamento, rollback; nenhum serviço paralelo de governança.

## 5. Roadmap e aceite do MVP 2

| Fase | Entrega / gate |
|---|---|
| M2-01 | Reconciliação focalizada do motor editorial, código/CLI e relatórios locais; não reauditar DSS001. Registrar shortlist com demanda, janela, evidências, concorrência, viabilidade, embalagem e ranking provisório conforme 2.1; nenhuma nova frente simultânea. |
| M2-02 | Comparar Antares/Mira, Blender, HyperFrames, Rhubarb e FFmpeg em papel: licença, custo, hardware, integração, rollback; selecionar um caminho mínimo. |
| M2-03 | Prova isolada 10–20s, dois personagens, pelo menos três planos, movimento independente da câmera, diálogo autorizado e continuidade; R$ 0 em APIs. |
| M2-04 | Produzir pelo próprio Biblr uma história comercial de 60–120s selecionada com evidência de interesse, com fontes, bíblia visual, voz, atuação, 4–6 ou mais planos quando justificado, som, sincronismo, legibilidade e MP4 reproduzível. |
| M2-05 | Aprovação humana com inspeção integral: identidade preservada, cortes intencionais, sincronia labial e de legendas, ausência de deformações relevantes, fidelidade editorial, procedência/direitos, custo medido/registrado. Reprovar defeitos em vez de mascará-los. Coletar críticas de público independente e documentar correções (2.3). |
| M2-06 | Após aceite técnico/editorial/de direitos: preparar pacote de publicação e solicitar autorização específica do owner; publicação real e coleta de métricas são critérios de validação de mercado, não autorização implícita. Registrar exposição e limitações; concluir pelo menos um ciclo de aprendizado com recomendação para a próxima pauta. Ampliação de duração/canais e analytics avançado só depois. |

Modo padrão DRY_RUN; nenhum gasto, troca de provedor, bypass de licença, autorização automática, geração externa ou publicação nesta PR. Não repetir auditorias do MVP 1. QA automatizado da entrega documental não equivale a teste do MVP 2. **Próxima ação única:** reconciliar o WIP central na [PR AVP #39](https://github.com/Mayerikson/ai-venture-powerhouse/pull/39), ainda draft, antes da execução M2-01. O aceite do MVP 2 exige demonstrar oportunidade editorial, produção, crítica externa, publicação autorizada e aprendizado com audiência; não exige um número arbitrário de views nem promete viralização.


## 6. Catálogo de produção audiovisual recuperado

O inventário consolidado está em [BIBLR-MOTION-PRODUCTION-CATALOG.md](../visual/BIBLR-MOTION-PRODUCTION-CATALOG.md). Ele separa código integrado, especificações pendentes, ferramentas avaliadas e templates/workflows externos recuperados. A listagem não autoriza instalação, importação de workflows, troca de provedor ou uso comercial. O material Sandeco/Antares é referência metodológica; não foi tratado como código-fonte auditado.

A base a reaproveitar inclui Research, Trends, Alerts, Global Topic Intelligence, perfis editoriais, Storyboard/Visual Bible, Voice Lab, FFmpeg, Engine Registry, State, Observer, Budget, Compliance e procedência. O Audio Post-Production Engine está especificado, mas não implementado. HyperFrames foi avaliado, mas não instalado. Blender, Rhubarb e Mira/D3.js são candidatos, não decisões.

## 7. Estimativa de prazo e cenários

**Base de planejamento:** 7 horas semanais protegidas, owner + IA, orçamento incremental R$ 0 e reaproveitamento do núcleo existente. As probabilidades são julgamentos técnicos preliminares, não estatísticas calibradas.

| Entrega | Favorável | Base | Adverso |
|---|---:|---:|---:|
| Prova de movimento 10–20 s | 2–3 semanas | 3–6 semanas | 6–10 semanas |
| Curta 60–120 s | 6–8 semanas acumuladas | 10–16 semanas acumuladas | 16–24 semanas |
| Curta com crítica externa, correções e ciclo de métricas após publicação autorizada | 8–10 semanas | 12–20 semanas | 20–28+ semanas |
| Plataforma ampliada (long-form, derivados, múltiplas editorias, áudio avançado, distribuição e analytics) | 4–6 meses | 6–9 meses | 9–12+ meses ou redução de escopo |

| Marco | Probabilidade preliminar |
|---|---:|
| Prova técnica de 10–20 s | 75–85% |
| Curta de 60–120 s com qualidade aprovada | 55–70% |
| Ciclo com crítica externa, publicação autorizada e métricas úteis | 40–55% |
| Visão ampliada sem custo incremental, a 7 h/semana | 25–40% |

O cenário favorável depende de ferramenta local que atenda ao teste sem exigir APIs pagas. O cenário adverso decorre principalmente de consistência de personagens, atuação, lip sync PT-BR, limites de GPU/tempo, direitos e disponibilidade de dados. A GPU local de 6 GB deve ser tratada como restrição de benchmark, não como garantia de execução de modelos de vídeo. Reduzir escopo ou testar alternativa isolada é preferível a introduzir custo ou trocar provedor silenciosamente.

## 8. Shortlist temática inicial — hipóteses

Nenhum tema foi selecionado por demanda comprovada. Estes títulos são candidatos de investigação, não um ranking de tendências:

1. **Rute e Noemi: a promessa que mudou o destino de duas mulheres** — piloto técnico de dois personagens e continuidade; revisão teológica obrigatória e nenhuma fala inventada.
2. **Como as pirâmides do Egito foram construídas? O que a arqueologia realmente sabe** — evergreen, forte componente visual e necessidade de distinguir evidência arqueológica de hipótese.
3. **A origem do Carnaval: como uma festa atravessou séculos até chegar ao Brasil** — candidato sazonal/cultural para 2027, sujeito a pesquisa e prazo realista.

Alternativa sazonal local: **São Sebastião: por que se tornou padroeiro do Rio?**. M2-01 deverá comparar esses candidatos com evidências, janela, concorrência, adequação editorial, fontes, viabilidade e alternativa evergreen. A seleção permanece humana.

## 9. Início de execução — M2-01

- **M2-01A — inventário estático:** concluído nesta atualização por leitura do código, CLI e documentos do branch. Não houve execução local nem alteração de runtime.
- **M2-01B — relatórios locais:** pendente. Executar `research profiles`, `trends status`, `trends report`, `alerts list` e `topics report` no workspace do owner. Os comandos de relatório/listagem não exigem coleta de rede nem LLM; preservar códigos de saída e cobertura.
- **M2-01C — shortlist baseada em evidência:** pendente dos relatórios locais. Não converter candidatos hipotéticos em ranking factual.

A PR de governança do portfólio [AVP #39](https://github.com/Mayerikson/ai-venture-powerhouse/pull/39) permanece aberta em Draft e é o registro central da transição de WIP=1. Esta PR Biblr não declara a governança central mesclada. Até a reconciliação, o trabalho realizado limita-se à preparação documental e à inspeção estática, sem abrir uma segunda frente de implementação.

## 10. Próxima sequência após M2-01

M2-02 compara HyperFrames, Blender, Rhubarb e FFmpeg sem instalar nada; M2-03 prova 10–20 segundos com dois personagens e três ou mais planos; M2-04 produz curta original de 60–120 segundos; M2-05 exige inspeção integral, crítica externa e correções; M2-06 prepara pacote, solicita autorização específica para publicar e registra métricas disponíveis. O catálogo contém os limites e os critérios de promoção de cada ferramenta.

## 11. Complemento incremental de auditoria editorial e cinematográfica — 21/12/2026

**Entrega única:** BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1,
R$0 incremental. A sequência M2-01 a M2-06 não muda. Referências de
conhecimento, não novos gates ou adoções automáticas:
[Biblr #197](https://github.com/Mayerikson/Biblr/pull/197),
[Biblr #198](https://github.com/Mayerikson/Biblr/pull/198),
[AVP #41](https://github.com/Mayerikson/ai-venture-powerhouse/pull/41) e
[AVP #42](https://github.com/Mayerikson/ai-venture-powerhouse/pull/42)
estão merged; os documentos foram consultados nos heads
`a7591d8f`, `5a39fd43`, `b36202ac` e `4e87712b`.
[Biblr #196](https://github.com/Mayerikson/Biblr/pull/196) permanece
OPEN/DRAFT, base `feat/m2-ledger-integrity-anchor`, head auditado
`74c2de087b0c75feb8c3276068ed1c40fac7196d`, CI #2428/#2429 SUCCESS
(1.253 testes e 87 subtestes), não integrado à main. Auditoria estática
do código desse head, não homologação externa. Biblr #197/#198 CI
#2417/#2426 SUCCESS; runs pull_request AVP #41/#42 não retornados pelo
conector nesta consulta. Sem reauditar DSS001.

| Referência | Estado e evidência de reuso | Disposição e critério de aceite |
|---|---|---|
| D04/D05, D20, D11 — decisão e inteligência competitiva | `vbp/editorial_opportunity.py` possui dimensões demanda, momentum, atenção, fit, lacuna, concorrência, viabilidade, confiança/cobertura; `validate_experiment`; `country_opportunities.py`, `opportunity_evidence.py`, `market_opportunities.py` oferecem dois modos e evidência parcial com score nulo. | JÁ EXISTE base; COMPLEMENTO M2-01: somente após fonte/termos e amostra comparáveis, evidência relativa de concorrentes (views/mediana), numerador, denominador positivo, N, janela, formato, idade, mercado, plataforma, ads desconhecidos e viés. Limiar 5x não é regra. Não misturar YouTube API/Analytics isolados com score nem criar crawler/score novo. Sem dados, INCONCLUSIVO. |
| D21/B14/B16 — estrutura narrativa | `research_store.py`, `research_script.py`, `editorial_evaluation.py`, `storyboard.py` e `continuity_audit.py` já sustentam fontes, claims, roteiro, planos e continuidade. Não foi encontrado analisador homologado de vídeo concorrente. | COMPLEMENTO M2-01 qualitativo com material autorizado, separar observação/hipótese e registrar gancho, objetivo, conflito, ritmo, resolução e lacuna no briefing existente; no M2-03/04 avaliar roteiro/resultado original com esses critérios. Não copiar roteiro, mídia, voz ou personagem. A/B público/temporadas só após gate de publicação. |
| D03/D07/D08/D09, A09 — modelos por tarefa e qualidade | ADR-019, `scripts/benchmark_models.py`, `vbp/budget.py`, `research_benchmark.py`, testes e gates já existem. Não há evidência de promoção de modelo novo ou benchmark audiovisual desses candidatos. | REUSAR avaliação versionada por tarefa, custo por resultado aceito, qualidade, latência, erros/retries, privacidade/direitos e rollback. Benchmark isolado em fase necessária, R$0 confirmado; sem troca automática, novo RAG, oito agentes ou treino próprio. |
| B02–B06/B10/B13/M03/M07/M09/M10 — direção, continuidade e motion | `visual_bible.py`, `continuity_audit.py`, `storyboard.py`, `renderers/registry.py`, `renderers/ffmpeg.py`; catálogo e Quality Standard. Reuso de hero/referências de identidade e cenário; presença de contrato não comprova acting. | COMPLEMENTO M2-02: avaliar Blender/HyperFrames/Antares/Mira/Rhubarb contra FFmpeg; blocagem/câmera, início/fim e continuidade. M2-03 prova 10–20 s, dois personagens, >=3 planos, atuação e câmera separadas, gesto/diálogo e render reproduzível. Não instalar uma stack adicional agora. |
| B07/B11/M15/M16/M17 — áudio e sync | `voices.py`, renderer FFmpeg, testes de voz/identidade e contratos storyboard; pipeline ilustrado preservado. Lipsync perceptível, mix e continuidade de ação ainda não homologados no MVP2. | COMPLEMENTO M2-02/03: comparar Rhubarb, alinhamento existente e, se lacuna medida, WhisperX/Librosa (hardware, licença modelo/dependências, tempo, qualidade). Openverse só candidato para ativos com direitos verificados. Gate M2-05 mantém revisão humana, boca/legenda/narração e áudio inteligível. |
| D27–29/M01–M02/M04–M06/M08/M11–M14/M18/B08–B09/B12 | MoneyPrinterTurbo, Fetra, Unreal MCP, ferramentas motion/efeitos foram referências documentais, não executadas. | ADIAR: benchmark pontual somente se baseline falhar e custo/segurança/licença comprovados. MoneyPrinterTurbo duplica montagem/roteiro/legenda; Fetra serviço não homologado; Unreal/MCP, React/Rust/3D web adicionam stack. Manim, FX, depth/upscale não são requisitos da prova de atuação. Não substituir pipeline. |
| D16–D19/D22–D26/D30–31/B15/B17 | Nichos comerciais, marketing, redublagem, gameplay, anime, SCP e infraestrutura são hipóteses, não dados nem demandas aprovadas. | POST-MVP / NÃO ADOTAR: formas autorais podem ser avaliadas no futuro sem nicho eleito; rejeitar cópia/redublagem sem direitos, clonagem, scraping não autorizado, assinatura, GPU/LLM próprio, duplicação de agente/engine/CRM, reabertura DSS001. Preservar gates. |

As referências restantes D01–D02/D06/D10/D12–D15/D32 e A01–A14 são
disciplina de evidências, testes, segurança, governança, simplicidade e
portabilidade (reuso do protocolo e ADRs; inferência causal/intervenções
somente após amostra e justificativa). C01–C11 permanecem no domínio
apropriado do portfólio, sem promover ICS ou PIA. Foco editorial não é
intenção de compra. AVP mantém maestro e WIP; ICS `content_engine.py`
é construtor de briefing comercial de claims verificadas, não copiar
para Biblr; PIA mandato fiscal read-only, congelado, sem simular revisão
independente. Nenhuma alteração no YAML/board, nas ventures ou nos gates.
Sem escolha de tema, público comercial, custo, direito ou previsão de
resultado. Novos benchmarks, licenças de dependências e hardware NOT_RUN.

### 11.1. Próximo gate M2-01B — validação real delimitada BR/US

A fonte pública Trending Now documenta exportação RSS e é apropriada
para descoberta de tendências recentes:
[ajuda oficial](https://support.google.com/trends/answer/3076011).
Índices de interesse históricos são relativos à janela/geografia, não
contagem absoluta de pesquisas
([FAQ](https://support.google.com/trends/answer/4365533)).
A [API oficial alpha](https://developers.google.com/search/apis/trends)
requer elegibilidade/acesso confirmado; BigQuery Sandbox permanece
candidato condicionado a conta, esquema e cobertura. Nenhuma ativação.

- Piloto de transporte: uma rodada, dois GETs públicos no endpoint RSS
  já implementado, BR e US apenas, nenhum retry, credencial, scheduler,
  publicação, custo ou novo serviço. Falha parcial de mercado não implica
  ausência de interesse. O segundo país independente pode ser tentado,
  sem repetir o país que falhou. Usar runtime autorizado com egress
  permitido e State privado/persistente; o ambiente atual não dispõe
  desse acesso; nenhuma solicitação live foi iniciada.
- Reusar `sources collect --source trends.rss --geo BR --geo US --confirm-network`
  e relatório `sources market-opportunities --as-of YYYY-MM-DD --country BR --country US`.
  O dia deve corresponder à captura UTC. Não repetir piloto bibliográfico
  nem transformar o comando offline em coletor.
- Aceite técnico: ambos os países com resposta válida e observações
  persistidas separadamente, data/locale/hash e cobertura consistentes,
  relatório read-only sem rede, nenhuma fonte extra, resultado parcial
  declarado quando necessário. Metadados persistidos não equivalem a
  revalidação do payload bruto ou homologação. Dados, termos inéditos e
  State ficam privados; somente agregados sanitizados podem ser relatados.
- Aceite editorial posterior: comparar janelas fechadas e séries
  equivalentes por tópico/mercado, recorrência e sazonalidade contra
  tendências pontuais. Uma lista ou múltiplas presenças no RSS não provam
  demanda absoluta; ausência, feed incompleto, sem correspondência
  canônica ou cobertura desconhecida permanecem UNKNOWN. Reusar
  `trend_intelligence.py`, `trend_observations.py` e
  `opportunity_evidence.py` para série histórica comparável; não somar
  escalas de fontes, usar tradução automática como identidade, ou validar
  shortlist por pico. Frequência e novas rodadas somente após revisão
  autorizada do piloto; rankings dependem de demanda e audiência/fit
  válidos e gate editorial existente.
- Testes de transporte com opener simulado, sem sockets: exatamente
  dois GETs BR/US com timeout/redirect bloqueado, persistência e leitura,
  falha parcial e nenhuma repetição. 8 testes de market opportunities e
  13 de country opportunities PASS; full local pytest indisponível,
  hosted CI pendente para novo head. Validação live NOT_RUN,
  independent: false; M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN.

**Única próxima ação:** executar o piloto BR/US delimitado no runtime
autorizado quando disponível e conferir sua evidência privada.
Não iniciar M2-02 enquanto M2-01 não estiver aceito.

## 2026-12-22 — A0 encerramento operacional / A1 liberação técnica

Decisão explícita do owner em 22/12/2026: separar homologação técnica neutra da editorial, encerrar A0 operacionalmente e iniciar A1 sem tema comercial. A regra anterior M2-01 antes de M2-02 permanece para seleção editorial/comercial, mas não bloqueia A1–A5 técnicos neutros. M2-01B PARTIAL/BLOCKED e M2-01C NOT_RUN permanecem requisitos de homologação final; publicação real exige autorização separada. WIP=1, R$0, MVP1 congelado. A0 encerrada no escopo focal, não auditoria exaustiva ou independente; Adventures/Randy não recuperados, licenças externas condicionadas à adoção. Nenhuma nova auditoria geral sem mudança material.

PR #224 MERGED e13f6d56, CI #2621 PASS. Próxima entrega A1: reutilizar Visual Bible, Asset Registry, storyboard e rigging; dois personagens originais, IDs estáveis, fichas versionadas, referências com hash/direitos, três planos, revisão humana e testes negativos de duplicidade, referência ausente, hash alterado, direitos inválidos e legado. Sem novo banco, gerador ou dependência. Implementação A1 ainda NOT_RUN; aguardar integração desta decisão.

## A1 — sequência original recuperada e explicitada (22/12/2026)

Fonte: conversa original recuperada pelo owner, roadmap Sandeco/Antares aprovado. Bonecos são protótipos de engenharia, não identidade do produto. A1.1 Character Bible: identidade independente de técnica, dois personagens originais, IDs estáveis, atributos e figurino versionados. A1.2 Character Sheet: referências consistentes de rosto/corpo, vistas e expressões, hashes e direitos, três planos com revisão humana. A1.3 Engenharia automatizada de assets: avaliar e implementar preparação de imagens geradas por IA para técnicas aplicáveis (máscaras, transparência, segmentação, profundidade, reconstrução de áreas ocultas, pivôs e articulações); reutilizar registry e rigging, não exigir rigging para vídeo generativo. Validar integridade, compatibilidade, qualidade visual e custo zero; automação ainda NOT_RUN. Não prometer segmentação universal; registrar limites e fallback manual. A2 compara 2D/2.5D/3D/image-to-video e IA generativa elegível; A3 seletor por cena e Acting Director independente da técnica; A4 voz, expressões e sincronização labial quando aplicável; A5 piloto 60–120s; A6 homologação. Sem nova auditoria geral. Próxima ação após merge: implementar A1.1, não apenas documentar. Tema e estilo comerciais indefinidos.


## Complemento estratégico A2/A3 — Geração audiovisual orientada por imagens (23/12/2026)

Decisão aprovada pelo owner: priorizar a geração de imagens cinematográficas de referência seguida de animação I2V quando a consistência visual e a intenção narrativa justificarem essa técnica.

### Estratégia operacional

- Reutilizar Visual Bible, Character Bible, Character Sheet, Asset Registry, storyboard e Acting Director.
- Utilizar LTX para geração rápida T2V e I2V, conforme qualificação.
- Qualificar Wan 2.2 I2V para cenas cinematográficas que demandem maior controle visual.
- Avaliar geração de imagens de referência com identidade, figurino, composição, iluminação e ambiente consistentes.
- Estudar os workflows de Codex e Antigravity como referências operacionais, sem dependência obrigatória dessas ferramentas.
- Preservar a seleção inteligente entre T2V, I2V, 2D, 2.5D, rigging, 3D e motion graphics.
- Reutilizar a infraestrutura Windows–Colab, os modelos persistidos no Google Drive e os contratos existentes.
- Avaliar processamento em lotes e reutilização de modelos carregados para reduzir tempo e consumo de recursos.

### Prioridades e dependências

| Item | Prioridade | Dependência |
|---|---|---|
| Consolidação do executor LTX T2V | P0 | Integração audiovisual atual |
| Integração LTX I2V | P0 | Referências visuais e executor |
| Integração Wan 2.2 I2V | P0 | Qualificação de modelo, licença e GPU |
| Geração consistente de referências | P0 | Visual Bible e Character Sheet |
| Seleção automática por cena | P0 | Seletor multimodal existente |
| Processamento em lotes | P1 | Executor estável |
| Benchmark Codex e Antigravity | P1 | Evidências reproduzíveis |

### Evidências disponíveis

- LTX T2V: geração observada de 25,26 segundos, pico de memória GPU de 8,53 GiB.
- LTX I2V: benchmark anterior de 22,6 segundos.
- Wan 2.2 I2V: benchmark anterior de aproximadamente 7,91 minutos em Tesla T4.
- Cache LTX e T5: nove arquivos, 23,647 GiB, integridade SHA-256 verificada.
- Bridge Windows–Colab: geração experimental real e retorno de MP4 validados tecnicamente.
- Regressão direcionada: 49 testes aprovados.

Os tempos correspondem a experimentos específicos e não constituem garantia de desempenho. O relato externo de geração em cinco minutos permanece não verificado.

### Critérios de aceitação

1. Preservação da identidade visual entre cenas.
2. Movimento coerente com a intenção narrativa.
3. Continuidade de personagens, objetos e ambientes.
4. Integridade técnica e decodificação integral dos vídeos.
5. Direitos comerciais verificados para os modelos e ativos utilizados.
6. Medição de tempo, memória e custo por vídeo efetivamente aprovado, incluindo falhas.
7. Piloto integrado de 60–120 segundos com narração real e avaliação humana.

### Restrições

WIP=1. Custo incremental autorizado: R$0. MVP1 preservado. Tema comercial indefinido. Nenhuma publicação automática autorizada.

Esta decisão complementa A2/A3 e não cria um pipeline paralelo. A homologação artística e comercial permanece pendente. Não iniciar nova auditoria geral nem repetir benchmarks sem necessidade operacional.
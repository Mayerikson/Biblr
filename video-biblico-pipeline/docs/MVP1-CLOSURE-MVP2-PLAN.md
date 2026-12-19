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

Referências no código: `vbp/trend_intelligence.py`, `vbp/global_topic_intelligence.py`, `vbp/cli.py`. Reutilizar o perfil `biblr-biblical` ativo; History/Science são draft. O guia editorial está em [prompts/editorial.md](../prompts/editorial.md). O motor não comprova demanda comercial, nem dispõe automaticamente de 15 anos de histórico: a série histórica depende de CSV exportado pelo operador, com cobertura/lacunas explícitas.

Comandos existentes conferidos no parser CLI; **não executados nesta PR**, destinados à futura reconciliação local em workspace isolado:

```cmd
python scripts\vbp.py research profiles
python scripts\vbp.py trends status
python scripts\vbp.py trends report --target-month 2027-01 --limit 10
python scripts\vbp.py alerts list
python scripts\vbp.py topics report --profile biblr-biblical --target-month 2027-01 --limit 10
```

Não coletar redes, importar dados sem procedência ou criar episódios automaticamente a partir do ranking. Os pesos e critérios existentes permanecem intactos. Para selecionar o piloto, comparar adequação editorial, fontes verificáveis, narrativa, complexidade de personagens/planos, custo incremental zero e demanda observada quando disponível. Lacunas são UNKNOWN, não zero; a escolha é humana e não pode substituir a verificação factual.

## 3. Tema do piloto de movimento

Candidato técnico recomendado (não ranking de demanda): **Rute e Noemi — uma promessa de lealdade**, Rute 1:16–17. Retoma uma linha de pesquisa já documentada em [PILOTO-RENDER-RUTE.md](PILOTO-RENDER-RUTE.md), sem reaproveitar materiais sem autorização ou confundir o antigo ensaio de render com motion. Duas personagens, ambiente controlado e sequência de 4–6 planos; oportunidade de demonstrar continuidade, atuação e diálogo fundamentado. Alternativas: José e seus irmãos (reconciliação) e o Bom Samaritano (compaixão), com complexidades diferentes. Nenhum tema declarado vencedor de tendências sem execução e evidência dos motores.

**Fidelidade:** não inventar falas de personagens bíblicos ou apresentar uma reconstrução visual como registro histórico. Basear fala/paráfrase na passagem, identificar interpretação, respeitar tradução/licença e revisão teológica humana. Se o piloto estritamente técnico exigir falas originais para testar lip-sync, usar personagens fictícios neutros, claramente identificados como teste independente, sem inventá-las para os personagens bíblicos.

## 4. Pesquisa recuperada e arquitetura-alvo

A [PR #66](https://github.com/Mayerikson/Biblr/pull/66) foi merged; [registro audiovisual de dezembro](POST-MVP-AI-MEDIA-OPPORTUNITIES-2026-12.md) e [avaliação Antares de Sandeco Macedo](ANTARES-INTEGRATION-ASSESSMENT.md) já existem. Recuperar seus padrões em vez de duplicar o runtime. O Framework Antares (galeria: https://sandeco.com.br/antares/styles) é referência metodológica; Mira/D3.js é candidato a estudar para mapas e motion, com acesso/licença ainda a verificar. Não distribuir o livro privado nem copiar seu código, design ou assets. Templates históricos VEO3, Fusion, Infantil, Podcast Bebê, Bíblico e Histórias de amor/FFmpeg são referências conceituais; não importar workflows, credenciais ou criar dependência obrigatória de n8n.

| Candidato | Experimento posterior |
|---|---|
| Blender | Animação 2D/3D, rigging, câmera e exportação; API Python. |
| HyperFrames | Composição programática HTML/JS; comparar com FFmpeg/registry existente. |
| FFmpeg | Renderer/exportação padrão preservado; montagem, mux e validação ffprobe. |
| Rhubarb Lip Sync | Movimento de boca 2D; testar PT-BR, sincronismo e naturalidade. |
| Mira/D3.js | Mapas/gráficos animados; validar disponibilidade, licença e integração. |
| ComfyUI, Wan, LTX | Geração opcional de movimento; verificar modelos leves, memória/RAM/VRAM e licenças; não presumir viabilidade em GPU de 6 GB. |
| Veo, Kling, PhAI-M1, Hedra, Voicebox, Remotion, Shotstack, Creatomate, Upload-Post | Pesquisa comparativa; não aprovar provedor, custo ou serviço; Remotion alternativa, não duplicar HyperFrames. |

Fluxo alvo: sinais → pauta → fontes/claims → roteiro e revisão → Bíblia Visual/personagens → planos e diálogo → voz → animação/composição → FFmpeg e controle de qualidade → MP4 → distribuição opcional aprovada.

Núcleo Python, SQLite, research, evidências, aprovação selada, Budget, Observer, registry, contratos, voz e render preservados. Adicionar somente as lacunas de direção por plano, atuação facial/corporal, sincronismo labial, continuidade de personagens/ambiente, sound design e QA de movimento. A arquitetura-alvo não está implementada. PEA preservada: contratos substituíveis, experimento isolado, evidência, orçamento, rollback; nenhum serviço paralelo de governança.

## 5. Roadmap e aceite do MVP 2

| Fase | Entrega / gate |
|---|---|
| M2-01 | Reconciliação focalizada do motor editorial, código/CLI e relatórios locais; não reauditar DSS001. Registrar shortlist e fontes; nenhuma nova frente simultânea. |
| M2-02 | Comparar Antares/Mira, Blender, HyperFrames, Rhubarb e FFmpeg em papel: licença, custo, hardware, integração, rollback; selecionar um caminho mínimo. |
| M2-03 | Prova isolada 10–20s, dois personagens, pelo menos três planos, movimento independente da câmera, diálogo autorizado e continuidade; R$ 0 em APIs. |
| M2-04 | Produzir pelo próprio Biblr uma história de 60–120s com fontes, bíblia visual, voz, atuação, 4–6 ou mais planos quando justificado, som, sincronismo, legibilidade e MP4 reproduzível. |
| M2-05 | Aprovação humana com inspeção integral: identidade preservada, cortes intencionais, sincronia labial e de legendas, ausência de deformações relevantes, fidelidade editorial, procedência/direitos, custo medido/registrado. Reprovar defeitos em vez de mascará-los. |
| M2-06 | Só após aceite: ampliar duração, canais, produção comercial ou distribuição inteligente. Publicação requer autorização e direitos separados. |

Modo padrão DRY_RUN; nenhum gasto, troca de provedor, bypass de licença, autorização automática, geração externa ou publicação nesta PR. Não repetir auditorias do MVP 1. QA automatizado da entrega documental não equivale a teste do MVP 2. **Próxima ação única:** reconciliar a prioridade no controle central e então executar M2-01 nos motores já integrados, com dados reais disponíveis e sem cobrança.

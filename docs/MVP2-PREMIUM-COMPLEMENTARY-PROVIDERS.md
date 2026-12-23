# MVP2 — Fornecedores premium complementares
Data: 2026-12-23. Status: CAPTURE-ONLY / NOT_RUN para fornecedores premium. Estratégia aprovada pelo proprietário; contratação e implementação não autorizadas. Prioridade P1 de avaliação após benchmark gratuito, sem alterar WIP atual.

## Decisão
Biblr mantém inteligência editorial, pesquisa, roteiro, storyboard, identidade, direção, seleção de técnica/modelo, montagem, revisão e aprendizagem. Provedores externos são substituíveis, nunca o núcleo. Qualidade é gate obrigatório; entre opções equivalentes, minimizar custo por segundo/vídeo aceito. Usar premium apenas quando o ganho artístico ou operacional justificar custo aprovado. Não impor percentuais fixos gratuitos/premium.

## Evidências e candidatos
- PR #316 e checkpoint K04-A: https://github.com/Mayerikson/Biblr/pull/316#issuecomment-7977762367. LTX 2B e Wan2.2 5B Q6_K executados no Colab T4 sem gasto incremental reportado; nenhum homologado artisticamente. Wan cold workflow 513.39s, pico VRAM amostrado 12.45 GiB; LTX warm K01-D 22.3s, comparação de latência não controlada. K04-B em andamento, resultado pendente.
- https://higgsfield.ai/ — captura fornecida pelo proprietário em 23/12 anuncia Seedance 2.6, Kling 4.5, Muse 2, Nano Banana 3, Happy Wan, Anime Studio, GPT-Ada e MCP. Nomes e promoção até 69% são alegações da interface, não confirmação independente de disponibilidade, integração, qualidade ou preço. Não confundir Happy Wan com pesos Wan locais. Nenhum acesso premium testado.
- Candidatos adicionais: Kling, Seedance, Veo e outros provedores diretos; comparar agregador vs API direta, sem assumir equivalência de versões.
- Reutilizar seleção por cena e contratos existentes (PRs #213–215), Engine/Provider Registry, asset registry, budget e observabilidade; montagem FFmpeg, Remotion/HyperFrames conforme técnica. PR #314 blueprint e #317 FITQ são referências de avaliação, não homologação.

## Matriz de decisão
| Classe | Candidato | Uso hipotético | Gate |
|---|---|---|---|
| Gratuito/local | LTX, Wan | atuação generativa e prévias | qualidade por cena, recursos |
| Controlável | Blender, FFmpeg, HyperFrames, Remotion | 3D, gráficos, montagem | adequação à cena |
| Premium complementar | Higgsfield e APIs diretas | atuação complexa, continuidade, câmera, lip sync | ganho mensurável e autorização |
| Referência visual | Nano Banana e outros editores | identidade e keyframes quando necessários | direitos, consistência |
| Integração | MCP/API oficial | jobs assíncronos e entrega | autenticação, escopo, preço, segurança |

## Gates antes de qualquer contratação
Confirmar documentação oficial, modelo/versão, plano, preço normal e promocional, renovação, créditos por geração, limites de ilimitado/fair use, resolução/duração, filas e concorrência, expiração, reembolso, API/MCP incluído ou cobrado separadamente, exportação sem marca, direitos comerciais, retenção/treino de dados e privacidade. Verificar termos por modelo e conta. MCP não implica acesso gratuito nem automação autorizada; não automatizar interface em desacordo com termos. Segredos fora do repositório; ferramentas com escopo mínimo e aprovação de gasto/publicação.

## Protocolo
1. Concluir K04 e consolidar baseline gratuito.
2. Pesquisa documental de planos e endpoints; registrar URL, data, moeda, impostos, validade e evidência. Sem compra por urgência promocional.
3. Selecionar uma cena original 5–8s com ação verificável (explorador entrega cubo ao robô, mãos visíveis). Comparar mesma intenção, resolução/duração equivalentes quando possível, documentar diferenças, versões, seeds, tentativas, hashes, tempo e recursos.
4. Revisão humana de atuação, contato, identidade, estabilidade temporal, composição, fidelidade e direitos. Não aprovar por nota média se falhar ação essencial.
5. Somente com teto explícito aprovado, executar teste premium limitado; sem retry pago automático. Registrar custos de falhas, créditos, assinatura atribuível e impostos, separando tempo humano/compute.
6. Integrar apenas se ganho justificar custo e dependência, usando contratos existentes; idempotência, timeout, cancelamento, polling, validação de mídia, proveniência, fallback explícito e circuit breaker. Sem downgrade silencioso para slideshow.

## Economia e aceitação
Custo por vídeo aceito = total atribuível de produção incluindo falhas / quantidade aceita. Se zero aceitos, indefinido. Custo por segundo aceito análogo. Não confundir custo incremental zero com custo total zero. Assinatura deve ser rateada de forma explícita sem dupla contagem de créditos. Simular proporções premium variáveis; exemplo 20% é hipótese, não meta. Avaliar volume, margem, capacidade, dependência e custo de oportunidade. Sem preços confirmados, custo desconhecido.

## Escopo e próximos passos
R$0 de novo gasto autorizado. Nenhum código, credencial, compra, publicação, chamada premium ou mudança no MVP1 nesta PR. K04-B continua como WIP. Após benchmark, revisar Higgsfield e alternativas, comparar evidências e apresentar decisão de contratar ou descartar. Tema editorial permanece indefinido. Riscos: lock-in, alterações de planos, limites ocultos, direitos, qualidade inconsistente, latência, falhas de integração e custos de tentativas. Status futuro: CAPTURED -> DOCUMENTED -> ELIGIBLE -> BENCHMARKED -> APPROVED/REJECTED, com aprovação humana e evidência por etapa.

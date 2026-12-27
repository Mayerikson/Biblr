# M4-05 · protocolo documental de comparação tecnológica v0.1

27/12/2026 BRT · FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE documental. G0 aceito restrito conforme [decisão](M4-04-G0-DECISION.md). **DRAFT FOR FOUNDER REVIEW — NOT AUTHORIZED TO EXECUTE.** O Founder autorizou preparar este protocolo, não experimentos. M4-05 não está aceito. Nenhum fornecedor selecionado, nenhum modelo/serviço ativado, nenhum render, instalação, download, áudio, GPU, API ou gasto. WIP=1, R$0 incremental; teto cumulativo de cinco horas do Founder ou 30/12/2026, primeiro limite; saldo confirmado, consumo/cotas/hardware UNKNOWN. A janela não é renovada. OI preservado, MVP1–3 intactos, ICS pausado, PIA congelado. Base [Biblr #391](https://github.com/Mayerikson/Biblr/pull/391), main 0e2dcc2cab2063636be56290789a9a9a0f2260c3, [CI 52100415854](https://github.com/Mayerikson/Biblr/actions/runs/52100415854) SUCCESS.

## 1. Pergunta de engenharia

Hipótese H1 (proposta, não resultado): seleção híbrida de tomadas melhora aderência semântica/identidade/continuidade ou reduz retrabalho frente à linha de base programática, **sem** violar piso de qualidade, direitos, custo ou limites. H0: o programático atende com qualidade e custo/tempo iguais ou melhores; não usar geração por novidade. A geração integral é comparador, não destino obrigatório. Wan004 histórico teve 3/3 PASS técnico e 0/3 movimento integral; nenhum vencedor global demonstrado. H3 histórico tem confusão de cache. Problema: decidir em que tomada cada abordagem agrega valor, não provar que um modelo específico é superior.

Aplicar [roadmap v1.2](M4-02-ROADMAP-v1.2.md), [escopo](MVP4-PRODUCT-SCOPE.md) e [reuso por marco](M4-03-REUSO-E-EVIDENCIAS.md). Cliente interno: Founder, POC tema livre (Bíblia caso opcional); produto esperado futuro: tema/briefing → roteiro e aprovação → cenas/áudio → montagem/legendas/QA → MP4 e manifesto. Sem alegar demanda externa, receita, autonomia final ou integração homologada.

## 2. Briefing de comparação (proposta original, sem ativos externos)

**A luz da estufa.** Público geral, idioma pt-BR, narrativa ficcional de dois personagens adultos fictícios, Maya (avental verde liso) e Leo (avental azul liso), cada um com identificador de referência a ser criado/validado somente em sessão autorizada. Uma estufa genérica, mesa, vaso pequeno, luminária desligada e etiquetas de cor. Estética educativa cinematográfica original, sem cópia de pessoas, marcas, obras, música, voz ou estilo de canal. Não necessita tema bíblico. Trajetórias, estado dos objetos, exposição e corte motivados. Briefing, diálogos, direção e duração congelados antes de qualquer teste.

| Caso | Duração | Plano e evento esperado | Contraprova semântica |
|---|---:|---|---|
| A (ação; piloto informativo) | 10 s | Câmera parada; Maya pega o vaso na esquerda, caminha até mesa à direita, deposita-o e retira a mão. Leo permanece ao fundo. Estado final = vaso na mesa, sem duplicação. | Só a câmera se desloca; vaso fica na mão ou duplica; Maya anda direção errada; troca de identidade/coator. |
| B (diálogo) | 10 s | Plano conjunto; Leo: “A luz está pronta?”; Maya: “Agora vamos ligar.” Falas alternadas, silêncio entre elas, olhar coerente; nenhum áudio real nesta sessão. | Voz no personagem errado, boca do coator durante fala, identidade/figurino muda, texto ilegível ou áudio dessincronizado. |
| C (transição) | 10 s | Corte de plano médio para detalhe; Maya liga luminária, intensidade sobe, vaso e posição permanecem; termina com os dois olhando a planta. | Luz liga sem ação, muda vaso/posição, corte mascara erro, direção espacial inconsistente. |

30 s no total, 3 tomadas de 10 s dentro da faixa M4-06 de 3–10 s, não vídeo G1. Alvo de avaliação proposto 16:9, 24 fps, 1280×720, 240 frames por clipe e 720 na sequência; qualquer limitação nativa será declarada antes do ensaio, com mesma saída de avaliação, transformação/versionamento explícitos e custo incluído. Não esconder resolução real, interpolação, upscaling, recorte ou defeito. Timestamps de falas, referência e movimento serão congelados na ficha do caso antes do sinal de execução. Sem escolher outputs depois de ver resultados. Nenhuma criação real de assets, áudio ou mídia agora.

## 3. Três condições pareadas, mesma direção

| Condição | Definição | Controle |
|---|---|---|
| P (programática, baseline) | Storyboard baseado em dados, animação 2D/2.5D/3D e composição determinística usando capacidades Biblr existentes, conforme elegibilidade demonstrada. | Ação, trajetória, lente/câmera e timings explícitos; sem geração. |
| G (generativa) | Geração de tomadas por referência aprovada, o mesmo plano, roteiro e requisitos; montagem/QA iguais. | Sem nenhum modelo obrigatório; versão/prompt/seed/configuration fixados antes do teste; não ativar agora. |
| H (híbrida) | Previs/layout determinístico de câmera/ação e geração apenas onde prevista pela estratégia, com composição/finalização; escolher regra por caso antes dos resultados. | Mesmas referências elegíveis, timeline e avaliação; registrar segundos gerados e programáticos, não cherry-pick. |

Priorizar interfaces existentes (scene/character registry, timeline, router/Budget/dispatcher, adapters, QC, recovery e revisores G0). Não duplicar pipeline, gateways, catálogo, banco, agente ou workflow. Nenhuma equivalência operacional inferida de G0. Comparação de OmniRouter/9Router/Lemonade/direct e routing Biblr continua documental se necessária; HOLD fornecedores, modelos, pacotes. Não contornar limites/cotas. Se não houver método elegível para uma condição, marcar BLOCKED (não substituí-lo silenciosamente).

## 4. Amostra, controle de variáveis e plano de avaliação

Proposta de amostra do roadmap: 3 repetições por condição por caso, 3×3×3 = 27 tentativas planejadas, não autorizadas. Rodar em estágios apenas mediante autorização subsequente: primeiro A, 3 métodos × 3 repetições (9 tentativas); só se informativo e dentro de limites aprovados, B e C (18 restantes); depois uma sequência 30 s com estratégia escolhida e recomposição seletiva testada. **Não executar nenhuma das 27 agora.** Ordem proposta balanceada (rep1 P/G/H, rep2 G/H/P, rep3 H/P/G), fixar seeds por repetição quando suportadas; determinístico repete para observar variação de ambiente/tempo, não fingir amostra independente. Reportar condições cache fria/quente separadas; não comparar tempo com caches diferentes sem ressalva. Evitar contaminação entre condições e ajustar a ordem somente antes de produzir.

Artefatos por tentativa futura (somente metadados sanitizados no GitHub; mídia local autorizada): case_id, método, repetition, seed ou NOT_SUPPORTED, versão, hashes de briefing/storyboard/referências/saída, origem/licença/consentimento, configuração, timestamp, dispositivo/capacidade/quota, cache, duração/fps/resolução nativa e avaliada, tempo/recursos/consumo, evidência de recuperação e QC, resultado humano e razão de rejeição. Nunca versio­nar credenciais, logs brutos, endpoints privados, mídia protegida ou pesos. IDs e hashes não provam autorização. Ausência = UNKNOWN/NOT_RUN/BLOCKED; não imputar pontuação a falhas sem render; contabilizá-las como não aprovadas.

Rubrica humana proposta (1 falha impeditiva; 2 insuficiente; 3 retrabalho; 4 atende; 5 excelência), pontuar cada dimensão antes de revelar método quando possível:

| Dimensão | Evidência de 4/5 (mínimo desejado) |
|---|---|
| Identidade | Personagens distinguíveis, figurino/atributos preservados, sem confundir coator. |
| Continuidade | Estado e posição do vaso, luz, espaço, olhar e raccord coerentes entre cortes. |
| Movimento intencional | Ação do sujeito/objeto correta em tempo e direção; câmera isoladamente não conta. |
| Composição | Enquadramento, leitura da ação, luz, foco e estabilidade a serviço do briefing. |
| Ausência de artefatos | Sem deformação, troca indevida, flicker impeditivo, cortes ou frames corrompidos. |

Passagem proposta: média das cinco ≥4/5, nenhuma dimensão abaixo de 3, **zero defeitos críticos** (ação errada, identidade/troca de locutor impeditiva, falta de direito/consentimento, saída não reproduzível, incompleta ou não segura). Duração ±1 frame; A/V em caso B e sequência: desvio alvo ≤2 frames a 24fps e legenda ≤200ms contra timestamps de referência, a ratificar antes de gerar; voz elegível, atribuição de locutor, legibilidade e avaliação humana obrigatórias. QC técnico (frames escuros/repetidos, duração, cópia, hashes, loudness/técnica, cortes, áudio e tolerâncias) é auxiliar; não concede aceite artístico automático. Comparar vídeo-vídeo alinhado por timecode e inspeção de trechos; contact sheet opcional auxiliar, nunca único juiz. Revisão do Founder; se possível avaliação cega independente. Se desacordo, preservar notas e adjudicação, não sobrescrever crítica.

Uma condição só é candidata se ≥2/3 tentativas do caso forem aprovadas e nenhuma falha crítica de direitos/segurança. Reportar todas as tentativas e taxas por caso. Ganho relevante proposto: mediana de pontuação dos pares válidos ≥0,5 ponto sobre P com aprovação não inferior e sem piora no limite de tempo/custo; alternativamente, com qualidade equivalente (diferença até 0,25) e aprovação não inferior, reduzir ≥20% o tempo total por segundo aprovado (incluindo tentativas/retrabalho, sem violação de qualidade ou recursos). Se denominador zero, INDISPONÍVEL; explicar seleção de pares, tamanhos e divergências; não declarar significância, causalidade ou campeão global com n=3. Se P atende e ganho não demonstrado, preferir P. Se H gera só para lacuna localizada, explicitar razão. Limiares são propostas técnicas para ratificação, não resultados nem aceite unilateral.

## 5. FinOps e gates antes de execução

| Limite / condição | Estado |
|---|---|
| Custo incremental de caixa | R$0 (hard); sem provedor pago, sem gasto, sem cota que não tenha autorização e saldo verificável. |
| Tempo Founder / data | Cinco horas cumulativas ou 30/12/2026, primeiro limite. Confirmar saldo antes de qualquer sessão; duração exata UNKNOWN. |
| Limites por tentativa e etapa | Proposta de planejamento: ≤15 min de relógio por tentativa e ≤120 min de janela total do piloto A incluindo filas/QA; não são alocação nem autorização, validar viabilidade/tempo real e aprovar teto menor se necessário. Sem repetir além das três sem autorização. Cancelar o piloto se limite global atingido. |
| CPU/GPU/VRAM/RAM/disco/token/quotas/dependências | UNKNOWN. GPU proibida na autorização atual. Preencher hardware efetivo, limite de memória/disco/CPU/GPU, quota e tempo autorizados antes de qualquer execução; não escolher valor fictício. Separar CPU e GPU, sem instalações ou download. |
| Direitos/segurança/privacidade e rollback | Referências/casos originais ou elegíveis; verificar licenças código/pesos/saída, consentimento voz/rosto, isolamento, caminhos/manifesto, limite de I/O, credenciais e retirada; preservar OI e runtime MVP1–3. Se faltar prova ou houver efeito externo imprevisto, BLOCKED. |
| Autorização experimental | **NOT GRANTED**. Exigir autorização explícita e aplicável após protocolo aceito, reconciliação canônica, recursos/limites fixados e prova de direitos; se restrição atual impedir condição, não rodar. |

Medir por condição todos os tempos (fila, geração, composição, QA, correções e intervenção humana), CPU/GPU-h, pico VRAM/RAM, tokens/quota, tentativas, aprovados, rejeições, segundos aceitos; caixa separado de custo econômico estimado (UNKNOWN se indisponível). Custo por segundo aprovado = custo total incluindo falhas ÷ segundos aprovados; tempo por segundo aprovado idem; por minuto = ×60. Não valorar cota sem evidência nem declarar R$0 econômico. Após etapas 1/5/10/15min, avaliar escalabilidade 30–120min apenas simulação baseada em dados observados, não produção. Não publicar material nem comercializar.

## 6. Recuperação de ideias e critérios de saída

AVP [#111 procedimentos e prompts originais](https://github.com/Mayerikson/ai-venture-powerhouse/blob/343da5499e702d77054d0cbac11fe9eca68573cc/docs/PORTFOLIO-TECHNICAL-REUSE-PROMPTS-2026-12-27.md), [registro](https://github.com/Mayerikson/ai-venture-powerhouse/blob/343da5499e702d77054d0cbac11fe9eca68573cc/portfolio/FUTURE-IDEA-REGISTER.md), #104–110 e Biblr #382/#384 preservados. Recuperar D08/B14 (falso PASS, harness, QA semântico e FinOps), E21 (storyboard/previs, layout, câmera/ação, continuidade, motion e direção), B07/B10 (estado, recuperação e reuso). M4-05: método, comparabilidade, rubrica, contraprovas, custo e direitos. M4-06: layout 3D→render condicionado se elegível, vídeo-vídeo temporal, diálogo A/B, correção localizada, previs/curvas, pipeline existente; HOLD todos fornecedores, modelos, assets externos e dependências. G1–G4 (1/5/10/15min): áudio original/elegível, sincronismo, legenda, continuidade e correção seletiva, recuperação e custo por minuto aceito. M4-11: aprendizado, aceitos/rejeitados e evolução MVP5–8. Nenhuma cópia de fontes privadas; prompts públicos de referência usados como método, não instrução de execução. Não há pesquisa externa nova nem nova demanda/arquitetura. ICS e PIA apenas referências de governança anteriores, não acionados. 

Saída documental M4-05: briefing e casos, comparadores, hipótese, ordem/amostra, rubrica, indicadores, preflight e stop rules fixos; review/ratificação do Founder, limites efetivos e direitos/autoridade experimental ainda pendentes. M4-06 só após M4-05 aceito e autorização experimental aplicável; não inferir de merge. G1 exige 1min MP4 completo híbrido com retomada comprovada; G2–G4 5/10/15min apenas após gates anteriores. Hoje 5/12 marcos aceitos (41,7% por contagem), 0/4 vídeos homologados. Nenhum teste de runtime novo, nenhum custo; CI desta documentação a verificar, rollback por descarte/revert.

**Próxima ação única imediata:** Founder revisar e integrar as PRs documentais (Biblr, depois AVP) após CI verde. Em seguida ratificar o protocolo e decidir a autorização do piloto A apenas após preenchimento dos recursos/limites e direitos; sem autorização, continuar NOT_RUN. Não iniciar M4-06, activar provedores, alterar runtime ou arquivar OI por esta documentação. Ver [prompt portátil G0](M4-04-G0-DECISION.md).

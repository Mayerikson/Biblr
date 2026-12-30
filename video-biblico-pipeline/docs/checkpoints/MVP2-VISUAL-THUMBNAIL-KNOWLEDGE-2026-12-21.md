# Checkpoint MVP 2 — inteligência visual, thumbnails e identidade
**2026-12-21 | CAPTURE-ONLY / referência para próxima auditoria | Biblr baseline df24bac580ce5c81ecdc751917408eba28633e13.**

## 1. Gate operacional inalterado
BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1; R$0 incremental. #196, #197, #198, #199 integradas na main inspecionada; M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN. ICS pausado, PIA congelado. Preservar [CURRENT](CURRENT.md), plano MVP2, código e quadro AVP. Não iniciar sprint de thumbnails, motor gráfico paralelo, nova arquitetura, integração ou publicação. A próxima ação é a validação operacional do caminho de coleta privada/gratuita existente, não design. Não escolher nicho: o motor é tematicamente flexível. Este registro não é autorização de implementação.

## 2. Fonte/decisão estratégica
[Parecer completo F01–F18 no AVP — branch documental](https://github.com/Mayerikson/ai-venture-powerhouse/blob/docs/strategic-compatibility-visual-thumbnail-2026-12-21/docs/PORTFOLIO-STRATEGIC-COMPATIBILITY-VISUAL-THUMBNAIL-2026-12-21.md). Materiais: PDF 37 páginas OCR (cores, contrastes, arquétipos, identidade, moodboard, logotipo), 4 ZIPs (fontes, thumbnails, textos, caso visual Red Bull), 3 presets (ASL/GRD) e 8 TXT (sete links Drive inacessíveis, Thumbs Up não testado). Inspeção estrutural e visual, não execução dos arquivos. 280 fontes (237 TTF, 43 OTF): 122 com alertas pessoal/trial/demo, 59 sem campo licença, 55 indicadas OFL, 42 outros termos, 2 Apache; triagem heurística, não clearance. 19 PSD / 18 distintos por CRC+tamanho, referências de camadas e miniaturas. Nenhum binário/arquivo autoral incorporado. Números promocionais não validados.

## 3. Estado existente versus oportunidade
| Evidência verificada no snapshot | Existente | Questão de auditoria (não requisito novo) |
|---|---|---|
| [VISUAL-DESIGN-SYSTEM](../visual/VISUAL-DESIGN-SYSTEM.md) | Contratos de identidade, visual bible por episódio, gramática e saída; contraste, leitura, hierarquia, promessa fiel e anti-slop documentados. | Reconciliar regras com execução existente antes de propor qualquer ampliação. |
| [VISUAL-BIBLE-V1](../visual/VISUAL-BIBLE-V1.md) | Contrato de consistência visual do episódio distinto de identidade de canal. | Manter separado tema, marca e gramática visual; não fixar nicho. |
| [media.py L867–895, baseline imutável](https://github.com/Mayerikson/Biblr/blob/df24bac580ce5c81ecdc751917408eba28633e13/video-biblico-pipeline/vbp/media.py#L867-L895) | Seleciona primeira low_angle/close_up ou primeira cena; Pillow redimensiona para largura 1280, recorta 1280×720; texto thumbnail em maiúsculas, candidatos DejaVuSans/Arial por SO, tamanho nominal 120 px, posição fixa (60,520), dourado e contorno preto 6; emite uma PNG. Fallback ImportError copia fonte se existir, sem garantir aquelas dimensões. | Não são visíveis ajuste/quebra de texto, seleção adaptativa ao layout, variantes ou prévias em dispositivos nessa função. Investigar se já há solução em outras partes. Inspeção estática, não defeito reproduzido nem confirmação da saída real. |
| [EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001](../editorial/EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001.md) | Comparação editorial e hipóteses de teste, baseline, métricas, amostra e confundidores já documentados; não duplicar uploads. | Separar intenção documentada de execução real/resultado; só promover quando gates permitirem. |
| Registro de ativos/proveniência existente | Há referências a rastreabilidade em código e documentação. | Verificar direitos efetivos e controles para cada tipo de ativo; metadata não prova autorização. |

## 4. Reutilização e limites
| Unidade do parecer | Decisão Biblr | Aplicação conceitual / condição |
|---|---|---|
| F01, F03–05 | SIM | Composição/legibilidade, layouts próprios reutilizáveis, tipografia licenciada, contraste e paleta. Avaliar reuso de Pillow e contratos existentes, sem novo renderer. |
| F02 | SIM | Coerência visual por canal, parâmetros independentes do tema. Não criar marcas antes de validar canal. |
| F06–07 | PARCIALMENTE | Cores/arquetipagem como hipótese cultural, sem alegar causalidade ou impor um arquétipo universal. |
| F08–10 | SIM | Hierarquia de fundo/foco/texto, tratamentos próprios de contraste, efeitos discretos. Não importar PSD/ASL/GRD nem copiar visual proprietário. Só útil se saída ficar mais clara. |
| F11 | SIM | Conferir miniatura em tamanho reduzido/mobile e desktop, cortar ou sobrepor texto? Revisão visual no contexto de saída, sem dependência de Thumbs Up. |
| F12 | SIM | Testes nativos de metadados/capas são oportunidade já documentada: até três opções, participação no tempo de exibição quando elegível. Exige publicação autorizada e sinal adequado; não criar vídeos duplicados nem prometer CTR. |
| F13 | SIM | Análise competitiva de padrões, diferenciação e adequação à promessa, sem copiar títulos/capas, fotos, logos ou personagens. |
| F14 | SIM | Conferir procedência, licença e autorização de cada ativo (imagens, fontes, músicas, voz e templates). Preferir fontes oficiais com licença comprovada; não remover marcas d’água para esconder origem. |
| F15 | PARCIALMENTE | Logotipo por canal quando identidade/nicho forem definidos, não motor de logos. |
| F16–18 | NÃO | Importação indiscriminada, editor semelhante a Photoshop, reprodução de marcas/capas; risco e desvio do escopo. |

## 5. Critérios para a próxima auditoria (não execução)
- [ ] Ler checkpoint operacional atual, histórico integrado e este documento (branch documental antes do merge), comparar com o HEAD efetivo; verificar se gap visual já foi resolvido.
- [ ] Distinguir código implementado, plano escrito, teste sintético, observação visual real e hipótese. Não atribuir ganho de CTR/receita ao layout sem experimento válido.
- [ ] Se o motor existente já oferecer uma saída de revisão no caminho atual, avaliar proporcionalidade/legibilidade, ausência de corte, promessa fiel, consistência com episódio/identidade e licenças; registrar como resultado observado ou NOT_RUN. Não renderizar/publicar mídia adicional só para fechar checklist.
- [ ] Reconciliar reuso de contratos, QA, registro de ativos e experimentos; só considerar propostas mínimas após entrega ativa aceita e aprovação expressa. Não adicionar schema, engine, provedor ou camada de orquestração.
- [ ] Experimento externo somente após autorização humana, elegibilidade e dados reais; usar métrica definida, baseline, amostra e limitações; nada de sucesso por número de variações.
- [ ] Não transferir arquivos de terceiros ou credenciais; custo zero; manter ICS pausado/PIA congelado e WIP=1. Não modificar CURRENT ou declarar M2-01B/M2-01C concluídos.

## 6. Referências externas e situação de validação
[YouTube: teste A/B](https://support.google.com/youtube/answer/16391400), [miniaturas](https://support.google.com/youtube/answer/72431), [política](https://support.google.com/youtube/answer/9229980), [Google Fonts](https://developers.google.com/fonts/). Respeitar elegibilidade, termos e licenças por ativo; referências comerciais não são garantia de gratuidade/resultado. Acesso a sete links Drive inconclusivo; mockup Thumbs Up não testado; nenhum ativo de terceiros, código, workflow ou pipeline alterado neste checkpoint. Testes de runtime NOT_RUN; revisão documental não é homologação. Rollback por revert documental, sem reescrever histórico.

**Conclusão:** capturar conhecimento de inteligência visual de modo que a próxima auditoria possa avaliar diretamente o Biblr MVP 2 e evitar reabrir arquitetura. Prioridade real permanece a conclusão da validação operacional da entrega ativa.

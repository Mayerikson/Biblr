# DSS001 — auditoria histórica e visual do storyboard

**Data:** 16/12/2026  
**Escopo:** storyboard oficial de 27 cenas + recorte CVI-19 de 19 cenas.  
**Base:** branch docs/dss001-editorial-reconciliation-2026-12-16; storyboard oficial e roteiro JSON atuais.  
**Natureza:** auditoria documental e de direção de arte; não equivale a parecer acadêmico independente, aprovação teológica final ou autorização de mídia.

## 1. Resultado executivo

A auditoria confirma uma distinção importante:

- O **storyboard oficial de 27 cenas** apresenta uma estrutura historicamente cautelosa. Não foi encontrado erro factual grave no texto das cenas. A cena 12 já foi corrigida para especificar as variantes de Isaías 53:11 e 2:9b–10; a referência inadequada da cena 18 também foi substituída. As cenas 4, 9 e 15 tiveram os prompts substituídos por composições conceituais/arquivísticas sem reunião comunitária ou procedimento específico; a revisão documental atual não mantém WARN.
- O **recorte CVI-19** concentra os problemas visuais mais sérios. Dez cenas têm descrições/prompts que acrescentam ações, objetos, materiais ou procedimentos sem sustentação específica. Esses prompts não devem ser usados para gerar mídia antes da revisão.
- A matriz CVI-19 anterior era provisória e não rastreava afirmações por trecho. Esta auditoria inicia a trilha por cena, mas não substitui a validação final de cada afirmação e a revisão humana.

**Resultado do storyboard oficial após as correções desta revisão:** 27 PASS, 0 WARN, 0 FAIL.  
**Resultado visual CVI-19 V1 (antes da revisão):** 7 PASS, 2 WARN, 10 FAIL. FAIL significa bloquear o prompt V1 para geração; não significa que a narração inteira da cena seja falsa. **V2:** os 12 prompts sinalizados foram reescritos e as 19 cenas receberam referências; a V2 ainda não foi reclassificada nem aprovada por revisão humana.

Nenhuma imagem, TTS, render ou publicação foi executada.

## 2. Critérios

- **PASS:** afirmação principal sustentada por fonte institucional/acadêmica identificável e representação visual compatível com o nível de certeza.
- **WARN:** afirmação geral aceitável, mas falta precisão, localizador específico, qualificação ou controle de uma inferência visual.
- **FAIL:** o prompt atual introduz como se fosse fato um detalhe não documentado, conflita com a evidência disponível ou usa material/procedimento não identificado.
- **NOT ASSESSED:** evidência insuficiente para classificar. Não usar como PASS.

A avaliação factual da narração e a avaliação da imagem são independentes. Uma cena pode ter texto PASS e prompt FAIL.

## 3. Fontes institucionais e localizadores

| Código | Fonte | Localizador útil |
|---|---|---|
| S1 | Library of Congress — Introduction: https://www.loc.gov/exhibits/scrolls/intr.html | “The World of the Scrolls”, linhas 28–33: descoberta de 1947, sete rolos, onze cavernas, cronologia e controvérsia; linhas 34–40: geografia e clima. |
| S2 | Israel Antiquities Authority — Discovery and Publication: https://www.deadseascrolls.org.il/learn-about-the-scrolls/discovery-and-publication?locale=en_US | Linhas 50–67: descoberta, qualificação “As the story goes”, jarros e percurso inicial dos rolos; linhas 72–96: Sukenik, circulação, publicação e Shrine of the Book; linhas 105–108: achados em dez cavernas adicionais e mais de 900 textos. |
| S3 | Israel Antiquities Authority — Discovery Sites: https://www.deadseascrolls.org.il/learn-about-the-scrolls/discovery-sites | Linhas 52–56: Cave 1 e os sete rolos; linhas 63–76: caves 2–11, datas, tipos de achados e exemplos de papiro. |
| S4 | Library of Congress — The Qumran Community: https://www.loc.gov/exhibits/scrolls/comm.html | Linhas 6–11: debate sobre o assentamento, hipótese essênia, alternativas e abandono de Qumran. |
| S5 | Library of Congress — The Qumran Library: https://www.loc.gov/exhibits/scrolls/libr.html | Linhas 26–36: corpus, línguas, categorias e limites da atribuição a um único grupo. |
| S6 | Library of Congress — The Psalms Scroll: https://www.loc.gov/exhibits/scrolls/scr1.html | Linhas 10–23: manuscrito 11QPs, pergaminho, datação, conteúdo e procedência da Caverna 11. |
| S7 | Library of Congress — Two Thousand Years Later: https://www.loc.gov/exhibits/scrolls/today.html | Linhas 23–35: importância histórica, debates e contexto do judaísmo do período. |
| S8 | Israel Museum — Great Isaiah Scroll exhibition PDF: https://www.imj.org.il/sites/default/files/IMJ%20Great%20Isaiah%20Scroll%20Exhibition.pdf | PDF, linhas 17–25: onze cavernas, cronologia geral, 1QIsaᵃ, 54 colunas/66 capítulos, localização e restrições de exposição. |
| S9 | Israel Museum — Digital Dead Sea Scrolls: https://dss.collections.imj.org.il/isaiah | Fonte institucional para o objeto 1QIsaᵃ e seu acesso digital. |
| S10 | John D. Meade — “He will see light” in Isaiah 53:11: https://evangelicaltextualcriticism.blogspot.com/2020/04/he-will-see-light-in-isaiah-5311.html | Linhas 17–30: testemunhos de Qumran e grego com “luz”; linhas 33–49: leitura massorética e discussão textual. É fonte acadêmica especializada, não autoridade institucional do objeto. |
| S11 | Evidencepage — The Great Isaiah Scroll (1QIsaᵃ): https://evidencepage.org/objects-inscriptions/dead-sea-scrolls-great-isaiah-scroll/ | Linhas 34–36, 50–56 e 187–195: resumo das variantes Isaías 2:9b–10 e 53:11, fontes e interpretações concorrentes. Usar como síntese secundária com referências, não como substituto da edição crítica. |
| S12 | Israel Antiquities Authority — Conservation: https://www.deadseascrolls.org.il/learn-about-the-scrolls/conservation?locale=en_US | Linhas 49–55: estabilidade ambiental, riscos pós-remoção e proporção de materiais; linhas 63–90: danos históricos e inventário; linhas 97–112: laboratório, controle climático, documentação e digitalização; linhas 136–148: exposição e imagens digitais. |
| S13 | Israel Museum — “Conserving the Great Isaiah Scroll: What We Know - and What We Still Don’t” (abril de 2026): https://www.imj.org.il/en/node/6594533 | Linhas 130–134: fragilidade, reparos, incertezas e revisão de medições; linhas 151–174: composição em folhas de pele animal e características materiais. |
| S14 | The Metropolitan Museum of Art — Dead Sea Scroll jar and lid: https://www.metmuseum.org/art/collection/search/325659 | Linhas 22–30 e 57–63: objeto cerâmico, data aproximada, procedência Qumran Cave 1Q e identificação do objeto. Não é fonte para clima ou procedimentos de conservação. |
| S15 | Israel Museum — Rule of Community Scroll (1QS): https://www.imj.org.il/en/node/6594062 | Linhas 299–330: identificação do objeto, data, material e descrição do conteúdo normativo do manuscrito. |
| S16 | Library of Congress — Translation of The Community Rule Scroll: https://www.loc.gov/exhibits/scrolls/trans3.html | Linhas 19–24: tradução de normas de conduta e instruções para membros da comunidade. |
| S17 | Oxford Academic — War Scroll (1QM), Sons of Light and Sons of Darkness: https://academic.oup.com/jts/article/70/1/21/5404472; Israel Museum Digital Dead Sea Scrolls: https://dss.collections.imj.org.il/war | O estudo identifica 1QM 1.1 como o confronto dos Filhos da Luz contra os Filhos das Trevas; o registro do Israel Museum identifica o objeto 1QM. |

## 4. Auditoria do storyboard oficial — 27 cenas

| Cena | Estado | Verificação factual e visual | Ação |
|---:|---|---|---|
| 1 | PASS | Descoberta de 1947 e versão dos pastores compatíveis com S1/S2. A imagem é paisagem, não encena o instante do achado. | Manter. |
| 2 | PASS | Geografia do Mar Morto, Deserto da Judeia e Qumran compatível com S1/S3. | Manter mapa ilustrativo; não gerar rótulos automáticos. |
| 3 | PASS | Cronologia ampla do período compatível com S1/S5. A redação não atribui todos os manuscritos a uma única data. | Manter; não converter intervalo geral em data de cada manuscrito. |
| 4 | PASS | A diversidade de grupos é sustentada por S4/S5; o prompt foi convertido em composição conceitual de manuscritos e recipientes, sem reunião ou prática comunitária específica. | Prompt atualizado; não atribuir os objetos a um único grupo. |
| 5 | PASS | Hipótese essênia e relação entre assentamento e manuscritos corretamente qualificadas como debatidas por S4/S5. | Manter. |
| 6 | PASS | Descoberta por pastores em 1947 é sustentada por S1/S2. O texto qualifica como versão difundida e o prompt não mostra o arremesso da pedra. | Manter. |
| 7 | PASS | Percurso inicial por comerciantes e estudiosos sustentado por S2, linhas 67–78. O jarro visual é genérico e não é identificado como o objeto exato. | Manter. |
| 8 | PASS | Exploração entre 1947 e 1956, onze cavernas e milhares de fragmentos sustentados por S1/S2/S3. | Manter; não sugerir que todas as cavernas tinham a mesma disposição. |
| 9 | PASS | O texto sobre exame, conservação e comparação é sustentado por S2/S12; o prompt agora é uma reconstituição editorial genérica de pesquisadores dos anos 1950, sem identificar instituição, pessoas ou procedimento. | Prompt atualizado para evitar ferramentas e protocolos não documentados. |
| 10 | PASS | 1QIsaᵃ, Caverna 1 e quase integralidade do livro de Isaías sustentados por S3/S8/S9. O prompt é deliberadamente genérico e não fac-similar. | Manter. |
| 11 | PASS | Antiguidade em relação aos códices medievais e existência de variantes compatíveis com S1/S8/S10. | Manter; não afirmar que o texto é idêntico ao massorético. |
| 12 | PASS | A redação foi corrigida para Isaías 53:11 e 2:9b–10; testemunhos paralelos e a natureza debatida da interpretação estão explicitados. | Correção aplicada ao roteiro JSON/Markdown e ao storyboard JSON; referências textuais atualizadas. |
| 13 | PASS | A afirmação do manuscrito como testemunho para estudar transmissão textual é compatível com S5/S8/S9. A imagem não simula variantes específicas. | Manter. |
| 14 | PASS | Categorias de textos bíblicos, comentários, regras, liturgia e apocalíptica sustentadas por S5. | Manter a ressalva de que as categorias são classificações acadêmicas, não consenso sobre autoria. |
| 15 | PASS | A diversidade social é sustentada por S4/S5; o prompt agora usa uma composição conceitual de fragmentos e fichas, sem inventar pátio, reunião ou prática social. | Prompt atualizado; manter sem símbolos ou identificação sectária. |
| 16 | PASS | Regra da Comunidade, Comentário de Habacuque e Rolo da Guerra são documentos identificáveis em S3/S5/S9/S15/S16/S17. | Manter manuscrito genérico; não inserir escrita inventada. |
| 17 | PASS | Limite da atribuição de todos os textos a um único grupo sustentado por S4/S5. | Manter. |
| 18 | PASS | O clima seco como fator de preservação é sustentado por S1/S12. A referência inadequada ao Met foi removida porque comprova o jarro, não o clima. | Referências atualizadas para LOC Introduction e IAA Conservation; não inferir microclima exato a partir da paisagem. |
| 19 | PASS | Fragmentação e vulnerabilidade após a retirada das cavernas sustentadas por S12/S13. | Manter. |
| 20 | PASS | Cuidados atuais, armazenamento, limitação de manipulação e documentação sustentados por S12/S13. O prompt evita protocolo específico. | Manter. |
| 21 | PASS | Imagens digitais e documentação para reduzir manuseio sustentadas por S12/S9. | Manter. |
| 22 | PASS | Relevância para o estudo do judaísmo do Segundo Templo e história textual sustentada por S5/S7. | Manter. |
| 23 | PASS | Continuidade e variação na transmissão textual compatíveis com S5/S8/S10. | Manter sem representar uma variante específica como se estivesse legível. |
| 24 | PASS | Questões de origem, autoria e relação entre Qumran e cavernas sustentadas por S1/S4/S5. | Manter. |
| 25 | PASS | Síntese sobre perguntas abertas e evidência material sustentada por S7. | Manter. |
| 26 | PASS | Diversidade documental e testemunhos do período sustentados por S5/S7. | Manter. |
| 27 | PASS | Conclusão sobre comparação, contextualização e estudo contínuo compatível com S5/S7/S8. | Manter. |

### 4.1 Correção factual necessária na cena 12

A redação anterior dizia apenas que “em Isaías 53” existe a palavra “luz” e que “no capítulo 2” parte de uma passagem não aparece no rolo. A forma corrigida, já aplicada ao roteiro e à cena 12, é:

- **Isaías 53:11:** 1QIsaᵃ inclui אור (“luz”) após “ver”; o texto massorético não contém essa palavra nessa posição. Outros testemunhos de Qumran e a tradição grega também apresentam “luz” (S9/S10/S11).
- **Isaías 2:9b–10:** 1QIsaᵃ não preserva a segunda metade do versículo 9 nem o versículo 10. Esses trechos aparecem em outros testemunhos antigos. Há interpretações acadêmicas concorrentes sobre a história textual dessas linhas; a ausência no 1QIsaᵃ não deve ser apresentada como prova isolada de qual forma é original (S11, linhas 187–195).

**Texto substituto aplicado ao roteiro JSON/Markdown e ao storyboard oficial:**

> Ao comparar o Grande Rolo de Isaías com o texto massorético, os pesquisadores encontram diferenças. Em Isaías 53:11, o 1QIsaᵃ inclui a palavra “luz” depois de “ver”, enquanto o texto massorético não traz essa palavra. Em Isaías 2:9b–10, o rolo não preserva a segunda metade do versículo 9 nem o versículo 10; esses trechos aparecem em outros testemunhos antigos. A interpretação dessas diferenças exige comparar os manuscritos, sem presumir que uma única cópia resolva toda a história do texto.

## 5. Auditoria visual do recorte CVI-19 V1 — 19 cenas

A tabela abaixo registra o diagnóstico da V1 original. As correções propostas foram incorporadas à V2 descrita na seção 6; não usar os status FAIL da V1 como se fossem o estado final da V2.

| Cena | Estado do prompt atual | Problema | Correção exigida na V2 |
|---:|---|---|---|
| 1 | PASS | Composição separa o manuscrito genérico da caverna e não simula o achado. Referências estavam ausentes. | Preservar descrição/prompt aprovados; adicionar referências rastreáveis. |
| 2 | PASS | Paisagem compatível com a geografia, mas referência era placeholder. | Preservar composição; substituir placeholder por S1/S3. |
| 3 | FAIL | “Jovens pastores e estudiosos” reunidos em fogueira discutindo textos não é sustentado e mistura a descoberta moderna com uma cena comunitária antiga. | Substituir por paisagem genérica da Judeia no período do Segundo Templo, sem pessoas, fogueira ou ação coletiva específica. |
| 4 | FAIL | Papiros e mãos segurando fragmentos pressupõem material e procedimento sem identificar manuscrito. | Usar “fragmento de manuscrito antigo” sem especificar papiro/pergaminho e sem manipulação. |
| 5 | FAIL | O arremesso da pedra é encenado como fato certo e os rolos são chamados de papiro. A IAA introduz a pedra com “As the story goes” (S2, linha 56). | Qualificar a narração como relato tradicional; não encenar o arremesso. Mostrar apenas caverna/recipiente genérico, como ilustração. |
| 6 | FAIL | Prateleira dentro da caverna, lanterna, papiros organizados e mãos com luvas não têm sustentação específica. | Mostrar falésias e aberturas naturais; sem prateleiras, iluminação artificial, objetos organizados ou pessoas dentro da caverna. |
| 7 | FAIL | Bancadas de aço, luvas, suporte antiestático e papiro criam protocolo técnico não documentado para aquela cena. | Mostrar ambiente contemporâneo de conservação de forma genérica, com observação sem contato e sem instrumentos/procedimentos específicos. |
| 8 | PASS | Representação genérica de um rolo, sem inscrição nem fac-símile identificável, conforme DEC-002. | Preservar descrição/prompt aprovados; adicionar referências. |
| 9 | WARN | Várias folhas com grafias e omissões podem sugerir reproduções de variantes específicas que não estão identificadas. | Mostrar reproduções genéricas sem texto legível e explicitar que não são fac-símiles de variantes determinadas. |
| 10 | PASS | Um testemunho genérico de pergaminho, sem marcas ou texto específico, conforme DEC-002. | Preservar descrição/prompt aprovados; adicionar referências. |
| 11 | PASS | Conjuntos variados de rolos e fragmentos, sem atribuir um objeto a gênero específico, conforme DEC-002. | Preservar descrição/prompt aprovados; adicionar referências. |
| 12 | FAIL | Líderes em volta de fogueira apontando papiros sobre pedra inventam uma reunião, hierarquia, local e material. | Substituir por arranjo de documentos genéricos em suportes neutros, sem representar prática comunitária específica. |
| 13 | FAIL | Mão segurando papiro pressupõe material não identificado e manuseio de original. | Mostrar pesquisador consultando reproduções digitais, sem tocar originais e sem texto legível. |
| 14 | PASS | Paisagem árida coerente com S1/S12. | Preservar; adicionar fontes específicas. |
| 15 | FAIL | Prateleiras de vidro, lupa, papiro e bancada sugerem protocolo de conservação específico não comprovado. | Mostrar armazenamento controlado de forma genérica, sem identificar suporte ou procedimento não documentado. |
| 16 | WARN | Caixas e notas de arquivo são uma ilustração plausível, mas não devem ser entendidas como fotografia de um arquivo real. | Identificar como ambiente acadêmico genérico e evitar etiquetas/textos legíveis inventados. |
| 17 | FAIL | Prateleiras com dezenas de rolos dentro de caverna criam uma disposição arqueológica sem fonte e confundem armazenamento com o achado. | Trocar por ambiente de pesquisa contemporâneo com fragmentos separados ou paisagem de caverna sem prateleiras. |
| 18 | FAIL | Vitrines com o Grande Rolo de Isaías e visitantes podem sugerir que o original completo está em exposição permanente. O Israel Museum informa que normalmente só uma pequena parte do original fica exposta; o restante visível no Shrine é fac-símile (S8, linhas 22–25). | Usar exposição genérica de fragmentos, sem reproduzir o Shrine of the Book nem mostrar o rolo completo como exposição permanente. |
| 19 | PASS | Manuscrito genérico e espaço vazio, conforme DEC-002. Referências estavam ausentes. | Preservar descrição/prompt aprovados; adicionar fontes de contexto. |

### 5.1 Regra de material dos manuscritos

Não usar “papiro” como sinônimo genérico de manuscrito antigo. A IAA informa aproximadamente 80% em couro/pergaminho e 20% em papiro (S12). A própria IAA identifica, por exemplo, Cave 6 como contendo fragmentos majoritariamente em papiro e Cave 5 como contendo pergaminhos (S3, linhas 71–75).

Na ausência de identificação do manuscrito ou da caverna representada, a V2 deve usar **“fragmento de manuscrito antigo”** ou **“material orgânico de escrita”**. Só especificar papiro ou pergaminho quando a fonte identificar aquele objeto.

### 5.2 Conservação e exposição

- Não inventar luvas, suportes antiestáticos, mesas de aço, ferramentas ou gestos de conservação.
- A IAA documenta a fragilidade dos materiais, intervenções históricas, controle ambiental, documentação e digitalização (S12).
- O Israel Museum informa em abril de 2026 que 1QIsaᵃ é composto por 17 folhas de pele animal, provavelmente de ovelha ou cabra, e registra que medidas tradicionais de comprimento foram revistas: a medição recente apresentada pela curadora é de aproximadamente 7,17 m, em vez dos 7,34 m tradicionalmente citados (S13, linhas 130–134 e 151–174). Não introduzir medidas como detalhe visual sem necessidade.
- O original completo não deve ser apresentado como exposição permanente. O museu informa que, normalmente, só uma pequena parte do original fica exposta e que o fac-símile ocupa o espaço central do Shrine of the Book (S8, linhas 22–25).

## 6. Correções editoriais executadas nesta revisão

1. Preparada uma nova cópia CVI-19 V2, preservando o JSON aprovado anterior. SHA-256 do conteúdo JSON UTF-8 com newline final: 3667b78b552b471f33abc5a748eb9805b4bf6f3947d93f1c8885fe8cf271d372.
2. Preservadas literalmente as descrições e prompts das cenas 1, 8, 10, 11 e 19; referências serão adicionadas na nova cópia.
3. Corrigidos os prompts das cenas 3, 4, 5, 6, 7, 9, 12, 13, 15, 16, 17 e 18 para remover detalhes visuais sem fonte.
4. Qualificada a narrativa da pedra como relato tradicional na cena 5.
5. Substituídos os placeholders genéricos e as três listas vazias de referências por fontes identificáveis.
6. A nova V2 não herda automaticamente a aprovação DEC-002. A alteração do arquivo e das referências gera nova versão e exige nova revisão humana, mesmo quando alguns prompts foram preservados.
7. A V2 está em video-biblico-pipeline/docs/episodes/DSS001/cvi-19/storyboard-revisado-v2.json. A cópia anterior permanece intacta.
8. A correção do texto da cena 12 no roteiro oficial e no storyboard oficial será sincronizada nos arquivos JSON/Markdown/auditoria.

## 7. Limitações e gates

- Esta revisão é documental; **não** é revisão acadêmica independente.
- As fontes institucionais apoiam o contexto, mas nem toda escolha de vestuário, arquitetura ou rotina cotidiana pode ser comprovada. Reconstruções artísticas devem continuar genéricas.
- A matriz não concede direito de reprodução de fotografias ou fac-símiles.
- Nenhuma imagem foi gerada, nenhum TTS foi chamado, nenhum render do DSS001 foi executado e nenhuma publicação ocorreu.
- O gate humano operacional continua fechado.
- A revisão teológica independente continua NOT_RUN.

## 8. Evidência por afirmação

A matriz detalhada das 27 cenas, com as afirmações centrais, localizadores e limites de cada fonte, está em [MATRIZ-EVIDENCIAS-DSS001-27-CENAS.md](MATRIZ-EVIDENCIAS-DSS001-27-CENAS.md). As referências do roteiro JSON/Markdown e do storyboard foram alinhadas aos localizadores relevantes.

## 8. Próxima ação

Revisar a V2 do CVI-19, confirmar as correções visuais e aprovar formalmente a nova versão. Depois, concluir a checagem de evidências por afirmação das 27 cenas e selar a versão editorial final antes de qualquer geração de mídia.

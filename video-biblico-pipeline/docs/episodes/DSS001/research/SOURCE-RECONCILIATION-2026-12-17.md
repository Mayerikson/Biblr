# DSS001 — Reconciliação de referências do roteiro e storyboard

**Data:** 2026-12-17  
**Escopo:** URLs encontradas em `roteiro.md`, `roteiro.json` e `storyboard.json`, comparadas ao manifesto curado.  
**Resultado:** 18 URLs distintas; 3 correspondências exatas com o manifesto de oito fontes.  
**Estado:** triagem documental; nenhuma URL foi declarada capturada no Research Store ou aprovada como evidência.

## Regras de decisão

- URL institucional ou acadêmica: candidata a fonte curada, sujeita à captura, inspeção do original, autoria, data e adequação à claim.
- URL antiga ou rota alternativa: só registrar como alias após confirmar redirecionamento e identidade do conteúdo.
- Blog, agregador ou página de divulgação não é evidência principal quando há fonte institucional ou acadêmica melhor.
- PDF e imagens de museu não concedem licença para reproduzir imagens no vídeo.
- URL no roteiro não significa fonte revisada. Captura permanece `UNVERIFIED` até revisão humana append-only.

## Referências institucionais — candidatas a ingestão

| URL | Recurso | Decisão / próxima ação |
|---|---|---|
| `https://www.loc.gov/exhibits/scrolls/intr.html` | Library of Congress — Introduction | Já é DSS-SRC-001. Capturar e revisar cronologia, sete rolos e onze cavernas. |
| `https://www.loc.gov/exhibits/scrolls/comm.html` | Library of Congress — rota antiga da comunidade de Qumran | Verificar redirecionamento. A página institucional atualmente indexada é `late.html`; não presumir alias antes de conferir. |
| `https://www.loc.gov/exhibits/scrolls/libr.html` | Library of Congress — The Qumran Library | Candidata distinta para línguas, gêneros e composições. |
| `https://www.loc.gov/exhibits/scrolls/today.html` | Library of Congress — Two Thousand Years Later | Incluir se a seção de recepção moderna usar seu conteúdo específico. |
| `https://www.loc.gov/exhibits/scrolls/scr1.html` | Library of Congress — item de coleção | Identificada como Psalms Scroll (11QPs), achado na Caverna 11; usar apenas para afirmações sobre esse manuscrito. |
| `https://www.deadseascrolls.org.il/learn-about-the-scrolls/discovery-and-publication?locale=en_US` | Israel Antiquities Authority — Discovery and Publication | Fonte institucional atual; candidata prioritária para cronologia, contagens com unidade, publicação e Caverna 4. |
| `https://www.deadseascrolls.org.il/learn-about-the-scrolls/discovery-sites` | Israel Antiquities Authority — Discovery Sites | Página específica ainda não inspecionada; usar se cenas geográficas dependerem dela. |
| `https://www.deadseascrolls.org.il/learn-about-the-scrolls/conservation?locale=en_US` | Israel Antiquities Authority — Conservation | Fonte institucional atual; candidata prioritária para conservação e digitalização. |
| `https://dss.collections.imj.org.il/isaiah` | Israel Museum — Great Isaiah Scroll | Confirmar rota/ficha do objeto; não inferir licença de reprodução. |
| `https://dss.collections.imj.org.il/war` | Israel Museum — War Scroll | Confirmar rota/ficha e usar somente nas cenas correspondentes. |
| `https://dss.collections.imj.org.il/` | Israel Museum — Digital Dead Sea Scrolls | Já consta como DSS-SRC-005; a página inicial não substitui ficha de objeto. |
| `https://www.imj.org.il/en/node/6594533` | Israel Museum — Conserving the Great Isaiah Scroll | Já consta como DSS-SRC-006; revisar artigo curatorial de abril de 2026. |
| `https://www.imj.org.il/en/node/6594062` | Israel Museum — Rule of Community Scroll (1QS) | Página de objeto confirmada; informa Qumran, datação, material, dimensões e ficha do museu. Registrar que a interpretação curatorial do museu sobre essênios é mais assertiva que a formulação cautelosa da Library of Congress; não transformar divergência interpretativa em consenso sem literatura acadêmica. |
| `https://www.imj.org.il/sites/default/files/IMJ%20Great%20Isaiah%20Scroll%20Exhibition.pdf` | Israel Museum — publicação da exposição | Pode sustentar contexto curatorial; direitos de fotos/arte exigem autorização independente. |
| `https://www.imj.org.il/en/exhibitions/voice-desert` | Israel Museum — A Voice from the Desert | Recurso da exposição de 2026; datas são temporais, não condição permanente. |

## Referências que não devem ser promovidas automaticamente

| URL | Tipo | Decisão |
|---|---|---|
| `https://evangelicaltextualcriticism.blogspot.com/2020/04/he-will-see-light-in-isaiah-5311.html` | Blog especializado | Não usar como evidência principal para Isaías 53:11. Substituir por edição crítica/publicação acadêmica ou comparação direta dos testemunhos. |
| `https://evidencepage.org/objects-inscriptions/dead-sea-scrolls-great-isaiah-scroll/` | Agregador independente | Não usar como fonte primária nem licença de imagem; rastrear suas referências até as publicações originais. |
| `https://academic.oup.com/jts/article/70/1/21/5404472` | Página acadêmica Oxford/JTS | Metadados e relação direta com a claim ainda precisam de conferência; não atribuir conteúdo sem inspeção. |
| `https://www.deadseascrolls.org.il/` | Portal institucional geral | Redundante com páginas específicas; ponto de entrada, não prova de claims particulares. |

## Manifesto atual sem correspondência narrativa literal

- DSS-SRC-002 — James C. VanderKam, Oxford Research Encyclopedia, “Dead Sea Scrolls”.
- DSS-SRC-003 — Jodi Magness, Oxford Research Encyclopedia, “Archaeology of Qumran and the Dead Sea Scrolls”.
- DSS-SRC-004 — Robert E. Jones, “A History of Research on the Aramaic Dead Sea Scrolls”.
- DSS-SRC-007 — rota legada `iaa-dss.appspot.com` para Discovery and Publication. Considerar substituição pela URL atual da IAA após confirmar equivalência; preservar proveniência do endereço legado.

## Ajustes factuais/editoriais

1. **Contagens:** a IAA distingue mais de 900 textos/manuscritos e dezenas de milhares de fragmentos; atribui cerca de 500 manuscritos aos milhares de fragmentos da Caverna 4. Não intercambiar “900”, “1.000”, “manuscritos”, “composições” e “fragmentos”.
2. **Qumran e essênios:** manter a identificação como hipótese influente, não consenso demonstrado; a própria Library of Congress descreve debate e interpretações divergentes.
3. **Isaías 53:11:** a claim sobre “luz” em 1QIsaᵃ e sua ausência no Texto Massorético exige testemunho/edição acadêmica identificável. Retirar o blog como referência final e não transformar variante textual em conclusão teológica.
4. **Comprimento do Grande Rolo de Isaías:** materiais antigos registram 7,34 m; a medição curatorial de 2026 informa aproximadamente 7,17 m. Preferir a medição atual do Israel Museum e explicar a divergência se for relevante. A exposição de 2026 informa exibição integral entre 24/02 e 03/10/2026; não apresentar essa exibição como disponível atualmente.
5. **Conservação:** a IAA descreve o início de trabalhos dedicados em 1991 e a criação de procedimentos/laboratório especializado. Não reduzir isso a uma data de inauguração sem a formulação exata.
6. **Direitos:** imagens disponíveis publicamente não equivalem a licença audiovisual. O Asset Registry exige evidência por ativo, titular, licença, atribuição e autorização.

## Gate de encerramento

A reconciliação só estará concluída quando todas as URLs usadas nas 27 cenas estiverem mapeadas a fonte capturada ou removidas/substituídas; rotas legadas forem verificadas; fontes tiverem `source_id`, `content_sha256` e `evidence_id` reais; claims tiverem localizadores e revisão humana; fontes secundárias estiverem identificadas; e direitos visuais forem avaliados separadamente.

**Status desta triagem:** parcialmente reconciliada; bloqueada para aprovação factual. Nenhuma captura do Research Store foi executada por esta atualização documental.


## Verificações pontuais adicionais (consulta pública de 2026-12-17)

- A rota da Library of Congress `scr1.html` identifica o fragmento como Psalms Scroll (11QPs), encontrado na Caverna 11; não é um registro do Grande Rolo de Isaías.
- A rota `trans3.html` é a tradução do Community Rule Scroll, com tradução atribuída a E. Qimron.
- A página do Israel Museum `/en/node/6594062` identifica o objeto como Rule of Community Scroll (1QS), com origem indicada como Qumran, Cave 1, datação do primeiro século BCE–CE e solicitação de permissão para uso da imagem.
- A página do Israel Museum sobre o Grande Rolo informa comprimento de aproximadamente 7,17 m e documenta a revisão da medida anteriormente citada como 7,34 m.
- A página de exposição “A Voice from the Desert” indica o período de 24 de fevereiro a 3 de outubro de 2026; a informação é histórica e não deve ser apresentada como exposição em curso em 17/12/2026.


## Nova fonte acadêmica/técnica candidata — DSS-SRC-008

O artigo de Uziel et al. (2026), *Searching for Changes: The Use of High-resolution Multispectral Imaging for the Very-long-term Monitoring of the 2,000-Year-Old Dead Sea Scrolls*, foi incluído no manifesto como fonte candidata de conservação. O registro público informa licença CC BY 4.0 para o artigo. Essa licença não deve ser interpretada como licença para reutilizar fotografias de manuscritos ou ativos de terceiros incluídos no artigo. Confirmar metadados, texto integral, autoria, licença e conteúdo efetivamente capturado antes de qualquer revisão factual.


Ver também `SOURCE-ID-CROSSWALK.md` para o mapeamento explícito entre os 12 IDs da matriz visual e as oito chaves do manifesto. Após a correção da URL canônica da IAA, existem três correspondências exatas por URL.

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

## Checagem pública de acesso e escopo das oito fontes do manifesto — 2026-12-17

**Natureza:** verificação externa assistida por navegador para confirmar disponibilidade pública, metadados e escopo aparente. Não é captura no Research Store, não compara hashes do SQLite e não constitui decisão humana append-only. Nenhuma fonte foi marcada `VERIFIED` e nenhuma claim foi marcada `APPROVED`.

| Chave | Resultado da checagem pública | Uso/limite confirmado |
|---|---|---|
| DSS-SRC-001 | A página da Library of Congress abriu integralmente. | Sustenta a descoberta inicial de 1947, sete rolos, busca de quase uma década, milhares de fragmentos em onze cavernas, datação ampla e aridez regional. Manter as perguntas sobre identidade dos depositantes como debate. |
| DSS-SRC-002 | A página de capítulo da Oxford Research Encyclopedia não foi acessível pelo leitor público usado nesta checagem. | Não usar como evidência de texto integral. Metadados/abstract, se capturados, só sustentam o que estiver efetivamente visível. Obter acesso autorizado para argumentos específicos do capítulo. |
| DSS-SRC-003 | A página de capítulo da Oxford Research Encyclopedia não foi acessível pelo leitor público usado nesta checagem. | Mesma restrição: não atribuir argumentos arqueológicos ao capítulo integral a partir de metadados. |
| DSS-SRC-004 | Artigo SAGE abriu como Open Access; autoria, título e data de publicação (25/07/2023) visíveis. | O resumo informa cerca de trinta composições aramaicas; o texto também estima que correspondem a aproximadamente 10–15% dos manuscritos de Qumran (cerca de 120–130 de mais de 900). É recorte do corpus aramaico, não estatística de todo o conjunto. |
| DSS-SRC-005 | O portal Digital Dead Sea Scrolls não foi acessível pelo leitor público usado nesta checagem. | Não declarar a fonte indisponível em definitivo. A ficha de objeto deve ser capturada/inspecionada separadamente quando necessária; acesso público a uma imagem não concede licença audiovisual. |
| DSS-SRC-006 | Página institucional do Israel Museum abriu; autora Hasia Rimon e data abril de 2026 confirmadas. | A curadora informa comprimento aproximado de 7,17 m, em vez dos 7,34 m tradicionalmente citados; descreve 17 folhas de pele animal, provavelmente ovelha ou cabra, e campanha com mais de mil imagens em 2024–2025. Também declara questões materiais ainda não resolvidas. Atribuir esses dados ao Grande Rolo de Isaías, não a todos os manuscritos. |
| DSS-SRC-007 | Página atual da Israel Antiquities Authority abriu integralmente. | A própria página qualifica o relato da pedra com “As the story goes”; registra sete rolos iniciais, dez cavernas adicionais, restos de mais de 900 manuscritos e cerca de 500 rolos representados por fragmentos da Caverna 4. Distinguir manuscritos, textos, rolos e fragmentos. |
| DSS-SRC-008 | PDF técnico abriu; seis páginas; autores e licença CC BY 4.0 aparecem no documento. | Sustenta o histórico de monitoramento multiespectral e protocolos de imagem. A licença do artigo não licencia automaticamente fotografias ou imagens de terceiros nele reproduzidas. |

### Consequências para a revisão editorial

1. A narrativa da descoberta deve conservar a ressalva de tradição/relato para o episódio da pedra; a página da IAA usa explicitamente “As the story goes”.
2. A contagem deve conservar a unidade e a formulação da fonte. “Mais de 900 manuscritos” não deve ser convertido em “900 fragmentos” ou “900 composições”.
3. O dado de 7,17 m é uma medição curatorial de 2026 atribuída a Hasia Rimon; registrar a divergência em relação aos 7,34 m históricos, sem apagar a proveniência da medida anterior.
4. O artigo de Jones é adequado para contextualizar o corpus aramaico, mas não deve fundamentar afirmações sobre todos os manuscritos.
5. As páginas Oxford e o portal Digital Dead Sea Scrolls continuam pendentes de captura e inspeção no ambiente local. Falha de acesso pelo navegador desta checagem não prova falha de ingestão HTTP do Biblr.
6. A fonte de imagem multiespectral pode sustentar a explicação técnica de monitoramento, mas não a reutilização de imagens sem licença própria.

### Próxima operação verificável

Executar o runbook local de captura das oito URLs no SQLite existente, guardar o relatório `DSS001-capture.json`, comparar o conteúdo capturado com as páginas originais e exportar `DSS001-review-queue.json`. Depois disso, o revisor humano deve registrar decisões individuais `VERIFIED/REJECTED/REVIEW_REQUIRED/INACCESSIBLE` por fonte e `APPROVED/REJECTED/REVISION_REQUIRED` por claim, sempre vinculadas aos hashes efetivamente capturados. Esta checagem externa não preenche esses ledgers.

## Achado adicional — claim textual de Isaías 53:11 e 2:9b–10

A matriz de evidências marca a cena 12 como PASS, mas as referências específicas incluem o blog Evangelical Textual Criticism (Meade, 2020) e o agregador Evidencepage. A própria reconciliação documental já determina que essas duas páginas não sejam promovidas automaticamente como evidência final.

A bibliografia também cita Eugene Ulrich (2015), mas a matriz ainda não informa página, seção ou localizador que demonstre exatamente qual parte da análise sustenta cada uma das duas afirmações. Portanto:

- manter a redação prudente atual, sem declarar qual leitura é original;
- não considerar a claim plenamente fechada só pela presença de URLs na matriz;
- localizar e registrar páginas/localizadores precisos de Ulrich ou de outra edição crítica/publicação acadêmica acessível;
- separar a evidência para Isaías 53:11 (“luz”) da evidência para Isaías 2:9b–10 (ausência no 1QIsaᵃ e testemunhos paralelos);
- manter a cena 12 em revisão até que cada afirmação tenha evidência primária/acadêmica adequada e decisão humana append-only.

Esta é uma lacuna documental identificada na checagem; não é uma rejeição da afirmação nem uma decisão no ledger de claims.


## Retomada operacional DSS001 — 17/12/2026 (America/Sao_Paulo)

- O relatório local `DSS001-capture.json` (arquivo recuperado do owner, não uma nova captura) registra 8 tentativas, 3 fontes ingeridas, 17 evidências e 5 falhas: 4 HTTP 403 (001–004) e 1 negociação TLS (005). As fontes 006/007/008 foram capturadas e permanecem UNVERIFIED. A fila local `DSS001-review-queue.json` registra 8 fontes e 1 claim pendentes, sem revisão humana. Não repetir as três capturas bem-sucedidas. A claim da descoberta contém detalhes do relato tradicional; manter a formulação cautelosa já existente no roteiro.
- Para a cena 12, duas referências acadêmicas acessíveis foram localizadas e lidas nos trechos pertinentes: Darrell D. Hannah — Isaiah within Judaism of the Second Temple Period, in Isaiah in the New Testament (2005), p. 9 (https://api.pageplace.de/preview/DT0400.9780567611666_A23695789/preview-9780567611666_A23695789.pdf#page=22), e Joshua R. Scott — Second Temple Jewish Messianism as Social Political Discourse, University of Michigan PhD dissertation (2022), p. 41 (https://deepblue.lib.umich.edu/bitstream/handle/2027.42/174405/scottjos_1.pdf?sequence=1#page=53). A primeira sustenta 53:11; a segunda documenta a diferença em 2:9b–10, sem resolver a direção da variante. Substituídas as referências de blog/agregador no roteiro JSON/Markdown e nas cenas 11/12; narração, prompts, enquadramentos e as 27 cenas permanecem idênticos. Não registrar essas consultas como ingestão do Research Store nem fingir decisões no ledger. O registro histórico de auditoria é preservado.
- Backup do owner `BIBLR-V1.2-PROJETO.zip` de 10/12 inspecionado: o master Charon e referencia.wav têm o mesmo SHA-256 público já registrado (b7771ef820fade744e74238a0281b24cc4c5ddbc39919569750821abfd109c3d), WAV PCM24, mono 48 kHz, 18,74 s. Há um smoke TTS MP3 de 10,848 s e um JPEG FLUX de 512×512; não são comprovadamente mídias finais por cena. Registro de ativos DSS001 do backup vazio. Sem narração integral, imagens definitivas ou MP4 DSS001 nesse backup. Estado do Windows atual ainda precisa ser confirmado; não copiar credenciais nem regenerar arquivos existentes.
- Amostra planejada: cenas oficiais 1–4 (193 palavras; 83–89 s estimados a 140–130 ppm), movimentos pan_right, pan_left, pan_right e zoom_in_slow, Charon documental e SRT sincronizado ao áudio real. Nenhuma mídia produzida nesta atualização: dependem de revisão dos hashes, direitos, autorização Charon (Issue #104), direitos dos ativos e orçamento. Não substituir por voz diferente ou placeholder.
- Próxima operação: recuperar os arquivos reais do workspace Windows atual e os registros de aprovação/direitos para as cenas 1–4, reconciliar a fila já capturada e completar os gates antes de renderizar a amostra. Nenhum novo recurso de software ou provedor será desenvolvido nesta frente.

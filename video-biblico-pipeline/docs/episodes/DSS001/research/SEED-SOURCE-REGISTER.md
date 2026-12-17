# DSS001 — Registro inicial de fontes para Research Intelligence

**Estado:** SEED REGISTER — fontes identificadas, ainda não ingeridas no SQLite e não aprovadas para liberação editorial.
**Perfil editorial:** `biblr-biblical`
**Tema:** Manuscritos do Mar Morto, descoberta, contexto de Qumran, diversidade textual e conservação.
**Regra:** este documento é um roteiro de coleta. Não substitui a captura integral, o hash, a segmentação, a revisão humana e o ledger de evidências do Biblr.

## 1. Fontes selecionadas

| ID | Fonte | Natureza | Uso previsto | Limitação / cuidado |
|---|---|---|---|---|
| DSS-SRC-001 | Library of Congress — *Scrolls from the Dead Sea: Introduction* | Institucional / exposição documental | Descoberta de 1947, sete rolos iniciais, onze cavernas, contexto arqueológico e debate sobre Qumran | Página expositiva histórica; conferir datas e sínteses com bibliografia acadêmica recente. |
| DSS-SRC-002 | James C. VanderKam — *Dead Sea Scrolls*, Oxford Research Encyclopedia of Religion (2025) | Referência acadêmica | Quantidade aproximada de manuscritos, cronologia, línguas, gêneros e diversidade de círculos judaicos | Resumo de referência; acesso integral pode exigir assinatura. Não converter hipótese sobre essênios em consenso absoluto. |
| DSS-SRC-003 | Jodi Magness — *Archaeology of Qumran and the Dead Sea Scrolls*, Oxford Research Encyclopedia (2024) | Referência acadêmica / arqueologia | História da pesquisa arqueológica, assentamento de Qumran e relação entre sítio e cavernas | Distinguir evidência arqueológica, interpretação de de Vaux e debates posteriores. |
| DSS-SRC-004 | Robert E. Jones — *A History of Research on the Aramaic Dead Sea Scrolls*, Journal for the Study of the Pseudepigrapha (2023) | Artigo acadêmico | Corpus aramaico, história da pesquisa e diversidade de composições | Recorte específico dos manuscritos aramaicos; não generalizar seus percentuais para todo o corpus. |
| DSS-SRC-005 | Israel Museum — *Digital Dead Sea Scrolls* | Acervo institucional primário / digitalização | Consulta visual dos manuscritos: Grande Rolo de Isaías, Rolo do Templo, Rolo da Guerra, Regra da Comunidade e Pesher de Habacuque | Fonte primária para objetos digitalizados; não substitui estudos paleográficos ou codicológicos. |
| DSS-SRC-006 | Israel Museum — *Conserving the Great Isaiah Scroll: What We Know — and What We Still Don’t* (2026) | Conservação / curadoria institucional | Materialidade, intervenções de conservação, medição do rolo, imagens recentes e questões ainda abertas | Distinguir observação curatorial recente de conclusões acadêmicas consolidadas. |
| DSS-SRC-007 | Israel Antiquities Authority — *The Dead Sea Scrolls: Discovery and Publication* | Autoridade patrimonial / síntese institucional | Descobertas nas cavernas, papel dos beduínos, escavações posteriores, história da publicação e conservação institucional | Distinguir síntese institucional de estudos arqueológicos especializados; verificar cada número e cronologia em fontes acadêmicas. |
| DSS-SRC-008 | Joseph Uziel et al. — *Searching for Changes: The Use of High-resolution Multispectral Imaging for the Very-long-term Monitoring of the 2,000-Year-Old Dead Sea Scrolls* (2026) | Artigo técnico-científico / conservação e imagem multiespectral | Monitoramento de longo prazo, protocolos de imagem multiespectral e preservação; informa a formação do laboratório especializado da IAA em 1991 | Confirmar texto integral, metadados finais e escopo durante a captura. Licença CC BY 4.0 do artigo não licencia automaticamente imagens dos manuscritos. |

## 2. URLs canônicas

1. https://www.loc.gov/exhibits/scrolls/intr.html
2. https://academic.oup.com/edited-volume/62249/chapter-abstract/551366799
3. https://academic.oup.com/edited-volume/62249/chapter-abstract/551359071
4. https://journals.sagepub.com/doi/10.1177/1476993X231185789
5. https://dss.collections.imj.org.il/
6. https://www.imj.org.il/en/node/6594533
7. https://www.iaa-dss.appspot.com/learn-about-the-scrolls/discovery-and-publication
8. https://library.imaging.org/archiving/articles/23/1/19

## 3. Matriz inicial de investigação

| Pergunta de pesquisa | Evidência esperada | Risco de simplificação |
|---|---|---|
| O que foi efetivamente encontrado em 1947 e o que veio depois? | Registros institucionais, cronologia das descobertas e documentação arqueológica | Tratar toda a coleção como descoberta em um único episódio. |
| Quantos manuscritos, fragmentos e cavernas estão envolvidos? | Sínteses acadêmicas com definição explícita da unidade de contagem | Confundir fragmentos, manuscritos reconstruídos e composições. |
| Qual é a relação entre Qumran e os manuscritos? | Arqueologia do sítio, proveniência dos achados e historiografia | Afirmar como fato incontroverso que todos os manuscritos foram produzidos ou usados pela comunidade do assentamento. |
| Quem eram os grupos associados aos textos? | Textos sectários, fontes históricas e estudos comparativos | Tratar a identificação essênia como certeza total ou aplicar uma identidade única a todo o corpus. |
| O que os manuscritos mostram sobre a diversidade textual bíblica? | Comparação de testemunhos manuscritos e estudos textuais especializados | Dizer que um manuscrito isolado “prova” ou “desmente” uma tradição religiosa moderna. |
| O que o Grande Rolo de Isaías permite observar? | Imagens do objeto, transcrições, estudos paleográficos e conservação | Confundir idade do manuscrito com data de composição do livro; ignorar variantes e estado material. |
| Como os manuscritos foram preservados e restaurados? | Registros de conservação, materiais, intervenções e documentação de imagem | Narrar condições de conservação como se fossem uniformes em todas as cavernas e objetos. |

## 4. Regras de uso no roteiro DSS001

- Separar **fato documentado**, **interpretação acadêmica**, **hipótese debatida** e **lacuna de conhecimento**.
- Toda afirmação factual do roteiro deve apontar para um ou mais `claim_id` aprovados no perfil `biblr-biblical`.
- A evidência deve conservar `source_id`, `evidence_id`, localizador, hash do conteúdo e hash do trecho.
- Fonte identificada não equivale a fonte verificada. Resumo de busca não equivale a trecho capturado.
- A hipótese essênia e a relação entre o assentamento de Qumran e todos os manuscritos devem permanecer explicitamente qualificadas.
- Quando fontes divergirem, registrar a divergência e sua base; não selecionar apenas a formulação mais conveniente para a narrativa.
- Não transformar textos religiosos em afirmações arqueológicas sem mediação crítica.
- Imagens de manuscritos devem ser rastreadas ao acervo custodiante e às condições de uso/licença antes da produção audiovisual.

## 5. Critério de passagem para o pipeline

Este registro só poderá ser considerado ingerido quando o comando de descoberta/ingestão gerar, no banco de pesquisa do workspace DSS001:

1. fonte com URL canônica e metadados;
2. hash SHA-256 do conteúdo capturado;
3. evidências segmentadas com localizadores verificáveis;
4. estado inicial `UNVERIFIED`;
5. fila de revisão humana preenchida;
6. claims e avaliações vinculadas às evidências;
7. decisões humanas append-only para cada fonte e claim usada no roteiro.

**Status atual:** nenhuma das sete entradas deste registro é declarada como ingerida, verificada ou aprovada pelo Biblr.

## 6. Verificação bibliográfica preliminar — 2026-12-16

Esta verificação confirma a existência, os metadados básicos e o escopo declarado das páginas. Ela **não** equivale à captura no SQLite nem à aprovação humana das afirmações.

| Fonte | Metadado/observação confirmado | Uso permitido nesta fase | Limite |
|---|---|---|---|
| DSS-SRC-001 | A Library of Congress informa que a descoberta inicial de 1947 rendeu sete rolos; a busca posterior durou quase uma década e produziu milhares de fragmentos de onze cavernas. | Contextualizar a descoberta como processo, não como achado único. | A exposição não substitui bibliografia arqueológica especializada. |
| DSS-SRC-002 | VanderKam, publicado em 16 abr. 2025, descreve a coleção como restos fragmentários de cerca de 930 manuscritos, em onze cavernas, com datação geral do século III a.C. ao século I d.C. | Usar a ordem de grandeza com a unidade de contagem explícita: manuscritos. | Não misturar “manuscritos”, “rolos”, “fragmentos” e “composições” como se fossem a mesma unidade. |
| DSS-SRC-003 | Magness, publicado em 23 out. 2024, resume a descoberta de aproximadamente mil rolos em onze cavernas e apresenta a interpretação de uma seita judaica aparentemente essênia ligada ao assentamento. | Apresentar a hipótese de associação entre Qumran e os manuscritos com atribuição à autora. | A hipótese essênia e a relação entre o sítio e o corpus devem permanecer debatidas, não declaradas como consenso incontroverso. |
| DSS-SRC-004 | Jones, publicado em 25 jul. 2023 e disponível em acesso aberto, trata de aproximadamente trinta composições aramaicas e da pesquisa sobre sua língua, literatura e localização social. | Explorar a diversidade do corpus aramaico e a produção literária judaica do período helenístico. | O artigo é um recorte do corpus aramaico, não um resumo quantitativo de todos os Manuscritos do Mar Morto. O próprio artigo alerta para questões de proveniência e fragmentos não autenticados no mercado posterior a 2002. |
| DSS-SRC-005 | O acervo digital do Israel Museum lista o Grande Rolo de Isaías, Rolo do Templo, Rolo da Guerra, Regra da Comunidade e Comentário de Habacuque. A página do Grande Rolo de Isaías conserva a medida tradicional de 734 cm. | Consultar objetos, imagens e identificação dos manuscritos sob custódia do museu. | A medida de 734 cm é contestada pela atualização de conservação de 2026 (fonte 006); não a repetir sem qualificação. |
| DSS-SRC-006 | A página institucional é assinada por Hasia Rimon e datada de abril de 2026. A autora informa medição de aproximadamente 7,17 m, em vez dos 7,34 m historicamente citados; descreve 17 folhas de pele animal, provavelmente de ovelha ou cabra, e mais de mil imagens produzidas em 2024–2025. | Atualizar a descrição material e explicar que a conservação continua produzindo conhecimento. | A própria curadora identifica questões ainda não resolvidas, incluindo depósito mineral branco e marcas de dobra; não apresentar hipóteses como conclusões. |
| DSS-SRC-007 | A Israel Antiquities Authority descreve a descoberta de milhares de fragmentos em dez cavernas adicionais, totalizando restos de mais de 900 manuscritos; destaca a participação dos beduínos, a concentração de fragmentos da Caverna 4 e o processo de publicação iniciado em 1953, com expansão da equipe internacional nos anos 1990. | Explicar a passagem da descoberta à escavação, organização e publicação científica. | Conferir unidade de contagem e cronologia com fontes arqueológicas; não misturar os números da IAA com estimativas de outras fontes sem explicar seus critérios. |

### Regras factuais adicionais para o roteiro

- Quando forem citadas quantidades, declarar a unidade: manuscritos, rolos, fragmentos, composições ou cavernas.
- Não fixar uma única contagem sem explicar que as fontes usam unidades e critérios diferentes.
- Tratar a hipótese essênia como hipótese acadêmica atribuída, não como identidade provada de todos os manuscritos.
- Não usar fragmentos sem proveniência arqueológica segura como evidência primária do corpus de Qumran.
- Para o comprimento do Grande Rolo de Isaías, registrar a divergência entre o valor tradicional de 7,34 m no portal digital e a medição de aproximadamente 7,17 m divulgada pela responsável pela conservação em 2026.
- A descrição material “17 folhas de pele animal, provavelmente ovelha ou cabra” deve ser atribuída à publicação curatorial de 2026, não generalizada a todos os manuscritos.

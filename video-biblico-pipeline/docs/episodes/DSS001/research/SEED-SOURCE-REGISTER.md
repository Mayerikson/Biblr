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

## 2. URLs canônicas

1. https://www.loc.gov/exhibits/scrolls/intr.html
2. https://academic.oup.com/edited-volume/62249/chapter-abstract/551366799
3. https://academic.oup.com/edited-volume/62249/chapter-abstract/551359071
4. https://journals.sagepub.com/doi/10.1177/1476993X231185789
5. https://dss.collections.imj.org.il/
6. https://www.imj.org.il/en/node/6594533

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

**Status atual:** nenhuma das seis entradas deste registro é declarada como ingerida, verificada ou aprovada pelo Biblr.
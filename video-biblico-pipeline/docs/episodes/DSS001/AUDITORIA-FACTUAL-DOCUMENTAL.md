> **Atualização em 16/12/2026:** este documento permanece como auditoria preliminar de 10/12 e evidência histórica. A auditoria atual do storyboard oficial de 27 cenas e do recorte CVI-19 está em [AUDITORIA-HISTORICA-VISUAL-27-CENAS.md](AUDITORIA-HISTORICA-VISUAL-27-CENAS.md). A cópia corrigida do CVI-19 está em [storyboard-revisado-v2.json](cvi-19/storyboard-revisado-v2.json); a V1 e a decisão DEC-002 foram preservadas.

# DSS001 — auditoria factual e documental preliminar

**Data:** 10/12/2026
**Escopo:** roteiro oficial, storyboard editorial de 27 cenas, auditoria textual e recorte CVI de 19 cenas.
**Natureza:** auditoria documental preliminar; não é revisão acadêmica independente nem aprovação teológica/editorial final.

## 1. Resultado executivo

A narrativa geral do DSS001 é compatível com as fontes institucionais consultadas quanto à descoberta em 1947, à exploração de cavernas até 1956, ao contexto do período do Segundo Templo, à diversidade textual, às controvérsias sobre a relação entre Qumran e os manuscritos e à importância da conservação.

Foram identificados quatro pontos que precisam ser resolvidos antes da produção de mídia:

1. Uma referência do Metropolitan Museum estava apontando para um objeto errado. O endereço foi corrigido nos quatro artefatos documentais listados na seção 2.
2. O recorte CVI de 19 cenas não possui referências individualizadas utilizáveis: 16 cenas usam o placeholder genérico “Fontes de pesquisa do DSS001 — ver notas editoriais” e três cenas estão sem referências.
3. Sete prompts do recorte CVI identificam objetos como papiro sem evidência de que os objetos representados sejam especificamente desse material.
4. A narrativa da pedra lançada na abertura da caverna deve ser apresentada como versão tradicional do relato, não como detalhe documental incontroverso.

Nenhuma imagem, narração, render ou publicação foi produzida ou autorizada por esta auditoria.

## 2. Correção executada — referência do jarro de Qumran

A referência antiga https://www.metmuseum.org/art/collection/search/324055 abria o registro de um recipiente mesopotâmico do período Jemdet Nasr, datado de aproximadamente 3100–2900 a.C. Esse objeto não é o jarro dos Manuscritos do Mar Morto.

A URL foi corrigida para https://www.metmuseum.org/art/collection/search/325659, registro do Metropolitan Museum intitulado “Dead Sea Scroll jar and lid”, datado de aproximadamente o século II a.C. e catalogado com procedência Qumran, Caverna 1Q.

Arquivos corrigidos:
- docs/episodes/DSS001/roteiro.json
- docs/episodes/DSS001/roteiro.md
- docs/episodes/DSS001/storyboard.json
- docs/episodes/DSS001/AUDITORIA-STORYBOARD.txt

A correção altera apenas a URL da referência. Não altera a narração, os textos das cenas, as categorias visuais, os prompts ou as decisões humanas já registradas.

## 3. Achados factuais e editoriais

### F-01 — Descoberta de 1947 e o relato da pedra

**Estado:** REQUER QUALIFICAÇÃO EDITORIAL.

O roteiro narra que um dos pastores lançou uma pedra na abertura e ouviu cerâmica quebrando. A página da Israel Antiquities Authority apresenta esse detalhe com a ressalva “As the story goes”; a Library of Congress confirma a descoberta por pastores beduínos, os jarros e o início das buscas, mas não detalha o episódio da pedra na mesma passagem.

**Recomendação:** manter o episódio somente com enquadramento explícito como relato tradicional/versão conhecida da descoberta (por exemplo, “Segundo o relato tradicional…”). A reconstituição visual deve continuar identificada como ilustração, não como registro documental.

Fontes:
- Israel Antiquities Authority — Discovery and Publication: https://www.deadseascrolls.org.il/learn-about-the-scrolls/discovery-and-publication?locale=en_US
- Library of Congress — Introduction: https://www.loc.gov/exhibits/scrolls/intr.html

### F-02 — Materiais dos manuscritos nos prompts CVI-19

**Estado:** REQUER CORREÇÃO ANTES DE GERAÇÃO.

Os prompts das cenas 4, 5, 6, 7, 12, 13 e 15 usam “papiro” como se o material estivesse identificado. A Israel Antiquities Authority informa que cerca de 80% dos manuscritos são escritos em couro/pergaminho e cerca de 20% em papiro. Portanto, não se deve presumir papiro para um objeto não identificado.

**Recomendação:** quando a fonte não identificar o manuscrito, usar “fragmento de manuscrito antigo” ou “material orgânico de escrita” sem especificar o suporte. Quando a cena representar o Grande Rolo de Isaías (1QIsaᵃ), usar pergaminho, conforme a documentação institucional. Não alterar a decisão de manter a cena 8 genérica.

Fonte:
- Israel Antiquities Authority — Conservation: https://www.deadseascrolls.org.il/learn-about-the-scrolls/conservation?locale=en_US

### F-03 — Referências incompletas no recorte CVI-19

**Estado:** BLOQUEIO DE RASTREABILIDADE.

No arquivo cvi-19/storyboard-revisado.json, 16 das 19 cenas contêm apenas o placeholder “Fontes de pesquisa do DSS001 — ver notas editoriais”; as cenas 1, 18 e 19 estão sem referências. Esses valores não permitem rastrear qual fonte sustenta cada afirmação ou escolha visual.

**Recomendação:** preparar uma matriz cena → afirmação/narração → fonte primária/secundária → trecho de apoio. Substituir placeholders somente em uma nova versão, preservando o arquivo revisado e a decisão humana DEC-002 como histórico. A nova versão deve receber novo hash e passar por nova revisão humana para confirmar que a aprovação continua válida.

O arquivo CVI-19 aprovado não foi alterado nesta auditoria.

### F-04 — Procedimentos de conservação representados visualmente

**Estado:** REQUER VALIDAÇÃO DE DIREÇÃO DE ARTE.

Alguns prompts descrevem detalhes procedimentais específicos (por exemplo, luvas e suporte antiestático) sem que a fonte institucional consultada sustente esses detalhes para o procedimento representado.

**Recomendação:** representar o ambiente de conservação de forma genérica e cuidadosa, sem inventar protocolos, instrumentos ou gestos técnicos. Quando um procedimento específico for importante para a cena, exigir referência institucional que o documente.

Fonte de contexto:
- Israel Antiquities Authority — Conservation: https://www.deadseascrolls.org.il/learn-about-the-scrolls/conservation?locale=en_US

### F-05 — Uso da referência do Metropolitan Museum

**Estado:** CORRIGIDO NA DOCUMENTAÇÃO; USO EDITORIAL LIMITADO.

O registro correto do Met documenta um jarro cerâmico associado a Qumran, Caverna 1Q. Ele pode sustentar a identificação/contextualização de um recipiente arqueológico. Não deve ser tratado como fonte principal para explicar técnicas modernas de conservação ou condições microclimáticas das cavernas; para esses pontos, usar a Israel Antiquities Authority e a Library of Congress.

Fonte:
- The Metropolitan Museum of Art — Dead Sea Scroll jar and lid: https://www.metmuseum.org/art/collection/search/325659

## 4. Pontos que estão adequadamente qualificados nas fontes consultadas

- A relação entre a comunidade de Qumran, os essênios e todos os manuscritos é apresentada no roteiro como hipótese debatida, o que é compatível com a Library of Congress.
- O recorte histórico geral do período do Segundo Templo é compatível com a cronologia institucional apresentada pela Library of Congress.
- A diversidade dos textos não bíblicos e bíblicos é compatível com a descrição da “Qumran Library”, desde que as categorias não sejam tratadas como consenso absoluto sobre autoria ou grupo produtor.
- A explicação geral de preservação em ambiente árido é compatível com a Israel Antiquities Authority; a redação deve evitar sugerir que o clima, sozinho, explique toda a conservação.

## 5. Integridade, limites e não alterações

- A cópia CVI-19 revisada e sua decisão editorial DEC-002 permanecem intocadas nesta auditoria. Não foram alterados seus prompts, descrições, referências ou hash vinculado à decisão.
- O storyboard editorial oficial de 27 cenas foi alterado apenas para corrigir a URL do objeto do Metropolitan Museum.
- O roteiro oficial foi alterado apenas para corrigir a mesma URL em sua lista de fontes.
- Não houve geração de imagens, TTS, renderização, publicação, chamada paga ou mudança no runtime.
- Esta auditoria não equivale a revisão teológica independente, revisão acadêmica por especialista ou aprovação final do episódio.
- A decisão editorial das cenas 1, 10, 11 e 19 não autoriza produção de mídia. A cena 8 permanece genérica. A produção continua sujeita aos gates operacionais e a autorização explícita separada.

## 6. Próxima sequência recomendada

1. Aprovar esta correção de fonte e o relatório de auditoria.
2. Criar matriz de rastreabilidade das 19 cenas CVI.
3. Corrigir os materiais visuais não comprovados e os procedimentos de conservação, em nova versão do recorte.
4. Submeter as alterações à revisão humana e registrar novo hash/decisão.
5. Só então preparar um lote de teste sem custo ou, mediante autorização separada, um lote de mídia com orçamento limitado e direitos verificados.

# DSS001 — Crosswalk de IDs de fontes

**Data:** 2026-12-17  
**Status:** proposta de reconciliação documental; não cria evidências nem altera estados de validação.

## Princípio

Há dois inventários com finalidades distintas:

- `visual-claims-matrix.v1.json`: 12 fontes bibliográficas candidatas associadas ao contexto visual das 27 cenas.
- `research/SOURCE-MANIFEST.json`: oito fontes selecionadas para ingestão controlada no Research Store, incluindo referências acadêmicas gerais e fontes institucionais.

Os identificadores `DSS001-SRC-xxx` e `DSS-SRC-xxx` pertencem a namespaces diferentes. Não são aliases automáticos e não podem ser unidos apenas por semelhança de título.

## Crosswalk por URL e decisão

| ID da matriz visual | URL/título resumido | Chave do manifesto | Decisão |
|---|---|---|---|
| DSS001-SRC-001 | Library of Congress — Introduction | DSS-SRC-001 | Correspondência exata por URL. |
| DSS001-SRC-002 | IAA — Discovery and Publication (domínio atual) | DSS-SRC-007 | Correspondência exata após substituir a rota legada appspot no manifesto. |
| DSS001-SRC-003 | Library of Congress — Qumran Community (`comm.html`) | — | Candidata adicional; verificar a rota/alias atual antes de capturar. |
| DSS001-SRC-004 | Library of Congress — Qumran Library | — | Candidata adicional; incluir somente se as claims de diversidade textual dependerem do conteúdo específico. |
| DSS001-SRC-005 | Israel Museum — Great Isaiah Scroll (`/isaiah`) | — | Candidata adicional de objeto; captura distinta do portal geral DSS-SRC-005. |
| DSS001-SRC-006 | Israel Museum — catálogo PDF do Grande Rolo de Isaías | — | Candidata documental; verificar extração textual e direitos das imagens separadamente. |
| DSS001-SRC-007 | Israel Museum — Digital Dead Sea Scrolls (portal) | DSS-SRC-005 | Correspondência exata por URL. |
| DSS001-SRC-008 | IAA — Conservation (rota legada appspot) | — | Candidata adicional; localizar a rota atual no domínio institucional antes de ingestão. |
| DSS001-SRC-009 | Library of Congress — Psalms Scroll | — | Candidata de objeto específico; útil somente para claims sobre 11QPs. |
| DSS001-SRC-010 | The Metropolitan Museum of Art — Dead Sea Scroll jar and lid | — | Candidata de objeto arqueológico; não usar como evidência para todos os jarros de Qumran. |
| DSS001-SRC-011 | IAA — Digital Dead Sea Scrolls Library (portal geral) | — | Candidata de portal; evitar duplicação com recursos de descoberta e objetos específicos. |
| DSS001-SRC-012 | Library of Congress — Two Thousand Years Later | — | Candidata de contexto moderno; selecionar se houver claim correspondente no roteiro. |

## Fontes do manifesto sem ID na matriz visual

| Chave | Fonte | Justificativa |
|---|---|---|
| DSS-SRC-002 | James C. VanderKam — Dead Sea Scrolls (Oxford Research Encyclopedia) | Síntese acadêmica ampla; não é necessariamente um asset/visual reference. |
| DSS-SRC-003 | Jodi Magness — Archaeology of Qumran and the Dead Sea Scrolls (Oxford Research Encyclopedia) | Contexto arqueológico e debate historiográfico. |
| DSS-SRC-004 | Robert E. Jones — History of Research on the Aramaic Dead Sea Scrolls | Pesquisa especializada sobre corpus aramaico. |
| DSS-SRC-006 | Israel Museum — Conserving the Great Isaiah Scroll (2026) | Conservação e medição curatorial recente; complementar ao portal de objetos. |
| DSS-SRC-008 | Uziel et al. — multispectral imaging and long-term monitoring (2026) | Fonte técnica complementar sobre conservação e imagem multiespectral. |

## Correção canônica aplicada

A chave `DSS-SRC-007` agora aponta para:

`https://www.deadseascrolls.org.il/learn-about-the-scrolls/discovery-and-publication?locale=en_US`

A URL antiga `https://www.iaa-dss.appspot.com/learn-about-the-scrolls/discovery-and-publication` deve ser preservada apenas como rota legada/proveniência histórica. Não é necessário capturar as duas como se fossem fontes distintas sem evidência de conteúdo diferente.

## Regras para fechar o crosswalk

1. Cada claim deve referenciar a fonte que efetivamente contém o suporte, não apenas uma página relacionada.
2. A inclusão de uma URL no manifesto exige seleção editorial explícita, validação do esquema, captura bem-sucedida e hash real.
3. Fontes de objeto (manuscrito, jarro, fragmento) devem manter IDs próprios quando a evidência específica depender do objeto.
4. Não converter fontes candidatas em `OBSERVED`, `EVIDENCE_LINKED` ou `APPROVED` antes da captura e revisão.
5. Não inferir direitos de uso de uma página de acervo ou de uma licença de artigo.
6. Após ingestão, registrar a ligação entre os IDs editoriais, `source_id`, `evidence_id`, localizador e SHA-256 retornados pelo Research Store.

**Resultado atual:** 3 correspondências exatas de URL entre os dois inventários após a correção da URL canônica da IAA; as demais relações permanecem candidatas, contextuais ou não selecionadas.

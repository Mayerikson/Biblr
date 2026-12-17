# DSS001 — Public-source review memo (pre-ingestion)

**Purpose:** record a bounded public-page inspection to improve the documentary treatment before the sources are ingested into the Biblr Research Store.
**Episode:** DSS001 — Os Manuscritos do Mar Morto
**Editorial profile:** `biblr-biblical`
**Review date:** 2026-12-17
**Status:** PRELIMINARY DESK REVIEW — NOT A RESEARCH-STORE INGESTION, NOT A SOURCE APPROVAL, NOT A CLAIM APPROVAL.

## 1. Source access and inspection status

| Source key | Page | Inspection result | Permitted use at this stage |
|---|---|---|---|
| DSS-SRC-001 | Library of Congress, “Scrolls from the Dead Sea: Introduction” | Page opened and relevant introductory text inspected. | Preliminary contextual facts, pending local ingestion and source review. |
| DSS-SRC-002 | VanderKam, “Dead Sea Scrolls”, Oxford Research Encyclopedia (2025) | Page did not load in the inspection environment. | Bibliographic lead only; no new factual claims derived from inaccessible full text. |
| DSS-SRC-003 | Magness, “Archaeology of Qumran and the Dead Sea Scrolls”, Oxford Research Encyclopedia (2024) | Page did not load in the inspection environment. | Bibliographic lead only; no new factual claims derived from inaccessible full text. |
| DSS-SRC-004 | Jones, “A History of Research on the Aramaic Dead Sea Scrolls” (2023) | Open-access article opened; abstract and relevant body sections inspected. | Preliminary claims about the Aramaic subset only, pending local ingestion and source review. |
| DSS-SRC-005 | Israel Museum, Digital Dead Sea Scrolls | Collection landing page did not load in the inspection environment. | Object/visual source lead only; do not treat this inspection as asset verification or rights clearance. |
| DSS-SRC-006 | Rimon, “Conserving the Great Isaiah Scroll: What We Know — and What We Still Don’t” (Israel Museum, April 2026) | Institutional page opened; article and captions inspected. | Preliminary curatorial/conservation claims, attributed to the author, pending local ingestion and source review. |

## 2. Facts directly observed in accessible sources

### 2.1 Discovery as a process — Library of Congress

The Library of Congress introductory exhibition states that the initial 1947 discovery yielded seven scrolls. It describes a search lasting nearly a decade and producing thousands of fragments from eleven caves. It also states that the scrolls and the Qumran ruin were dated, using historical, palaeographic, linguistic and radiocarbon evidence, to a broad period from the third century BCE to 68 CE.

**Narrative implication:** do not present the discovery as one isolated event in 1947. Distinguish the first seven scrolls from the later multi-year process and the corpus of fragments recovered from multiple caves.

**Caution:** this is a historical exhibition page, not a substitute for specialist archaeology or a current critical synthesis. The same page explicitly notes scholarly debate about the identity of the settlement and the relationship between its inhabitants and the manuscripts.

### 2.2 The Aramaic subset — Robert E. Jones (2023)

The open-access article abstract describes roughly thirty distinct Aramaic compositions and discusses their language, literary content and social location. In the article's overview, Jones reports estimates that the Aramaic manuscripts account for roughly 10–15% of the manuscripts found at Qumran, approximately 120–130 out of more than 900 identifiable scrolls; only around 80–90 are sufficiently preserved for meaningful analysis.

**Narrative implication:** this is useful for a short section on linguistic and literary diversity, but it describes the Aramaic subset, not the entire Dead Sea Scrolls collection. Do not use its percentages as a general count of all languages, all fragments or all compositions.

**Caution:** counts are estimates and depend on the unit being counted. The article itself distinguishes manuscripts, compositions and other Judean Desert documentary material.

### 2.3 The Great Isaiah Scroll — Hasia Rimon, Israel Museum (April 2026)

The Israel Museum conservation article states that the scroll's overall length has long been cited as 7.34 metres, while the author's recent measurement from a tracing is closer to 7.17 metres. It describes seventeen sheets of animal skin, most likely sheep or goat. The author also discusses structural features, surface changes, ancient repairs, folds and unresolved questions about manufacture and handling.

**Narrative implication:** the Great Isaiah Scroll offers a concrete case study of how conservation and material analysis can revise inherited measurements and deepen our understanding of an artefact.

**Caution:** attribute the 7.17 m measurement to Hasia Rimon's 2026 conservation account and explain the measurement method. Do not silently replace all historical catalogues with a universal measurement. The article distinguishes observations from questions that remain unresolved.

## 3. Claims suitable for provisional script development

These are editorially bounded formulations, not approved Research Store claims:

1. “A descoberta inicial de 1947 revelou sete rolos; a investigação continuou durante anos e levou à recuperação de milhares de fragmentos em onze cavernas.” — LOC; verify wording and chronology against ingested passage.
2. “A coleção exige distinguir rolos, manuscritos identificáveis, fragmentos e composições literárias.” — methodological distinction supported by LOC/Jones; exact definitions require additional specialist sources.
3. “Os textos aramaicos constituem um subconjunto importante e diversificado da coleção, com cerca de trinta composições identificadas na literatura especializada.” — Jones; retain “cerca de” and scope to Aramaic texts.
4. “O Grande Rolo de Isaías continua a ser estudado; uma análise de conservação publicada pelo Museu de Israel em 2026 propõe uma medição próxima de 7,17 metros, em contraste com a medida tradicional de 7,34 metros.” — Rimon; attribute the measurement and preserve the difference in method.
5. “A relação entre o assentamento de Qumran, seus habitantes e todos os manuscritos não deve ser apresentada como uma questão encerrada.” — LOC explicitly notes the continuing debate; additional specialist archaeological sources are required before detailed narration.

## 4. Research gaps before script lock

- Re-open and inspect the full VanderKam and Magness sources through an accessible institutional or library route; the current browser inspection could not load these pages.
- Capture the Israel Museum digital object records and confirm object identifiers, image metadata and usage rights for every selected manuscript image.
- Add at least one specialist source on the textual witnesses to the Hebrew Bible before making broad claims about textual transmission.
- Add a specialist source for the archaeological debate on Qumran; do not rely on a single institutional exhibition summary.
- Verify the chronology and the unit behind every number (caves, scrolls, identifiable manuscripts, fragments, compositions).
- For every planned script claim, preserve exact passage locators and distinguish direct evidence, scholarly synthesis and interpretation.

## 5. Mandatory downstream gates

1. Execute the existing `INGESTION-RUNBOOK.md` on the owner's actual workspace and preserve the returned source/evidence IDs and hashes.
2. Review each source against its original page; keep source status `UNVERIFIED` until a real human decision is recorded.
3. Extract claims only from captured evidence, with profile `biblr-biblical` and episode `DSS001`.
4. Review each claim against its exact passage and record an append-only decision; no bulk approval.
5. Draft the complete Portuguese script only from reviewed claims, with citations and uncertainty preserved.
6. Require owner/editor approval of exact script and storyboard hashes before any live TTS or image generation.
7. Confirm Charon rights and authorization independently; this memo does not grant voice or provider rights.

## 6. Source URLs

- Library of Congress: https://www.loc.gov/exhibits/scrolls/intr.html
- VanderKam / Oxford Research Encyclopedia: https://academic.oup.com/edited-volume/62249/chapter-abstract/551366799
- Magness / Oxford Research Encyclopedia: https://academic.oup.com/edited-volume/62249/chapter-abstract/551359071
- Jones / SAGE: https://journals.sagepub.com/doi/10.1177/1476993X231185789
- Israel Museum Digital Dead Sea Scrolls: https://dss.collections.imj.org.il/
- Rimon / Israel Museum: https://www.imj.org.il/en/node/6594533

**Final status:** useful desk research has been completed on three accessible pages. None of the six sources is thereby declared ingested or approved in Biblr. The DSS001 script remains blocked on actual Research Store capture, evidence review and editorial approval.

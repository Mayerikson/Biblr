# DSS001 — Supplementary reference reconciliation

**Review date:** 2026-12-17  
**Scope:** resolve the relationship between the 12 URLs cited by the existing script/storyboard and the seven curated source records.  
**Important:** this is a public-page desk review only. It is not Research Store ingestion, source approval, claim approval, or media-rights clearance.

## 1. Decision principle

The seven entries in `SOURCE-MANIFEST.json` are curated source records, not an exhaustive list of every page cited by the script. Several citations are separate pages within the same institutional exhibition or digital collection. They must not be silently treated as already ingested merely because the institution matches.

A page may be:
- a separate evidence-bearing page that should be captured under its own source key;
- a canonical/alternate URL for the same article, after redirect and content identity are checked;
- an object or image record that requires separate asset-rights review;
- an unused citation that should be removed from the final script.

## 2. Public-page checks

| Existing citation | Public inspection | Recommended handling |
|---|---|---|
| Library of Congress `comm.html` | Opens as “The Qumran Community”; explicitly describes competing interpretations of Qumran and the scrolls. | Keep as a separate page-level source record if used to support the Qumran debate. |
| Library of Congress `libr.html` | Opens as “The Qumran Library”; discusses manuscript fragments, composition categories and Hebrew/Aramaic/Greek texts. | Keep as a separate page-level source record if used for corpus diversity and genres. |
| Library of Congress `scr1.html` | Opens as the Psalms Scroll object page; describes 11QPs, its contents, date and find context. | Keep only if the final narration uses the Psalms Scroll as a concrete example; capture this object page separately. |
| Library of Congress `today.html` | Opens as “Two Thousand Years Later”; provides an institutional overview of discovery and modern scholarly interest. | Optional contextual citation; capture separately if retained. |
| Israel Antiquities Authority discovery/publication page on `deadseascrolls.org.il` | Opens as “Discovery and Publication”; includes the initial seven scrolls and the sequence of early discovery events. | Retain as a distinct URL from the existing IAA source record until canonical identity is established; do not assume it is already captured. |
| Israel Museum Great Isaiah Scroll object page `dss.collections.imj.org.il/isaiah` | Direct URL was not accessible to the page inspection tool; the collection landing page is accessible and identifies the Great Isaiah Scroll. | Treat as a primary-object lead; retry capture from the local ingestion environment and verify metadata. |
| Israel Museum Great Isaiah Scroll exhibition PDF | Seven-page institutional exhibition document opened; describes the scroll and its exhibition context, including historic length and material. | Keep as a distinct document source; record page-level locators. Do not treat historical exhibition text as a substitute for the 2026 conservation article. |
| Israel Antiquities Authority conservation page on `iaa-dss.appspot.com` | Opens as “Conservation”; discusses preservation risks, early interventions, digitization and institutional conservation work. | Keep as a distinct evidence source if the conservation section uses it. |
| The Metropolitan Museum of Art jar-and-lid object page | Opens as object 64.26a,b, ceramic jar and lid, dated ca. 2nd century BCE, associated with Qumran Cave 1. The Met states that its Open Access public-domain images may be used without permission or fee. | Keep as an object/visual lead. Verify the exact image asset and its Open Access status before registering it for production. |
| Israel Museum Digital Dead Sea Scrolls landing page | Accessible; lists the Great Isaiah Scroll and other digitized manuscripts. | Existing DSS-SRC-005 covers the landing page; the specific Isaiah object page remains a separate object-level reference. |

## 3. Evidence notes relevant to script revision

### Qumran interpretation
The Library of Congress page explicitly records disagreement about whether Qumran was an Essene settlement, a different kind of site, or whether a single definitive explanation is supported. The script should preserve that uncertainty and avoid presenting one theory as settled.

### Manuscript diversity
The Library of Congress Qumran Library page describes tens of thousands of fragments, almost one thousand compositions, and Hebrew, Aramaic and Greek texts. The unit being counted must be stated carefully: fragments, manuscripts and compositions are not interchangeable.

### Psalms Scroll example
The Library of Congress object page describes the Psalms Scroll as including parts of 41 biblical psalms in a non-canonical sequence and previously unknown hymns. This is a possible concrete example for the diversity section, but only include it if the narrative benefits and the page is captured and reviewed.

### Great Isaiah Scroll
The Israel Museum exhibition PDF presents the traditional 7.34 m length and exhibition context. The separate 2026 conservation article by Hasia Rimon reports a newer measurement near 7.17 m from a tracing. These measurements must be attributed to their respective sources and methods; do not silently replace one with the other or imply that the discrepancy is settled without explanation.

### Conservation
The IAA conservation page describes the risks introduced by removing scrolls from stable cave environments, early adhesive-tape interventions, later treatment efforts, and digitization as a way to reduce physical handling. Distinguish the IAA's institutional account from independent technical studies.

### Jar visual
The Met's jar-and-lid object is a real archaeological artefact associated with Qumran Cave 1. Its object record can support object metadata, but the production asset must be the exact image whose rights status is recorded. Do not generate a synthetic jar and present it as the actual artefact.

## 4. Proposed source-key additions

If the corresponding citation remains in the final script, add these as separately captured records rather than treating the seven current records as covering them:

- `DSS-SRC-008`: Library of Congress — The Qumran Community (`comm.html`).
- `DSS-SRC-009`: Library of Congress — The Qumran Library (`libr.html`).
- `DSS-SRC-010`: Library of Congress — The Psalms Scroll (`scr1.html`).
- `DSS-SRC-011`: Library of Congress — Two Thousand Years Later (`today.html`).
- `DSS-SRC-012`: Israel Antiquities Authority — Discovery and Publication (`deadseascrolls.org.il` URL).
- `DSS-SRC-013`: Israel Museum — Great Isaiah Scroll object page.
- `DSS-SRC-014`: Israel Museum — Great Isaiah Scroll exhibition PDF.
- `DSS-SRC-015`: Israel Antiquities Authority — Conservation (`iaa-dss.appspot.com` URL).
- `DSS-SRC-016`: The Metropolitan Museum of Art — Dead Sea Scroll jar and lid object record.

These are proposed IDs only. Do not insert them into the Research Store or mark them verified until the manifest, local capture report, source IDs, content hashes and human review records exist.

## 5. Next operational steps

1. Decide which of these citations remain necessary after the script's factual claims are mapped to claim IDs.
2. Add only retained records to the manifest and seed register.
3. Update the runbook's expected source-key range and idempotency checks.
4. Back up the existing Biblr SQLite database and execute the bounded manifest ingestion locally.
5. Review each captured source individually and preserve access failures.
6. Verify object-image rights separately from textual source reliability.
7. Revise the script only after evidence IDs and claim reviews are available.

**Current state:** public pages inspected; no local ingestion, no Research Store IDs, no source verification, no claim approval, and no image license approval are asserted by this document.

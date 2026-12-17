---
id: archive-ingestion-strategy
title: Bernard Lonergan Archive Ingestion Strategy
status: working
updated: 2026-12-17
---

# Bernard Lonergan Archive Ingestion Strategy

This document proposes a concrete, repeatable, and legally conservative strategy for identifying, triaging, and ingesting **easily-ingested primary sources authored by Bernard Lonergan** from the Bernard Lonergan Archive (`https://bernardlonergan.com/search/`). It aligns with [`AGENTS.md`](../AGENTS.md), [`docs/METHOD.md`](METHOD.md), [`docs/CONVENTIONS.md`](CONVENTIONS.md), [`corpus/CATALOG.md`](../corpus/CATALOG.md), and [`scripts/README.md`](../scripts/README.md).

**Scope boundary:** This strategy is grounded in respectful public inspection conducted on `2026-12-12` (metadata queries, public UI/sitemap/RSS inspection, and a bounded 5-PDF text-layer probe cleaned up immediately from `/tmp`). **No bulk crawl has been executed.** On `2026-12-12`, the bounded 4+1 Archive Pilot (Section 6.2–6.3; 4 Tier 1A works promoted, `23640DTE070` initially held at `REVIEW_TIER2A`), the **Wave 1 Tier 1A Batch** (Section 6.4; [`corpus/manifests/wave-1.json`](../corpus/manifests/wave-1.json); 23 Tier 1A works promoted, `8630ADTE060` held in Wave 1), the **Wave 2 Tier 1A Batch** (Section 6.5; [`corpus/manifests/wave-2.json`](../corpus/manifests/wave-2.json); 26/26 Tier 1A works promoted, including all 19 1970 BC Institute lectures, 4 1982 LW Q&As, `96000DTE070`, `47501DTE070`, and multilingual re-evaluation of `8630ADTE060`), the **Wave 3 Tier 1A Batch** (Section 6.6; [`corpus/manifests/wave-3.json`](../corpus/manifests/wave-3.json); 19/19 Tier 1A works promoted covering the complete July 1969 Regis College Institute on Method), the **Wave 4 Tier 1A Batch** (Section 6.7; [`corpus/manifests/wave-4.json`](../corpus/manifests/wave-4.json); 14/14 Tier 1A works promoted, completing all 15 sole-Lonergan Fall 1979 Boston College *Method* course transcripts alongside Wave 1's `2966ADTE070`), and the **Bounded 2-SKU Tier 2 QC Pilot** (Section 6.8; [`corpus/manifests/tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json); `23640DTE070` promoted via Tier 2A and `18420DTE050` promoted via Tier 2B via [`scripts/qc_tier2.py`](../scripts/qc_tier2.py)) were executed. On `2026-12-17`, **Tier 2 QC Wave 1** (Section 6.9; [`corpus/manifests/tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json); 7 promoted works—4 `bla_tier2a_qc` and 3 `bla_tier2b_reocr_qc`, for `9` promoted Tier 2A/2B pixel-QC works total) completed all remaining eligible Wave 4–5 typescripts, bringing the indexed corpus to **99 works total** (4 books, 3 essays, 79 lectures/Q&As, 13 archival notes; 95 promoted archival works), with Priority 10 `20510D0E060` remaining queued for `/home/dgk/workspace/lonergan-transcription` handwritten handoff.

---

## 1. Archive Architecture & Access Findings

### 1.1 Platform Stack & Public Endpoints

Live public inspection of `https://bernardlonergan.com` establishes a three-part static + search architecture maintained by the **Marquette Lonergan Project** (Department of Theology, Marquette University):

| Component | Observed Endpoint / Artifact | Observed Details (`2026-12-12`) |
|---|---|---|
| Static website | `https://bernardlonergan.com/` | Hugo (`gohugo.io`) static site (`Even` theme). No login wall, paywall, or CAPTCHA on public pages. |
| Robots policy | `https://bernardlonergan.com/robots.txt` | HTTP 200 (`63` bytes): `User-agent: *` with `Sitemap: https://bernardlonergan.com/sitemap.xml` and no `Disallow` directives. (`search.bernardlonergan.com/robots.txt` returns HTTP 404.) |
| XML Sitemap | `https://bernardlonergan.com/sitemap.xml` | HTTP 200, **`2,573` `<loc>` URLs** total: `2,558` under `/archive` (`2,557` individual item pages + `/archive/` index), `3` `/post`, `3` `/announcement`, and `9` top-level pages. |
| RSS 2.0 feeds | `https://bernardlonergan.com/index.xml` and `/archive/index.xml` | Live Hugo RSS 2.0 feeds reporting recent archive additions (latest observed item: `92240a0e080`, `2025-01-22`). Useful for lightweight incremental monitoring. |
| Search UI | `https://bernardlonergan.com/search/` | React + Searchkit SDK single-page app bundled in `/static/js/main.4b54b4ea.js` (`985,703` bytes). |
| Search JSON API | `https://search.bernardlonergan.com/archive3/_search` | Unauthenticated public **Elasticsearch 7.1.0** (`Lucene 8.0.0`) cluster queried directly by the browser SPA. `/archive3/_mapping` is also readable (HTTP 200). Contains **`2,560` indexed records** (3 more than `sitemap.xml`). |
| Media CDN | `https://media.bernardlonergan.com/media/<media_path>` | Public direct downloads for PDFs (`pdf/<SKU>.pdf`), MP3 audio (`audio/<SKU>.mp3`), and video assets. |
| Absent endpoints | `/index.json`, `/terms/`, `/copyright/` | All return HTTP 404. No OAI-PMH, CSV, or REST export endpoint is exposed beyond Elasticsearch `_search` and Hugo XML feeds. |

### 1.2 Search UI Facets, Query Syntax & Index Schema

Inspection of `/static/js/main.4b54b4ea.js` reveals the exact Searchkit configuration:

- **Full-text query (`MultiMatchQuery`):** Searches `boost`, `sku`, `title`, `transcription`, `description`, and `content`.
- **Sort options:** Only `relevance` (`_score: desc`).
- **Four UI facets (`RefinementSelectFacet`, all multi-select):**
  1. `media_type` ("Media type")
  2. `author` ("Author")
  3. `decade` ("Decade")
  4. `language` ("Language")
- **Browser URL query syntax (`qs` serialization via `stateToRoute` / `routeToState`):**
  ```text
  https://bernardlonergan.com/search/?query=<text>&sort=relevance&size=10&from=0&filters[0][identifier]=author&filters[0][value]=Lonergan%2C%20B.&filters[1][identifier]=media_type&filters[1][value]=PDF&filters[2][identifier]=language&filters[2][value]=English
  ```
- **Elasticsearch `archive3` mapping (22 fields):**
  - `keyword`: `archivalnum`, `author`, `decade`, `language` (array), `media_path`, `media_type`, `page_number`.
  - `text` + `.keyword`: `audio`, `pdf`, `video`, `language1`, `language2`.
  - `text` only: `boost`, `content`, `description`, `pdf_page_title`, `sku`, `title`, `transcription`.
  - `date`: `createdAt`, `publishedAt`, `updatedAt`.
- **Critical schema findings:**
  - `content` and `page_number` are mapped in `archive3`, but **`0` of `2,560` documents populate `content` or `page_number`**. The search index stores **item-level metadata and inline `transcription` text**, *not* page-level extracted PDF body text.
  - `media_type` breakdown across all `2,560` records: **`PDF`: 2,158**, **`Audio`: 386**, **`Video`: 7**, and **`9` video records with no `media_type` / `media_path`** (e.g., `29340V0E070`, `77190V0E070`, `29320V0E070`).

### 1.3 Item Permalink, SKU Anatomy & Observed Catalog Anomalies

- **Item permalink:** `https://bernardlonergan.com/archive/<sku-lowercase>/` (e.g., `https://bernardlonergan.com/archive/85300dte070/`).
- **Direct media URL:** `https://media.bernardlonergan.com/media/<media_path>` where `<media_path>` uses **UPPERCASE** SKUs (e.g., `pdf/85300DTE070.pdf`, `audio/74900A0E070.mp3`).
- **Observed SKU convention (`11` characters, with historical exceptions):**
  - Positions 1–4/5: Archive/tape catalog prefix + variant character (`0` for base item; `A`/`B`/`C` for companion transcriptions, translations, or reverse-side fragments, e.g., `40000DTL040` -> `4000ADTL040`, `5A000DTL040` -> `5A00ADTL040` transcription and `5A00BDTL040` translation).
  - Media/script flags: `D` = Document (PDF), `A` = Audio (MP3), `V` = Video; `T` = Typed/Typeset/Transcription vs. `0` = Handwritten/Audio/Video non-typed original.
  - Language code(s): `E` = English, `L` = Latin, `EL`/`LE` = bilingual English/Latin, `F` = French, `G` = German/Greek, etc.
  - Decade suffix: `030` (1930s) through `080` (1980s).
- **Observed metadata anomalies that any automated client must tolerate:**
  - **Missing `.pdf` suffix in `media_path` (10 records):** e.g., `20470DTE050` has `media_path: "pdf/20470DTE050"` without `.pdf`.
  - **Filename punctuation typo:** `29600A0E070` has `media_path: "audio/29600A0E070,mp3"` (comma instead of dot).
  - **SKU code typos:** `813A0ATE070` has `ATE` despite `media_type: "PDF"`; `34740DTE090` ends in `090` despite `decade: "1980"`; `46600D0EL50` ends in `50` while cataloged in the 1960s.
  - **Dirty facet strings:** `language` includes `"Frendh"` (1), trailing spaces in `language2` (`"German "`, 3), and translation notes placed inside `language1` (`"English translation of 10180DTL030"`, etc., 3 records); `decade` includes `""` (2), `"1950 (and 1960?)"` (1), `"1970 (?)"` (1), and `"1970 and 1980"` (1).

### 1.4 Stated Provenance, Privacy & Copyright Notices

Observed directly on public archive pages and sample items:
- **`/about/project/`:** States that the original papers are **"the property of the Jesuits in English Canada"**, preserved at the **Lonergan Research Institute, Toronto**, cataloged by Robert M. Doran (Trustee of the Bernard Lonergan Estate) and John Dadosky, scanned from microfilms or photocopies, with audio MP3s created by Greg Lauzon.
- **`/privacy/`:** Marquette Lonergan Project privacy notice (notes legacy registration text, though archive pages and PDFs are currently publicly accessible without login; contact `admin@bernardlonergan.com`).
- **Catalog description copyright:** Most `description` fields explicitly end with:
  `Database and descriptions © Copyright 2017 by Robert M. Doran`.
- **In-document copyright notices:** Individual scanned typescripts carry authorial/estate notices (e.g., `23640DTE070` *Insight Revisited* bears `© 1972 by Bernard J. F. Lonergan` on page 1).

No blanket open license (e.g., CC-BY or public-domain dedication) is granted anywhere on `bernardlonergan.com`.

---

## 2. Authorship & Primary-Source Filtering Rules

The `archive3` index spans **67 distinct `author` keyword values** across its `2,560` records (`sum_other_doc_count: 0`). Because the archive also stores correspondence, third-party papers Lonergan read, student notes, and editorial compilations, **naive keyword search without deterministic authorship filtering will contaminate the primary corpus**.

### 2.1 Deterministic `author` Filter Policy

| Category | Exact `author` Values Observed | Record Count | Pipeline Action |
|---|---|---:|---|
| **1. Strict Sole-Lonergan Allowlist** | `"Lonergan, B."` (2,296), `"B. Lonergan"` (12), `"Bernard Lonergan"` (3), `"Lonergan, B"` (1) | **2,312** | **Eligible** for automated format & content triage (`1,913` PDF, `386` Audio, `4` Video, `9` unlinked Video). |
| **2. Joint / Dialogue / Hybrid Quarantine** | `"Crowe, F. and Lonergan, B."` (2), `"Lonergan, B.  Kierans, E."` (2), `"Langevin, G. and Lonergan, B."` (1), `"Lawrence, F. and Lonergan, B."` (1), `"Lonergan et al."` (1), `"Various with BL"` (1), `"Lonergan, B.  Vogelin, E.  Gadamer, H.  Poole, R."` (1) | **9** | **Manual review only.** Admissible *only* if speaker turns are explicitly separated and non-Lonergan speakers are tagged outside Lonergan's direct authorial claims (e.g., `29590DTE070` Q&A Method 79; `32810DTE070` 1969 TMI Interview). |
| **3. Hard-Excluded Hybrid Records** | `"Martin O'Hara/B. Lonergan"` (1, `10034DTE040` student-compiled course notes), `"Lonergan (Plato)"` (1, `71308D0G030` Plato excerpt), `"Lonergan, B (and Aristotle)"` (1, `1800AD0E040` Aristotle index), `"Not give. Notes by BL"` (1, `5900ADTL040` reading notes), `"Pius XII, Pope, quoted by Lonergan"` (1) | **5** | **Exclude** from primary Lonergan text corpus (not standalone authored works by Lonergan). |
| **4. Non-Lonergan & Unknown Denylist** | `"Unknown"` (129), `"unknown"` (2), `"Thomas Aquinas"` (11), `"Bleau, Paulin"` (10), `"P. Hoenen"` (8), `"McShane, P."` (7), `"Lawrence, F."` (5), `"Various"` (5), `"Arrupe, P."` (4), `"Doran, R."` (4), `"Crowe, F.E."` (3), `"Neufeld, K."` (3), `"Komonchak, J."` (2), and 38 single-record non-Lonergan authors | **234** | **Hard-exclude** unconditionally. Never ingest secondary literature, commentaries, external readings, or unattributed items. |

*(Note: Filtering solely on `"Bernard Lonergan"` would miss `2,309` of `2,312` sole-authored records—only 3 recent 1978 Macroeconomics MP3 uploads use `"Bernard Lonergan"`. Automated queries MUST match all four normalized allowlist strings.)*

### 2.2 Content & Textual-Stratum Filtering Rules

Even inside the 2,312 sole-Lonergan records, five secondary content rules are mandatory:

1. **Q&A and Interview Transcripts (`Q:` / `A:` Stratum Discipline):**
   - *Rule:* Admissible as primary sources when verbatim recordings or Lonergan's own typed replies exist (e.g., `94700DTE070` *Interview on Mathematics*, `43200DTE060` *Q&A following Dimensions of Meaning*, `84900DTE070`–`85400DTE070` 1975 LW Q&As, `91800DTE070` 1977 LW Q&A).
   - *Stratum rule:* Preserve verbatim speaker markers (`Q:` / `A:` or `[Questioner]` / `[Lonergan]`) in `body`, place transcriber/editor banners (`Newly typed version RD March 16, 2014`, session dates, archive call numbers) into a separate `editors_preface` / `frontmatter` zone, and prohibit attributing interviewer/questioner premises to Lonergan in interpretations.
2. **Student-Compiled Notes vs. Verbatim Transcripts:**
   - *Rule:* Reject items whose `description` indicates student reconstruction rather than Lonergan's pen or taped voice (e.g., `10034DTE040`, where the catalog explicitly notes *"There do not seem to be extant notes from Lonergan's own pen"*). Require positive catalog provenance (`BL's typescript`, `BL's lecture notes`, `transcription of the audio recording`).
3. **Verbatim Transcriptions vs. Editorial Variant Collations:**
   - *Rule:* Among the `545` sole-Lonergan items with non-empty `transcription` fields, `358` are short cross-references (`< 500` chars, e.g., `"Corresponds to CWL 17 pp. 119-39"` or `"A transcription appears in 4000ADTL040"`), while `187` contain `>= 500` chars (`91` in English). Some long `transcription` entries are verbatim Lonergan text (e.g., `9A000D0E040`, `38100DTE050`), whereas others are **Doran's editorial collation notes** comparing printed vs. typescript variants (e.g., `42100DTE050` using `pt 748, l. 7 (ts 28): ts: ...`). Automated ingestion must detect collation patterns (`\bpt\s+\d+,\s*l\.` / `ts\s+\d+`) and route editorial collations to `editorial_notes` or reject them from `body`.
4. **Language & Translation Strata:**
   - *Rule:* Prioritize English-primary records (`1,490` of `1,913` sole-Lonergan PDFs) for initial waves. Exclude or defer Latin-only treatises (`588` PDFs) until dedicated Latin indexing is planned. Whenever an English record is a **third-party translation** of a Latin Lonergan text (e.g., `1750ADTE040`, *"An English translation by Michael G. Shields of 17500DTL040"*), tag it explicitly in metadata (`translation_of`, `translator`) so interpretive work never mistakes translator wording for Lonergan's original English.
5. **Deduplication Against `corpus/books/` & CWL Overlap Tracking:**
   - *Rule:* **Exclude from routine ingestion** archival publisher's typescripts and chapter drafts that duplicate the four works already in `corpus/books/`—specifically:
     - *Insight* chapter/epilogue typescripts (`37300DTE050`, `42100DTE050`, `40200DTE050`, `42000DTE050`),
     - *Method in Theology* publisher's typescripts (`79000DTE070`–`79500DTE070`),
     - *An Essay in Circulation Analysis* manuscript (`34450DTE070`, basis of `cwl-15-macroeconomic-dynamics`).
     *(Deleted fragments like `38100DTE050` or `35100DTE050` may still be ingested selectively if explicitly labeled as pre-publication draft witnesses, never conflated with the published CWL text.)*
   - *CWL correspondence tracking:* Roughly `130` sole-Lonergan records explicitly reference `Collected Works` / `CWL` in their descriptions (most frequently CWL 4, 5, 6, 13, 16, 17, 18, 20, 21, 25—none of which are yet locally ingested per [`corpus/CATALOG.md`](../corpus/CATALOG.md)). Archival versions of those lectures/essays remain high-value targets for our workspace *provided* catalog metadata explicitly records the archive witness provenance (e.g., `1975 Lonergan Workshop lecture transcription; later published in CWL 16 [not yet locally ingested]`) and never fabricates CWL page numbers.

---

## 3. "Easily-Ingested" Format Tiering & Triage

### 3.1 Empirical 5-PDF Probe Results (`2026-12-12`)

To establish objective extraction gates rather than guessing from catalog descriptions, five representative sole-Lonergan English PDFs were downloaded to a temporary directory, inspected with `pdfinfo`, `pdffonts`, and `pdftotext`, and immediately deleted:

| SKU | Title | Bytes | Pages | KB/pg | `pdfinfo` Creator / Producer | `pdffonts` Signature | Non-WS Chars/pg | Alpha Ratio | Empirical Text Fidelity | Assigned Tier |
|---|---|---:|---:|---:|---|---|---:|---:|---|---|
| `94700DTE070` | *Interview on Mathematics - Transcript* | 256,318 | 12 | 21.4 | `Microsoft® Word 2013` | Embedded TrueType / CID `Times New Roman` | 1,945.2 | 0.934 | **Pristine.** Zero OCR errors; crisp `Q:`/`A:` turns and 7-line RD header. | **Tier 1A** |
| `85300DTE070` | *Healing and Creating in History transcription* | 100,332 | 7 | 14.3 | `Microsoft® Office Word 2007` | Embedded TrueType / CID `Times New Roman` | 3,128.7 | 0.971 | **Pristine.** Zero OCR errors; clean paragraphs with `\x0c<page>` breaks. | **Tier 1A** |
| `87100DTE070` | *The Ongoing Genesis of Methods* | 67,671 | 16 | 4.2 | `Microsoft Word - 87100DTE070.doc` / `ScanSoft PDF Create! 6` | Embedded TrueType `TimesNewRoman` | 3,046.9 | 0.976 | **Pristine.** Zero OCR errors; ~9,420 words in 68 KB. | **Tier 1A** |
| `23640DTE070` | *Insight Revisited* | 544,394 | 15 | 36.3 | *(empty)* / `ScanSoft OmniPage 16` | Unembedded Type 1 (`Courier`, `Times-Roman`, `Helvetica`) | 1,748.5 | 0.941 | **Mostly readable (~98%+), but OCR drift present:** `©` -> `0`, `Lonergan` -> `Loriergan`, `.::authors`, margin noise `47 '\n)`. | **Tier 2A** |
| `18420DTE050` | *General Character of Mathematical Logic* | 214,608 | 5 | 42.9 | *(empty)* / `ScanSoft OmniPage 16` | Unembedded Type 1 (`Helvetica`, `Times-Bold`, `Courier`) | 1,811.4 | 0.964 | **Severely corrupted despite 0 weird chars:** `A.`/`B.`/`1.` -> `Ao`/`Bo`/`10`; periods -> `°` (`attempted°`); garbled words (`DesamtaaLlangli`, `Auroadh`, `Pretechinicalt`, `skilled torkors`, `series of Wes`). | **Tier 2B** |

**Key empirical takeaway:**
1. **No `.doc`/`.docx`, `.rtf`, or `.epub` files are served on `bernardlonergan.com`** (despite `/about/project/` mentioning Word files). Instead, Doran's and Marquette's Word transcriptions were exported to **born-digital PDFs** (`Microsoft Word` / `PDF Create!`), which extract with 100% accuracy via `pdftotext`.
2. **Naive character-set / alpha-ratio checks FAIL to catch severe `ScanSoft OmniPage 16` corruption.** `18420DTE050` scored `0.964` alpha-word ratio and `0` weird characters while mangling section headings and technical terms. **`pdfinfo` (`Creator`/`Producer`) + `pdffonts` (`emb=yes` TrueType/CID vs. unembedded Type 1) is the primary deterministic fork**, backed by English dictionary out-of-vocabulary (OOV) and OCR-artifact checks.

### 3.2 Operational Format Tiers

| Tier | Format & Provenance Signature | Ingestion Ease & Fidelity | Automated Triage Rule |
|---|---|---|---|
| **Tier 1A-PDF** | **Born-digital Word-exported PDFs** (retyped lectures, workshops, interviews, Q&A transcripts; mostly `TC` / `BC70` / `DTE` SKUs). | **Highest yield / zero OCR.** Instant `pdftotext` extraction; requires only deterministic page-number stripping and `editorial_header`/`body` zoning. | `Creator`/`Producer` matches `Microsoft.*Word|PDF Create!|Writer|Acrobat Distiller` (excluding `OmniPage`), embedded TrueType/CID fonts present, `>= 500` non-ws chars/page, OOV rate `< 3%`, zero `°`/garble patterns. |
| **Tier 1A-HTML** | **Verbatim inline `transcription` text** on `/archive/<sku>/` and `archive3` (`187` sole-Lonergan records `>= 500` chars; `91` in English). | **Highest yield / zero OCR.** Direct HTML-entity unescaping (`&nbsp;`, `&ldquo;`, etc.), no PDF parsing needed. | `len(transcription.strip()) >= 500`, sole-Lonergan allowlist, passes non-collation check (no `pt \d+, l\.` editorial-apparatus signature). |
| **Tier 2A** | **Clean 1960s–1980s typed scans with `ScanSoft OmniPage 16` OCR** (e.g., `23640DTE070` *Insight Revisited*, `28690DTE070` *Natural Right*). | **Moderate effort.** Clean base scan, ~98%+ OCR accuracy, but requires automated OOV/proper-noun flagging + light proofread or modern re-OCR pass before promotion to `body`. | `Producer` matches `OmniPage` (or unembedded Type 1 overlay), `chars/pg >= 800`, dictionary OOV rate `2%–6%`, low punctuation-substitution count (`°` count `< 2/page`). |
| **Tier 2B** | **Degraded 1940s–1950s typewriter/mimeograph/microfilm scans with `OmniPage 16` OCR** (e.g., `18420DTE050` *Mathematical Logic*). | **Higher effort.** Embedded text layer is unsafe for direct citation; must be re-OCR'd from page rasters (`pdftoppm` + modern OCR/VLM) and verified against scans. | `Producer` matches `OmniPage`, OOV rate `> 6%` OR OCR-corruption markers (`[a-z]°`, `^(Ao|Bo|10)\s+[A-Z]`, frequent `rn`/`m` or consonant-cluster garble). **Auto-blocked from direct ingestion.** |
| **Tier 3 (Out of Scope)** | **Handwritten manuscript scans** (`D0` SKUs: `327` sole-Lonergan PDFs, `~307` tagged `handwritten`; image-only scans like `18450D0E050`) and **Audio/Video-only recordings** (`386` MP3s + `13` videos lacking transcripts, including `24` Macroeconomics lecture MP3s). | **Out of scope for easy text ingestion.** | `media_type in {"Audio", "Video"}` OR `chars/pg < 100` (image-only PDF) OR `handwritten` without verified inline transcription. **Route handwritten scans to `/home/dgk/workspace/lonergan-transcription`; route audio to a future ASR pipeline.** |

---

## 4. Prioritized Candidate Acquisition Waves

The following five waves target **verified sole-Lonergan primary items** on `bernardlonergan.com` that directly extend our four-book corpus (`cwl-02-verbum`, `cwl-03-insight`, `cwl-15-macroeconomic-dynamics`, `method-in-theology-1973`) and reinforce active workspace vertical slices ([`interpretations/implicit-definition-and-pure-conjugates.md`](../interpretations/implicit-definition-and-pure-conjugates.md), [`interpretations/cognitional-structure-and-verbum.md`](../interpretations/cognitional-structure-and-verbum.md), [`correlations/cognitional-structure-and-frontier-ai.md`](../correlations/cognitional-structure-and-frontier-ai.md), [`interpretations/macroeconomic-circulation-analysis.md`](../interpretations/macroeconomic-circulation-analysis.md), [`interpretations/bias-decline-and-healing-in-history.md`](../interpretations/bias-decline-and-healing-in-history.md), and [`phenomena/ai-capex-cycle-and-financialization.md`](../phenomena/ai-capex-cycle-and-financialization.md)).

### Wave 1 — Born-Digital Lecture & Interview Transcripts (Tier 1A-PDF — **100% Ingested**)

*Status (`2026-12-12`): All 6 Wave 1 candidates are now promoted and indexed (`85300DTE070`, `87100DTE070`, and `94700DTE070` in [`pilot-v1.json`](../corpus/manifests/pilot-v1.json); `86700DTE070`, `86900DTE070`, and `99100DTE080` in [`wave-1.json`](../corpus/manifests/wave-1.json)), alongside `814A0DTE070` (*Sacralization and Secularization*, June 20, 1974) added in Wave 1.*

| SKU | Archival Ref / Date | Title | Permalink | Workspace Alignment |
|---|---|---|---|---|
| `85300DTE070` | `TC 853 A&b` (June 19, 1975) | *Healing and Creating in History transcription* *(probed: Tier 1A)* | `https://bernardlonergan.com/archive/85300dte070/` | Directly anchors two-vector history (creating from below / healing from above) for [`bias-decline-and-healing-in-history.md`](../interpretations/bias-decline-and-healing-in-history.md). |
| `87100DTE070` | `TC 871 A&B` (March 4, 1976) | *The Ongoing Genesis of Methods* *(Mathers Lecture 3; probed: Tier 1A)* | `https://bernardlonergan.com/archive/87100dte070/` | Extends `cwl-03-insight` and `method-in-theology-1973` on evolving scientific, scholarly, and philosophical methods. |
| `86700DTE070` | `TC 867 A&B` (March 2, 1976) | *Religious Experience Transcription* *(Mathers Lecture 1)* | `https://bernardlonergan.com/archive/86700dte070/` | Completes the 1976 Mathers trilogy alongside `86900DTE070` and `87100DTE070`. |
| `86900DTE070` | `TC 869 A&B` (March 3, 1976) | *Religious Knowledge Transcription* *(Mathers Lecture 2)* | `https://bernardlonergan.com/archive/86900dte070/` | Connects interiority, value, and knowledge across late Lonergan. |
| `94700DTE070` | `A947` (Aug 30, 1976) | *Interview on Mathematics - Transcript* *(Paul Manning; probed: Tier 1A)* | `https://bernardlonergan.com/archive/94700dte070/` | Primary biographical/methodological witness on Lonergan's mathematical training and formal reasoning for Slice 1. |
| `99100DTE080` | `TC 991` (1980s) | *Transcript of excerpt from Morfin Interview* | `https://bernardlonergan.com/archive/99100dte080/` | Late-career retrospective interview clarifying methodological shifts. |

### Wave 2 — Lonergan Workshop & Institute Q&A / Course Transcripts (Tier 1A-PDF — **100% Ingested**)

*Status (`2026-12-12`): All 14 Q&A transcripts in rows 1–5 (`43200DTE060`, `91800DTE070`, 1974 LW Q&As 1–5 including `813A0ATE070`, 1975 LW Q&As 1/2/4/5, and 1979 BC Q&As `96300DTE070`, `96400DTE070`, `2966ADTE070`) were promoted via [`wave-1.json`](../corpus/manifests/wave-1.json). The complete 19-part 1970 Boston College Institute series (`591BCDTE070`–`609BCDTE070`, 19/19 promoted), 4/4 1982 LW Q&As (`9991ADTE080`–`9993BDTE080`), `96000DTE070` (*Response to William Dych*), `47501DTE070` (*Interview with William Ryan*), and multilingual re-evaluation of `8630ADTE060` (*History*, Georgetown Institute Notes) were promoted and indexed via [`wave-2.json`](../corpus/manifests/wave-2.json). Subsequently, the complete 19-part July 1969 Regis College Institute on Method series (`51500DTE060`–`533R0DTE060`, 19/19 promoted) was ingested via [`wave-3.json`](../corpus/manifests/wave-3.json), and the remaining 14 Fall 1979 Boston College *Method* course transcripts (`2958ADTE070`–`1910ADTE070`, 14/14 promoted, completing 15/15 with Wave 1's `2966ADTE070`) were ingested via [`wave-4.json`](../corpus/manifests/wave-4.json).*

| SKU(s) | Archival Ref / Date | Title / Series | Permalink(s) | Workspace Alignment |
|---|---|---|---|---|
| `43200DTE060` | `A525b` (1965) | *Q&A following Dimensions of Meaning Marquette transcript* | `https://bernardlonergan.com/archive/43200dte060/` | Clarifies meaning, classical vs. modern control of meaning, and transition toward `method-in-theology-1973`. |
| `91800DTE070` | `TC 918 A` (1977) | *Transposition Q&A following 'Natural Right' LW 1977* | `https://bernardlonergan.com/archive/91800dte070/` | Direct Q&A elaboration on historicity, dialectic, and natural right. |
| `809A0DTE070`, `810A0DTE070`, `812A0DTE070`, `815A0DTE070` | `TC 809–815` (June 1974) | *1974 Lonergan Workshop Q&A Sessions 1–3, 5* *(plus `813A0ATE070` Q&A 4)* | `https://bernardlonergan.com/archive/809a0dte070/` (etc.) | Post-*Method* clarifications on cognitional theory, bias, economics, and dialectics. |
| `84900DTE070`, `85000DTE070`, `85200DTE070`, `85400DTE070` | `TC 849–854` (June 1975) | *1975 Lonergan Workshop Q&A Sessions 1, 2, 4, 5* | `https://bernardlonergan.com/archive/84900dte070/` (etc.) | Contemporaneous with *Healing and Creating in History* (`85300DTE070`). |
| `96300DTE070`, `96400DTE070`, `2966ADTE070` | `TC 963–964`, `966_M10A` (1979) | *1979 LW Q&As 1–2 & 1979 Method Course Q&A* | `https://bernardlonergan.com/archive/96300dte070/` (etc.) | Late Boston College clarifications on method and praxis. |
| `591BCDTE070`–`609BCDTE070` | `BC70-1A`..`10B` (June 1970) | *1970 Boston College Institute on Method in Theology* *(19/19 promoted in Wave 2)* | `https://bernardlonergan.com/archive/591bcdte070/` (etc.) | Pre-publication spoken exposition of `method-in-theology-1973` drafts. |

### Wave 3 — Inline Plain-Text Archival Notes & Early Fragments (Tier 1A-HTML — **100% Ingested**)

*Status (`2026-12-12`): All 5 Wave 3 inline archival notes are now promoted and indexed (`9A000D0E040` in [`pilot-v1.json`](../corpus/manifests/pilot-v1.json); `52700DTEL60`, `472A0DTE060`, `35100DTE050`, and `38100DTE050` in [`wave-1.json`](../corpus/manifests/wave-1.json)). Both 1960s Georgetown Institute PDF notes are now promoted as `PASS_TIER1A`: `8730ADTE060` (*Mediation*) in Wave 1 and `8630ADTE060` (*History*, held in Wave 1 due to multi-page German historical-theology quotations) in Wave 2 under the multilingual born-digital gate.*

| SKU | Archival Ref / Date | Title | Inline Chars | Permalink | Workspace Alignment |
|---|---|---|---:|---|---|
| `9A000D0E040` | `A9a` (1940s) | *Types of Economic Law* | 2,583 | `https://bernardlonergan.com/archive/9a000d0e040/` | Distinguishes antecedent, functional, and technical economic laws—directly enriches [`macroeconomic-circulation-analysis.md`](../interpretations/macroeconomic-circulation-analysis.md). |
| `52700DTEL60` | `A527` (1960s) | *Two Apprehensions of Man (Method in Theology)* | 11,110 | `https://bernardlonergan.com/archive/52700dtel60/` | Early *Method* anthropology and consciousness draft. |
| `472A0DTE060` | `A472a V72` (1960s) | *Method in theology -- internal problem: Rejected page* | 5,664 | `https://bernardlonergan.com/archive/472a0dte060/` | Pre-breakthrough methodological framing. |
| `35100DTE050` | `A351` (1950s) | *Practical value of INSIGHT, fragment* | 5,600 | `https://bernardlonergan.com/archive/35100dte050/` | Earlier draft of *Insight*'s practical value (tag as pre-publication witness). |
| `38100DTE050` | `A381` (1950s) | *Insight Chapter 10 Section 8 fragment that was deleted* | 18,229 | `https://bernardlonergan.com/archive/38100dte050/` | Deleted 1953 *Insight* Ch. 10 §8 material on reflective understanding (tag as deleted draft witness). |

### Wave 4 — Standalone Essays & Late Economics Notes (Tier 2A/2B Pixel-QC — **6/6 Promoted**)

*Status (`2026-12-17`): All 6 Wave 4 SKUs are now promoted and indexed via [`scripts/qc_tier2.py`](../scripts/qc_tier2.py) ([`docs/TIER2_OCR_QC_WORKFLOW.md`](TIER2_OCR_QC_WORKFLOW.md)). `23640DTE070` (*Insight Revisited*) was promoted in [`corpus/manifests/tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json) (Section 6.8); `28690DTE070`, `23680DTE070`, `34930DTE070`, and `33980DTE080` were promoted via Tier 2A (`bla_tier2a_qc`) and `13120DTE070` was empirically re-triaged to `corpus/notes/` + Tier 2B (`bla_tier2b_reocr_qc`) in [`corpus/manifests/tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json) (Section 6.9).*

| SKU | Archival Ref / Date | Title | Permalink | Workspace Alignment |
|---|---|---|---|---|
| `23640DTE070` | `A2364` (1972/1973) | *Insight Revisited* *(15 pp.; **Promoted**, `bla_tier2a_qc`)* | `https://bernardlonergan.com/archive/23640dte070/` | Lonergan's own retrospective bridge from `cwl-03-insight` to `method-in-theology-1973`. |
| `28690DTE070` | `A2869` (1977) | *Natural Right and Historical Mindedness - typescript* *(20 pp.; **Promoted**, `bla_tier2a_qc`)* | `https://bernardlonergan.com/archive/28690dte070/` | Core late essay on historicity, progress, and collective responsibility. |
| `23680DTE070` | `A2368` (1970s) | *Dialectic of Authority corrected* *(9 pp.; **Promoted**, `bla_tier2a_qc`)* | `https://bernardlonergan.com/archive/23680dte070/` | Authenticity vs. institutional power—extends Slice 2 bias/decline analyses. |
| `34930DTE070` | `A3493` (Spring 1979) | *Intro to 1979 Macroeconomics course* *(4 pp.; **Promoted**, `bla_tier2a_qc`)* | `https://bernardlonergan.com/archive/34930dte070/` | Situates circulation analysis within the dialectic of history. |
| `33980DTE080` | `A3398` (1980) | *references for integration of Circulation Analysis with GPKE* *(3 pp.; **Promoted**, `bla_tier2a_qc`)* | `https://bernardlonergan.com/archive/33980dte080/` | Maps Lonergan's own cross-references between 1944/1980 circulation drafts and `cwl-15-macroeconomic-dynamics`. |
| `13120DTE070` | `A1312` (1970s) | *Functional Specialties 1312* *(Dublin lecture notes, 6 pp.; **Promoted**, re-triaged to `corpus/notes/` + `bla_tier2b_reocr_qc`)* | `https://bernardlonergan.com/archive/13120dte070/` | Concise typed lecture outline of functional specialization. |

*(Economics coverage note: Live `archive3` aggregation confirms that among `45` sole-Lonergan records with `Macroeconomics`/`Economic`/`Circulation` in the title, **`24` are Audio-only MP3s**—including the 1978–1983 Boston College lectures such as `92220A0E080`–`92240A0E080`—and **`21` are PDFs** covering 1940s circulation drafts, fragments, and 1978–1980 course syllabi/reading notes. Until an audio-ASR workflow exists, text-based economics expansion draws from `9A000D0E040`, `34930DTE070`, `33980DTE080`, and future ingestion of CWL 21.)*

### Wave 5 — Mathematical Logic & Formal Systems Notes (Tier 2B: Pixel-Grounded Re-OCR — **3/3 Eligible Promoted**)

*Status (`2026-12-17`): All 3 eligible typed 1957 mathematical-logic notes are now promoted and indexed via [`scripts/qc_tier2.py`](../scripts/qc_tier2.py) ([`docs/TIER2_OCR_QC_WORKFLOW.md`](TIER2_OCR_QC_WORKFLOW.md)): `18420DTE050` in [`corpus/manifests/tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json) (Section 6.8), and `18440DTE050` and `18430DTE050` (witness-independent) in [`corpus/manifests/tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json) (Section 6.9). Priority 10 `20510D0E060` remains queued for Tier 3 handwritten handoff to `/home/dgk/workspace/lonergan-transcription`.*

| SKU | Archival Ref / Date | Title | Permalink | Workspace Alignment |
|---|---|---|---|---|
| `18420DTE050` | `A1842` (1957) | *General Character of Mathematical Logic* *(5 pp.; **Promoted**, `bla_tier2b_reocr_qc`)* | `https://bernardlonergan.com/archive/18420dte050/` | Foundational for formal-systems/AI correlations (`correlations/cognitional-structure-and-frontier-ai.md`); transcribed via banded pixel-grounded re-OCR + independent Pass 2 audit. |
| `18440DTE050` | `A1844` (1957) | *The development of mathematical Logic* *(3 pp.; **Promoted**, `bla_tier2b_reocr_qc`)* | `https://bernardlonergan.com/archive/18440dte050/` | Second 1957 Boston College lecture note; witness-independent from `18430DTE050`. |
| `18430DTE050` | `A1843` (1957) | *Notes for last four days of lectures on mathematical logic* *(17 pp.; **Promoted**, `bla_tier2b_reocr_qc`)* | `https://bernardlonergan.com/archive/18430dte050/` | Covers Gödel, formalization, and limits of deductive systems; 660/660 lines audited via banded pixel-grounded re-OCR + independent Pass 2 audit. |
| `20510D0E060` | `A2051` (1960s) | *Notes on Lorenzen's logic* *(5 pp., mixed typed & script; **Queued Handoff**)* | `https://bernardlonergan.com/archive/20510d0e060/` | Operative logic notes; remains queued for `/home/dgk/workspace/lonergan-transcription` handwritten handoff. |

---

## 5. Repeatable, Respectful Ingestion Pipeline & Repo Integration Design

### 5.1 End-to-End 5-Stage Pipeline

```text
Stage 1: Discovery & Manifest      (bounded ES archive3 query + RSS poll -> corpus/manifests/<wave>.json)
         |
         v
Stage 2: Polite Fetch & Raw Stage  (1 req/s, single-threaded -> gitignored corpus/_raw/bla/<SKU>.pdf + SHA-256)
         |
         v
Stage 3: Automated Quality Gate    (pdfinfo + pdffonts + pdftotext + OOV/garble checks -> PASS_1A / QC_2A / REOCR_2B / REJECT_3)
         |
         v
Stage 4: Deterministic Normalize   (UTF-8 LF/CRLF normalization, page-marker cleanup, editorial/body zoning -> corpus/{essays,lectures,notes}/)
         |
         v
Stage 5: Catalog, Index & Verify   (corpus/CATALOG.md + scripts/index_corpus.py --write + cite.py + unittest)
```

#### Stage 1 — Manifest Discovery & Incremental Change Tracking
- Query `https://search.bernardlonergan.com/archive3/_search` using bounded, filter-restricted JSON payloads (`author` in the 4-string allowlist, `media_type == "PDF"`, target `language`/`decade`/topic) rather than scraping all `2,557` HTML pages.
- Normalize `media_path` anomalies at manifest generation time (append `.pdf` when `media_type == "PDF"` and extension is missing, flagging anomalies in the manifest for HEAD verification).
- Track new archive uploads incrementally via `https://bernardlonergan.com/archive/index.xml` (comparing `<guid>` SKUs against local manifests).
- **Manifest schema (`corpus/manifests/<wave>.json` — tracked in Git, metadata-only):** Store `sku`, `corpus_id`, `collection` (`essays` | `lectures` | `notes`), `title`, `author_raw`, `archivalnum`, `decade`, `languages`, `archive_url`, `media_url`, `source_mode` (`pdf` | `inline_transcription`), `cwl_correspondence` (if known), `license_status` (`copyrighted_local_only`), and `ingest_status`. **Never copy Doran's full copyrighted `description` prose verbatim into Git-tracked manifests**; write brief original provenance notes instead.

#### Stage 2 — Respectful Fetch & Immutable Raw Staging
- **Rate limits & etiquette:** Single-threaded (`concurrency = 1`), minimum `1.0–2.0s` delay between HTTP requests, descriptive `User-Agent` identifying scholarly research use, honor `robots.txt` and `Retry-After` headers, exponential backoff on transient 5xx, and **immediate hard-stop** on HTTP 401/403/429 persistent blocks or any anti-bot/CAPTCHA challenge.
- **Immutable raw cache:** Store downloaded PDFs untouched in gitignored `corpus/_raw/bla/<SKU>.pdf` alongside a local receipt JSON (`retrieved_utc`, `http_status`, `content_type`, `etag`, `last_modified`, `raw_bytes`, `raw_sha256`). Treat raw PDFs as read-only inputs.

#### Stage 3 — Automated Text-Layer Quality Gates
Before any file enters `corpus/{essays,lectures,notes}/`, an automated validator (`scripts/probe_archive_pdf.py`, proposed) computes six deterministic metrics via `pdfinfo`, `pdffonts`, and `pdftotext`:

| Gate Check | `PASS_TIER1A` (Auto-Eligible) | `REVIEW_TIER2A` (Light QC) | `REOCR_TIER2B` / `REJECT_TIER3` |
|---|---|---|---|
| PDF Producer / Creator | Born-digital (`Microsoft.*Word`, `PDF Create!`, etc.) & NOT `OmniPage` | `ScanSoft OmniPage` (or scanned PDF with hidden OCR layer) | No text layer / image-only |
| Font embedding (`pdffonts`) | Embedded TrueType / CID TrueType (`emb=yes` or Word TrueType) | Unembedded standard Type 1 overlay (`emb=no`) | Zero fonts listed |
| Text density | `>= 500` non-ws chars/page (ex. short cover/title page) | `>= 500` non-ws chars/page | `< 100` non-ws chars/page (`REJECT_TIER3`) |
| Empty-page ratio | `<= 10%` of pages have `< 50` non-ws chars | `<= 15%` | `> 25%` |
| Dictionary OOV rate (English word list, excl. proper nouns/Latin) | `< 3.0%` | `3.0% – 6.0%` | `> 6.0%` (`REOCR_TIER2B`) |
| OmniPage artifact score (`[a-z]°`, `^(Ao\|Bo\|10)\s+[A-Z]`, `\uFFFD`, control chars) | `0` hits | `<= 2` hits total | `> 2` hits or `>= 1` per 2 pages (`REOCR_TIER2B`) |

For **Tier 1A-HTML** inline transcriptions, apply an equivalent gate: `len(text) >= 500`, clean HTML unescaping, and rejection of Doran collation-note signatures (`\bpt\s+\d+,\s*l\.` / `\(ts\s+\d+\)`).

#### Stage 4 — Canonical Plain-Text Normalization & Stratum Separation
- **Tier 1A-PDF (`pdftotext` -> `.txt`):**
  - Extract UTF-8 text via `pdftotext` (no layout-column reflow unless multi-column detected).
  - Strip standalone form-feed page-number headers/footers (`\x0c\d+\n`) deterministically *or* preserve inline `[p. N]` markers only if explicitly documented in `corpus/CATALOG.md` (preferred default: remove bare `\x0c` control characters and standalone running page numbers so line citations remain clean, while recording original PDF page count in `CATALOG.md`).
  - Prepend a **strictly delimited local provenance header** (or keep raw extracted editorial banner untouched in `frontmatter`/`editors_preface` zone) so `scripts/index_corpus.py` cleanly separates editorial/transcriber headers from Lonergan's `body` text.
  - **Never silently alter Lonergan's words.** Once written into `corpus/{essays,lectures,notes}/`, treat the `.txt` file as **read-only**, identical to `corpus/books/`.
- **Tier 1A-HTML (`transcription` -> `.txt`):**
  - Unescape HTML entities (`html.unescape`), convert `<br>`/`<p>` to newlines, normalize `\xa0` non-breaking spaces to ASCII spaces, strip trailing whitespace, and zone any initial archive call-number/editorial preamble (`The item reads as follows:`) into `frontmatter` / `editors_preface`.

### 5.2 Storage Layout & Public-Repository Copyright Hygiene

Because `somebloke1/lonergan` is a **public GitHub repository**, copyrighted primary texts MUST NEVER be committed to Git. Align the storage layout directly with [`AGENTS.md`](../AGENTS.md) and [`corpus/CATALOG.md`](../corpus/CATALOG.md):

| Directory | Contents | Git Tracking Policy |
|---|---|---|
| `corpus/books/` | Existing 4 full-length books (read-only) | **Gitignored** (already in [`.gitignore`](../.gitignore)) |
| `corpus/essays/` | Standalone papers & essays (e.g., `bla-23640dte070-insight-revisited.txt`) | **MUST add to `.gitignore` before ingestion** |
| `corpus/lectures/` | Lecture, workshop, interview, and Q&A transcripts (e.g., `bla-85300dte070-healing-and-creating-in-history.txt`) | **MUST add to `.gitignore` before ingestion** |
| `corpus/notes/` | Archival course outlines, fragments, and short notes (e.g., `bla-9a000d0e040-types-of-economic-law.txt`) | **MUST add to `.gitignore` before ingestion** |
| `corpus/_raw/` | Unmodified downloaded archive PDFs & fetch receipts | **MUST add to `.gitignore` before ingestion** |
| `corpus/manifests/` | Metadata-only acquisition manifests (SKUs, URLs, tiers, SHA-256s; no full texts or Doran descriptions) | **Tracked in Git** |
| `corpus/CATALOG.md` & `corpus/structure.json` | Human catalog + machine-readable structural/checksum index | **Tracked in Git** |

**Canonical archival ID naming convention:**
```text
bla-<sku-lowercase>-<short-kebab-slug>
```
Examples:
- `bla-85300dte070-healing-and-creating-in-history` -> `corpus/lectures/bla-85300dte070-healing-and-creating-in-history.txt`
- `bla-87100dte070-ongoing-genesis-of-methods` -> `corpus/lectures/bla-87100dte070-ongoing-genesis-of-methods.txt`
- `bla-94700dte070-interview-on-mathematics` -> `corpus/lectures/bla-94700dte070-interview-on-mathematics.txt`
- `bla-9a000d0e040-types-of-economic-law` -> `corpus/notes/bla-9a000d0e040-types-of-economic-law.txt`

This pattern matches `^[a-z0-9-]+$` (so it is immediately compatible with `COLON_REF_RE` in [`scripts/cite.py`](../scripts/cite.py)), embeds the immutable archive SKU for collision-free uniqueness, and remains human-readable in citations such as `bla-85300dte070-healing-and-creating-in-history:L15-L28`.

### 5.3 Concrete Repo Integration & Tooling Extension Points

Based on direct inspection of [`scripts/index_corpus.py`](../scripts/index_corpus.py), [`scripts/cite.py`](../scripts/cite.py), and [`tests/test_corpus_tools.py`](../tests/test_corpus_tools.py), minimal backward-compatible extensions are required before running the first pilot:

1. **[`.gitignore`](../.gitignore):**
   - Extend the copyrighted-text ignore block to cover `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`, and `corpus/_raw/` *before* any file is fetched or written locally.
2. **[`corpus/CATALOG.md`](../corpus/CATALOG.md):**
   - Add sections `## Essays (corpus/essays/)`, `## Lectures & Q&As (corpus/lectures/)`, and `## Archival Notes (corpus/notes/)` with columns: `File`, `Work`, `Archive SKU / Ref`, `Date / Venue`, `Tier`, `Bytes`, `Lines`, `Words`, `SHA-256`.
   - Record raw PDF SHA-256, `pdfinfo` Producer/Creator, extraction method (`pdftotext` vs. inline HTML), speaker/stratum notes, and any known uningested CWL volume correspondence in the Edition & Ingestion Notes section.
3. **[`scripts/index_corpus.py`](../scripts/index_corpus.py) & [`corpus/structure.json`](../corpus/structure.json) (Schema v2, backward-compatible):**
   - Currently `index_corpus.py` hardcodes `BOOK_SPECS` and resolves `corpus_dir / spec["filename"]` against `corpus/books/`.
   - **Extension:** Bump `SCHEMA_VERSION` to `2` (keeping the top-level `"books"` array name or adding `"works"` as an alias so existing callers do not break) and add per-entry fields:
     - `rel_path` (e.g., `"corpus/lectures/bla-85300dte070-healing-and-creating-in-history.txt"`),
     - `collection` (`"books"` | `"essays"` | `"lectures"` | `"notes"`),
     - `source_tier` (`"published_book"` | `"bla_tier1a_pdf"` | `"bla_tier1a_inline"` | `"bla_tier2a_qc"`),
     - `archive_sku`, `archive_url`, `raw_sha256` (nullable for published books).
   - Add a deterministic `parse_archival_document(lines, spec)` parser supporting:
     - `frontmatter` / `editors_preface` (transcriber/editor headers and archive call-number banners) vs. `body` (Lonergan's text and clearly marked `Q:`/`A:` turns), reusing existing `VALID_ZONES` so `--body-only` works identically across books and archive texts.
     - Optional section detection for numbered parts/questions (`Q1`, `1.`, explicit headings) with a single top-level `body` section fallback for continuous lectures/essays.
   - Read archival specs from a declarative registry (`corpus/manifests/indexed_works.json`) rather than hand-editing Python code for every new essay or lecture.
4. **[`scripts/cite.py`](../scripts/cite.py):**
   - Update `read_book_lines` to resolve `repo_root() / book["rel_path"]` when `rel_path` is present, falling back to `corpus_dir / book["filename"]` for Schema v1 compatibility.
   - Add optional `--collection <books|essays|lectures|notes>` filtering on `search` and display `archive_sku` / `archive_url` in `outline` output when present.
   - No change needed to `COLON_REF_RE` (`^([a-z0-9-]+):L(\d+)(?:-L(\d+))?$`), which already accepts `bla-<sku>-<slug>:L<start>-L<end>`.
5. **[`tests/test_corpus_tools.py`](../tests/test_corpus_tools.py):**
   - Generalize `WorkspaceIntegrityTests.CANONICAL_REF_RE` (currently restricted to `cwl-\d{2}-...` and `method-in-theology-\d{4}`) to also validate `bla-[a-z0-9-]+:L(\d+)(?:-L(\d+))?` references against `corpus/structure.json`.
   - Generalize `test_all_four_books_present_and_catalog_sha256_match` to verify SHA-256 parity across all cataloged collections (`books`, `essays`, `lectures`, `notes`) when locally present, while skipping missing gitignored local directories cleanly in public CI.
   - Add unit tests for the PDF quality-gate classifier covering synthetic `PASS_TIER1A`, `REVIEW_TIER2A`, `REOCR_TIER2B`, and `REJECT_TIER3` fixtures.

---

## 6. Risks, Licensing/Copyright Guardrails & Recommended First Pilot

### 6.1 Legal, Copyright & Operational Guardrails

1. **Copyright & Ownership Boundaries:**
   - Archival originals belong to the **Jesuits in English Canada** (LRI Toronto); literary rights rest with the **Bernard Lonergan Estate**; CWL editions are copyright **University of Toronto Press / LRI**; catalog descriptions carry **`© Copyright 2017 by Robert M. Doran`**.
   - **Public-repo zero-leak rule:** Never commit downloaded PDFs, raw extracted `.txt` files, audio/video files, or verbatim bulk copies of Doran's `description` text into `somebloke1/lonergan`. Keep all full texts strictly in gitignored local folders (`corpus/books/`, `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`, `corpus/_raw/`), committing only bibliographic metadata, structural line maps, SHA-256 digests, and brief fair-use scholarly citations in interpretive notes.
   - **No redistribution or model-training claim:** Local ingestion is strictly for private scholarly research and verified citation within this workspace; public accessibility on `bernardlonergan.com` does not confer redistribution rights.
2. **Operational & Etiquette Risks:**
   - **No bulk crawling:** Fetch only explicitly approved manifest SKUs (`<= 20–30` per wave), single-threaded at `>= 1.0s` spacing. If future scaling beyond small waves is ever contemplated, contact `admin@bernardlonergan.com` first.
   - **Upstream schema/URL drift:** Because `search.bernardlonergan.com/archive3` is an internal SPA backend, pin every ingested item by immutable `archive_url`, `media_url`, retrieval date, and `raw_sha256`, and retain `sitemap.xml` / `/archive/<sku>/` HTML fallback if the ES endpoint ever changes or closes.
3. **Textual & Epistemic Risks:**
   - **Silent OmniPage corruption:** Mitigated by mandatory `pdfinfo`/`pdffonts` + dictionary-OOV + artifact gating in Stage 3.
   - **Conflating archive witness with published CWL edition:** Mitigated by explicit provenance headers, `bla-<sku>-<slug>` IDs distinct from `cwl-<nn>-<slug>`, and explicit `CATALOG.md` mapping of known CWL correspondences.
   - **Misattributing Q&A questioners or editorial notes to Lonergan:** Mitigated by mandatory speaker-label preservation and `editors_preface`/`body` zone separation.

### 6.2 Executed First Pilot (4 Tier 1A Items + 1 Tier 2A Gate Test — Completed `2026-12-12`)

On `2026-12-12`, the bounded **4+1 Archive Pilot** was executed via [`scripts/ingest_archive.py`](../scripts/ingest_archive.py) with results recorded in [`corpus/manifests/pilot-v1.json`](../corpus/manifests/pilot-v1.json) and promoted works registered in [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json):

| # | SKU | `corpus_id` | Target Folder | Format / Path Tested | Pilot Outcome (`2026-12-12`) |
|---:|---|---|---|---|---|
| 1 | `85300DTE070` | `bla-85300dte070-healing-and-creating-in-history` | `corpus/lectures/` | **Tier 1A-PDF** (Word 2007, 7 pp.) | **`PASS_TIER1A` — Promoted** (`324` lines, `4,544` words, OOV `0.28%`, `0` OCR artifacts). Strengthens Slice 2 ([`bias-decline-and-healing-in-history.md`](../interpretations/bias-decline-and-healing-in-history.md)). |
| 2 | `87100DTE070` | `bla-87100dte070-ongoing-genesis-of-methods` | `corpus/lectures/` | **Tier 1A-PDF** (Word / PDF Create! 6, 16 pp.) | **`PASS_TIER1A` — Promoted** (`690` lines, `9,472` words, OOV `0.84%`, `0` OCR artifacts). Validated multi-page normalization and numbered section parsing. |
| 3 | `94700DTE070` | `bla-94700dte070-interview-on-mathematics` | `corpus/lectures/` | **Tier 1A-PDF** (Word 2013, 12 pp.) | **`PASS_TIER1A` — Promoted** (`424` lines, `5,218` words, OOV `1.54%`, `0` OCR artifacts). Validated `editors_preface` zoning and verbatim `Q:`/`A:` speaker-turn preservation. |
| 4 | `9A000D0E040` | `bla-9a000d0e040-types-of-economic-law` | `corpus/notes/` | **Tier 1A-HTML** (inline transcription, 2,583 bytes) | **`PASS_TIER1A` — Promoted** (`42` lines, `462` words, `0` collation hits). Validated inline-HTML extraction for Slice 2 ([`macroeconomic-circulation-analysis.md`](../interpretations/macroeconomic-circulation-analysis.md)). |
| *(5, gate test)* | `23640DTE070` | `bla-23640dte070-insight-revisited` | `corpus/essays/` *(not promoted)* | **Tier 2A-PDF** (OmniPage 16, 15 pp.) | **`REVIEW_TIER2A` — Held (`held_for_review`)**. Automatically blocked from promotion (`ScanSoft OmniPage 16`, `9` unembedded Type 1 fonts) and excluded from `corpus/structure.json`. |

### 6.3 Pilot Acceptance Criteria (Verified `2026-12-12`)

1. **[PASS]** [`.gitignore`](../.gitignore) updated and verified to ignore `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`, and `corpus/_raw/` before fetching.
2. **[PASS]** Only the 5 approved pilot SKUs were fetched (`>= 1.5s` spacing) via [`scripts/ingest_archive.py`](../scripts/ingest_archive.py), with raw SHA-256 and normalized `.txt` SHA-256 recorded in [`corpus/CATALOG.md`](../corpus/CATALOG.md) and [`corpus/manifests/pilot-v1.json`](../corpus/manifests/pilot-v1.json).
3. **[PASS]** Automated quality gates returned `PASS_TIER1A` for items 1–4 (promoted and registered in [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json)) and `REVIEW_TIER2A` for item 5 (`23640DTE070`, held out of `corpus/essays/` and `corpus/structure.json`).
4. **[PASS]** Schema v2 indexing (`corpus/structure.json`, 8 total indexed works), `python3 scripts/index_corpus.py --check`, `python3 scripts/cite.py verify-ref <work-id>:L<start>-L<end> --body-only`, and `python3 -m unittest discover -s tests` all pass with zero regressions and zero copyrighted full texts tracked in Git.

### 6.4 Executed Wave 1 Tier 1A Batch (24 SKUs — Completed `2026-12-12`)

On `2026-12-12`, the bounded **Wave 1 Tier 1A Batch** (24 curated sole-Lonergan SKUs) was executed via [`scripts/ingest_archive.py`](../scripts/ingest_archive.py) with full per-SKU metrics and SHA-256 digests recorded in [`corpus/manifests/wave-1.json`](../corpus/manifests/wave-1.json) and promoted works registered in [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json):

- **Promoted (`23` `PASS_TIER1A` works):**
  - **Major lectures (`3`, `corpus/lectures/`):** `86700DTE070` (*Religious Experience*), `86900DTE070` (*Religious Knowledge*), and `814A0DTE070` (*Sacralization and Secularization*).
  - **Interviews & Q&A transcripts (`15`, `corpus/lectures/`):** `99100DTE080`, `43200DTE060`, `91800DTE070`, 1974 LW Q&As 1–5 (`809A0DTE070`, `810A0DTE070`, `812A0DTE070`, `813A0ATE070`, `815A0DTE070`), 1975 LW Q&As 1, 2, 4, 5 (`84900DTE070`, `85000DTE070`, `85200DTE070`, `85400DTE070`, with deterministic Word margin line-number stripping on `85200DTE070`), and 1979 BC Q&As (`96300DTE070`, `96400DTE070`, `2966ADTE070`).
  - **Archival notes & pre-publication draft witnesses (`5`, `corpus/notes/`):** `8730ADTE060` (*Mediation*), `52700DTEL60`, `472A0DTE060`, `35100DTE050`, and `38100DTE050`.
- **Held (`1` item, NOT promoted):** `8630ADTE060` (*History*, Georgetown Institute Notes) was automatically held at `REOCR_TIER2B` (`13.33%` OOV `> 6%`) because pages 12 and 18–21 contain multi-page German historical-theology quotations alongside Latin/French terms. Held pending multilingual gate support rather than relaxing English OOV thresholds.

### 6.5 Executed Wave 2 Tier 1A Batch (26 SKUs — Completed `2026-12-12`)

On `2026-12-12`, the bounded **Wave 2 Tier 1A Batch** (26 curated sole-Lonergan SKUs) was executed via [`scripts/ingest_archive.py`](../scripts/ingest_archive.py) after adding Unicode diacritic tokenization, multilingual born-digital scholarly quotation gating, and born-digital `10 <Heading>` disambiguation (keeping `10 <Cap>` penalized on non-born-digital/OmniPage scans). All **26/26** SKUs passed `PASS_TIER1A` and were promoted, with full per-SKU metrics and SHA-256 digests recorded in [`corpus/manifests/wave-2.json`](../corpus/manifests/wave-2.json) and registered in [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json):

- **1970 Boston College Institute on Method in Theology (`19/19`, `corpus/lectures/`):** Complete spoken lecture series `591BCDTE070`–`609BCDTE070` (`BC70-1A` through `BC70-10B`, June 14–25, 1970), including `608BCDTE070` (*Lecture 10, Part 1*, `10 Foundations`). Cited strictly as pre-publication spoken-draft witnesses distinct from `method-in-theology-1973`.
- **1982 Lonergan Workshop Q&A Sessions 1–4 (`4/4`, `corpus/lectures/`):** `9991ADTE080`, `9991BDTE080`, `9993ADTE080`, and `9993BDTE080` (June 14–17, 1982).
- **Conference Response & Interview (`2`, `corpus/lectures/`):** `96000DTE070` (*Response to William Dych*, March 29, 1979, Marquette Conference on Karl Rahner) and `47501DTE070` (*Interview with William Ryan*, June 1968, Regis College, with strict `Lonergan:` / `Ryan:` speaker-turn attribution).
- **Multilingual Archival Note Re-Evaluation (`1`, `corpus/notes/`):** `8630ADTE060` (*History*, Georgetown Institute Notes), promoted under the multilingual born-digital `PASS_TIER1A` gate (overall OOV `12.87%`, English `median_page_oov_rate` `2.63% < 3%`, `multilingual_oov_share` `40.49% >= 15%`, `0` OCR artifacts).

### 6.6 Executed Wave 3 Tier 1A Batch (19 SKUs — Completed `2026-12-12`)

On `2026-12-12`, the bounded **Wave 3 Tier 1A Batch** (19 curated sole-Lonergan SKUs covering the complete July 7–18, 1969 Regis College Institute on *Method in Theology*, Willowdale, Ontario) was executed via [`scripts/ingest_archive.py`](../scripts/ingest_archive.py) after adding trailing blank-page exclusion (`trailing_blank_pages` / `interior_empty_page_ratio`) for high-density born-digital PDFs (`>= 500` non-ws chars/page) while keeping interior empty pages and all OmniPage/scanned PDFs strictly penalized. All **19/19** SKUs passed `PASS_TIER1A` and were promoted, with full per-SKU metrics and SHA-256 digests recorded in [`corpus/manifests/wave-3.json`](../corpus/manifests/wave-3.json) and registered in [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json):

- **1969 Regis College Institute on Method Lectures (`18/18`, `corpus/lectures/`):** `51500DTE060`–`53200DTE060` (Lectures 1A–10, July 7–18, 1969; born-digital `Microsoft Word` / `ScanSoft PDF Create! 4` PDFs, OOV `0.37%–1.22%`, `0` OCR artifacts). Cited strictly as 1969 pre-publication spoken-draft witnesses distinct from both `method-in-theology-1973` and the June 1970 BC Institute (`591BCDTE070`–`609BCDTE070`), observing the manuscript-reconstruction vs. verbatim-audio boundary in Lecture 9 (`53100DTE060`) and unlabelled alternating Q&A paragraphs in Part B sessions.
- **Sunday Extra Q&A (`1/1`, `corpus/lectures/`):** `533R0DTE060` (*Sunday Extra Q&A*, July 13, 1969; `13` pp., `trailing_blank_pages = 2`, `interior_empty_page_ratio = 0.0`, OOV `1.81%`, `0` OCR artifacts), completing **19/19** 1969 Regis College Institute works.

### 6.7 Executed Wave 4 Tier 1A Batch (14 SKUs — Completed `2026-12-12`)

On `2026-12-12`, the bounded **Wave 4 Tier 1A Batch** (14 curated sole-Lonergan SKUs covering the remaining Fall 1979 Boston College *Method in Theology* course transcripts) was executed via [`scripts/ingest_archive.py`](../scripts/ingest_archive.py). All **14/14** SKUs passed `PASS_TIER1A` and were promoted (`0` held/rejected), completing **15/15** sole-Lonergan 1979 BC *Method* course transcripts alongside Wave 1's `2966ADTE070` (Nov 8 Q&A Part 1), with full per-SKU metrics and SHA-256 digests recorded in [`corpus/manifests/wave-4.json`](../corpus/manifests/wave-4.json) and registered in [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json):

- **Opening Lecture 1 (`2/2`, `corpus/lectures/`):** `2958ADTE070` (Part 1) and `2958BDTE070` (Part 2), September 6, 1979.
- **Fall 1979 Course Q&A Transcripts (`12/12`, `corpus/lectures/`):** `2959ADTE070`, `2960ADTE070`, `2961ADTE070`, `2961BDTE070`, `2962ADTE070`, `2962BDTE070`, `2963ADTE070`, `2963DDTE070`, `2964ADTE070`, `2966BDTE070`, `2967ADTE070`, and `1910ADTE070` (September 20–December 6, 1979; born-digital `Microsoft Word` / `ScanSoft PDF Create! 6` PDFs, OOV `0.32%–2.37%`, `0` OCR artifacts), preserving strict Q&A speaker-turn attribution and isolating occasional upstream PDF header SKU/date typos in `editors_preface`.

### 6.8 Executed Bounded 2-SKU Tier 2 QC Pilot (`23640DTE070` & `18420DTE050` — Completed `2026-12-12`)

On `2026-12-12`, the bounded **2-SKU Tier 2 QC Pilot** was executed via [`scripts/qc_tier2.py`](../scripts/qc_tier2.py) under [`docs/TIER2_OCR_QC_WORKFLOW.md`](TIER2_OCR_QC_WORKFLOW.md), exercising both Tier 2A dual-witness adjudication and Tier 2B banded pixel-grounded re-OCR. Metadata-only provenance, hash chains, and QC metrics are recorded in [`corpus/manifests/tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json) (zero full texts, zero scan images, zero copied Robert M. Doran 2017 descriptions) and registered in [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json):

- **Pilot Item 1 — `23640DTE070` (*Insight Revisited*, `bla_tier2a_qc`, `corpus/essays/bla-23640dte070-insight-revisited.txt`):** Promoted (`32,136` bytes, `595` lines, `5,248` words; `frontmatter` `L1-L17`, `body` `L18-L595`). All `356/356` hotspots resolved (`55` dropped margin noise, `15` `[ms insertion: ...]`, `5` `[deleted: ...]`, `0` `[illegible]`), `60` stratified agreed lines spot-checked in Pass 2 with `0` body discrepancies, `0.0%` post-whitelist OOV, and `0` OCR artifacts.
- **Pilot Item 2 — `18420DTE050` (*General Character of Mathematical Logic*, `bla_tier2b_reocr_qc`, `corpus/notes/bla-18420dte050-general-character-of-mathematical-logic.txt`):** Promoted (`13,882` bytes, `300` lines, `1,966` words; `frontmatter` `L1-L18`, `editors_preface` `L19-L22`, `body` `L23-L300`). All `15/15` overlapping bands (`206` non-empty body lines) 100% audited against raw scans in Pass 2 with `0` discrepancies, preserving `[deleted: illegible]` and `Pᵢa → aQᵢ`, `0.19%` post-whitelist OOV, and `0` OCR artifacts.
- **Zero-leak & integrity verification:** `corpus/_qc/` added to [`.gitignore`](../.gitignore) before execution; both SKUs exited `0` on `scripts/qc_tier2.py adjudicate-check`; all **92 indexed works** pass `python3 scripts/index_corpus.py --check`; and `42/42` tests pass in `tests/test_corpus_tools.py` with zero copyrighted texts or working rasters tracked in Git.

### 6.9 Executed Tier 2 QC Wave 1 (7 SKUs — Completed `2026-12-17`)

On `2026-12-17`, **Tier 2 QC Wave 1** (all 7 remaining eligible Wave 4–5 scanned typescripts) was executed via [`scripts/qc_tier2.py`](../scripts/qc_tier2.py) under [`docs/TIER2_OCR_QC_WORKFLOW.md`](TIER2_OCR_QC_WORKFLOW.md). All 7 SKUs passed all five Stage 5 fail-closed promotion gates (`0` discrepancies reopened, `0` OCR artifact hits) and were promoted into the indexed corpus with metadata-only provenance and SHA-256 hash chains recorded in [`corpus/manifests/tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json) and [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json):

- **Tier 2A (`bla_tier2a_qc`, 4 works — `36` pages, `797` hotspots resolved, `0.0%` post-whitelist OOV):**
  - `28690DTE070` (`corpus/essays/bla-28690dte070-natural-right-and-historical-mindedness.txt`, 20 pp., `433` hotspots, `60` agreed lines spot-checked, `0` illegible).
  - `23680DTE070` (`corpus/essays/bla-23680dte070-dialectic-of-authority.txt`, 9 pp., `154` hotspots, `36` agreed lines spot-checked, `1` illegible).
  - `34930DTE070` (`corpus/notes/bla-34930dte070-intro-to-1979-macroeconomics-course.txt`, 4 pp., `128` hotspots, `29/29` agreed lines checked, `2` illegible raw scan clips).
  - `33980DTE080` (`corpus/notes/bla-33980dte080-circulation-analysis-gpke-references.txt`, 3 pp., `82` hotspots, `53/53` agreed lines checked, `0` illegible, raw-pixel `house tops` restored).
- **Tier 2B (`bla_tier2b_reocr_qc`, 3 works — `26` pages, `78` overlapping bands audited):**
  - `13120DTE070` (`corpus/notes/bla-13120dte070-functional-specialties-1312.txt`, 6 pp., `18` bands, `4` illegible including raw scan clip `doctri[illegible]`, `1.48%` post-WL OOV; empirically re-triaged from expected `lectures`/Tier 2A due to telegraphic outline genre and `7.12%` OmniPage OOV).
  - `18440DTE050` (`corpus/notes/bla-18440dte050-development-of-mathematical-logic.txt`, 3 pp., `9` bands, `0` illegible, `0.63%` post-WL OOV; witness-independent from `18430DTE050`).
  - `18430DTE050` (`corpus/notes/bla-18430dte050-mathematical-logic-last-four-days.txt`, 17 pp., `51` bands, `660/660` lines audited, `2` vanished-ink `[illegible]` spans on p. 7, `0.62%` post-WL OOV; witness-independent from `18440DTE050`).

**Status:** The 4+1 Archive Pilot ([`corpus/manifests/pilot-v1.json`](../corpus/manifests/pilot-v1.json)), Wave 1–4 Tier 1A Batches ([`wave-1.json`](../corpus/manifests/wave-1.json), [`wave-2.json`](../corpus/manifests/wave-2.json), [`wave-3.json`](../corpus/manifests/wave-3.json), [`wave-4.json`](../corpus/manifests/wave-4.json)), Bounded 2-SKU Tier 2 QC Pilot ([`corpus/manifests/tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json)), and Tier 2 QC Wave 1 ([`corpus/manifests/tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json)) are completed and verified as of `2026-12-17`: **99 indexed works total** (4 books in `corpus/books/`, 3 essays in `corpus/essays/`, 79 lectures/Q&As in `corpus/lectures/`, 13 archival notes in `corpus/notes/`; 95 promoted archival works, including `9` promoted Tier 2A/2B pixel-QC works across pilot [2] and Wave 1 [7]). Pipeline implementations live in [`scripts/ingest_archive.py`](../scripts/ingest_archive.py) (Tier 1A) and [`scripts/qc_tier2.py`](../scripts/qc_tier2.py) (Tier 2A/2B), with the active archival index registry in [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json). Strategy Waves 1–5 eligible text targets (including the 1969 Regis College Institute and 1979 Boston College *Method* course series) are 100% ingested, and Priority 10 (`20510D0E060`) remains queued for `/home/dgk/workspace/lonergan-transcription` handwritten handoff.

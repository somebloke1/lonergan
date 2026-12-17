---
id: conventions
title: Workspace Conventions & Note Schema
status: working
updated: 2026-12-17
---

# Workspace Conventions & Note Schema

This document defines the minimal, durable Markdown and YAML frontmatter specification for notes in `interpretations/`, `phenomena/`, and `correlations/`. It operationalizes [`AGENTS.md`](../AGENTS.md) and [`docs/METHOD.md`](METHOD.md), and aligns directly with the verification CLI in [`scripts/cite.py`](../scripts/cite.py) and the shared Explanatory Register in [`interpretations/register.md`](../interpretations/register.md).

---

## 1. File Naming & Directory Placement

| Directory | `kind` | Purpose | Naming Pattern |
|---|---|---|---|
| `interpretations/` | `interpretation` | Close readings, implicit-definition studies, cross-work developmental reconstructions, and the shared Explanatory Register (`register.md`). | `<kebab-case-slug>.md` |
| `phenomena/` | `phenomenon` | Empirical, technical, institutional, or historical dossiers studied on their own terms with verifiable external sources. | `<kebab-case-slug>.md` |
| `correlations/` | `correlation` | Bidirectional studies bringing grounded Lonerganian explanatory structures into contact with documented phenomena. | `<kebab-case-slug>.md` |

Rules:
- Filename stem MUST match frontmatter `id` exactly (e.g., `interpretations/implicit-definition-and-pure-conjugates.md` has `id: implicit-definition-and-pure-conjugates`).
- Use lowercase ASCII letters, digits, and hyphens only (`^[a-z0-9]+(?:-[a-z0-9]+)*$`).
- Never place derived files, notes, or indexes inside `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`, `corpus/_raw/`, or `corpus/_qc/`.

---

## 2. Minimal YAML Frontmatter Specification

Every substantive note in `interpretations/`, `phenomena/`, and `correlations/` begins with a YAML frontmatter block delimited by `---`.

### Required and Conditional Fields

| Field | Type | Requirement | Description |
|---|---|---|---|
| `id` | `string` | Required (all) | Unique kebab-case slug matching the filename stem. |
| `kind` | `enum` | Required (all) | Exactly one of `interpretation`, `phenomenon`, or `correlation`. |
| `title` | `string` | Required (all) | Concise human-readable title. |
| `status` | `enum` | Required (all) | Exactly one of `draft`, `working`, or `reviewed`. |
| `updated` | `YYYY-MM-DD` | Required (all) | ISO-8601 calendar date of last substantive update. |
| `register_terms` | `list[string]` | Required (all) | Canonical `register_id` values from [`interpretations/register.md`](../interpretations/register.md) engaged by the note. May be `[]` for a purely raw phenomenon dossier prior to correlation, though usually linked when relevant. |
| `corpus_refs` | `list[string]` | Required for `interpretation` and `correlation`; optional or `[]` for `phenomenon` | Verified `<work-id>:L<start>-L<end>` (or `<work-id>:L<line>`) references across `corpus/{books,essays,lectures,notes}/` anchoring the note's core textual claims. |
| `external_refs` | `list[string]` | Required for `phenomenon` and `correlation`; optional or `[]` for `interpretation` | Verifiable external citations (DOIs, stable URLs, arXiv/RFC/filing IDs, or full bibliographic keys with dates). |
| `related` | `list[string]` | Required (all; `[]` if none) | Workspace-relative paths to linked notes across `interpretations/`, `phenomena/`, and `correlations/` (e.g., `interpretations/register.md`). |

### Field Hygiene
- Do not invent ad-hoc `register_terms` IDs; register new mutually-defining clusters in [`interpretations/register.md`](../interpretations/register.md) first.
- Keep `corpus_refs` in frontmatter representative of the note's primary anchors (every inline corpus reference in the body must still satisfy the citation rules below).
- Keep frontmatter flat and parseable with standard YAML (no custom tags, anchors, or multiline prose blocks).

---

## 3. Canonical Corpus Citation Syntax

All primary references to Lonergan's ingested works MUST match [`scripts/cite.py`](../scripts/cite.py) and [`corpus/CATALOG.md`](../corpus/CATALOG.md).

### Syntax
- **Line range:** `` `<work-id>:L<start>-L<end>` `` (1-based inclusive line numbers in `corpus/<collection>/<work-id>.txt`, where `<collection>` is one of `books`, `essays`, `lectures`, or `notes`).
  - Published books use `<book-id>:L<start>-L<end>` (e.g., `cwl-03-insight:L1625-L1629`).
  - Bernard Lonergan Archive texts use `bla-<sku>-<slug>:L<start>-L<end>` across `corpus/{essays,lectures,notes}/`.
- **Single line:** `` `<work-id>:L<line>` `` (or `` `bla-<sku>-<slug>:L<line>` ``).
- **Structural accompaniment:** Pair the code-formatted reference with its verified structural breadcrumb (Part / Chapter / Section, or Preface / Appendix / archival section name) as reported by `scripts/cite.py show` or `scripts/cite.py verify-ref`.
  - Example: `cwl-03-insight:L1625-L1629` (*Insight*, Part One, Ch. 3, §4.1 "Classical Laws").

### Currently Ingested Work IDs (99 Works; Registry-Backed)
The canonical list of locally ingested texts is governed by [`corpus/CATALOG.md`](../corpus/CATALOG.md), registered in [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json), and indexed in [`corpus/structure.json`](../corpus/structure.json) (Schema v2). Currently ingested:
- **Books (`corpus/books/`, 4 works):**
  - `cwl-02-verbum` — *Verbum: Word and Idea in Aquinas* (CWL Vol. 2, 1997/2005)
  - `cwl-03-insight` — *Insight: A Study of Human Understanding* (CWL Vol. 3, 5th ed., 1992/2005)
  - `cwl-15-macroeconomic-dynamics` — *Macroeconomic Dynamics: An Essay in Circulation Analysis* (CWL Vol. 15, 1999/2005)
  - `method-in-theology-1973` — *Method in Theology* (2nd ed., 1973/2007 — pre-CWL, distinct from CWL Vol. 14)
- **Promoted Bernard Lonergan Archive works (`bla-<sku>-<slug>`, 95 works: 3 in `corpus/essays/`, 79 in `corpus/lectures/`, 13 in `corpus/notes/`):**
  - Acquired across [`corpus/manifests/pilot-v1.json`](../corpus/manifests/pilot-v1.json) (4 works), [`corpus/manifests/wave-1.json`](../corpus/manifests/wave-1.json) (23 promoted `PASS_TIER1A` works), [`corpus/manifests/wave-2.json`](../corpus/manifests/wave-2.json) (26 promoted `PASS_TIER1A` works, including all 19 1970 BC Institute lectures, 1982 LW Q&As, `96000DTE070`, `47501DTE070`, and `8630ADTE060`), [`corpus/manifests/wave-3.json`](../corpus/manifests/wave-3.json) (19 promoted `PASS_TIER1A` works covering the complete July 1969 Regis College Institute on Method), [`corpus/manifests/wave-4.json`](../corpus/manifests/wave-4.json) (14 promoted `PASS_TIER1A` works completing the 15-part Fall 1979 Boston College *Method* course alongside Wave 1's `2966ADTE070`), [`corpus/manifests/tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json) (2 promoted Tier 2A/2B pixel-QC works: `23640DTE070` and `18420DTE050`), and [`corpus/manifests/tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json) (7 promoted Tier 2A/2B pixel-QC Wave 1 works: `28690DTE070`, `23680DTE070`, `34930DTE070`, `33980DTE080`, `13120DTE070`, `18440DTE050`, and `18430DTE050`).
  - `corpus/essays/` IDs: `bla-23640dte070-insight-revisited`, `bla-28690dte070-natural-right-and-historical-mindedness`, `bla-23680dte070-dialectic-of-authority`.
  - Representative `corpus/lectures/` IDs: `bla-85300dte070-healing-and-creating-in-history`, `bla-86700dte070-religious-experience`, `bla-87100dte070-ongoing-genesis-of-methods`, `bla-94700dte070-interview-on-mathematics`, `bla-43200dte060-qa-dimensions-of-meaning`, `bla-809a0dte070-lw-1974-qa-1`, `bla-591bcdte070-bc70-method-lecture-1a`, `bla-47501dte070-interview-with-william-ryan`, `bla-51500dte060-regis69-method-lecture-1a`, `bla-53100dte060-regis69-method-lecture-9`, `bla-2958adte070-method-1979-lecture-1a`, `bla-1910adte070-method-1979-qa-dec6`.
  - Representative `corpus/notes/` IDs: `bla-9a000d0e040-types-of-economic-law`, `bla-8730adte060-mediation-notes`, `bla-8630adte060-history-notes`, `bla-35100dte050-practical-value-of-insight-fragment`, `bla-38100dte050-insight-ch10-s8-deleted-fragment`, `bla-472a0dte060-method-internal-problem-rejected-page`, `bla-18420dte050-general-character-of-mathematical-logic`, `bla-34930dte070-intro-to-1979-macroeconomics-course`, `bla-33980dte080-circulation-analysis-gpke-references`, `bla-13120dte070-functional-specialties-1312`, `bla-18440dte050-development-of-mathematical-logic`, `bla-18430dte050-mathematical-logic-last-four-days`.
  - Use [`corpus/CATALOG.md`](../corpus/CATALOG.md) and [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json) as the authoritative registry for all 95 archival IDs rather than duplicating them across notes.

### Referencing Uningested Lonergan Works
- Explicitly tag references to Lonergan works not yet ingested into `corpus/` as `[not yet locally ingested]`.
- Record full bibliographic citations in `external_refs` (verified whenever cited directly for substantive claims).
- **Never** invent `<book-id>:L<start>-L<end>` line citations or unverified printed page numbers for uningested works.

### Hard Provenance Constraints
1. **Never fabricate printed page numbers.** Do not guess, recall from memory, or extrapolate CWL or 1973 pagination. Cite printed pages *only* if an explicitly verified paginated source or inline page marker has been directly inspected.
2. **Never cite `index` or `frontmatter` as primary evidence.** Back-of-book indexes and frontmatter tables of contents are discovery aids only.
3. **Distinguish textual strata explicitly:**
   - **Lonergan's body text (`body` zone):** Primary authorial argument. Must pass `python3 scripts/cite.py verify-ref <ref> --body-only`.
   - **Lonergan's authorial endnotes / appendices (`endnotes`, `appendix` zones):** Permitted *only* when explicitly labeled as `[authorial endnote]` or `[appendix]` (and verified without `--body-only`).
   - **Editorial apparatus (`editors_preface`, `editorial_notes`, `lexicon`, or inline editorial insertions inside `body`):** Always attribute explicitly to the editors or transcribers (e.g., Crowe & Doran in CWL 2/3; Lawrence, Byrne & Hefling in CWL 15; archive transcriber headers in `bla-*` files), never to Lonergan. Where CWL 15 preserves composition-date markers (`[1944]`, `[1978]`, `[1980]`, `|1982|`), note the stratum when tracing development. Likewise, inline bracketed editorial glosses (`[RD: ...]`) or closing archival remarks embedded inside `body` (e.g., in `bla-472a0dte060-method-internal-problem-rejected-page` or `bla-35100dte050-practical-value-of-insight-fragment`) must be treated strictly as editorial apparatus, never as Lonergan's own prose.
   - **Speaker-turn attribution in interviews and Q&A transcripts (`Q:` / `A:`, `Question:` / `Lonergan:`, `Ryan:` / `Lonergan:`):** Preserve verbatim speaker labels when quoting interviews or workshop Q&As (such as `bla-94700dte070-interview-on-mathematics`, `bla-47501dte070-interview-with-william-ryan`, the 1974–1982 Lonergan Workshop Q&As, or the closing Q&A turns in the 1970 BC Institute sessions). **Never attribute interviewer or questioner (`Q:` / `Question:` / `Ryan:`) prompts, prepared questions, premises, or editorial bracketed insertions to Lonergan**; anchor claims about Lonergan's own position strictly to his `A:` / `Lonergan:` responses, and explicitly note when a questioner supplied the framing (including where Lonergan reads `Ryan’s prepared question (read by Lonergan):` aloud in `bla-47501dte070-interview-with-william-ryan`). In early transcripts where questioner and Lonergan paragraphs alternate without explicit speaker prefixes (e.g., `bla-43200dte060-qa-dimensions-of-meaning`), verify speaker identity from surrounding context before citing and note the unlabelled turn structure explicitly.
   - **Pre-publication spoken-draft and deleted archival draft witnesses:** Drafts, rejected pages, deleted typescript sheaves (`bla-35100dte050-practical-value-of-insight-fragment`, `bla-38100dte050-insight-ch10-s8-deleted-fragment`, `bla-472a0dte060-method-internal-problem-rejected-page`), the **1969 Regis College Institute on Method** pre-publication spoken drafts (`bla-51500dte060-regis69-method-lecture-1a` through `bla-533r0dte060-regis69-extra-qa`, spoken July 7–18, 1969), and the **1970 Boston College Institute on Method** lectures (`591BCDTE070`–`609BCDTE070`, spoken June 14–25, 1970 prior to *Method in Theology*'s 1972/1973 publication) must always be cited explicitly as pre-publication spoken-draft or archival draft witnesses and **never conflated with published editions (`method-in-theology-1973`, `cwl-03-insight`, or CWL 14 `[not yet locally ingested]`)**.
     - *1969 Regis College Institute specifics:* Treat page-bottom numbered archive transcriber footnotes embedded inside `body` as editorial apparatus, verify speaker identity in unlabelled alternating Q&A paragraphs (Part B sessions, Lecture 9, and `bla-533r0dte060-regis69-extra-qa`), and observe the reconstruction boundary in Lecture 9: `bla-53100dte060-regis69-method-lecture-9:L18-L580` (Part 1, Sections 1–5) is a reconstructed textual witness assembled from archival manuscript material after audio loss, whereas `bla-53100dte060-regis69-method-lecture-9:L581-L1300` (Part 2, Sections 6–8, plus evening Q&A) are verbatim audio transcripts.
   - **1979 Boston College *Method* course series (`bla-2958adte070-method-1979-lecture-1a` through `bla-1910adte070-method-1979-qa-dec6`, plus Wave 1's `bla-2966adte070-method-1979-qa`):** Preserve strict speaker-turn attribution across the twelve Q&A transcripts (`Question:`, `Questioner:`, `Question (someone else):`, `Question repeated:`, `Lonergan:`, `Response:`, and continuation turns), never attributing student prompts or embedded transcriber notes to Lonergan. Occasional upstream PDF header SKU/date typos (such as `2958ADTE060` in `2958ADTE070` or `20 September 2011` / `2959ADTE060` in `2960ADTE070`) are preserved verbatim and cleanly isolated in `editors_preface`; rely on `frontmatter` and [`corpus/CATALOG.md`](../corpus/CATALOG.md) for canonical SKU and session dates.
   - **Tier 2 pixel-QC'd archival typescripts (`bla_tier2a_qc`, `bla_tier2b_reocr_qc`):** Cite strictly as archival typescript witnesses with zero silent conformance to published CWL editions (e.g., CWL 13, CWL 16, or CWL 18 `[not yet locally ingested]`). Preserve diplomatic revision and uncertainty markers (`[ms insertion: ...]`, `[deleted: ...]`, `[illegible]`) verbatim when quoting; never strip or silently resolve them. Consult the `[Archival Provenance]` `Notation Note:` for verified 1957 symbolic conventions (e.g., `Pᵢa → aQᵢ`) and respect isolated `editors_preface` filing stamps such as `bla-18420dte050-general-character-of-mathematical-logic` (`L19-L22`, `editors_preface`, never cited as Lonergan's body text). In `bla-23640dte070-insight-revisited`, preserve the typescript's handwritten endnote renumbering verbatim rather than conforming note numbers to published CWL 13 pagination or numbering.
     - *Wave 1 diplomatic guardrails (`tier2-qc-wave1.json`):* Maintain strict **witness independence** between overlapping 1957 mimeographs (`bla-18440dte050-development-of-mathematical-logic` vs. `bla-18430dte050-mathematical-logic-last-four-days` pp. 1–3)—each witness is transcribed solely from its own scan pixels and must never be silently harmonized against the other. Preserve **raw physical scan edge-clip and vanished-ink `[illegible]` spans** verbatim without conjectural completion (specifically the `2` raw scan edge clips in `bla-34930dte070-intro-to-1979-macroeconomics-course`, the `4` illegible spans including raw scan clip `doctri[illegible]` in `bla-13120dte070-functional-specialties-1312`, and the `2` vanished-ink spans on p. 7 of `bla-18430dte050-mathematical-logic-last-four-days`).
   - **Our interpretive synthesis:** Clearly separate workspace reconstruction, paraphrase, and contemporary application from primary quotations and verified citations.

### Verification Commands
Before marking any note `working` or `reviewed`, run:
```bash
python3 scripts/index_corpus.py --check
python3 scripts/cite.py verify-ref <work-id>:L<start>-L<end> --body-only
python3 scripts/cite.py show <work-id>:L<start>-L<end>
```
Omit `--body-only` *only* for explicitly annotated `appendix` or authorial `endnotes` references, and confirm that the reported zone is never `index` or `frontmatter`.

---

## 4. Separation-of-Layers Conventions Inside Notes

Following functional differentiation in [`docs/METHOD.md`](METHOD.md), every note MUST use explicit top-level section boundaries so a reader can always distinguish which cognitive operation is active:

1. **Primary Evidence (`Research` / Textual or Empirical Assembly)**
   - In `interpretations/`: verified passages from Lonergan's `body` text (with any `endnotes` or editorial apparatus visibly separated and labeled).
   - In `phenomena/`: empirical facts, technical architectures, datasets, primary filings, and dated external sources—described on their own terms without premature Lonerganian vocabulary.
   - In `correlations/`: pointer summary to the grounded interpretation note(s) and phenomenon dossier(s) being brought into contact.
2. **Explanatory / Heuristic Analysis (`Interpretation` & `History`)**
   - Implicit definitions, systems of pure conjugates, functional relations, schemes of recurrence, or domain-native causal/formal mechanisms, situated developmentally over time.
3. **Dialectical Conflicts & Discontinuities (`Dialectic`)**
   - Competing empirical or interpretive accounts, horizon clashes, bias diagnoses, structural discontinuities, and explicit guardrails against category mistakes or loose analogizing.
4. **Normative Evaluations & Open Questions (`Foundations` / Reciprocal Critique)**
   - Explicit statement of evaluative criteria (e.g., transcendental precepts, scale of values, macroeconomic norms, or domain-specific standards) separated from descriptive reporting, plus unresolved tensions and reciprocal questions raised back to Lonergan or to the empirical field.

---

## 5. Minimal Note Templates

### 5.1 Interpretation Note (`interpretations/<slug>.md`)

```markdown
---
id: implicit-definition-and-pure-conjugates
kind: interpretation
title: Implicit Definition and Pure Conjugates in Insight
status: draft
updated: 2026-12-17
register_terms:
  - implicit-definition-conjugates
  - heuristic-structures
corpus_refs:
  - cwl-03-insight:L1021-L1029
  - cwl-03-insight:L1617-L1631
external_refs: []
related:
  - interpretations/register.md
---

# Implicit Definition and Pure Conjugates in *Insight*

## 1. Primary Textual Evidence
<!-- Keep textual strata visibly distinct: Lonergan body text, Lonergan endnotes, editorial apparatus. -->
- **Lonergan body text:** `cwl-03-insight:L1025-L1029` (*Insight*, Part One, Ch. 1, §2.8 "Implicit Definition") defines implicit definition as explanatory definition without nominal restriction.
- **Lonergan body text:** `cwl-03-insight:L1617-L1631` (*Insight*, Part One, Ch. 3, §4.1 "Classical Laws") contrasts experiential conjugates (relations to sense) with pure conjugates (correlatives implicitly defined by verified equations).
- **Editorial / Endnote stratum:** *(None cited, or explicitly attributed to editors / authorial endnotes.)*

## 2. Explanatory & Developmental Analysis
<!-- State the system of mutually defining terms and relations, contrast with commonsense usage, and trace cross-work development. -->

## 3. Dialectical Conflicts & Boundary Conditions
<!-- Competing readings, counterpositions (e.g., Galileo's primary/secondary quality split), and misuse risks. -->

## 4. Open Questions & Normative Implications
<!-- Unresolved interpretive questions and links to phenomena or correlations. -->
```

### 5.2 Phenomenon Dossier (`phenomena/<slug>.md`)

```markdown
---
id: example-contemporary-phenomenon
kind: phenomenon
title: Empirical Dossier on a Contemporary Phenomenon
status: draft
updated: 2026-12-17
register_terms: []
corpus_refs: []
external_refs:
  - "Author (YYYY), 'Title', Venue/URL/DOI (accessed YYYY-MM-DD)"
related: []
---

# Empirical Dossier on a Contemporary Phenomenon

## 1. Empirical & Technical Documentation
<!-- Document verifiable facts, primary artifacts, datasets, dates, and institutional/technical mechanisms strictly in domain-native terms. Do NOT import Lonerganian labels here. -->

## 2. Domain-Native Explanatory Models & Trajectory
<!-- Summarize how domain practitioners and researchers model the mechanism and its historical evolution. -->

## 3. Competing Accounts, Counter-Evidence & Limits
<!-- Include rival empirical explanations, negative/mixed results, measurement boundaries, and unresolved anomalies. -->

## 4. Open Empirical Questions
<!-- Questions that remain unsettled within the phenomenon's own technical or empirical literature. -->
```

### 5.3 Correlation Study (`correlations/<slug>.md`)

```markdown
---
id: example-explanatory-correlation
kind: correlation
title: Bidirectional Correlation Between [Lonergan Structure] and [Phenomenon]
status: draft
updated: 2026-12-17
register_terms:
  - emergent-probability
  - bias-and-decline
corpus_refs:
  - cwl-03-insight:L2013-L2017
  - cwl-03-insight:L2877-L2887
external_refs:
  - "Author (YYYY), 'Title', Venue/URL/DOI (accessed YYYY-MM-DD)"
related:
  - interpretations/register.md
  - phenomena/example-contemporary-phenomenon.md
---

# Bidirectional Correlation: [Lonergan Structure] and [Phenomenon]

## 1. Grounded Inputs
- **Textual basis:** Linked interpretation note(s) and verified `corpus_refs` (body stratum).
- **Empirical basis:** Linked phenomenon dossier(s) and verified `external_refs`.

## 2. Explanatory Fit: What Lonergan's Structures Clarify
<!-- Show non-obvious structural relations (schemes of recurrence, conjugate correlations, bias dynamics, circuit crossovers) rather than swapping ordinary words for Lonerganian labels. -->

## 3. Dialectical Conflicts, Discontinuities & Category Mistakes
<!-- State explicitly where Lonergan's categories do NOT map onto the phenomenon, guard against false analogies, and identify competing theoretical horizons. -->

## 4. Normative Evaluation & Reciprocal Questions Back to Lonergan
<!-- Separate explicit normative grounds (transcendental precepts, scale of values, economic norms) from empirical facts, and specify what genuine open problems or limits the phenomenon exposes in Lonergan's framework. -->
```

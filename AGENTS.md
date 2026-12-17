# Project Agent Contract — Lonergan Interpretation & World Correlation

This file is the operating contract for `/home/dgk/workspace/lonergan`. It applies alongside `/home/dgk/workspace/AGENTS.md` and pairs with [`docs/METHOD.md`](docs/METHOD.md) for methodological discipline.

## 1. Project Scope & Directory Boundaries

This workspace integrates rigorous textual interpretation of Bernard Lonergan's works with empirically grounded analysis of contemporary world phenomena.

| Path | Ownership & Purpose | Constraints |
|---|---|---|
| `corpus/` | Read-only primary source texts (`corpus/books/`, `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`), raw archive staging (`corpus/_raw/`), Tier 2 pixel-QC working artifacts (`corpus/_qc/`), and tracked provenance metadata (`corpus/CATALOG.md`, `corpus/structure.json`, `corpus/manifests/`). Currently indexes 99 works (4 books, 3 essays, 79 lectures/Q&As, 13 archival notes). | **Read-only & gitignored primary texts.** Never edit, reformat, strip, or overwrite bytes in `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`, or `corpus/_raw/`, and never stage or commit files from `corpus/_qc/`. All six directories are gitignored because they hold copyrighted texts, raw downloads, or scan rasters/QC ledgers; `corpus/CATALOG.md`, `corpus/structure.json`, and `corpus/manifests/` remain tracked. Place derived indexes and metadata outside those gitignored directories. |
| `interpretations/` | Close readings and explanatory studies of Lonergan's texts (implicit definitions, pure conjugates, heuristic structures, functional specialties, cross-work development). | Ground all claims in exact primary passages and distinguish textual strata. |
| `phenomena/` | Grounded empirical and technical accounts of contemporary phenomena studied on their own terms. | Cite explicit, verifiable external sources; do not force Lonerganian vocabulary onto raw empirical documentation. |
| `correlations/` | Integrated studies bringing Lonergan's explanatory structures into bidirectional contact with documented phenomena. | Must build on grounded textual and empirical evidence and satisfy the correlation discipline in `docs/METHOD.md`. |
| `docs/` | Methodological discipline (`docs/METHOD.md`) and durable workspace design notes. | Keep concise, concrete, and consistent with `README.md` and `corpus/CATALOG.md`. |
| `scripts/` | Local corpus indexing, search, citation-verification, archive-ingestion, and Tier 2 pixel-QC utilities (`scripts/index_corpus.py`, `scripts/cite.py`, `scripts/ingest_archive.py`, `scripts/qc_tier2.py`). | Must treat existing primary texts in `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`, and `corpus/_raw/` as strictly read-only, and confine Tier 2 QC working files to gitignored `corpus/_qc/`. |
| `tests/` | Automated `unittest` suite validating corpus indexing, citation checks, and integrity invariants. | Verify behavior at real boundaries; do not mutate primary source texts. |

## 2. Citation & Provenance Rules

### Canonical Reference Format
Anchor every textual claim about Lonergan to:
1. **Edition-explicit work ID** matching the file stem in [`corpus/CATALOG.md`](corpus/CATALOG.md) — **Currently ingested work IDs (99 indexed works; authoritative registry in [`corpus/CATALOG.md`](corpus/CATALOG.md) and [`corpus/manifests/indexed_works.json`](corpus/manifests/indexed_works.json))**:
   - **Published books (`corpus/books/`, 4 works):**
     - `cwl-02-verbum` (*Verbum: Word and Idea in Aquinas*, CWL Vol. 2, 1997/2005)
     - `cwl-03-insight` (*Insight*, CWL Vol. 3, 5th ed., 1992/2005)
     - `cwl-15-macroeconomic-dynamics` (*Macroeconomic Dynamics*, CWL Vol. 15, 1999/2005)
     - `method-in-theology-1973` (*Method in Theology*, 2nd ed., 1973/2007 — **pre-CWL**, distinct from CWL Vol. 14)
   - **Promoted Bernard Lonergan Archive works (`bla-<sku>-<slug>`, 95 works: 3 in `corpus/essays/`, 79 in `corpus/lectures/`, 13 in `corpus/notes/`):**
     - Named by immutable archive SKU (`bla-<sku-lowercase>-<short-kebab-slug>`) across [`corpus/manifests/pilot-v1.json`](corpus/manifests/pilot-v1.json) (4 works), [`corpus/manifests/wave-1.json`](corpus/manifests/wave-1.json) (23 promoted works; `8630ADTE060` held in Wave 1 and subsequently promoted in Wave 2), [`corpus/manifests/wave-2.json`](corpus/manifests/wave-2.json) (26 promoted works, including all 19 1970 BC Institute lectures, 1982 LW Q&As, `96000DTE070`, `47501DTE070`, and `8630ADTE060`), [`corpus/manifests/wave-3.json`](corpus/manifests/wave-3.json) (19 promoted works covering the complete 1969 Regis College Institute on Method), [`corpus/manifests/wave-4.json`](corpus/manifests/wave-4.json) (14 promoted works completing the 15-part 1979 Boston College *Method* course alongside Wave 1's `2966ADTE070`), [`corpus/manifests/tier2-qc-pilot.json`](corpus/manifests/tier2-qc-pilot.json) (2 promoted Tier 2A/2B pixel-QC pilot works: `23640DTE070` and `18420DTE050`), and [`corpus/manifests/tier2-qc-wave1.json`](corpus/manifests/tier2-qc-wave1.json) (7 promoted Tier 2A/2B pixel-QC Wave 1 works: `28690DTE070`, `23680DTE070`, `34930DTE070`, `33980DTE080`, `13120DTE070`, `18440DTE050`, and `18430DTE050`). Representative examples: `bla-23640dte070-insight-revisited`, `bla-28690dte070-natural-right-and-historical-mindedness`, `bla-23680dte070-dialectic-of-authority` (`corpus/essays/`); `bla-85300dte070-healing-and-creating-in-history`, `bla-86700dte070-religious-experience`, `bla-87100dte070-ongoing-genesis-of-methods`, `bla-94700dte070-interview-on-mathematics`, `bla-591bcdte070-bc70-method-lecture-1a`, `bla-47501dte070-interview-with-william-ryan`, `bla-51500dte060-regis69-method-lecture-1a`, `bla-53100dte060-regis69-method-lecture-9`, `bla-2958adte070-method-1979-lecture-1a`, `bla-1910adte070-method-1979-qa-dec6` (`corpus/lectures/`); `bla-9a000d0e040-types-of-economic-law`, `bla-38100dte050-insight-ch10-s8-deleted-fragment`, `bla-8630adte060-history-notes`, `bla-18420dte050-general-character-of-mathematical-logic`, `bla-13120dte070-functional-specialties-1312`, `bla-18430dte050-mathematical-logic-last-four-days` (`corpus/notes/`). Consult [`corpus/CATALOG.md`](corpus/CATALOG.md) and [`corpus/manifests/indexed_works.json`](corpus/manifests/indexed_works.json) for the full authoritative list.
2. **Structural location**: Part, chapter, and section heading (or preface, appendix, or archival fragment/section name).
3. **Exact 1-based line range** in `corpus/<collection>/<work-id>.txt` (where `<collection>` is `books`, `essays`, `lectures`, or `notes`), formatted as `<work-id>:L<start>-L<end>` (e.g., `cwl-03-insight:L1234-L1240`, or single line `cwl-03-insight:L1234`).
4. **Archive catalog copyright boundary:** Never copy Robert M. Doran's `© Copyright 2017` Bernard Lonergan Archive catalog `description` text into tracked files (`corpus/CATALOG.md`, `corpus/manifests/`, `docs/`, `interpretations/`, etc.); write concise original provenance notes instead.

### Never Fabricate Printed Page Numbers
- **NEVER guess, recall from memory, or extrapolate printed CWL or 1973 page numbers.** The `.txt` extractions in `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, and `corpus/notes/` omit page breaks and printed pagination.
- Cite printed page numbers *only* if an explicitly verified paginated source or inline page marker is actually present and inspected. Otherwise, rely strictly on `<work-id>`, structural headings, and verified line ranges.

### Distinguish Textual Strata Explicitly
Every interpretation or correlation must keep four strata visibly distinct:
1. **Lonergan's body text** — primary authorial argument.
2. **Lonergan's footnotes / endnotes** — authorial qualifications, references, and side remarks (stored after the body/index in these `.txt` extractions).
3. **Editorial apparatus** — editors' prefaces, introductions, editorial notes, glossaries, and lexicons (e.g., Crowe & Doran in CWL 2/3; Lawrence, Byrne & Hefling in CWL 15). Never attribute editorial commentary to Lonergan himself.
4. **Our interpretive synthesis** — reconstructions, paraphrases, cross-work comparisons, and applications written in this workspace.

### Back-of-Book Indexes Are Not Primary Evidence
- **Never cite back-of-book `Index` entries as textual evidence** (e.g., `cwl-03-insight` Index begins at `L6871`, `cwl-15-macroeconomic-dynamics` at `L3779`, `method-in-theology-1973` at `L2762`).
- You may use indexes and lexicons to locate candidate topics, but every substantive citation must resolve to body text or explicitly labeled authorial/editorial notes.

### Corpus-Boundary Humility
- **Never claim Lonergan "never addressed X" or treat the locally ingested subset as his complete oeuvre.** The 99 works currently ingested across `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, and `corpus/notes/` are only an initial subset of Lonergan's broader corpus (the 25-volume *Collected Works*, standalone editions, essays, lectures, Q&A transcripts, interviews, and archival manuscripts cataloged in `corpus/CATALOG.md`).
- Scope every textual claim, developmental thesis, and perceived gap strictly to the works actually inspected, and flag relevant uningested CWL or archival works as open checkpoints for future verification.

### Referencing Uningested Lonergan Works
- **Never fabricate `<book-id>:L<start>-L<end>` line ranges or unverified printed page numbers for works not yet in `corpus/`.**
- When referencing an uningested Lonergan work (for example, to mark a developmental milestone or open checkpoint), cite it using standard bibliographic details explicitly tagged `[not yet locally ingested]`, and record any directly cited external bibliographic source in `external_refs`.

## 3. Empirical Hygiene (`phenomena/` and `correlations/`)

- **Study phenomena on their own terms first.** Document contemporary technical, institutional, scientific, economic, or cultural realities using verifiable external sources (primary documentation, datasets, peer-reviewed literature, official filings, reproducible artifacts) with full source attribution and dates.
- **Reject proof-texting, cherry-picking, and loose analogizing:**
  - *No proof-texting*: do not lift isolated Lonergan sentences out of their explanatory context to validate a pre-chosen conclusion.
  - *No cherry-picking*: include counter-evidence, boundary conditions, and competing empirical explanations alongside confirming data.
  - *No loose analogizing*: surface lexical similarity (e.g., "insight," "bias," "surplus," "horizon") is not structural equivalence; demonstrate explanatory relations or mark the discontinuity explicitly.
- **Follow [`docs/METHOD.md`](docs/METHOD.md)** to keep descriptive reporting, explanatory modeling, and normative/evaluative judgment clearly separated yet integrated.

## 4. Verification Discipline

After edits to scripts, tests, corpus metadata, or cited interpretive/correlation documents, run the relevant checks and record what passed (along with any remaining material limit):

1. **Corpus index & SHA-256 integrity check:**
   ```bash
   python3 scripts/index_corpus.py --check
   ```
   Confirm that every indexed file across `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, and `corpus/notes/` matches its byte count, line count, and SHA-256 digest in `corpus/CATALOG.md` and `corpus/structure.json`.
2. **Citation verification:**
   ```bash
   python3 scripts/cite.py verify-ref <work-id>:L<start>-L<end>
   ```
   Verify all newly added or modified textual references against the actual lines in `corpus/<collection>/<work-id>.txt` (and confirm they point to the intended stratum, not an index entry, frontmatter, or mismatched passage).
3. **Automated test suite:**
   ```bash
   python3 -m unittest discover -s tests
   ```
4. **Repository hygiene check:** Ensure `git status` shows no unintended commits of copyrighted files or working artifacts under `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`, `corpus/_raw/`, or `corpus/_qc/` and no stray temporary artifacts.

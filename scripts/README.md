# Corpus Tools (`scripts/`)

Deterministic structural indexing, citation verification, respectful archival ingestion, and Tier 2 pixel-QC utilities for the primary Bernard Lonergan texts in [`corpus/`](../corpus/). `index_corpus.py` and `cite.py` use the Python 3 standard library only; `ingest_archive.py` uses the Python 3 standard library plus Poppler (`pdfinfo`, `pdffonts`, `pdftotext`) and `/usr/share/dict/words`; `qc_tier2.py` additionally uses Pillow (`PIL`), `pdfimages`, and Tesseract `5.5.0`. All tools treat `corpus/books/` as strictly read-only and preserve public-repository copyright hygiene.

## `scripts/ingest_archive.py`

Implements the bounded, respectful, quality-gated ingestion pipeline for sole-authored primary texts from the Bernard Lonergan Archive (`docs/ARCHIVE_INGESTION_STRATEGY.md`):

- **Strict sole-Lonergan filter:** Accepts only `"Lonergan, B."`, `"B. Lonergan"`, `"Bernard Lonergan"`, or `"Lonergan, B"`, and rejects student-compiled note reconstructions.
- **Polite single-threaded fetcher:** Enforces `>= 1.5s` spacing between HTTP requests, uses a descriptive scholarly `User-Agent`, aborts immediately on HTTP `401`/`403`/`429` or anti-bot/CAPTCHA pages, and stores unmodified PDFs and fetch receipts in gitignored `corpus/_raw/bla/`.
- **Deterministic Stage 3 quality gates:**
  - PDFs (`probe_pdf` / `classify_pdf_metrics`): Inspects `pdfinfo`, `pdffonts`, `pdftotext` density/empty-page ratio (computing `trailing_blank_pages` and `interior_empty_page_ratio` so trailing 0-char Word blank pages on high-density born-digital PDFs with `>= 500` non-ws chars/page—such as `533R0DTE060`—do not false-trigger empty-page rejection, while interior empty pages and all OmniPage/scanned PDFs remain penalized identically), Unicode diacritic-aware English dictionary OOV rate (preserving intact German/French/Latin words such as *Göttingen* or *problématique* while still catching mid-word mixed-case OCR garble), multilingual born-digital scholarly quotation gating (allowing born-digital Word/TrueType PDFs with `0` OCR artifacts, clean English `median_page_oov_rate < 3%`, `oov_rate <= 20%`, and `multilingual_oov_share >= 15%` to pass `PASS_TIER1A` while keeping OmniPage scans and ToUnicode gibberish strictly gated), and OmniPage artifact patterns (`num10_prefix` `10 <Heading>` is penalized only on non-born-digital/OCR PDFs so born-digital chapter headings like `10 Foundations` do not false-positive), assigning `PASS_TIER1A`, `REVIEW_TIER2A`, `REOCR_TIER2B`, or `REJECT_TIER3`.
  - Inline HTML (`probe_inline_transcription`): Requires `>= 500` clean unescaped chars and rejects Robert Doran editorial collation-note signatures (`\bpt\s+\d+,\s*l\.` / `\(ts\s+\d+\)`).
- **Stage 4 promotion (`PASS_TIER1A` ONLY):** Writes normalized plain text with explicit `frontmatter` (`[Archival Provenance]`), optional `editors_preface` (`[Editorial / Transcriber Header]`), and `body` separation into gitignored `corpus/{essays,lectures,notes}/`, including deterministic stripping of Microsoft Word per-page margin line-number columns (e.g., `1..45` on `85200DTE070`) without altering transcript text. Non-`PASS_TIER1A` items (e.g., `REVIEW_TIER2A` or `REOCR_TIER2B`) are never promoted.
- **Metadata-only Git-trackable outputs:** Writes per-SKU provenance, gate metrics, and SHA-256 digests (zero full texts, zero copied Doran `© 2017` descriptions) to `corpus/manifests/<wave>.json` and updates the declarative registry `corpus/manifests/indexed_works.json`.

```bash
# Run the bounded 4+1 pilot (default target set)
python3 scripts/ingest_archive.py

# Dry-run specific SKUs without writing promoted texts or manifests
python3 scripts/ingest_archive.py --skus 85300DTE070,23640DTE070 --dry-run

# Run from an explicit wave manifest (pilot, Wave 1, Wave 2, Wave 3, or Wave 4)
python3 scripts/ingest_archive.py --manifest corpus/manifests/pilot-v1.json --output-manifest corpus/manifests/pilot-v1.json --registry corpus/manifests/indexed_works.json
python3 scripts/ingest_archive.py --manifest corpus/manifests/wave-1.json --output-manifest corpus/manifests/wave-1.json --registry corpus/manifests/indexed_works.json
python3 scripts/ingest_archive.py --manifest corpus/manifests/wave-2.json --output-manifest corpus/manifests/wave-2.json --registry corpus/manifests/indexed_works.json
python3 scripts/ingest_archive.py --manifest corpus/manifests/wave-3.json --output-manifest corpus/manifests/wave-3.json --registry corpus/manifests/indexed_works.json
python3 scripts/ingest_archive.py --manifest corpus/manifests/wave-4.json --output-manifest corpus/manifests/wave-4.json --registry corpus/manifests/indexed_works.json
```

## `scripts/qc_tier2.py`

Implements the active 6-stage Tier 2A (`bla_tier2a_qc`) and Tier 2B (`bla_tier2b_reocr_qc`) pixel-grounded proofread and re-OCR workflow for scanned OmniPage Bernard Lonergan Archive typescripts (specified in [`docs/TIER2_OCR_QC_WORKFLOW.md`](../docs/TIER2_OCR_QC_WORKFLOW.md)):

- **Gitignored working boundary (`corpus/_qc/`):** All extracted raw page PNGs (`raw_pages/`), 6% dark-band masked rasters (`working_pages/`), Tier 2A hotspot context strips (`strips/`), Tier 2B overlapping horizontal bands (`bands/`), `crop_manifest.json`, and `qc_ledger.json` live strictly inside gitignored `corpus/_qc/bla/<SKU>/`. Zero copyrighted scan images, raw OCR dumps, or full texts are ever committed.
- **Two operational tiers:**
  - `bla_tier2a_qc` (clean 1960s–1980s typed scans, e.g., `23640DTE070`): dual-witness alignment (embedded OmniPage 16 × border-masked Tesseract 5.5.0) producing deduplicated hotspot packets and cropped context strips for pixel-grounded adjudication.
  - `bla_tier2b_reocr_qc` (degraded 1950s mimeograph/mathematical-logic scans, e.g., `18420DTE050`): overlapping horizontal visual bands paired with non-authoritative OCR hints for full-page pixel-grounded visual transcription.
- **Five fail-closed Stage 5 promotion gates (`adjudicate-check` / `promote`):** Promotion exits non-zero and writes zero files if any gate fails:
  1. `unresolved_hotspots == 0` with valid statuses, non-empty `evidence_note`, and matching `strip_sha256` bindings.
  2. Clean post-QC `ingest_archive.compute_text_quality_metrics` (`artifact_hits == 0` and post-whitelist `oov_rate < 3.0%`).
  3. Independent Pass 2 audit (`second_pass_audit.verified == true`, distinct `reviewer != adjudicator`, `discrepancies_reopened == 0`, all hotspots `second_pass_status == "verified"`).
  4. Exact `[illegible]` span parity (`summary.illegible_spans` matches candidate text count and stays `< 1.0%` of words unless explicitly overridden).
  5. Immutable SHA-256 hash chain across `raw_pdf_sha256`, `crop_manifest_sha256`, and `qc_ledger.json`.

```bash
# Stage 1–2: polite fetch (or reuse corpus/_raw/bla/<SKU>.pdf), geometry audit, raw PNGs & 6% margin masking
python3 scripts/qc_tier2.py prepare --sku 23640DTE070 --tier 2a

# Stage 3: generate Tier 2A dual-witness hotspot strips or Tier 2B overlapping visual bands + qc_ledger.json
python3 scripts/qc_tier2.py diff --sku 23640DTE070

# Stage 5: validate all 5 hard promotion gates without mutating corpus/
python3 scripts/qc_tier2.py adjudicate-check --sku 23640DTE070

# Stage 6: promote verified text into gitignored corpus/{essays,lectures,notes}/ & update metadata-only manifest
# (e.g., corpus/manifests/tier2-qc-pilot.json or corpus/manifests/tier2-qc-wave1.json)
python3 scripts/qc_tier2.py promote --sku 23640DTE070 --manifest corpus/manifests/tier2-qc-pilot.json
```

## `scripts/index_corpus.py`

Parses all four books in `corpus/books/` (cross-checking headings against each book's embedded table of contents) plus all promoted archival works registered in [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json), verifies structural invariants, and writes or checks [`corpus/structure.json`](../corpus/structure.json) (**Schema v2**).

```bash
# Regenerate corpus/structure.json (Schema v2)
python3 scripts/index_corpus.py --write

# Verify corpus/structure.json matches a fresh parse and SHA-256 checksums for all indexed works
python3 scripts/index_corpus.py --check

# In clean public checkouts without gitignored archival .txt files, validate stored archival schema while checking present texts
python3 scripts/index_corpus.py --check --allow-missing-archival
```

Optional overrides: `--corpus-dir <path>`, `--registry <path>`, `--output <path>`, `--allow-missing-archival`.

## `scripts/cite.py`

Queries [`corpus/structure.json`](../corpus/structure.json) and the local primary texts (`corpus/books/`, `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`) for outlines, zone- and collection-filtered searches, exact passage excerpts, and citation verification.

### Currently indexed `book_id` values (99 works; authoritative registry in [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json) and [`corpus/CATALOG.md`](../corpus/CATALOG.md))
- **Books (`corpus/books/`, 4 works):**
  - `cwl-02-verbum` — *Verbum: Word and Idea in Aquinas* (CWL Vol. 2)
  - `cwl-03-insight` — *Insight: A Study of Human Understanding* (CWL Vol. 3)
  - `cwl-15-macroeconomic-dynamics` — *Macroeconomic Dynamics: An Essay in Circulation Analysis* (CWL Vol. 15)
  - `method-in-theology-1973` — *Method in Theology* (2nd ed., 1973)
- **Essays (`corpus/essays/`, 3 works):**
  - `bla-23640dte070-insight-revisited` (*Insight Revisited*, Tier 2A pilot), `bla-28690dte070-natural-right-and-historical-mindedness` (*Natural Right and Historical Mindedness*, Tier 2A Wave 1), `bla-23680dte070-dialectic-of-authority` (*Dialectic of Authority*, Tier 2A Wave 1).
- **Lectures & Q&As (`corpus/lectures/`, 79 works):**
  - Representative IDs: `bla-85300dte070-healing-and-creating-in-history`, `bla-86700dte070-religious-experience`, `bla-86900dte070-religious-knowledge`, `bla-87100dte070-ongoing-genesis-of-methods`, `bla-814a0dte070-sacralization-and-secularization`, `bla-94700dte070-interview-on-mathematics`, `bla-43200dte060-qa-dimensions-of-meaning`, `bla-809a0dte070-lw-1974-qa-1`..`bla-2966adte070-method-1979-qa`, `bla-591bcdte070-bc70-method-lecture-1a`..`bla-609bcdte070-bc70-method-lecture-10b`, `bla-9991adte080-lw-1982-qa-1`..`bla-9993bdte080-lw-1982-qa-4`, `bla-96000dte070-response-to-william-dych`, `bla-47501dte070-interview-with-william-ryan`, `bla-51500dte060-regis69-method-lecture-1a`..`bla-533r0dte060-regis69-extra-qa`, `bla-2958adte070-method-1979-lecture-1a`..`bla-1910adte070-method-1979-qa-dec6`.
- **Archival Notes (`corpus/notes/`, 13 works):**
  - Representative IDs: `bla-9a000d0e040-types-of-economic-law`, `bla-8730adte060-mediation-notes`, `bla-8630adte060-history-notes`, `bla-52700dtel60-two-apprehensions-of-man`, `bla-472a0dte060-method-internal-problem-rejected-page`, `bla-35100dte050-practical-value-of-insight-fragment`, `bla-38100dte050-insight-ch10-s8-deleted-fragment`, `bla-18420dte050-general-character-of-mathematical-logic` (Tier 2B pilot), `bla-34930dte070-intro-to-1979-macroeconomics-course` (Tier 2A Wave 1), `bla-33980dte080-circulation-analysis-gpke-references` (Tier 2A Wave 1), `bla-13120dte070-functional-specialties-1312` (Tier 2B Wave 1), `bla-18440dte050-development-of-mathematical-logic` (Tier 2B Wave 1), `bla-18430dte050-mathematical-logic-last-four-days` (Tier 2B Wave 1).
- See [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json) and [`corpus/CATALOG.md`](../corpus/CATALOG.md) for the complete list of all 99 indexed IDs (4 books + 95 archival works).

### Subcommands

```bash
# 1. Outline: list collection, archive provenance (if any), zones, and body/appendix hierarchy
python3 scripts/cite.py outline cwl-03-insight --max-level 2
python3 scripts/cite.py outline bla-85300dte070-healing-and-creating-in-history
python3 scripts/cite.py outline bla-87100dte070-ongoing-genesis-of-methods

# 2. Search: defaults to --zones body,appendix; supports --book and --collection filters
python3 scripts/cite.py search "pure conjugates" --book cwl-03-insight
python3 scripts/cite.py search "healing" --collection lectures
python3 scripts/cite.py search "functional economic" --collection notes,books
python3 scripts/cite.py search "functional specialt(y|ies)" --book method-in-theology-1973 --regex

# 3. Show: display exact lines with canonical citation header (colon ref or positional lines)
python3 scripts/cite.py show cwl-03-insight:L1629-L1631
python3 scripts/cite.py show bla-85300dte070-healing-and-creating-in-history:L18-L25
python3 scripts/cite.py show bla-9a000d0e040-types-of-economic-law:L28-L35

# 4. Verify-ref: validate a line span and resolve its zone + section breadcrumb
python3 scripts/cite.py verify-ref cwl-03-insight:L1629-L1631 --body-only
python3 scripts/cite.py verify-ref bla-94700dte070-interview-on-mathematics:L24-L35 --body-only
```

### `search` Options
- `--book <id>`: restrict to one or more work IDs (repeatable or comma-separated).
- `--collection <list>`: restrict to one or more collections (`books`, `essays`, `lectures`, `notes`; repeatable or comma-separated).
- `--zones <list>`: comma-separated zone names or `all` (default: `body,appendix`).
- `--regex`: treat `<query>` as a Python regular expression.
- `--case-sensitive`: case-sensitive match (default: case-insensitive).
- `--context N`: show `N` lines before and after each match (default: `0`).
- `--limit N`: maximum matches displayed; `0` for unlimited (default: `50`).
- `--full-lines`: print full lines instead of match-centered snippets.
- `--json`: emit structured JSON output.

### `verify-ref` Exit Codes
- `0`: valid `book_id`, `1 <= start_line <= end_line <= total_lines`, and (when `--body-only` is set) the entire span lies strictly within the `body` zone.
- `1`: unknown `book_id`, out-of-range or inverted line span, or non-`body` zone overlap when `--body-only` is set.

## `corpus/structure.json` Schema (v2)

Top-level object:
- `schema_version` (`int`): currently `2`.
- `corpus_dir` (`str`): relative default books path (`"corpus/books"`).
- `books` (`list[object]`): ordered list of all indexed works across `books`, `essays`, `lectures`, and `notes` (key name retained for Schema v1 backward compatibility).

Each work object contains:
- `book_id` (`str`), `filename` (`str`), `rel_path` (`str`), `collection` (`"books" | "essays" | "lectures" | "notes"`)
- `source_tier` (`"published_book" | "bla_tier1a_pdf" | "bla_tier1a_inline" | "bla_tier2a_qc" | "bla_tier2b_reocr_qc"`)
- `archive_sku` (`str | null`), `archive_url` (`str | null`), `raw_sha256` (`str | null`) — `null` for published books
- `title` (`str`), `edition` (`str`)
- `sha256` (`str`): SHA-256 hex digest of the normalized `.txt` bytes at `rel_path`
- `total_lines` (`int`): 1-based line count (`splitlines()`)
- `zones` (`list[object]`): contiguous, non-overlapping partition of `1..total_lines`, each with `name`, `start_line`, `end_line`. Zone names are drawn from: `frontmatter`, `editors_preface`, `body`, `appendix`, `lexicon`, `editorial_notes`, `index`, `endnotes`.
- `sections` (`list[object]`): ordered hierarchical sections in `body` (and `appendix` where present), each with `id`, `zone`, `kind`, `number`, `title`, `raw_heading`, `level`, `parent`, `start_line`, `end_line`.

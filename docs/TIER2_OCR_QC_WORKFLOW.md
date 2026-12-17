---
id: tier2-ocr-qc-workflow
title: Tier 2A/2B Proofread & Re-OCR Workflow for Scanned Archive Typescripts
status: active
updated: 2026-12-17
---

# Tier 2A/2B Proofread & Re-OCR Workflow for Scanned Archive Typescripts

This document specifies a repeatable, pixel-grounded proofread and re-OCR workflow for admitting scanned Bernard Lonergan Archive (`bernardlonergan.com`) typescripts from Waves 4–5 of [`docs/ARCHIVE_INGESTION_STRATEGY.md`](ARCHIVE_INGESTION_STRATEGY.md) into the locally indexed primary-text corpus. It aligns with [`AGENTS.md`](../AGENTS.md), [`docs/METHOD.md`](METHOD.md), [`scripts/ingest_archive.py`](../scripts/ingest_archive.py), and [`scripts/index_corpus.py`](../scripts/index_corpus.py), and establishes an explicit boundary with the sibling handwritten-manuscript workspace at `/home/dgk/workspace/lonergan-transcription`.

**Scope boundary:** This workflow is **active** as of `2026-12-12`: [`scripts/qc_tier2.py`](../scripts/qc_tier2.py) is implemented, `corpus/_qc/` is gitignored, `bla_tier2b_reocr_qc` is supported in [`scripts/index_corpus.py`](../scripts/index_corpus.py), the Bounded 2-SKU Pilot (`23640DTE070` + `18420DTE050`; [`corpus/manifests/tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json)) passed all seven acceptance criteria, and **Tier 2 QC Wave 1** (`7` SKUs; [`corpus/manifests/tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json)) completed all remaining eligible Wave 4–5 typescripts on `2026-12-17` (`9` promoted Tier 2A/2B pixel-QC works total; `99` indexed works across the workspace). Empirical baseline metrics in Section 2 were measured on `2026-12-12` against cached `corpus/_raw/bla/23640DTE070.pdf` and two bounded single-threaded (`>= 1.5s` spacing) probe PDFs.

---

## 1. Purpose, Scope & Boundary with `lonergan-transcription`

With Waves 1–4 of the born-digital Tier 1A ingestion complete (**90 indexed works** across `corpus/books/`, `corpus/lectures/`, and `corpus/notes/`, tracked in [`corpus/CATALOG.md`](../corpus/CATALOG.md) and [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json)), the remaining highest-value English archive targets in [`docs/ARCHIVE_INGESTION_STRATEGY.md`](ARCHIVE_INGESTION_STRATEGY.md) are **scanned typescripts** produced with `ScanSoft OmniPage 16` OCR overlays. Under [`scripts/ingest_archive.py`](../scripts/ingest_archive.py), every OmniPage PDF is automatically barred from `PASS_TIER1A` promotion because embedded OCR overlays contain silent proper-noun, punctuation, margin-noise, and symbol corruptions.

To avoid either contaminating `corpus/` with unverified OCR or over-engineering a manuscript-transcription stack for clean typescripts, scanned archive PDFs follow a strict **three-way split**:

| Track | Source Profile | Target Wave 4–5 SKUs | Required Workflow | Workspace Ownership |
|---|---|---|---|---|
| **Tier 2A** (`bla_tier2a_qc`) | **Clean 1960s–1980s typed scans** with readable `ScanSoft OmniPage 16` overlays (unembedded Type 1 fonts, OOV `< 6%`, low/zero formal artifact hits, localized OCR drift and microfilm border noise). | `23640DTE070`, `28690DTE070`, `23680DTE070`, `34930DTE070`, `33980DTE080` *(all promoted)* | **Dual-Witness Alignment** (OmniPage 16 × border-masked Tesseract 5.5.0) + **Pixel-Grounded Hotspot Adjudication** + independent second-pass audit. | This workspace (`/home/dgk/workspace/lonergan`) via [`scripts/qc_tier2.py`](../scripts/qc_tier2.py). |
| **Tier 2B** (`bla_tier2b_reocr_qc`) | **Degraded 1950s mimeograph / ditto / typewriter scans** with broken OmniPage 16 overlays (`OOV > 6%` or dense `°`/list-prefix artifacts) and/or formal mathematical logic notation (`⊃`, `≡`, `~`, `∨`, `·`, `∀`, `∃`, `⊢`, `∈`). | `18420DTE050`, `18440DTE050`, `18430DTE050`, `13120DTE070` *(empirically re-triaged from Tier 2A; all promoted)* | **Full-Page / Banded Pixel-Grounded Visual Transcription** from masked native rasters (classical OCR retained only as non-authoritative alignment hints) + independent second-pass audit. | This workspace (`/home/dgk/workspace/lonergan`) via [`scripts/qc_tier2.py`](../scripts/qc_tier2.py). |
| **Tier 3 / Mixed Handwritten** (`REJECT_TIER3` -> Handoff) | **Handwritten manuscript scans** (`D0` SKUs, cursive script, marginalia, geometric/conceptual diagrams, or image-only scans lacking usable text). | `20510D0E060` (handwritten script portions) and all `D0` handwritten archive PDFs | **Explicit Handoff.** Requires facsimile-linked region inventories, writer-specific allograph comparison, diagram tracing, and diplomatic-layer encoding. | Sibling workspace `/home/dgk/workspace/lonergan-transcription` (governed by `/home/dgk/workspace/lonergan-transcription/docs/METHOD.md` and `/home/dgk/workspace/lonergan-transcription/docs/FULL_PAGE_REVIEW.md`). |

### Harmonization Rules with `/home/dgk/workspace/lonergan-transcription`

Although typed scans in this workspace promote to canonical plain text in `corpus/essays/`, `corpus/lectures/`, or `corpus/notes/` rather than facsimile-linked TeX proofs, Stages 2–5 adopt four methodological safeguards directly from `/home/dgk/workspace/lonergan-transcription/docs/METHOD.md` and `/home/dgk/workspace/lonergan-transcription/docs/FULL_PAGE_REVIEW.md`:

1. **Source-pixel primacy & non-destructive transforms:** Preserve untouched native scan PNGs before any margin masking or scaling; record exact pixel crop coordinates and SHA-256 digests so every adjudicated reading traces back to original scan pixels.
2. **Four-layer separation:** Keep *(1) Facsimile* (`corpus/_raw/bla/` & raw PNGs), *(2) Diplomatic QC Witness* (`corpus/_qc/bla/<SKU>/qc_ledger.json` with literal spelling, deletions, insertions, and uncertain spans), *(3) Canonical Plain-Text Witness* (`corpus/{essays,lectures,notes}/bla-<sku>-<slug>.txt`), and *(4) Interpretive Synthesis* (`interpretations/`, `correlations/`) strictly separate.
3. **Anti-hallucination & rival-reading discipline:** Treat both OCR outputs and VLM suggestions as **hypotheses**, never as ground truth. Never silently conform an archival typescript to a remembered published edition (e.g., CWL 13 *A Second Collection*, CWL 16 *A Third Collection*, or CWL 18 *Phenomenology and Logic*). Preserve `[illegible]` rather than fabricating fluent text when ink is absent or ambiguous.
4. **Mixed-script triage (`20510D0E060`):** When a PDF mixes typed and handwritten pages, Stage 1 page-level geometry audit partitions the item by page: handwritten script/diagram pages route exclusively to `/home/dgk/workspace/lonergan-transcription`, and no partial work may be promoted to `corpus/` without explicit page-coverage accounting in `[Archival Provenance]`.

---

## 2. Empirical Scan Diagnostics & Classical Re-OCR Findings (`2026-12-12`)

To ground the pipeline architecture in measured scan physics rather than assumptions, three representative Wave 4–5 PDFs were benchmarked on `2026-12-12` using Poppler `25.03.0` (`pdfinfo`, `pdffonts`, `pdfimages`), Pillow `11.1.0`, Tesseract `5.5.0` (`-l eng --oem 1 --psm 3`), and the exact quality-gate functions in [`scripts/ingest_archive.py`](../scripts/ingest_archive.py) (`probe_pdf`, `compute_text_quality_metrics`):

- **Cached Tier 2A baseline:** `corpus/_raw/bla/23640DTE070.pdf` (*Insight Revisited*, all 15 pages).
- **Temporary Tier 2B probe (deleted immediately from `/tmp`):** `18420DTE050.pdf` (*General Character of Mathematical Logic*, all 5 pages).
- **Temporary Tier 2A probe (deleted immediately from `/tmp`):** `28690DTE070.pdf` (*Natural Right and Historical Mindedness - typescript*, full 20-page PDF inspection + pages 1–3 OCR comparison).

### 2.1 Observed Scan Geometry (`pdfinfo`, `pdffonts`, `pdfimages -list`)

| SKU | Title | Bytes | Pages | `pdfinfo` Creator / Producer | `pdffonts` Signature | `pdfimages -list` Geometry (Every Page) | Stage 3 Gate Verdict |
|---|---|---:|---:|---|---|---|---|
| `23640DTE070` | *Insight Revisited* | 544,394 | 15 | *(empty)* / `ScanSoft OmniPage 16` | 9 unembedded Type 1 fonts (`Courier`, `Times-Roman`, `Helvetica`, `ZapfDingbats`, variants; `emb=no`) | 1 image/page, `1376–1392 × 1980` px, `gray`, 1 comp, **1-bit JBIG2**, **`150 × 150` PPI**, `23.1K–35.6K`/pg | `REVIEW_TIER2A` |
| `28690DTE070` | *Natural Right and Historical Mindedness - typescript* | 528,770 | 20 | *(empty)* / `ScanSoft OmniPage 16` | 11 unembedded Type 1 fonts (`Courier`, `Times-Roman`, `Helvetica`, `ZapfDingbats`, variants; `emb=no`) | 1 image/page, `1344–1408 × 1996` px, `gray`, 1 comp, **1-bit JBIG2**, **`150 × 150` PPI**, `16.6K–26.0K`/pg | `REVIEW_TIER2A` |
| `18420DTE050` | *General Character of Mathematical Logic* | 214,608 | 5 | *(empty)* / `ScanSoft OmniPage 16` | 6 unembedded Type 1 fonts (`Helvetica`, `Times-Bold`, `Times-Roman`, `Courier`, variants; `emb=no`) | 1 image/page, `1392 × 1980` px, `gray`, 1 comp, **1-bit JBIG2**, **`150 × 150` PPI**, `35.2K–37.9K`/pg | `REOCR_TIER2B` |

**Scan-physics observation:** All three archive scans share an identical digitization profile: **single axis-aligned 1-bit monochrome JBIG2 page rasters at `150 × 150` PPI** (`~1344–1408 × 1980–1996` px) with black microfilm/photocopy shadow bars along the outer margins (measured up to **`88.3%–89.2%` black pixel density** inside the outer 5% right margin and **`64.8%–87.9%` black density** inside the outer 5% bottom margin on `23640DTE070` pages 1–5).

### 2.2 Full 15-Page Benchmark: `23640DTE070` (*Insight Revisited*, Tier 2A)

| OCR Witness (`23640DTE070`, 15 pp.) | Non-WS Chars/pg | Eval Words | OOV Words | Overall OOV | Median Page OOV | Artifact Hits | Margin-Noise Lines | Observed Error Profile |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **OmniPage 16** (`pdftotext`) | 1,748.53 | 3,344 | 95 | **2.84%** | 2.10% | 0 | 25 | Low OOV, but real silent drift: `©` -> `0`, `Lonergan` -> `Loriergan`, `.::authors`, `GermanAn`, `SteiSanu`, `begani`, `pirT`, `I/bidding`, and margin noise `47 ' )`. |
| **Tesseract 5.5.0 — Uncropped** (`--dpi 150`) | 1,741.80 | 3,344 | 117 | **3.50%** *(3.59% default DPI)* | 2.76% | 0 | — | Recovers `Lonergan` where OmniPage erred, but introduces `cauthors`, `alse`, `sinee`, `froma`, `provinee`, `studants`, `beok`, `sertQin`, `aseribed`. |
| **Tesseract 5.5.0 — Border-Masked 2× LANCZOS** (`6%` dark-band detector, `--dpi 300`, 24px white pad) | 1,756.53 | 3,358 | 147 | **4.38%** | 3.29% | 0 | **6** *(down from 25)* | Removes right (`58–67 px`) and bottom (`18–110 px`) microfilm shadow bands safely without touching body text; 2× LANCZOS on 1-bit glyphs adds slight `.`/`,` ringing and `mathematies`, `O'Mara,`, `Josephts`, `Newmants`. |
| **Tesseract 5.5.0 — Wide 12% Margin Crop 2× LANCZOS** *(diagnostic contrast)* | 1,698.13 | 3,197 | 134 | **4.19%** | 3.26% | 0 | — | Eliminates page-1 top-edge noise (`47 ' )`), but `12%` dark-threshold scanning risks clipping dense top/bottom body lines (`-50` chars/pg); therefore rejected in favor of bounded `6%` border masking + margin-noise flagging. |

**Dual-Witness Agreement & Hotspot Yield (`23640DTE070`, 15 pp., OmniPage 16 vs. Border-Masked 2× Tesseract 5.5.0 `--dpi 300`):**

- **Token counts:** `5,202` OmniPage whitespace tokens vs. `5,278` border-masked Tesseract whitespace tokens.
- **Exact whitespace-token agreement:** **`91.89%`** (`88.59%` under the over-wide 12% crop; `90.22%` if the right microfilm shadow bar is left unmasked).
- **Normalized alphanumeric token agreement:** **`94.61%`** (per-page range `88.32%`–`99.42%`).
- **Exact line-level agreement:** **`49.27%`** (depressed primarily by punctuation `.`/`,` divergence and line-wrap differences, not whole-line word loss).
- **Raw hotspot counts (before deduplicating overlapping spans):**
  - `engine_disagreement`: **`336` spans** (`22.4`/page; many are single-character `.` vs `,` or capitalization checks)
  - `oov_token` (OmniPage): **`95` tokens** (`6.3`/page; includes legitimate scholarly terms like `nominalist`, `illative`, `scholasticate`, `tertianship`, `hypostatic`, `biennium`, `veritas`, `sociale`, `populaire`, `mouvements`)
  - `ocr_artifact`: **`0`**
  - `non_ascii_symbol`: **`12`**
  - `margin_noise_line`: **`25`** in OmniPage reduced to **`6`** in border-masked Tesseract.

### 2.3 Bounded Probe Benchmarks: `28690DTE070` (Tier 2A) & `18420DTE050` (Tier 2B)

| SKU & Scope | Witness | Non-WS Chars/pg | Eval Words | OOV Words | OOV Rate | Median Pg OOV | Effective Artifacts | Dual-Witness Agreement (Omni vs. Cropped 2× Tess) | Hotspot Breakdown |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| **`28690DTE070`** *(pp. 1–3 of 20, Tier 2A)* | OmniPage 16 | 1,383.33 | 567 | 2 | **0.35%** | 0.47% | 0 | Exact tok: **89.78%**<br>Norm tok: **95.24%**<br>Exact line: **41.11%** | `54` disagreement spans (`18.0`/pg), `2` OOV (`ontology`, split `ness`), `0` artifacts, `2` non-ASCII, `5` margin-noise lines. |
| **`28690DTE070`** *(pp. 1–3 of 20, Tier 2A)* | Tess Uncropped | 1,385.00 | 563 | 5 | **0.89%** | 1.04% | 0 | *(same pair)* | Errors: `conorete`, `understamling`, `thistorical`, `mants`. |
| **`28690DTE070`** *(pp. 1–3 of 20, Tier 2A)* | Tess Cropped 2× LANCZOS | 1,342.67 | 542 | 8 | **1.48%** | 1.61% | 0 | *(same pair)* | Errors: `diffioulty`, `econony`, `custoitary`, `understanmling`, `@` for `a`, plus systematic `.` -> `,` ringing (`situation.` -> `situation,`, `realize.` -> `realize,`). |
| **`18420DTE050`** *(all 5 pp., Tier 2B)* | OmniPage 16 | 1,811.40 | 1,059 | 80 | **7.55%** | 7.11% | **50** *(44 `°`, 4 `Ao`/`Bo`, 2 `10`)* | Exact tok: **73.54%**<br>Norm tok: **78.84%**<br>Exact line: **10.45%** | `271` disagreement spans (**`54.2`/pg**), `80` OOV, `50` artifacts, `46` non-ASCII (`°`), `3` margin-noise lines. |
| **`18420DTE050`** *(all 5 pp., Tier 2B)* | Tess Uncropped | 1,814.40 | 1,056 | 138 | **13.07%** | 12.79% | 4 | *(same pair)* | Errors: `condidered`, `sontribution`, `logis`, `sutomatic`, `mathomaties`, `baala`. |
| **`18420DTE050`** *(all 5 pp., Tier 2B)* | Tess Cropped 2× LANCZOS | 1,819.00 | 1,061 | 136 | **12.82%** | 12.84% | 3 | *(same pair)* | Errors: `GEYERAL`, `Desoriptive Appreach`, `6riginal`, `mitable`, `completenoss`, `trathematless`, `psrclpient`, `178)` for `1784`, plus p. 1/p. 5 mimeograph noise. |

**Representative `18420DTE050` (1957 Mathematical Logic) Corruption Patterns Observed:**
- **Section & list numbering collapse:** Typed `A.`, `B.`, `1.`, `2.`, `3.`, `4.` become `Ao`, `Bo`, `10`, `20`, `30`, `40` in OmniPage 16 (and `Ae`, `Bo`, `lo`, `2o`, `3c` in Tesseract) because faded 1950s mimeograph periods render as tiny hollow ink rings read as `o`/`0`/`°`.
- **Punctuation & abbreviation mangling:** Periods after words become degree signs (`attempted°`, `properties°`, `technical°`, `rules°`, `model°`, `eogo` for `e.g.`, `00600` for ellipses `.....`), while numerals and Roman numerals corrupt (`1784` -> `178)`, `MDCCLXIV` followed by `o` instead of `.`).
- **Severe lexical breakdown across both engines:** OmniPage outputs `DesamtaaLlangli`, `completeneas`, `shidh`, `beoomes`, `basiso`, `calculue`, `setao`, `vformalv`, `symboliceteohnical`, `sdholastic`, `wark`, `De Moivrels`; Tesseract independently outputs `GEYERAL`, `condidered`, `6riginal`, `sontribution`, `montal`, `intel Jjgonce`, `virtuelities`, `trathematless`. Per-page normalized agreement drops monotonically from `85.65%` (p. 1) to `69.45%` (p. 5).

### 2.4 Core Engineering Finding

1. **Classical Tesseract 5.5.0 alone CANNOT support blind promotion.** On 150-PPI 1-bit JBIG2 scans, Tesseract 5.5.0 scores **`3.50%–4.38%` OOV on Tier 2A** (`23640DTE070`) and **`12.82%–13.07%` OOV on Tier 2B** (`18420DTE050`)—worse in raw English OOV than OmniPage 16, and prone to period-to-comma (`.` -> `,`) ringing when 1-bit dots are upscaled with `LANCZOS` resampling.
2. **OmniPage 16 alone is equally unsafe for blind promotion.** Even when OmniPage 16 scores `< 3%` OOV and `0` formal artifact hits (`23640DTE070` at `2.84%`, `28690DTE070` pp. 1–3 at `0.35%`), it silently corrupts proper nouns, symbols, and margins (`Loriergan`, `0` for `©`, `.::authors`, `47 ' )`, split `ness`).
3. **Deterministic dark-border masking removes microfilm edge noise safely when bounded.** Inspecting only the outer `6%` margin window for solid dark shadow bands (`>= 25%` black density) eliminates right/bottom microfilm frames (`58–110 px`) and drops margin-noise lines sharply (`25` -> `6` on `23640DTE070`) without risking body-line clipping (unlike wider `12%` crops).
4. **Minimum sound architecture — Dual-Witness Alignment (Tier 2A) vs. Full-Page Visual Transcription (Tier 2B):**
   - On **Tier 2A**, OmniPage 16 and border-masked Tesseract 5.5.0 make largely **uncorrelated** errors (`94.61%–95.24%` normalized token agreement): where OmniPage reads `Loriergan`, Tesseract reads `Lonergan`; where Tesseract reads `mathematies` or `O'Mara,`, OmniPage reads `mathematics` and `O'Hara.`. Aligning both witnesses isolates nearly every real defect into a compact, pixel-checkable hotspot packet.
   - On **Tier 2B**, dual-witness agreement collapses (`73.54%` exact / `78.84%` normalized, `54+` disagreements/page) and neither classical engine reliably parses 1950s mimeograph glyphs or mathematical logic operators. Tier 2B therefore **bypasses spot-diffing** and uses **full-page / banded pixel-grounded visual transcription** with classical OCR retained only as a secondary cross-check.

---

## 3. 6-Stage Proofread / Re-OCR Pipeline ([`scripts/qc_tier2.py`](../scripts/qc_tier2.py))

```text
Stage 1: Polite Fetch & Scan Geometry Audit
         (PoliteFetcher >=1.5s -> corpus/_raw/bla/<SKU>.pdf + pdfinfo/pdffonts/pdfimages -list)
         |
         v
Stage 2: Native Raster Extraction & Deterministic Margin Masking
         (pdfimages -png -> raw_pages/p-NNN.png; 6% dark-band masker -> working_pages/p-NNN.png + crop_manifest.json)
         |
         +-----------------------------+-----------------------------+
         | Tier 2A (clean typescript)  | Tier 2B (degraded / logic)  |
         v                             v                             |
Stage 3A: Dual-Witness Diff &          Stage 3B: Overlapping Band    |
          Hotspot Packet Generator               Visual Prep         |
          (OmniPage x Cropped Tess               (2-3 bands/page +   |
           -> strips/ + qc_ledger.json)           OCR hint packet)   |
         |                             |                             |
         +-----------------------------+-----------------------------+
         v
Stage 4: Pixel-Grounded Visual Adjudication & Anti-Hallucination Protocol
         (Native Multimodal Agent read_file OR Optional Batch VLM w/ immutable receipts -> qc_ledger.json)
         |
         v
Stage 5: Mandatory Independent Second-Pass Audit & Deterministic Promotion Gate
         (Separate pass checks raw pixels; enforce unresolved==0, post-QC clean metrics, second_pass_verified==true)
         |
         v
Stage 6: Canonical Normalization, Schema v2 Indexing & Public-Repo Zero-Leak Storage
         (corpus/{essays,lectures,notes}/ + corpus/manifests/tier2-qc-<wave>.json + index_corpus.py --write/--check)
```

All working rasters, strips, VLM receipts, and ledgers live strictly inside **gitignored** `corpus/_qc/bla/<SKU>/`. No copyrighted scan image, raw OCR dump, or full transcribed text is ever tracked in Git.

### Stage 1: Polite Fetch & Scan Geometry Audit

- **Reuse existing polite fetcher:** Import `PoliteFetcher`, `check_author_and_provenance`, and `probe_pdf` directly from [`scripts/ingest_archive.py`](../scripts/ingest_archive.py) (single-threaded, `>= 1.5s` inter-request delay, scholarly `User-Agent`, immediate `PoliteFetchAbortError` hard-stop on HTTP `401`/`403`/`429` or any CAPTCHA/anti-bot page).
- **Immutable raw cache:** Reuse already-cached `corpus/_raw/bla/<SKU>.pdf` + `<SKU>.receipt.json` whenever present (e.g., `23640DTE070.pdf`); verify `raw_pdf_sha256` against the receipt before proceeding.
- **Scan geometry audit (`pdfimages -list`):** Verify every page's embedded image count, dimensions, color/bpc, compression (`jbig2`, `ccitt`, `jpeg`), and PPI. Flag anomalies immediately:
  - Standard single axis-aligned raster per page (`1 image/page`) -> native `pdfimages -png` extraction.
  - Multi-strip/tiled or vector-composite page (`!= 1 image/page`) -> fallback to `pdftoppm -png -r 300` with explicit note in `crop_manifest.json`.
  - Mixed handwritten pages detected during initial page triage -> quarantine handwritten pages for `/home/dgk/workspace/lonergan-transcription` handoff.

### Stage 2: Native Raster Extraction & Deterministic Margin Masking

- **Preserve raw facsimiles untouched:** Extract native page rasters into `corpus/_qc/bla/<SKU>/raw_pages/p-001.png`, `p-002.png`, ... (`pdfimages -png`, preserving native 1-bit pixels with zero resampling).
- **Deterministic 6% dark-band border masker (Pillow):**
  - Scan strictly within the outer `6%` left/right/bottom window and outer `5%` top window for microfilm shadow bands (`row_dark >= 0.25` or `col_dark >= 0.25`) or outer `1.5%` edge frame streaks (`>= 0.05`), stepping past the innermost detected band plus a `6 px` safety trim (hard-capped at `6%` so body text lines are never clipped).
  - Add a clean `24 px` white border padding around the masked raster so OCR line-segmentation never fails near page boundaries.
  - Emit **two** working rasters per page in `corpus/_qc/bla/<SKU>/working_pages/`:
    1. `p-NNN-masked-1x.png` (native 150-PPI masked bitmap for clean pixel-exact inspection and `--dpi 150` Tesseract comparison without 1-bit LANCZOS period ringing), and
    2. `p-NNN-masked-2x.png` (`2× LANCZOS` upscaled + padded raster for `--dpi 300` Tesseract witness and readable multimodal review).
- **Coordinate provenance (`crop_manifest.json`):** Record `raw_sha256`, `orig_size`, exact `crop_box [x0, y0, x1, y1]`, `scale_factor`, `pad_px`, and `working_sha256` for every page so any hotspot bounding box maps back deterministically to raw scan pixels.

### Stage 3: Dual-Witness Diff & Hotspot Packet Generation (Tier 2A) vs. Banded Visual Prep (Tier 2B)

#### Tier 2A Path — Dual-Witness Alignment & Hotspot Packets
1. Run Tesseract `5.5.0` (`-l eng --oem 1 --psm 3`) on masked working rasters alongside the embedded OmniPage 16 text (`pdftotext`). (Retain `--dpi 150` 1× masked Tesseract as an optional tie-breaker when 2× LANCZOS triggers `.`/`,` punctuation ringing.)
2. Align OmniPage and Tesseract per page with `difflib.SequenceMatcher` (whitespace-token and line alignment) and emit deduplicated hotspot records across six explicit categories:
   - `engine_disagreement`: any non-equal token span between OmniPage 16 and cropped Tesseract 5.5.0 (collapsing adjacent disagreements on the same line into one reviewable span).
   - `oov_token`: any token flagged OOV by `ingest_archive._evaluate_text_oov` even if both engines agreed (catches shared OCR mistakes on faded glyphs).
   - `ocr_artifact`: any hit on `ARTIFACT_DEGREE_ALPHA_RE`, `ARTIFACT_BAD_LIST_PREFIX_RE`, `ARTIFACT_NUM10_PREFIX_RE`, `\uFFFD`, or stray control chars.
   - `non_ascii_symbol`: any non-ASCII glyph (`©`, `°`, `§`, `é`, `ü`, smart quotes, dingbats, dashes) requiring visual confirmation.
   - `margin_noise_line`: short isolated lines (`<= 4` non-ws chars) that are not valid page numbers, list labels, or headings (e.g., `47 ' )`).
   - `math_logic_symbol`: any logical connective, quantifier, set/relation symbol, or suspicious symbol substitution (`vformalv`, `00600`, `178)`, stray `=`, `~`, `⊃`, `≡`).
3. **Cropped PNG evidence strips:** Using Tesseract TSV bounding boxes (`tesseract ... tsv`) mapped via `crop_manifest.json`, slice a generous horizontal context strip (`±1` line vertically, full line width horizontally) from the native scan into `corpus/_qc/bla/<SKU>/strips/<hotspot_id>.png` so the reviewer sees ascenders, descenders, baseline punctuation, and neighboring words directly from source pixels.

#### Tier 2B Path — Full-Page / Banded Visual Transcription Prep
Because classical OCR agreement drops to `~73%–79%` (`54+` disagreements/page) on 1950s mimeograph/mathematical-logic typescripts (`18420DTE050`), spot-diffing misses shared failures and swamps reviewers with fragmented strips. Instead:
1. Partition each masked page into **2–3 overlapping horizontal bands** (~45%–55% page height each, with `10%` vertical overlap so no line splits invisibly across a band edge) saved to `corpus/_qc/bla/<SKU>/bands/p-NNN-bM.png`, paired with the full masked page image for layout context.
2. Package OmniPage 16 and cropped Tesseract 5.5.0 page outputs strictly as **labeled, non-authoritative hint text** alongside the bands—never as a base draft assumed correct.

### Stage 4: Pixel-Grounded Visual Adjudication & Anti-Hallucination Protocol

#### Verified Host Tooling Options (2026-12-12)
The workflow supports two concrete, host-verified adjudication runners producing the exact same immutable `qc_ledger.json` artifact:

1. **Path A — Native Multimodal Agent Visual Review (Default for Pilots & Short Works):**
   - The agent inspects `working_pages/p-NNN-masked-2x.png`, `strips/<hotspot_id>.png`, or `bands/p-NNN-bM.png` directly via native multimodal `read_file`.
   - Requires **zero external API keys**, leaves zero third-party cloud egress, and cleanly handles 5–15 page works (`23640DTE070`, `18420DTE050`, `34930DTE070`, `33980DTE080`, `18440DTE050`).
2. **Path B — Optional Batch VLM Runner (For Longer Multi-Page Tier 2B Works like 17-pp. `18430DTE050`):**
   - **OpenRouter API runner:** Uses the host-installed `openai` (`1.69.0`) Python client targeting OpenRouter vision models (e.g., `qwen/qwen3.7-flash`, validated at `$0.0027` per 6 manuscript pages in `/home/dgk/workspace/lonergan-transcription/docs/FULL_PAGE_REVIEW.md`), implementing the exact receipt discipline of `/home/dgk/workspace/lonergan-transcription/scripts/recognize.py`: immutable per-call JSON receipts in `corpus/_qc/bla/<SKU>/vlm_receipts/`, explicit hard cost ceiling, prompt + image SHA-256 hashes, zero-secret request logging, and zero-network cache replay on reruns.
   - **Local Ollama VLM runner:** Uses the host's installed `/usr/local/bin/ollama` service backed by dual `NVIDIA GeForce RTX 3090` (`24 GiB` VRAM each) GPUs when a vision model is locally loaded and `ollama serve` is serving it, writing identical immutable per-call JSON receipts.
   - **Mandatory caveat (from `lonergan-transcription/docs/FULL_PAGE_REVIEW.md`):** VLM drafts are **provisional hypotheses only**. Neither VLM confidence scores nor model-proposed bounding boxes are accepted automatically; every uncertain line, symbol, and Tier 2B band still requires source-pixel verification and Stage 5 independent audit.

#### Strict Scholarly & Anti-Hallucination Rules
Aligned with [`AGENTS.md`](../AGENTS.md) and `/home/dgk/workspace/lonergan-transcription/docs/METHOD.md`:

1. **Zero silent edition-conformance:** NEVER replace archival typescript wording, spelling, punctuation, or section numbering with remembered wording from published CWL editions (e.g., CWL 13 *A Second Collection*, CWL 16 *A Third Collection*, CWL 18 *Phenomenology and Logic*). Every edit must be grounded in visible pixels on the archival scan.
2. **Literal diplomatic fidelity:** Preserve Lonergan's literal typed spelling (including Canadian/British forms such as `centre`, `colour`, `judgement`, `behaviour`), original punctuation, and typed abbreviations (`e.g.`, `i.e.`, `ML`). Correct only verified OCR errors against the pixels.
3. **Explicit revision and uncertainty markers:**
   - Handwritten interlinear or marginal additions by Lonergan: `[ms insertion: <text>]`
   - Typed strike-throughs or inked deletions still legible: `[deleted: <text>]` (or `[deleted: illegible]` if struck beyond recovery)
   - Physically damaged, clipped, or ink-faded spans that remain unreadable after inspecting native 1× and 2× rasters: `[illegible]` (never guess a contextually plausible word).
   - Running microfilm/archive artifacts outside the text block (e.g., `47 ' )`, black scanner borders): omit from `body` and record as `dropped_margin_noise` in `qc_ledger.json`.
4. **1957 Mathematical Logic Notation Standard (`18420DTE050`, `18440DTE050`, `18430DTE050`):**
   - Transcribe verified mathematical logic symbols using canonical UTF-8 Unicode operators matching the ink: material implication `⊃`, equivalence `≡`, negation `~` (or `¬` only if printed as `¬`), disjunction `∨`, conjunction `·`, universal quantifier `∀` (or typed `(x)` if Lonergan typed parenthesized variables), existential quantifier `∃`, turnstile `⊢`, membership `∈`.
   - Never silently translate Lonergan's 1957 typed notation (e.g., `(x)`, `.`, `v`, `~`, `⊃`) into modern LaTeX or Unicode symbols not supported by the scan; document any recurring typewriter-substitution conventions (e.g., typed `v` for disjunction `∨`, typed `o` vs `.` dot-quantifiers) explicitly in `qc_ledger.json` and the `[Archival Provenance]` `Notation Note` field.

#### Immutable Per-SKU `qc_ledger.json` Schema
Stored strictly in gitignored `corpus/_qc/bla/<SKU>/qc_ledger.json` (with its SHA-256 recorded in the Git-tracked manifest):

```json
{
  "schema_version": 1,
  "sku": "23640DTE070",
  "corpus_id": "bla-23640dte070-insight-revisited",
  "tier": "bla_tier2a_qc",
  "raw_pdf_sha256": "<64-hex>",
  "crop_manifest_sha256": "<64-hex>",
  "created_utc": "2026-12-12T00:00:00Z",
  "witness_engines": {
    "primary_embedded": "ScanSoft OmniPage 16 (pdftotext 25.03.0)",
    "secondary_ocr": "tesseract 5.5.0 (-l eng --oem 1 --psm 3 --dpi 300 on 6%-masked 2x LANCZOS)",
    "adjudication_mode": "native_multimodal_agent"
  },
  "alignment_summary": {
    "pages": 15,
    "exact_token_agreement": 0.9189,
    "norm_token_agreement": 0.9461,
    "exact_line_agreement": 0.4927
  },
  "notation_conventions": [],
  "hotspots": [
    {
      "id": "p001-h001",
      "page": 1,
      "line_hint": 3,
      "category": "engine_disagreement",
      "strip_path": "strips/p001-h001.png",
      "strip_sha256": "<64-hex>",
      "omni_text": "Loriergan",
      "tess_text": "Lonergan",
      "adjudicated_text": "Lonergan",
      "resolution": "accepted_tess",
      "status": "resolved",
      "evidence_note": "Native scan clearly shows typed 'n' in 'Lonergan'; OmniPage split 'n' into 'ri'.",
      "adjudicator": "pass1-agent",
      "adjudicated_utc": "2026-12-12T00:00:00Z",
      "second_pass_status": "verified",
      "second_pass_reviewer": "pass2-independent-auditor",
      "second_pass_utc": "2026-12-12T00:00:00Z"
    }
  ],
  "verified_oov_whitelist": [
    {"token": "tertianship", "page": 3, "reason": "Verified English Jesuit technical term on scan pixels"}
  ],
  "second_pass_audit": {
    "verified": true,
    "reviewer": "pass2-independent-auditor",
    "verified_utc": "2026-12-12T00:00:00Z",
    "hotspots_checked": 148,
    "agreed_lines_spot_checked": 65,
    "discrepancies_reopened": 0,
    "notes": "All adjudicated spans and 10%+ agreed lines verified against raw_pages/ PNGs."
  },
  "summary": {
    "total_hotspots": 148,
    "resolved_hotspots": 148,
    "unresolved_hotspots": 0,
    "dropped_margin_noise": 19,
    "illegible_spans": 0
  }
}
```

### Stage 5: Mandatory Independent Second-Pass Audit & Deterministic Promotion Gate

Before any Tier 2A or Tier 2B text may enter `corpus/{essays,lectures,notes}/`, an **independent second pass** (a distinct reviewer or separate clean-context verification agent with access to `raw_pages/` PNGs and the candidate plain text, never reusing the first-pass session's assumptions) must audit:
- **Tier 2A:** `100%` of resolved hotspots, dropped margin-noise lines, non-ASCII symbols, and `[illegible]`/`[deleted: ...]`/`[ms insertion: ...]` markers, PLUS a stratified spot-check of `>= 10%` of dual-witness-agreed lines across every page to rule out shared-engine blind spots or dropped lines.
- **Tier 2B:** `100%` of transcribed lines and mathematical logic formulas against the masked page rasters (`raw_pages/` and `bands/`), confirming zero silent omissions, zero invented symbols, and zero CWL memory bleed.

`scripts/qc_tier2.py adjudicate-check` (and `promote`) enforces five deterministic hard gates—failing closed (non-zero exit, zero files written) on any violation:

| Gate | Deterministic Check | Failure Action |
|---|---|---|
| **1. Zero Unresolved Hotspots** | `summary.unresolved_hotspots == 0` and every `hotspots[]` entry has `status in {"resolved", "dropped_margin_noise", "verified_illegible"}` with non-empty `evidence_note` and matching `strip_sha256`. | Refuse promotion. |
| **2. Clean Post-QC Text Metrics** | Run `ingest_archive.compute_text_quality_metrics` on assembled body text: `artifact_hits == 0` (including `num10_prefix == 0` unless verified heading in ledger) AND `oov_rate < 0.03` (excluding tokens explicitly verified in `verified_oov_whitelist` or passing the existing multilingual quotation share rule). | Refuse promotion. |
| **3. Independent Second-Pass Audit** | `second_pass_audit.verified == true`, `second_pass_audit.reviewer != adjudicator`, `discrepancies_reopened == 0`, and every hotspot has `second_pass_status == "verified"`. | Refuse promotion. |
| **4. Explicit Illegible-Span Accounting** | Count of literal `[illegible]` markers in candidate text equals `summary.illegible_spans`, every marker links to a `verified_illegible` ledger entry, and illegible spans remain `< 1.0%` of total words (higher ratios require explicit manual override flag with rationale). | Refuse promotion. |
| **5. Immutable Hash Chain** | On-disk `raw_pdf_sha256`, `crop_manifest_sha256`, and `qc_ledger.json` SHA-256 all match without drift. | Refuse promotion. |

### Stage 6: Canonical Normalization, Schema v2 Indexing & Public-Repo Zero-Leak Storage

#### Extended `[Archival Provenance]` Header
Promoted Tier 2 works reuse the exact `frontmatter` / `editors_preface` / `---` / `body` structure parsed by `parse_archival_document` in [`scripts/index_corpus.py`](../scripts/index_corpus.py), adding four explicit provenance keys inside `[Archival Provenance]` (keeping all QC metadata cleanly in `frontmatter`, never mixed into `body`):

```text
[Archival Provenance]
Work: Insight Revisited
Author: Bernard Lonergan (Archive author field: Lonergan, B.)
Corpus ID: bla-23640dte070-insight-revisited
Archive SKU: 23640DTE070
Archival Ref: A2364
Date / Venue: 1972/1973 typescript (A2364)
Archive URL: https://bernardlonergan.com/archive/23640dte070/
Media URL: https://media.bernardlonergan.com/media/pdf/23640DTE070.pdf
Source Mode: pdf_ocr_qc
Source Tier: bla_tier2a_qc
Raw SHA-256: <raw-pdf-sha256>
QC Method: dual-witness-omnipage16-tesseract550+pixel-adjudication+independent-pass2
QC Ledger SHA-256: <qc-ledger-sha256>
Unresolved Illegible Spans: 0
CWL Correspondence: Later published in CWL 13 (A Second Collection) [not yet locally ingested]
---
<Verified Lonergan body text begins here>
```

*(For Tier 2B works, `Source Tier` is `bla_tier2b_reocr_qc`, `QC Method` records `banded-visual-transcription+independent-pass2` plus runner identity, and an optional `Notation Note:` line documents verified 1957 symbolic conventions.)*

#### `scripts/qc_tier2.py` CLI Subcommands

| Subcommand | Purpose & I/O Contract |
|---|---|
| `python3 scripts/qc_tier2.py prepare --sku <SKU> [--tier 2a\|2b]` | Runs Stage 1–2: polite fetch (or reuse cached `corpus/_raw/bla/<SKU>.pdf`), geometry audit (`pdfinfo`, `pdffonts`, `pdfimages -list`), raw PNG extraction into `corpus/_qc/bla/<SKU>/raw_pages/`, 6% dark-band masking into `working_pages/`, and writes `crop_manifest.json`. |
| `python3 scripts/qc_tier2.py diff --sku <SKU>` | Runs Stage 3: for Tier 2A, executes cropped Tesseract 5.5.0 witness, aligns against OmniPage 16, slices context PNGs into `strips/`, and initializes `qc_ledger.json` with all hotspots marked `unresolved`; for Tier 2B, generates overlapping `bands/` PNGs + non-authoritative OCR hint packet + initialized `qc_ledger.json`. |
| `python3 scripts/qc_tier2.py adjudicate-check --sku <SKU>` | Runs Stage 5 validation without mutating `corpus/`: verifies all 5 hard gates (`unresolved_hotspots == 0`, post-QC `compute_text_quality_metrics`, `second_pass_audit.verified == true`, `[illegible]` parity, SHA-256 chain) and prints a machine-readable JSON gate report. |
| `python3 scripts/qc_tier2.py promote --sku <SKU> --manifest corpus/manifests/tier2-qc-<wave>.json` | Re-runs `adjudicate-check` unconditionally; writes normalized `.txt` into gitignored `corpus/{essays,lectures,notes}/bla-<sku>-<slug>.txt`, updates metadata-only `corpus/manifests/tier2-qc-<wave>.json` and [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json), and reminds the operator to run `index_corpus.py --write`, `index_corpus.py --check`, `cite.py verify-ref bla-<sku>-<slug>:L<start>-L<end> --body-only`, and `unittest`. |

#### Exact Repository Deltas Implemented (`2026-12-12`)

All four tracked repository updates required alongside [`scripts/qc_tier2.py`](../scripts/qc_tier2.py) have been implemented and verified:

1. **[IMPLEMENTED] [`.gitignore`](../.gitignore):** Added `corpus/_qc/` to the copyrighted-text ignore block *before* running `prepare` on any SKU so working PNGs, strips, VLM receipts, and ledgers can never be staged in Git.
2. **[IMPLEMENTED] [`scripts/index_corpus.py`](../scripts/index_corpus.py):** Added `"bla_tier2b_reocr_qc"` to `VALID_SOURCE_TIERS` alongside `"published_book"`, `"bla_tier1a_pdf"`, `"bla_tier1a_inline"`, and `"bla_tier2a_qc"`. Schema v2 structure stays backward-compatible.
3. **[IMPLEMENTED] Metadata-only manifest ([`corpus/manifests/tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json)):** Tracked in Git with **zero full text, zero raw OCR snippets, and zero copied Robert M. Doran 2017 archive catalog descriptions**. Stores only: `sku`, `corpus_id`, `collection`, `title`, `author_raw`, `archivalnum`, `date_venue`, `archive_url`, `media_url`, `source_tier` (`bla_tier2a_qc` | `bla_tier2b_reocr_qc`), `cwl_correspondence`, `license_status` (`copyrighted_local_only`), concise original `provenance_note`, `raw_sha256`, `crop_manifest_sha256`, `qc_ledger_sha256`, `text_sha256`, `qc_summary` (pages, agreement rates, hotspot totals, illegible span count, post-QC OOV/artifact metrics, `second_pass_verified`), and `ingest_status`.
4. **[IMPLEMENTED] [`tests/test_corpus_tools.py`](../tests/test_corpus_tools.py):** Added deterministic unit tests covering:
   - Dual-witness token/line diffing and hotspot categorization on synthetic Tier 2A fixtures,
   - `qc_ledger.json` schema validation and hard promotion refusal when `unresolved_hotspots > 0`, `second_pass_audit.verified == false`, or post-QC `artifact_hits > 0`,
   - `.gitignore` boundary check asserting `corpus/_qc/` is ignored (via `git check-ignore`),
   - Schema v2 indexing parity for both `bla_tier2a_qc` and `bla_tier2b_reocr_qc` entries and zero Doran copyright-notice leakage in `tier2-qc-*.json` manifests.

---

## 4. Prioritized Target Queue (Waves 4–5 of [`docs/ARCHIVE_INGESTION_STRATEGY.md`](ARCHIVE_INGESTION_STRATEGY.md))

The ten remaining Wave 4–5 targets from [`docs/ARCHIVE_INGESTION_STRATEGY.md`](ARCHIVE_INGESTION_STRATEGY.md) map cleanly across the three tracks below. No CWL page numbers are assumed; every uningested published correspondence is explicitly tagged `[not yet locally ingested]`.

| Priority | SKU | Archival Ref / Date | Title | Pages | Target Collection / Route | Expected Track | CWL Correspondence | Workspace Slice Alignment |
|---:|---|---|---|---:|---|---|---|---|
| **1** *(Pilot 1 — **Promoted**)* | `23640DTE070` | `A2364` (1972/1973) | *Insight Revisited* | 15 | `corpus/essays/` (`bla-23640dte070-insight-revisited`) | **Promoted — Tier 2A** (`bla_tier2a_qc`; [`tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json)) | CWL 13 (*A Second Collection*) `[not yet locally ingested]` | Retrospective bridge from `cwl-03-insight` to `method-in-theology-1973`; strengthens [`cognitional-structure-and-verbum.md`](../interpretations/cognitional-structure-and-verbum.md) and [`implicit-definition-and-pure-conjugates.md`](../interpretations/implicit-definition-and-pure-conjugates.md). |
| **2** *(Pilot 2 — **Promoted**)* | `18420DTE050` | `A1842` (1957) | *General Character of Mathematical Logic* | 5 | `corpus/notes/` (`bla-18420dte050-general-character-of-mathematical-logic`) | **Promoted — Tier 2B** (`bla_tier2b_reocr_qc`; [`tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json)) | Related to 1957 BC lectures in CWL 18 (*Phenomenology and Logic*) `[not yet locally ingested]` | Core formal-systems / symbolism-as-technique witness for [`cognitional-structure-and-frontier-ai.md`](../correlations/cognitional-structure-and-frontier-ai.md). |
| **3** *(Wave 1 — **Promoted**)* | `28690DTE070` | `A2869` (1977) | *Natural Right and Historical Mindedness - typescript* | 20 | `corpus/essays/` (`bla-28690dte070-natural-right-and-historical-mindedness`) | **Promoted — Tier 2A** (`bla_tier2a_qc`; [`tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json)) | CWL 16 (*A Third Collection*) `[not yet locally ingested]` | Historicity, progress, and collective responsibility; pairs with ingested `91800DTE070` Q&A and [`bias-decline-and-healing-in-history.md`](../interpretations/bias-decline-and-healing-in-history.md). |
| **4** *(Wave 1 — **Promoted**)* | `23680DTE070` | `A2368` (1970s) | *Dialectic of Authority corrected* | 9 | `corpus/essays/` (`bla-23680dte070-dialectic-of-authority`) | **Promoted — Tier 2A** (`bla_tier2a_qc`; [`tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json)) | CWL 16 (*A Third Collection*) `[not yet locally ingested]` | Authenticity vs. institutional power and alienation; extends [`bias-decline-and-healing-in-history.md`](../interpretations/bias-decline-and-healing-in-history.md). |
| **5** *(Wave 1 — **Promoted**)* | `34930DTE070` | `A3493` (Spring 1979) | *Intro to 1979 Macroeconomics course* | 4 | `corpus/notes/` (`bla-34930dte070-intro-to-1979-macroeconomics-course`) | **Promoted — Tier 2A** (`bla_tier2a_qc`; [`tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json)) | Related to CWL 15 & CWL 21 (*For a New Political Economy*) `[not yet locally ingested]` | Situates circulation analysis in historical dialectic; extends [`macroeconomic-circulation-analysis.md`](../interpretations/macroeconomic-circulation-analysis.md). |
| **6** *(Wave 1 — **Promoted**)* | `33980DTE080` | `A3398` (1980) | *references for integration of Circulation Analysis with GPKE* | 3 | `corpus/notes/` (`bla-33980dte080-circulation-analysis-gpke-references`) | **Promoted — Tier 2A** (`bla_tier2a_qc`; [`tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json)) | Cross-references 1944/1980 drafts & CWL 15 / CWL 21 `[not yet locally ingested]` | Maps Lonergan's own structural links across macroeconomic drafts for [`macroeconomic-circulation-analysis.md`](../interpretations/macroeconomic-circulation-analysis.md). |
| **7** *(Wave 1 — **Promoted**)* | `13120DTE070` | `A1312` (1970s) | *Functional Specialties 1312* (Dublin lecture notes) | 6 | `corpus/notes/` (`bla-13120dte070-functional-specialties-1312`) *(re-triaged from expected `lectures` due to telegraphic outline genre)* | **Promoted — Tier 2B** (`bla_tier2b_reocr_qc`; empirically re-triaged from Tier 2A due to `7.12%` OmniPage OOV; [`tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json)) | Related to `method-in-theology-1973` / CWL 14 `[not yet locally ingested]` | Concise typed lecture outline of functional specialization bridging `method-in-theology-1973` and 1969/1970 institutes. |
| **8** *(Wave 1 — **Promoted**)* | `18440DTE050` | `A1844` (1957) | *The development of mathematical Logic* | 3 | `corpus/notes/` (`bla-18440dte050-development-of-mathematical-logic`) | **Promoted — Tier 2B** (`bla_tier2b_reocr_qc`; [`tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json)) | Related to 1957 BC lectures in CWL 18 (*Phenomenology and Logic*) `[not yet locally ingested]` | Companion 1957 BC mathematical-logic lecture note (witness-independent from `18430DTE050`) for [`cognitional-structure-and-frontier-ai.md`](../correlations/cognitional-structure-and-frontier-ai.md). |
| **9** *(Wave 1 — **Promoted**)* | `18430DTE050` | `A1843` (1957) | *Notes for last four days of lectures on mathematical logic* | 17 | `corpus/notes/` (`bla-18430dte050-mathematical-logic-last-four-days`) | **Promoted — Tier 2B** (`bla_tier2b_reocr_qc`; [`tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json)) | Related to 1957 BC lectures in CWL 18 (*Phenomenology and Logic*) `[not yet locally ingested]` | Gödel's theorem, formalization, and limits of deductive systems (`660/660` lines audited; witness-independent from `18440DTE050`) for [`cognitional-structure-and-frontier-ai.md`](../correlations/cognitional-structure-and-frontier-ai.md). |
| **10** *(Handoff)* | `20510D0E060` | `A2051` (1960s) | *Notes on Lorenzen's logic* | 5 | **Handoff** to `/home/dgk/workspace/lonergan-transcription` *(handwritten script portions; typed pages only via Tier 2B if separable)* | **Tier 3 / Mixed** | Unpublished archival notes on Paul Lorenzen's operative logic `[not yet locally ingested]` | Operative logic and constructive formalism; defers promotion until handwritten portions are diplomatically transcribed in sibling workspace. |

---

## 5. Executed Bounded 2-SKU Pilot & Verified Acceptance Criteria (Completed `2026-12-12`)

On `2026-12-12`, the **bounded 2-SKU pilot** was executed via [`scripts/qc_tier2.py`](../scripts/qc_tier2.py), validating both operational paths (Tier 2A dual-witness essay and Tier 2B degraded mathematical-logic note) and promoting both works into the indexed corpus ([`corpus/manifests/tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json)):

1. **Pilot Item 1 (Tier 2A — Promoted):** `23640DTE070` (*Insight Revisited*, 15 pp., reused cached `corpus/_raw/bla/23640DTE070.pdf` -> zero network downloads)
   - Promoted path: `corpus/essays/bla-23640dte070-insight-revisited.txt` (`bla_tier2a_qc`)
   - Verified stats: `32,136` bytes, `595` lines, `5,248` words (`frontmatter` `L1-L17`, `body` `L18-L595`); `356/356` hotspots resolved (`55` dropped margin noise, `15` `[ms insertion: ...]`, `5` `[deleted: ...]`, `0` `[illegible]`); `60` stratified agreed lines spot-checked in Pass 2 with `0` body discrepancies; `0.0%` post-whitelist OOV; `0` artifacts.
2. **Pilot Item 2 (Tier 2B — Promoted):** `18420DTE050` (*General Character of Mathematical Logic*, 5 pp., 1957 -> 1 polite PDF fetch into `corpus/_raw/bla/18420DTE050.pdf`)
   - Promoted path: `corpus/notes/bla-18420dte050-general-character-of-mathematical-logic.txt` (`bla_tier2b_reocr_qc`)
   - Verified stats: `13,882` bytes, `300` lines, `1,966` words (`frontmatter` `L1-L18`, `editors_preface` `L19-L22`, `body` `L23-L300`); `15/15` overlapping bands (`206` non-empty body lines) 100% audited on raw scans in Pass 2 with `0` discrepancies; preserves `[deleted: illegible]` and `Pᵢa → aQᵢ`; `0.19%` post-whitelist OOV; `0` artifacts.

### Objective Pilot Acceptance Criteria (7/7 Passed — `2026-12-12`)

1. **[PASS] Zero-leak Git hygiene:** `corpus/_qc/` was added to [`.gitignore`](../.gitignore) before running `scripts/qc_tier2.py prepare`; `git status` and `git ls-tree` confirm zero PDFs, PNGs, strips, ledgers, or full `.txt` files are staged or tracked in Git.
2. **[PASS] Deterministic CLI & unit-test coverage:** [`scripts/qc_tier2.py`](../scripts/qc_tier2.py) (`prepare`, `diff`, `adjudicate-check`, `promote`) and `bla_tier2b_reocr_qc` support in [`scripts/index_corpus.py`](../scripts/index_corpus.py) are implemented and covered by `42/42` passing tests in [`tests/test_corpus_tools.py`](../tests/test_corpus_tools.py), including fail-closed promotion refusal when hotspots remain unresolved or `second_pass_verified` is false.
3. **[PASS] Complete pixel-grounded ledgers:** Both `corpus/_qc/bla/23640DTE070/qc_ledger.json` (`356/356` hotspots resolved) and `corpus/_qc/bla/18420DTE050/qc_ledger.json` (`15/15` overlapping bands audited) record `unresolved_hotspots == 0`, verified `strip_sha256` / `crop_manifest_sha256` bindings, explicit `[illegible]` / `[deleted: ...]` / `[ms insertion: ...]` accounting, and zero silent CWL edition conformance.
4. **[PASS] Independent second-pass verification:** Separate audit passes confirmed `second_pass_audit.verified == true` and `discrepancies_reopened == 0` for both SKUs against untouched `raw_pages/` PNGs (`60` stratified agreed lines spot-checked on `23640DTE070` with `0` body discrepancies; `100%` of `206` non-empty body lines audited on `18420DTE050` with `0` discrepancies).
5. **[PASS] Post-QC quality gates pass:** Both SKUs exited `0` on `scripts/qc_tier2.py adjudicate-check` with `artifact_hits == 0` and clean post-whitelist OOV rates (`0.0%` on `23640DTE070`, `0.19%` on `18420DTE050`).
6. **[PASS] Catalog, manifest, and Schema v2 index parity:** Metadata-only [`corpus/manifests/tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json) (zero copied Robert M. Doran 2017 descriptions), [`corpus/manifests/indexed_works.json`](../corpus/manifests/indexed_works.json), [`corpus/CATALOG.md`](../corpus/CATALOG.md), and [`corpus/structure.json`](../corpus/structure.json) (`92` indexed works) pass `python3 scripts/index_corpus.py --check`.
7. **[PASS] Citation & test suite verification:** `python3 scripts/cite.py verify-ref` passes `--body-only` on body passages and rejects `[Archival Provenance]` / `editors_preface` lines for both promoted works, and `python3 -m unittest discover -s tests` passes `42/42` tests (`100%`).

---

## 6. Executed Wave 1 Summary (`tier2-qc-wave1.json`)

On `2026-12-17`, **Tier 2 QC Wave 1** promoted all **7** remaining eligible Wave 4–5 scanned typescripts (**`62` pages**, **`875` total hotspots/bands**—`797` Tier 2A hotspots + `78` Tier 2B overlapping bands—with **`0` discrepancies reopened**, **`0` OCR artifact hits**, and **all 5 Stage 5 fail-closed gates passed** across every SKU), recorded in [`corpus/manifests/tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json) and indexed in [`corpus/structure.json`](../corpus/structure.json) (**`99` indexed works total**; `95` promoted archival works; `9` promoted Tier 2A/2B pixel-QC works):

| SKU | `corpus_id` | Collection | Track | Pages | Hotspots / Bands | Pass 2 Audit | Illegible Spans | Post-WL OOV | Key Diplomatic / QC Findings |
|---|---|---|---|---:|---:|---|---:|---:|---|
| `28690DTE070` | `bla-28690dte070-natural-right-and-historical-mindedness` | `essays` | `bla_tier2a_qc` | 20 | 433 hotspots | `60` agreed lines spot-checked, `0` reopened | 0 | `0.0%` | `58` margin-noise spans dropped; full 20-page typescript verified clean. |
| `23680DTE070` | `bla-23680dte070-dialectic-of-authority` | `essays` | `bla_tier2a_qc` | 9 | 154 hotspots | `36` agreed lines spot-checked, `0` reopened | 1 | `0.0%` | `22` margin-noise spans dropped; `1` verified `[illegible]` span preserved. |
| `34930DTE070` | `bla-34930dte070-intro-to-1979-macroeconomics-course` | `notes` | `bla_tier2a_qc` | 4 | 128 hotspots | `29/29` agreed lines checked, `0` reopened | 2 | `0.0%` | `10` margin-noise spans dropped; `2` raw physical scan edge-clip `[illegible]` spans explicitly accounted for. |
| `33980DTE080` | `bla-33980dte080-circulation-analysis-gpke-references` | `notes` | `bla_tier2a_qc` | 3 | 82 hotspots | `53/53` agreed lines checked, `0` reopened | 0 | `0.0%` | `8` margin-noise spans dropped; raw-pixel reading `house tops` restored. |
| `13120DTE070` | `bla-13120dte070-functional-specialties-1312` | `notes` | `bla_tier2b_reocr_qc` | 6 | 18 bands | 100% bands audited, `0` reopened | 4 | `1.48%` | Empirically re-triaged from expected `lectures`/Tier 2A due to telegraphic outline genre & `7.12%` OmniPage OOV; `4` illegible spans including raw scan edge clip `doctri[illegible]`. |
| `18440DTE050` | `bla-18440dte050-development-of-mathematical-logic` | `notes` | `bla_tier2b_reocr_qc` | 3 | 9 bands | 100% bands audited, `0` reopened | 0 | `0.63%` | Witness-independent from `18430DTE050` (no cross-witness harmonization). |
| `18430DTE050` | `bla-18430dte050-mathematical-logic-last-four-days` | `notes` | `bla_tier2b_reocr_qc` | 17 | 51 bands | `660/660` lines audited, `0` reopened | 2 | `0.62%` | Witness-independent from `18440DTE050`; `2` vanished-ink `[illegible]` spans on p. 7 preserved verbatim. |

**Status:** Active workflow — [`scripts/qc_tier2.py`](../scripts/qc_tier2.py) is implemented and both the Bounded 2-SKU Pilot ([`corpus/manifests/tier2-qc-pilot.json`](../corpus/manifests/tier2-qc-pilot.json)) and **Tier 2 QC Wave 1** ([`corpus/manifests/tier2-qc-wave1.json`](../corpus/manifests/tier2-qc-wave1.json)) are complete and promoted (`9` promoted Tier 2A/2B pixel-QC works; **`99` indexed works total**). Priority 10 (`20510D0E060`) remains queued for `/home/dgk/workspace/lonergan-transcription` handwritten handoff.

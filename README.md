# Lonergan Interpretation & World Correlation

An integrated workspace for interpreting the expressions of Bernard Lonergan—books, essays, lectures, and notes—and correlating his explanatory structures with phenomena in the contemporary world.

## Structure

- [`corpus/`](corpus/CATALOG.md) — Primary expressions of Bernard Lonergan, preserved as unmodified source texts, cataloged in [`corpus/CATALOG.md`](corpus/CATALOG.md), and structurally indexed in [`corpus/structure.json`](corpus/structure.json) (Schema v2; 90 indexed works total: 4 books, 79 lectures & Q&As, 7 archival notes).
  - `corpus/books/` — Initial 4-book subset of Bernard Lonergan's broader oeuvre (the 25-volume *Collected Works*, standalone editions, essays, lectures, and archival manuscripts cataloged in [`corpus/CATALOG.md`](corpus/CATALOG.md)), strictly read-only.
  - `corpus/lectures/` & `corpus/notes/` — Promoted Bernard Lonergan Archive texts (79 lecture, interview, and Q&A transcripts and 7 archival notes/drafts across the pilot and Waves 1–4 batches), strictly read-only; future `corpus/essays/` items follow the same cataloged layout.
  - `corpus/manifests/` — Git-tracked, metadata-only acquisition manifests ([`corpus/manifests/pilot-v1.json`](corpus/manifests/pilot-v1.json), [`corpus/manifests/wave-1.json`](corpus/manifests/wave-1.json), [`corpus/manifests/wave-2.json`](corpus/manifests/wave-2.json), [`corpus/manifests/wave-3.json`](corpus/manifests/wave-3.json), [`corpus/manifests/wave-4.json`](corpus/manifests/wave-4.json)) and the archival indexing registry ([`corpus/manifests/indexed_works.json`](corpus/manifests/indexed_works.json)).
- `docs/` — Operating contract, methodological discipline, and corpus expansion notes:
  - [`AGENTS.md`](AGENTS.md) — Workspace boundaries, citation/provenance rules, empirical hygiene, and verification discipline.
  - [`docs/METHOD.md`](docs/METHOD.md) — Methodological discipline (descriptive vs. explanatory knowledge, developmental reading, functional differentiation, correlation standards).
  - [`docs/CONVENTIONS.md`](docs/CONVENTIONS.md) — File naming, YAML frontmatter schema, canonical citation syntax, and note templates.
  - [`docs/ARCHIVE_INGESTION_STRATEGY.md`](docs/ARCHIVE_INGESTION_STRATEGY.md) — Bernard Lonergan Archive (`bernardlonergan.com`) triage and ingestion strategy.
  - [`docs/TIER2_OCR_QC_WORKFLOW.md`](docs/TIER2_OCR_QC_WORKFLOW.md) — Proposed Tier 2A/2B proofread and re-OCR workflow for scanned OmniPage archive typescripts ([`docs/ARCHIVE_INGESTION_STRATEGY.md`](docs/ARCHIVE_INGESTION_STRATEGY.md) Waves 4–5).
- `scripts/` — Deterministic local corpus indexing ([`scripts/index_corpus.py`](scripts/index_corpus.py)), search/citation verification ([`scripts/cite.py`](scripts/cite.py)), and Bernard Lonergan Archive ingestion ([`scripts/ingest_archive.py`](scripts/ingest_archive.py)) utilities (see [`scripts/README.md`](scripts/README.md)).
- `tests/` — Automated `unittest` suite (`tests/test_corpus_tools.py`) validating corpus structure, SHA-256 integrity, citation CLI behavior, and workspace link/citation/register invariants.
- `interpretations/` — Close readings, explanatory analyses, and the integration spine:
  - [`interpretations/register.md`](interpretations/register.md) — Shared Explanatory Register mapping mutually defining systems of terms and relations across the corpus.
  - [`interpretations/implicit-definition-and-pure-conjugates.md`](interpretations/implicit-definition-and-pure-conjugates.md) — Implicit Definition and Systems of Pure Conjugates Across the Currently Ingested Works.
  - [`interpretations/cognitional-structure-and-verbum.md`](interpretations/cognitional-structure-and-verbum.md) — Cognitional Structure, Inner Word, and Four-Level Intentionality Across *Verbum*, *Insight*, and *Method*.
  - [`interpretations/macroeconomic-circulation-analysis.md`](interpretations/macroeconomic-circulation-analysis.md) — Macroeconomic Circulation Analysis in Lonergan's *Macroeconomic Dynamics*.
  - [`interpretations/bias-decline-and-healing-in-history.md`](interpretations/bias-decline-and-healing-in-history.md) — Bias, Decline, Scale of Values, and Healing and Creating in History Across *Insight*, *Method*, and *Macroeconomic Dynamics*.
- `phenomena/` — Grounded empirical and technical dossiers on contemporary phenomena studied on their own terms:
  - [`phenomena/frontier-llm-and-agentic-ai.md`](phenomena/frontier-llm-and-agentic-ai.md) — Empirical and Technical Dossier on Frontier LLMs and Agentic AI Systems.
  - [`phenomena/ai-capex-cycle-and-financialization.md`](phenomena/ai-capex-cycle-and-financialization.md) — Empirical and Economic Dossier on the AI Infrastructure Capex Cycle and Financialization (2023–2026).
- `correlations/` — Bidirectional studies bringing Lonergan's explanatory structures into contact with documented phenomena:
  - [`correlations/cognitional-structure-and-frontier-ai.md`](correlations/cognitional-structure-and-frontier-ai.md) — Bidirectional Correlation: Lonergan's Cognitional Structure, Implicit Definition, and Frontier AI Systems.
  - [`correlations/circulation-analysis-bias-and-ai-capex.md`](correlations/circulation-analysis-bias-and-ai-capex.md) — Bidirectional Correlation: Macroeconomic Circulation Analysis, Historical Bias, and the AI Infrastructure Capex Cycle.

## Quick Start & Verification

```bash
# Verify corpus/structure.json (Schema v2) and SHA-256 integrity across all 90 indexed works
python3 scripts/index_corpus.py --check

# Inspect work zones and structural hierarchy
python3 scripts/cite.py outline cwl-03-insight --max-level 2

# Search body/appendix zones (excludes index, frontmatter, endnotes by default)
python3 scripts/cite.py search "pure conjugates" --book cwl-03-insight
python3 scripts/cite.py search "healing" --collection lectures

# Verify a canonical citation lies strictly within Lonergan's body text
python3 scripts/cite.py verify-ref cwl-03-insight:L1629-L1631 --body-only

# Run the full automated test suite
python3 -m unittest discover -s tests
```

See [`scripts/README.md`](scripts/README.md) for full CLI options and the [`corpus/structure.json`](corpus/structure.json) schema.

## Conventions

- **Primary text integrity:** Keep primary texts in `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, and `corpus/notes/` untouched as ingested. Record provenance, edition metadata, SHA-256 digests, and any file-level anomalies in [`corpus/CATALOG.md`](corpus/CATALOG.md). Derived indexes such as [`corpus/structure.json`](corpus/structure.json) and manifests in `corpus/manifests/` live outside the primary text folders.
- **Edition-explicit naming:** Prefix *Collected Works of Bernard Lonergan* volumes with `cwl-<nn>-` (e.g., `cwl-03-insight.txt`), mark pre-CWL or standalone editions by publication year (e.g., `method-in-theology-1973.txt`, distinct in pagination from CWL 14), and prefix Bernard Lonergan Archive items with `bla-<sku>-` (e.g., `bla-85300dte070-healing-and-creating-in-history.txt`).
- **Grounded citations:** Anchor interpretive claims to exact works, editions, structural headings, and verified 1-based line ranges (`<work-id>:L<start>-L<end>`), never fabricated printed page numbers; anchor contemporary claims to explicit empirical sources.
- **Repository hygiene:** `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`, and `corpus/_raw/` hold copyrighted texts or raw archive downloads and are all gitignored in [`.gitignore`](.gitignore) so primary full texts are never committed; provenance, checksums, structural metadata, and acquisition manifests remain tracked in [`corpus/CATALOG.md`](corpus/CATALOG.md), [`corpus/structure.json`](corpus/structure.json), and `corpus/manifests/`.

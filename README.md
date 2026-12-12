# Lonergan Interpretation & World Correlation

An integrated workspace for interpreting the expressions of Bernard Lonergan—books, essays, lectures, and notes—and correlating his explanatory structures with phenomena in the contemporary world.

## Structure

- [`corpus/`](corpus/CATALOG.md) — Primary expressions of Bernard Lonergan, preserved as unmodified source texts, cataloged in [`corpus/CATALOG.md`](corpus/CATALOG.md), and structurally indexed in [`corpus/structure.json`](corpus/structure.json).
  - `corpus/books/` — Currently holds an initial 4-book subset of Bernard Lonergan's broader oeuvre (the 25-volume *Collected Works*, standalone editions, essays, lectures, and archival manuscripts cataloged in [`corpus/CATALOG.md`](corpus/CATALOG.md)), strictly read-only.
  - Future expression types (e.g., `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`) follow the same cataloged layout as they are added.
- `docs/` — Operating contract, methodological discipline, and corpus expansion notes:
  - [`AGENTS.md`](AGENTS.md) — Workspace boundaries, citation/provenance rules, empirical hygiene, and verification discipline.
  - [`docs/METHOD.md`](docs/METHOD.md) — Methodological discipline (descriptive vs. explanatory knowledge, developmental reading, functional differentiation, correlation standards).
  - [`docs/CONVENTIONS.md`](docs/CONVENTIONS.md) — File naming, YAML frontmatter schema, canonical citation syntax, and note templates.
  - [`docs/ARCHIVE_INGESTION_STRATEGY.md`](docs/ARCHIVE_INGESTION_STRATEGY.md) — Bernard Lonergan Archive (`bernardlonergan.com`) triage and ingestion strategy.
- `scripts/` — Deterministic local corpus indexing, search, and citation-verification utilities (see [`scripts/README.md`](scripts/README.md)).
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
# Verify corpus/structure.json and SHA-256 integrity against corpus/books/
python3 scripts/index_corpus.py --check

# Inspect book zones and structural hierarchy
python3 scripts/cite.py outline cwl-03-insight --max-level 2

# Search body/appendix zones (excludes index, frontmatter, endnotes by default)
python3 scripts/cite.py search "pure conjugates" --book cwl-03-insight

# Verify a canonical citation lies strictly within Lonergan's body text
python3 scripts/cite.py verify-ref cwl-03-insight:L1629-L1631 --body-only

# Run the full automated test suite
python3 -m unittest discover -s tests
```

See [`scripts/README.md`](scripts/README.md) for full CLI options and the [`corpus/structure.json`](corpus/structure.json) schema.

## Conventions

- **Primary text integrity:** Keep files in `corpus/` untouched as ingested. Record provenance, edition metadata, SHA-256 digests, and any file-level anomalies in [`corpus/CATALOG.md`](corpus/CATALOG.md). Derived indexes such as [`corpus/structure.json`](corpus/structure.json) live outside `corpus/books/`.
- **Edition-explicit naming:** Prefix *Collected Works of Bernard Lonergan* volumes with `cwl-<nn>-` (e.g., `cwl-03-insight.txt`). Mark pre-CWL or standalone editions by publication year (e.g., `method-in-theology-1973.txt`, distinct in pagination from CWL 14).
- **Grounded citations:** Anchor interpretive claims to exact works, editions, structural headings, and verified 1-based line ranges (`<book-id>:L<start>-L<end>`), never fabricated printed page numbers; anchor contemporary claims to explicit empirical sources.
- **Repository hygiene:** `corpus/books/` holds copyrighted published texts and is gitignored by default in [`.gitignore`](.gitignore) so full book texts are not committed unintentionally; provenance, checksums, and structural metadata remain tracked in [`corpus/CATALOG.md`](corpus/CATALOG.md) and [`corpus/structure.json`](corpus/structure.json).

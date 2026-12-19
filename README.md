# Lonergan Interpretation & World Correlation

An integrated workspace for interpreting the expressions of Bernard Lonergan—books, essays, lectures, and notes—and correlating his explanatory structures with phenomena in the contemporary world.

## Structure

- [`corpus/`](corpus/CATALOG.md) — Primary expressions of Bernard Lonergan, preserved as unmodified source texts, cataloged in [`corpus/CATALOG.md`](corpus/CATALOG.md), and structurally indexed in [`corpus/structure.json`](corpus/structure.json) (Schema v2; 99 indexed works total: 4 books, 3 essays, 79 lectures & Q&As, 13 archival notes).
  - `corpus/books/` — Initial 4-book subset of Bernard Lonergan's broader oeuvre (the 25-volume *Collected Works*, standalone editions, essays, lectures, and archival manuscripts cataloged in [`corpus/CATALOG.md`](corpus/CATALOG.md)), strictly read-only.
  - `corpus/essays/`, `corpus/lectures/`, & `corpus/notes/` — Promoted Bernard Lonergan Archive texts (95 archival works total: 3 essays, 79 lecture, interview, and Q&A transcripts, and 13 archival notes/drafts across the pilot, Waves 1–4, Tier 2 QC pilot, and Tier 2 QC Wave 1 batches), strictly read-only.
  - `corpus/manifests/` — Git-tracked, metadata-only acquisition manifests ([`corpus/manifests/pilot-v1.json`](corpus/manifests/pilot-v1.json), [`corpus/manifests/wave-1.json`](corpus/manifests/wave-1.json), [`corpus/manifests/wave-2.json`](corpus/manifests/wave-2.json), [`corpus/manifests/wave-3.json`](corpus/manifests/wave-3.json), [`corpus/manifests/wave-4.json`](corpus/manifests/wave-4.json), [`corpus/manifests/tier2-qc-pilot.json`](corpus/manifests/tier2-qc-pilot.json), [`corpus/manifests/tier2-qc-wave1.json`](corpus/manifests/tier2-qc-wave1.json)) and the archival indexing registry ([`corpus/manifests/indexed_works.json`](corpus/manifests/indexed_works.json)).
  - `corpus/_raw/` & `corpus/_qc/` — Gitignored local staging directories for unmodified downloaded archive PDFs/receipts (`corpus/_raw/`) and Tier 2 pixel-QC working rasters, strips, bands, and ledgers (`corpus/_qc/`).
- `docs/` — Operating contract, methodological discipline, and corpus expansion notes:
  - [`AGENTS.md`](AGENTS.md) — Workspace boundaries, citation/provenance rules, empirical hygiene, and verification discipline.
  - [`docs/METHOD.md`](docs/METHOD.md) — Methodological discipline (descriptive vs. explanatory knowledge, developmental reading, functional differentiation, correlation standards).
  - [`docs/CONVENTIONS.md`](docs/CONVENTIONS.md) — File naming, YAML frontmatter schema, canonical citation syntax, and note templates.
  - [`docs/ARCHIVE_INGESTION_STRATEGY.md`](docs/ARCHIVE_INGESTION_STRATEGY.md) — Bernard Lonergan Archive (`bernardlonergan.com`) triage and ingestion strategy.
  - [`docs/TIER2_OCR_QC_WORKFLOW.md`](docs/TIER2_OCR_QC_WORKFLOW.md) — Active Tier 2A/2B pixel-grounded proofread and re-OCR workflow for scanned OmniPage archive typescripts ([`docs/ARCHIVE_INGESTION_STRATEGY.md`](docs/ARCHIVE_INGESTION_STRATEGY.md) Waves 4–5).
- `scripts/` — Deterministic local corpus indexing ([`scripts/index_corpus.py`](scripts/index_corpus.py)), search/citation verification ([`scripts/cite.py`](scripts/cite.py)), Bernard Lonergan Archive Tier 1A ingestion ([`scripts/ingest_archive.py`](scripts/ingest_archive.py)), and Tier 2A/2B pixel-QC ([`scripts/qc_tier2.py`](scripts/qc_tier2.py)) utilities (see [`scripts/README.md`](scripts/README.md)).
- `tests/` — Automated `unittest` suite (`tests/test_corpus_tools.py`) validating corpus structure, SHA-256 integrity, citation CLI behavior, and workspace link/citation/register invariants.
- `interpretations/` — Close readings, explanatory analyses, and the integration spine:
  - [`interpretations/register.md`](interpretations/register.md) — Shared Explanatory Register mapping 19 canonical `register_id` systems of mutually defining terms and relations across the 99 indexed works (including all 7 Tier 2 Wave 1 archival witnesses: `18440DTE050`, `18430DTE050`, `34930DTE070`, `33980DTE080`, `23680DTE070`, `28690DTE070`, and `13120DTE070`).
  - [`interpretations/space-time-and-invariance.md`](interpretations/space-time-and-invariance.md) — Space, Time, Reference Frames, and Invariant vs. Relative Expression in *Insight* Chapter 5 and Archival Witnesses (incorporating Tier 2 Wave 1 witnesses `bla-18430dte050-mathematical-logic-last-four-days` on formal metalanguage/invariance limits and `bla-28690dte070-natural-right-and-historical-mindedness` on normative/historical invariance).
  - [`interpretations/implicit-definition-and-pure-conjugates.md`](interpretations/implicit-definition-and-pure-conjugates.md) — Implicit Definition and Systems of Pure Conjugates Across the Currently Ingested Works (integrating *General Character of Mathematical Logic* `bla-18420dte050`, Tier 2 Wave 1 mathematical-logic notes `bla-18440dte050-development-of-mathematical-logic` & `bla-18430dte050-mathematical-logic-last-four-days`, *Natural Right and Historical Mindedness* `bla-28690dte070`, *Interview on Mathematics* `bla-94700dte070`, *Insight Revisited* `bla-23640dte070`, and the *Insight* Ch. 5 invariance cross-bridge).
  - [`interpretations/cognitional-structure-and-verbum.md`](interpretations/cognitional-structure-and-verbum.md) — Cognitional Structure, Inner Word, and Four-Level Intentionality Across *Verbum*, *Insight*, *Method*, and Archival Witnesses (integrating the *Insight Revisited* retrospective, 1950s deleted/pre-publication drafts, 1969/1970/1975/1979 spoken witnesses, and Tier 2 Wave 1 witnesses `bla-18430dte050`, `bla-28690dte070`, and *Functional Specialties* `bla-13120dte070`).
  - [`interpretations/macroeconomic-circulation-analysis.md`](interpretations/macroeconomic-circulation-analysis.md) — Macroeconomic Circulation Analysis in Lonergan's *Macroeconomic Dynamics* and Archival Witnesses (integrating *Types of Economic Law* `bla-9a000d0e040`, *Healing and Creating in History* `bla-85300dte070`, 1974/1979 Q&As, and Tier 2 Wave 1 witnesses `bla-34930dte070-intro-to-1979-macroeconomics-course` & `bla-33980dte080-circulation-analysis-gpke-references`).
  - [`interpretations/bias-decline-and-healing-in-history.md`](interpretations/bias-decline-and-healing-in-history.md) — Bias, Decline, Scale of Values, and Healing and Creating in History Across *Insight*, *Method*, *Macroeconomic Dynamics*, and Archival Witnesses (directly grounded in *Healing and Creating in History* `bla-85300dte070`, 1969/1975/1979 institutes & Q&As, *Insight Revisited*, and Tier 2 Wave 1 witnesses *Dialectic of Authority* `bla-23680dte070`, *Natural Right and Historical Mindedness* `bla-28690dte070`, `bla-34930dte070`, and `bla-13120dte070`).
  - [`interpretations/superposed-circuits-foreign-trade-and-multinationals.md`](interpretations/superposed-circuits-foreign-trade-and-multinationals.md) — Superposed Circuits, Foreign Trade, Fiscal Subsidies, and Multinational Corporations in Lonergan (`cwl-15` §§2, 20, 29–31, Part Two, plus 1940s–1980 archival witnesses including `bla-85200dte070-lw-1975-qa-4`, `bla-85300dte070-healing-and-creating-in-history`, `bla-813a0ate070-lw-1974-qa-4`, `bla-96400dte070-lw-1979-qa-2`, `bla-9a000d0e040`, and Tier 2 Wave 1 witnesses).
  - [`interpretations/higher-correspondences-operator-hierarchy-and-capital-valuation.md`](interpretations/higher-correspondences-operator-hierarchy-and-capital-valuation.md) — Higher Correspondences, Operator Hierarchies, Pure Surplus Cycles, and Capital Valuation in Lonergan (`cwl-15` §§7–12, 15, 23, 27–28, *Insight* invariance/tensors, *Method*, plus archival witnesses `bla-9a000d0e040`, `bla-813a0ate070-lw-1974-qa-4`, `bla-34930dte070`, `bla-96400dte070-lw-1979-qa-2`, and `bla-33980dte080`).
- `phenomena/` — Grounded empirical and technical dossiers on contemporary phenomena studied on their own terms:
  - [`phenomena/frontier-llm-and-agentic-ai.md`](phenomena/frontier-llm-and-agentic-ai.md) — Empirical and Technical Dossier on Frontier LLMs and Agentic AI Systems.
  - [`phenomena/ai-capex-cycle-and-financialization.md`](phenomena/ai-capex-cycle-and-financialization.md) — Empirical and Economic Dossier on the AI Infrastructure Capex Cycle and Financialization (2023–2026).
  - [`phenomena/global-trade-realignment-and-industrial-policy.md`](phenomena/global-trade-realignment-and-industrial-policy.md) — Empirical and Economic Dossier on Global Trade Realignment, Industrial Policy, and Supply-Chain Reshoring.
  - [`phenomena/input-output-matrices-valuation-blind-spots-and-capital-equities.md`](phenomena/input-output-matrices-valuation-blind-spots-and-capital-equities.md) — Empirical and Quantitative Dossier on Dynamic Input-Output Capital Matrices, Corporate Valuation Blind Spots, and Audited Capital-Goods Equities.
- `correlations/` — Bidirectional studies bringing Lonergan's explanatory structures into contact with documented phenomena:
  - [`correlations/cognitional-structure-and-frontier-ai.md`](correlations/cognitional-structure-and-frontier-ai.md) — Bidirectional Correlation: Lonergan's Cognitional Structure, Implicit Definition, and Frontier AI Systems (incorporating *Insight* Ch. 5 reference frames, invariance, and generic measurement alongside 1957 mathematical-logic witnesses `bla-18420dte050`, `bla-18440dte050`, & `bla-18430dte050`, *Insight Revisited* `bla-23640dte070`, *Natural Right and Historical Mindedness* `bla-28690dte070`, and *Functional Specialties* `bla-13120dte070`).
  - [`correlations/circulation-analysis-bias-and-ai-capex.md`](correlations/circulation-analysis-bias-and-ai-capex.md) — Bidirectional Correlation: Macroeconomic Circulation Analysis, Historical Bias, and the AI Infrastructure Capex Cycle (incorporating *Healing and Creating in History* `bla-85300dte070`, *Types of Economic Law* `bla-9a000d0e040`, 1974/1979 Q&As, and Tier 2 Wave 1 witnesses `bla-34930dte070`, `bla-33980dte080`, *Dialectic of Authority* `bla-23680dte070`, and *Natural Right and Historical Mindedness* `bla-28690dte070`).
  - [`correlations/superposed-circuits-trade-realignment-and-industrial-policy.md`](correlations/superposed-circuits-trade-realignment-and-industrial-policy.md) — Bidirectional Correlation: Superposed Circuits, Multinational Transfer Pricing, and Global Trade Realignment.
  - [`correlations/matrix-capital-hierarchy-economic-oversights-and-equity-mispricing.md`](correlations/matrix-capital-hierarchy-economic-oversights-and-equity-mispricing.md) — Bidirectional Correlation: Matrix-Operator Capital Hierarchies, Chronic Economic Oversights, and Systematically Undervalued Equities.

## Quick Start & Verification

```bash
# Verify corpus/structure.json (Schema v2) and SHA-256 integrity across all 99 indexed works
python3 scripts/index_corpus.py --check

# Inspect work zones and structural hierarchy
python3 scripts/cite.py outline cwl-03-insight --max-level 2
python3 scripts/cite.py outline bla-23640dte070-insight-revisited

# Search body/appendix zones (excludes index, frontmatter, endnotes by default)
python3 scripts/cite.py search "pure conjugates" --book cwl-03-insight
python3 scripts/cite.py search "healing" --collection lectures
python3 scripts/cite.py search "mathematical logic" --collection notes

# Verify a canonical citation lies strictly within Lonergan's body text
python3 scripts/cite.py verify-ref cwl-03-insight:L1629-L1631 --body-only
python3 scripts/cite.py verify-ref bla-23640dte070-insight-revisited:L18-L30 --body-only

# Verify Tier 2 pixel-QC ledger gates for a scanned archival SKU (reads gitignored corpus/_qc/)
python3 scripts/qc_tier2.py adjudicate-check --sku 23640DTE070

# Run the full automated test suite
python3 -m unittest discover -s tests
```

See [`scripts/README.md`](scripts/README.md) for full CLI options and the [`corpus/structure.json`](corpus/structure.json) schema.

## Conventions

- **Primary text integrity:** Keep primary texts in `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, and `corpus/notes/` untouched as ingested. Record provenance, edition metadata, SHA-256 digests, and any file-level anomalies in [`corpus/CATALOG.md`](corpus/CATALOG.md). Derived indexes such as [`corpus/structure.json`](corpus/structure.json) and manifests in `corpus/manifests/` live outside the primary text folders.
- **Edition-explicit naming:** Prefix *Collected Works of Bernard Lonergan* volumes with `cwl-<nn>-` (e.g., `cwl-03-insight.txt`), mark pre-CWL or standalone editions by publication year (e.g., `method-in-theology-1973.txt`, distinct in pagination from CWL 14), and prefix Bernard Lonergan Archive items with `bla-<sku>-` (e.g., `bla-85300dte070-healing-and-creating-in-history.txt`).
- **Grounded citations:** Anchor interpretive claims to exact works, editions, structural headings, and verified 1-based line ranges (`<work-id>:L<start>-L<end>`), never fabricated printed page numbers; anchor contemporary claims to explicit empirical sources.
- **Repository hygiene:** `corpus/books/`, `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`, `corpus/_raw/`, and `corpus/_qc/` hold copyrighted texts, raw archive downloads, or pixel-QC working artifacts and are all gitignored in [`.gitignore`](.gitignore) so primary full texts and scan rasters are never committed; provenance, checksums, structural metadata, and acquisition manifests remain tracked in [`corpus/CATALOG.md`](corpus/CATALOG.md), [`corpus/structure.json`](corpus/structure.json), and `corpus/manifests/`.

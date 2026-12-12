# Lonergan Interpretation & World Correlation

An integrated workspace for interpreting the expressions of Bernard Lonergan—books, essays, lectures, and notes—and correlating his explanatory structures with phenomena in the contemporary world.

## Structure

- [`corpus/`](corpus/CATALOG.md) — Primary expressions of Bernard Lonergan, preserved as unmodified source texts and indexed in [`corpus/CATALOG.md`](corpus/CATALOG.md).
  - `corpus/books/` — Book-length works (CWL volumes and standalone editions).
  - Future expression types (e.g., `corpus/essays/`, `corpus/lectures/`, `corpus/notes/`) follow the same cataloged layout as they are added.
- `interpretations/` *(as work begins)* — Close readings and explanatory analyses of Lonergan's texts: implicit definitions, systems of pure conjugates, heuristic structures, functional specialties, and cross-work development.
- `phenomena/` *(as work begins)* — Grounded accounts, empirical evidence, and structured cases of contemporary phenomena documented on their own terms.
- `correlations/` *(as work begins)* — Integrated studies connecting Lonergan's explanatory frameworks with contemporary phenomena rather than treating them as isolated parallels.

## Conventions

- **Primary text integrity:** Keep files in `corpus/` untouched as ingested. Record provenance, edition metadata, SHA-256 digests, and any file-level anomalies in [`corpus/CATALOG.md`](corpus/CATALOG.md). Any cleaned or segmented derivatives belong in a separate derived location rather than overwriting source texts.
- **Edition-explicit naming:** Prefix *Collected Works of Bernard Lonergan* volumes with `cwl-<nn>-` (e.g., `cwl-03-insight.txt`). Mark pre-CWL or standalone editions by publication year (e.g., `method-in-theology-1973.txt`, distinct in pagination from CWL 14).
- **Grounded citations:** Anchor interpretive claims to exact works, editions, and passages; anchor contemporary claims to explicit empirical sources.
- **Repository hygiene:** `corpus/books/` holds copyrighted published texts and is gitignored by default in [`.gitignore`](.gitignore) so full book texts are not committed unintentionally; provenance and checksums remain tracked in [`corpus/CATALOG.md`](corpus/CATALOG.md).

# Project Agent Contract — Lonergan Interpretation & World Correlation

This file is the operating contract for `/home/dgk/workspace/lonergan`. It applies alongside `/home/dgk/workspace/AGENTS.md` and pairs with [`docs/METHOD.md`](docs/METHOD.md) for methodological discipline.

## 1. Project Scope & Directory Boundaries

This workspace integrates rigorous textual interpretation of Bernard Lonergan's works with empirically grounded analysis of contemporary world phenomena.

| Path | Ownership & Purpose | Constraints |
|---|---|---|
| `corpus/` | Read-only primary source texts and provenance catalog (`corpus/CATALOG.md`). Currently holds `corpus/books/`; future types (`corpus/essays/`, `corpus/lectures/`, `corpus/notes/`) follow the same cataloged layout. | **Read-only.** Never edit, reformat, strip, or overwrite bytes in `corpus/books/`. `corpus/books/` is gitignored because it holds copyrighted texts; provenance, line counts, and SHA-256 digests are tracked in `corpus/CATALOG.md`. Place any derived indexes or extracted artifacts outside `corpus/books/`. |
| `interpretations/` | Close readings and explanatory studies of Lonergan's texts (implicit definitions, pure conjugates, heuristic structures, functional specialties, cross-work development). | Ground all claims in exact primary passages and distinguish textual strata. |
| `phenomena/` | Grounded empirical and technical accounts of contemporary phenomena studied on their own terms. | Cite explicit, verifiable external sources; do not force Lonerganian vocabulary onto raw empirical documentation. |
| `correlations/` | Integrated studies bringing Lonergan's explanatory structures into bidirectional contact with documented phenomena. | Must build on grounded textual and empirical evidence and satisfy the correlation discipline in `docs/METHOD.md`. |
| `docs/` | Methodological discipline (`docs/METHOD.md`) and durable workspace design notes. | Keep concise, concrete, and consistent with `README.md` and `corpus/CATALOG.md`. |
| `scripts/` | Local corpus indexing, search, and citation-verification utilities (e.g., `scripts/index_corpus.py`, `scripts/cite.py`). | Must treat `corpus/books/` as strictly read-only. |
| `tests/` | Automated `unittest` suite validating corpus indexing, citation checks, and integrity invariants. | Verify behavior at real boundaries; do not mutate primary source texts. |

## 2. Citation & Provenance Rules

### Canonical Reference Format
Anchor every textual claim about Lonergan to:
1. **Edition-explicit book ID** matching the file stem in `corpus/CATALOG.md` — **Currently ingested book IDs (extensible via `corpus/CATALOG.md`)**:
   - `cwl-02-verbum` (*Verbum: Word and Idea in Aquinas*, CWL Vol. 2, 1997/2005)
   - `cwl-03-insight` (*Insight*, CWL Vol. 3, 5th ed., 1992/2005)
   - `cwl-15-macroeconomic-dynamics` (*Macroeconomic Dynamics*, CWL Vol. 15, 1999/2005)
   - `method-in-theology-1973` (*Method in Theology*, 2nd ed., 1973/2007 — **pre-CWL**, distinct from CWL Vol. 14)
2. **Structural location**: Part, chapter, and section heading (or appendix/preface name).
3. **Exact 1-based line range** in `corpus/books/<book-id>.txt`, formatted as `<book-id>:L<start>-L<end>` (e.g., `cwl-03-insight:L1234-L1240`, or single line `cwl-03-insight:L1234`).

### Never Fabricate Printed Page Numbers
- **NEVER guess, recall from memory, or extrapolate printed CWL or 1973 page numbers.** The `.txt` extractions in `corpus/books/` omit page breaks and printed pagination.
- Cite printed page numbers *only* if an explicitly verified paginated source or inline page marker is actually present and inspected. Otherwise, rely strictly on `<book-id>`, structural headings, and verified line ranges.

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
- **Never claim Lonergan "never addressed X" or treat the locally ingested subset as his complete oeuvre.** The four books currently in `corpus/books/` are only an initial subset of Lonergan's broader corpus (the 25-volume *Collected Works*, standalone editions, essays, lectures, Q&A transcripts, interviews, and archival manuscripts cataloged in `corpus/CATALOG.md`).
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
   Confirm that every file in `corpus/books/` still matches the byte count, line count, and SHA-256 digest in `corpus/CATALOG.md`.
2. **Citation verification:**
   ```bash
   python3 scripts/cite.py verify-ref <book-id>:L<start>-L<end>
   ```
   Verify all newly added or modified textual references against the actual lines in `corpus/books/` (and confirm they point to the intended stratum, not an index entry or mismatched passage).
3. **Automated test suite:**
   ```bash
   python3 -m unittest discover -s tests
   ```
4. **Repository hygiene check:** Ensure `git status` shows no unintended commits of copyrighted files under `corpus/books/` and no stray temporary artifacts.

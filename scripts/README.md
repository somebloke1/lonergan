# Corpus Tools (`scripts/`)

Deterministic structural indexing and citation CLI for the primary Bernard Lonergan texts in [`corpus/books/`](../corpus/books/). Both tools use Python 3 standard library only and treat `corpus/books/` as strictly read-only.

## `scripts/index_corpus.py`

Parses all four books in `corpus/books/`, cross-checks headings against each book's embedded table of contents (stripping glued footnote markers and OCR drift), verifies structural invariants, and writes or checks [`corpus/structure.json`](../corpus/structure.json).

```bash
# Regenerate corpus/structure.json
python3 scripts/index_corpus.py --write

# Verify corpus/structure.json matches a fresh parse and book SHA-256 checksums
python3 scripts/index_corpus.py --check
```

Optional overrides: `--corpus-dir <path>`, `--output <path>`.

## `scripts/cite.py`

Queries [`corpus/structure.json`](../corpus/structure.json) and `corpus/books/` for outlines, zone-filtered searches, exact passage excerpts, and citation verification.

### Currently indexed `book_id` values (extensible)
- `cwl-02-verbum` — *Verbum: Word and Idea in Aquinas* (CWL Vol. 2)
- `cwl-03-insight` — *Insight: A Study of Human Understanding* (CWL Vol. 3)
- `cwl-15-macroeconomic-dynamics` — *Macroeconomic Dynamics: An Essay in Circulation Analysis* (CWL Vol. 15)
- `method-in-theology-1973` — *Method in Theology* (2nd ed., 1973)

Adding new texts to `corpus/` updates [`corpus/CATALOG.md`](../corpus/CATALOG.md), [`scripts/index_corpus.py`](index_corpus.py), and [`corpus/structure.json`](../corpus/structure.json).

### Subcommands

```bash
# 1. Outline: list zones and body/appendix hierarchy with line ranges
python3 scripts/cite.py outline cwl-03-insight
python3 scripts/cite.py outline cwl-03-insight --max-level 2
python3 scripts/cite.py outline cwl-02-verbum --zone appendix --json

# 2. Search: defaults to --zones body,appendix (excludes index, frontmatter, endnotes, etc.)
python3 scripts/cite.py search "pure conjugates" --book cwl-03-insight
python3 scripts/cite.py search "basic stage" --book cwl-15-macroeconomic-dynamics --context 2
python3 scripts/cite.py search "functional specialt(y|ies)" --book method-in-theology-1973 --regex
python3 scripts/cite.py search "verbum" --book cwl-02-verbum --zones lexicon,endnotes --case-sensitive --limit 20

# 3. Show: display exact lines with canonical citation header (colon ref or positional lines)
python3 scripts/cite.py show cwl-03-insight:L1629-L1631
python3 scripts/cite.py show cwl-03-insight 1629 1631
python3 scripts/cite.py show cwl-15-macroeconomic-dynamics 995

# 4. Verify-ref: validate a line span and resolve its zone + section breadcrumb
python3 scripts/cite.py verify-ref cwl-03-insight:L1629-L1631 --body-only
python3 scripts/cite.py verify-ref cwl-03-insight 1629 1631 --body-only
python3 scripts/cite.py verify-ref method-in-theology-1973 1102 1178 --body-only --json
```

### `search` Options
- `--book <id>`: restrict to one or more books (repeatable or comma-separated).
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

## `corpus/structure.json` Schema

Top-level object:
- `schema_version` (`int`): currently `1`.
- `corpus_dir` (`str`): relative path (`"corpus/books"`).
- `books` (`list[object]`): ordered list of indexed books.

Each book object contains:
- `book_id` (`str`), `filename` (`str`), `title` (`str`), `edition` (`str`)
- `sha256` (`str`): SHA-256 hex digest of the raw file bytes in `corpus/books/`
- `total_lines` (`int`): 1-based line count (`splitlines()`)
- `zones` (`list[object]`): contiguous, non-overlapping partition of `1..total_lines`, each with `name`, `start_line`, `end_line`. Zone names are drawn from: `frontmatter`, `editors_preface`, `body`, `appendix`, `lexicon`, `editorial_notes`, `index`, `endnotes` (only zones present in that book appear).
- `sections` (`list[object]`): ordered hierarchical sections in `body` (and `appendix` where present), each with:
  - `id` (`str`): unique section identifier within the book (e.g., `part-1`, `ch-03`, `ch-03-s-4-1`, `sec-15-appendix`)
  - `zone` (`str`): owning zone (`"body"` or `"appendix"`)
  - `kind` (`str`): structural role (`preface`, `summary`, `introduction`, `part`, `chapter`, `section`, `subsection`, `subsubsection`, `epilogue`, `appendix`)
  - `number` (`str | null`): section/chapter number if numbered
  - `title` (`str`): canonical cleaned title
  - `raw_heading` (`str`): verbatim heading text from the source file
  - `level` (`int`): 1-based hierarchy depth
  - `parent` (`str | null`): parent section `id`
  - `start_line` (`int`), `end_line` (`int`): inclusive 1-based line span (parent spans strictly enclose descendant spans)

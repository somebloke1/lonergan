# Corpus Catalog

Inventory of primary Bernard Lonergan texts ingested into `corpus/`. The four files currently in `corpus/books/` are the **currently ingested initial subset** of Bernard Lonergan's broader oeuvre—not his complete corpus. All four initial files were moved from `~/Downloads/` on 2026-12-12 (with the extraneous prompt wrapper stripped from `cwl-03-insight.txt`).

## Books (`corpus/books/`)

| File | Work | Series / Edition | Bytes | Lines | Words | SHA-256 |
|---|---|---|---:|---:|---:|---|
| [`cwl-02-verbum.txt`](books/cwl-02-verbum.txt) | *Verbum: Word and Idea in Aquinas* | CWL Vol. 2 (1997, repr. 2005) | 936,179 | 10,486 | 156,711 | `a6cc62fb617d20ec68b157abf7ce002dcff437e00de75af936b198ac82f521b7` |
| [`cwl-03-insight.txt`](books/cwl-03-insight.txt) | *Insight: A Study of Human Understanding* | CWL Vol. 3, 5th ed. rev. & aug. (1992, repr. 2005) | 2,262,661 | 15,447 | 358,494 | `a318adc9486b3fb86e7c5af9a10bf7672305d3b18d14cc4078fc74d1c588d34f` |
| [`cwl-15-macroeconomic-dynamics.txt`](books/cwl-15-macroeconomic-dynamics.txt) | *Macroeconomic Dynamics: An Essay in Circulation Analysis* | CWL Vol. 15 (1999, repr. 2005) | 686,021 | 5,855 | 109,716 | `597edd0b572dda16fcf3faf04369f015ace79f11ee66a779c8f115a4fbd82944` |
| [`method-in-theology-1973.txt`](books/method-in-theology-1973.txt) | *Method in Theology* | 2nd ed. (1973; UTP paperback repr. 2007, pre-CWL 14) | 893,989 | 9,518 | 141,107 | `7942624aa7858271f6a938e7744c34736899571ff7cb0e3d61160683903a22a6` |

## Edition & Ingestion Notes

All four files are valid UTF-8 plain text with CRLF line endings (ebook/Calibre plain-text extractions where apparatus—indexes, glossaries/lexicons, and endnotes—follows the body text).

### `books/cwl-02-verbum.txt`
- **Original filename:** `Verbum_ Word and Idea in Aquina - Bernard Lonergan.txt`
- **Edition:** *Collected Works of Bernard Lonergan*, Vol. 2, ed. Frederick E. Crowe and Robert M. Doran (Toronto: University of Toronto Press for Lonergan Research Institute, 1997; repr. 2005). ISBN `0-8020-4144-2` (cloth), `0-8020-7988-1` (paper).
- **Notes:** Includes Latin glossary and extensive editorial/authorial endnotes in the latter half of the file.

### `books/cwl-03-insight.txt`
- **Original filename:** `Insight_ A Study of Human Under - Bernard Lonergan.txt`
- **Edition:** *Collected Works of Bernard Lonergan*, Vol. 3, 5th ed. rev. & aug., ed. Frederick E. Crowe and Robert M. Doran (Toronto: University of Toronto Press, 1992; repr. 1997, 2000, 2005; 1st ed. Longmans, Green & Co., 1957). ISBN `0-8020-3454-3` (cloth), `0-8020-3455-1` (paper).
- **Ingestion cleanup:** Stripped a 7-line prompt wrapper (`Instructions:` / ```` ```text ````) at the start and the trailing blank line + closing ```` ``` ```` fence at the end (438 bytes removed; pre-strip SHA-256 `2bcdb87226f4e16952e69ca5ee156d6112b61997d025329087313b40af848f75`).
- **Structure:** Part One begins at L899, Part Two at L3581, Index at L6871, followed by endnotes.

### `books/cwl-15-macroeconomic-dynamics.txt`
- **Original filename:** `Macroeconomic Dynamics_ An Essa - Bernard Lonergan.txt`
- **Edition:** *Collected Works of Bernard Lonergan*, Vol. 15, ed. Frederick G. Lawrence, Patrick H. Byrne, and Charles C. Hefling, Jr. (Toronto: University of Toronto Press for Lonergan Research Institute, 1999; repr. 2005). ISBN `0-8020-4384-4` (cloth), `0-8020-8195-9` (paper).
- **Structure:** Part One at L747, Part Two at L1587, Part Three at L1657, Appendix on History of the Diagram at L2190, followed by Lexicon of Symbols, Index (L3779), and endnotes.

### `books/method-in-theology-1973.txt`
- **Original filename:** `Method in Theology_ (Lonergan S - Bernard Lonergan.txt`
- **Edition:** 2nd ed. (London: Darton, Longman & Todd / New York: Herder and Herder, 1973; 1st ed. 1972; UTP paperback repr. 1990–2007 for Lonergan Research Institute). ISBN `0-8020-6809-X`. Note: this is the standard pre-CWL edition, not CWL Vol. 14.
- **Structure:** Preface at L316, Introduction at L333, Part One (Background) at L356, Part Two (Foreground) at L1277, Index at L2762, followed by endnotes.

## Broader Lonergan Oeuvre (Not Yet Locally Ingested)

The four locally ingested texts above are anchor works within a much larger body of published and archival writings. Interpretive claims, developmental syntheses, and statements about gaps in Lonergan's thought must remain strictly scoped to the works actually inspected and treat uningested volumes below as open checkpoints.

### *Collected Works of Bernard Lonergan* (University of Toronto Press / Lonergan Research Institute)

| Vol. | Work | UTP Edition | Local Ingestion Status |
|---:|---|---|---|
| 1 | *Grace and Freedom: Operative Grace in the Thought of St Thomas Aquinas* | UTP 2000 | Not yet ingested |
| 2 | *Verbum: Word and Idea in Aquinas* | UTP 1997 | **Ingested** (`cwl-02-verbum.txt`) |
| 3 | *Insight: A Study of Human Understanding* | UTP 1992 | **Ingested** (`cwl-03-insight.txt`) |
| 4 | *Collection* | UTP 1988 | Not yet ingested |
| 5 | *Understanding and Being* | UTP 1990 | Not yet ingested |
| 6 | *Philosophical and Theological Papers, 1958–1964* | UTP 1996 | Not yet ingested |
| 7 | *The Ontological and Psychological Constitution of Christ* | UTP 2002 | Not yet ingested |
| 8 | *The Incarnate Word* | UTP 2016 | Not yet ingested |
| 9 | *The Redemption* | UTP 2018 | Not yet ingested |
| 10 | *Topics in Education* | UTP 1993 | Not yet ingested |
| 11 | *The Triune God: Doctrines* | UTP 2009 | Not yet ingested |
| 12 | *The Triune God: Systematics* | UTP 2007 | Not yet ingested |
| 13 | *A Second Collection* | UTP 2016 | Not yet ingested |
| 14 | *Method in Theology* | UTP 2017 | Pre-CWL 1973 2nd ed. ingested (`method-in-theology-1973.txt`); CWL 14 not yet ingested |
| 15 | *Macroeconomic Dynamics: An Essay in Circulation Analysis* | UTP 1999 | **Ingested** (`cwl-15-macroeconomic-dynamics.txt`) |
| 16 | *A Third Collection* | UTP 2017 | Not yet ingested |
| 17 | *Philosophical and Theological Papers, 1965–1980* | UTP 2004 | Not yet ingested |
| 18 | *Phenomenology and Logic* | UTP 2001 | Not yet ingested |
| 19 | *Early Latin Theology* | UTP 2011 | Not yet ingested |
| 20 | *Shorter Papers* | UTP 2007 | Not yet ingested |
| 21 | *For a New Political Economy* | UTP 1998 | Not yet ingested |
| 22 | *Early Works on Theological Method I* | UTP 2010 | Not yet ingested |
| 23 | *Early Works on Theological Method II* | UTP 2013 | Not yet ingested |
| 24 | *Early Works on Theological Method III* | UTP 2013 | Not yet ingested |
| 25 | *Archival Material: Early Papers on History* | UTP 2019 | Not yet ingested |

### Non-CWL Expressions & Archival Sources

Beyond the 25-volume *Collected Works*, Lonergan's broader oeuvre includes:
- Standalone pre-CWL editions (such as the 1973 2nd ed. of *Method in Theology* currently ingested, or earlier editions of *Insight*, *Collection*, *A Second Collection*, and *A Third Collection*).
- Uncollected lectures, institute courses, Q&A transcripts, interviews, and correspondence.
- Archival manuscripts, audio recordings, and working notes preserved at the **Bernard Lonergan Archive** (`https://www.bernardlonergan.com`).

### Workflow for Adding Future Works

When ingesting additional Lonergan texts into this workspace:
1. Place unmodified primary source files in the appropriate read-only expression folder (`corpus/books/`, `corpus/essays/`, `corpus/lectures/`, or `corpus/notes/`) using edition-explicit filenames (`cwl-<nn>-<slug>.txt` for CWL volumes; `<slug>-<year>.txt` for standalone/pre-CWL editions).
2. Record provenance, edition details, byte/line/word counts, SHA-256 checksums, and ingestion notes in `corpus/CATALOG.md`, updating the ingestion status table above.
3. Add structural parsing support in [`scripts/index_corpus.py`](../scripts/index_corpus.py) and regenerate [`corpus/structure.json`](structure.json) via `python3 scripts/index_corpus.py --write`.
4. Verify integrity with `python3 scripts/index_corpus.py --check` and `python3 -m unittest discover -s tests`.

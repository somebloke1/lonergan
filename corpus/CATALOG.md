# Corpus Catalog

Inventory of primary Bernard Lonergan texts ingested into `corpus/`. All four files were moved from `~/Downloads/` on 2026-12-12 (with the extraneous prompt wrapper stripped from `cwl-03-insight.txt`).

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

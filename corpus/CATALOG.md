# Corpus Catalog

Inventory of primary Bernard Lonergan texts ingested into `corpus/`. The **31 currently indexed works**—4 books in `corpus/books/`, 21 lectures, interviews, and Q&A transcripts in `corpus/lectures/`, and 6 archival notes/drafts in `corpus/notes/` (4 pilot + 23 Wave 1 Bernard Lonergan Archive items)—are only a **currently ingested subset** of Bernard Lonergan's broader oeuvre, not his complete corpus. The four initial book files were moved from `~/Downloads/` on 2026-12-12 (with the extraneous prompt wrapper stripped from `cwl-03-insight.txt`), and the archival pilot and Wave 1 items were ingested on 2026-12-12 via [`scripts/ingest_archive.py`](../scripts/ingest_archive.py) under the policy in [`docs/ARCHIVE_INGESTION_STRATEGY.md`](../docs/ARCHIVE_INGESTION_STRATEGY.md). All primary full texts and raw archive PDFs remain strictly gitignored.

## Books (`corpus/books/`)

| File | Work | Series / Edition | Bytes | Lines | Words | SHA-256 |
|---|---|---|---:|---:|---:|---|
| [`cwl-02-verbum.txt`](books/cwl-02-verbum.txt) | *Verbum: Word and Idea in Aquinas* | CWL Vol. 2 (1997, repr. 2005) | 936,179 | 10,486 | 156,711 | `a6cc62fb617d20ec68b157abf7ce002dcff437e00de75af936b198ac82f521b7` |
| [`cwl-03-insight.txt`](books/cwl-03-insight.txt) | *Insight: A Study of Human Understanding* | CWL Vol. 3, 5th ed. rev. & aug. (1992, repr. 2005) | 2,262,661 | 15,447 | 358,494 | `a318adc9486b3fb86e7c5af9a10bf7672305d3b18d14cc4078fc74d1c588d34f` |
| [`cwl-15-macroeconomic-dynamics.txt`](books/cwl-15-macroeconomic-dynamics.txt) | *Macroeconomic Dynamics: An Essay in Circulation Analysis* | CWL Vol. 15 (1999, repr. 2005) | 686,021 | 5,855 | 109,716 | `597edd0b572dda16fcf3faf04369f015ace79f11ee66a779c8f115a4fbd82944` |
| [`method-in-theology-1973.txt`](books/method-in-theology-1973.txt) | *Method in Theology* | 2nd ed. (1973; UTP paperback repr. 2007, pre-CWL 14) | 893,989 | 9,518 | 141,107 | `7942624aa7858271f6a938e7744c34736899571ff7cb0e3d61160683903a22a6` |

## Lectures & Q&As (`corpus/lectures/`)

| File | Work | Archive SKU / Ref | Date / Venue | Tier | Bytes | Lines | Words | SHA-256 |
|---|---|---|---|---|---:|---:|---:|---|
| [`bla-85300dte070-healing-and-creating-in-history.txt`](lectures/bla-85300dte070-healing-and-creating-in-history.txt) | *Healing and Creating in History* | `85300DTE070` / `TC 853 A&b` | June 19, 1975 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 27,182 | 324 | 4,544 | `19c0707eead6c2758b292d3d15fe923e5f88bb4dddf1317861729f572243de8c` |
| [`bla-87100dte070-ongoing-genesis-of-methods.txt`](lectures/bla-87100dte070-ongoing-genesis-of-methods.txt) | *The Ongoing Genesis of Methods* | `87100DTE070` / `TC 871 A&B` | March 4, 1976 (Mathers Lecture 3, Queen's University) | `bla_tier1a_pdf` | 59,079 | 690 | 9,472 | `f745d9d3ba1f45ccac93afb8d77475158fb96111a36fb046f46d99ebaa8dadb6` |
| [`bla-94700dte070-interview-on-mathematics.txt`](lectures/bla-94700dte070-interview-on-mathematics.txt) | *Interview on Mathematics* | `94700DTE070` / `A947` | August 30, 1976 (Interview with Paul Manning) | `bla_tier1a_pdf` | 29,408 | 424 | 5,218 | `8ed5ccc41062c56e88d9d3afc0770520a3f784f781cb7d75412ff306dab494d2` |
| [`bla-86700dte070-religious-experience.txt`](lectures/bla-86700dte070-religious-experience.txt) | *Religious Experience* | `86700DTE070` / `TC 867 A&B` | March 2, 1976 (Mathers Lecture 1, Queen's University) | `bla_tier1a_pdf` | 42,454 | 499 | 6,937 | `5a7ccb58f08c885e844b08b480bfb68d18369759f7f5de98716bbc5980484762` |
| [`bla-86900dte070-religious-knowledge.txt`](lectures/bla-86900dte070-religious-knowledge.txt) | *Religious Knowledge* | `86900DTE070` / `TC 869 A&B` | March 3, 1976 (Mathers Lecture 2, Queen's University) | `bla_tier1a_pdf` | 50,331 | 586 | 8,149 | `29d43396f6c92ec8a8a1fef4ebb620a85cf7501312cd3117464b7a2e3497b13d` |
| [`bla-814a0dte070-sacralization-and-secularization.txt`](lectures/bla-814a0dte070-sacralization-and-secularization.txt) | *Sacralization and Secularization* | `814A0DTE070` / `TC 814 A&B` | June 20, 1974 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 47,796 | 605 | 7,797 | `cb617b88788ab9ce81cd23ce11067a82d3e21a93abb22e68531dd4a2af7cd65b` |
| [`bla-99100dte080-morfin-interview-excerpt.txt`](lectures/bla-99100dte080-morfin-interview-excerpt.txt) | *Excerpt from Interview with Luis Morfin* | `99100DTE080` / `TC 991` | 1980s (Interview with Luis Morfin) | `bla_tier1a_pdf` | 4,263 | 60 | 682 | `4e91a8ad96b44e81721dd3d073d2ad6e94be097ac8b28b3e3c98c01434d1fe2a` |
| [`bla-43200dte060-qa-dimensions-of-meaning.txt`](lectures/bla-43200dte060-qa-dimensions-of-meaning.txt) | *Q&A following Dimensions of Meaning* | `43200DTE060` / `A525b` | 1965 (Marquette University) | `bla_tier1a_pdf` | 20,724 | 238 | 3,379 | `9856f1babd65dea8c3d315d3fa5d25c26283233734f85d7d7c7ac947ef60f401` |
| [`bla-809a0dte070-lw-1974-qa-1.txt`](lectures/bla-809a0dte070-lw-1974-qa-1.txt) | *Lonergan Workshop 1974 Q&A Session 1* | `809A0DTE070` / `TC 809 A&B` | June 17, 1974 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 39,661 | 457 | 6,887 | `edf2efc1c5301720af9055cf013dc1c739cb8a6be292d7357aa24e9db51178f5` |
| [`bla-810a0dte070-lw-1974-qa-2.txt`](lectures/bla-810a0dte070-lw-1974-qa-2.txt) | *Lonergan Workshop 1974 Q&A Session 2* | `810A0DTE070` / `TC 810 A&B` | June 18, 1974 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 41,313 | 470 | 7,074 | `8b7ff899fa658c5b053548dd5981b7ea8ba515949d9134995b5e462da210512e` |
| [`bla-812a0dte070-lw-1974-qa-3.txt`](lectures/bla-812a0dte070-lw-1974-qa-3.txt) | *Lonergan Workshop 1974 Q&A Session 3* | `812A0DTE070` / `TC 812 A&B` | June 19, 1974 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 40,514 | 463 | 6,964 | `6619c380aafcdc5997fd601285463ecdf29d4eff49ef6b1b14f15d695830f8bc` |
| [`bla-813a0ate070-lw-1974-qa-4.txt`](lectures/bla-813a0ate070-lw-1974-qa-4.txt) | *Lonergan Workshop 1974 Q&A Session 4* | `813A0ATE070` / `TC 813 A&B` | June 20, 1974 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 34,568 | 390 | 6,030 | `5a07789b4f444a080b416db1c8a13135d86b77a0ec6e4e729965f9763cb58956` |
| [`bla-815a0dte070-lw-1974-qa-5.txt`](lectures/bla-815a0dte070-lw-1974-qa-5.txt) | *Lonergan Workshop 1974 Q&A Session 5* | `815A0DTE070` / `TC 815 A&B` | June 21, 1974 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 34,066 | 397 | 5,967 | `41b2864fee242553630a56f2f446e641e81a8edd0cb1efbd3013354ffd605723` |
| [`bla-84900dte070-lw-1975-qa-1.txt`](lectures/bla-84900dte070-lw-1975-qa-1.txt) | *Lonergan Workshop 1975 Q&A Session 1* | `84900DTE070` / `TC 849 A&B` | June 16, 1975 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 24,243 | 287 | 4,205 | `02ef69d0de391199dd671a486bd87364ce28e88aca4e6f41cd674a5414a41bfa` |
| [`bla-85000dte070-lw-1975-qa-2.txt`](lectures/bla-85000dte070-lw-1975-qa-2.txt) | *Lonergan Workshop 1975 Q&A Session 2* | `85000DTE070` / `TC 850 A&B` | June 17, 1975 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 34,801 | 396 | 5,924 | `7d6f2598a94e5761dcf8ed7c561fafe1a0ff498a3a895b1ca7025ff219497a40` |
| [`bla-85200dte070-lw-1975-qa-4.txt`](lectures/bla-85200dte070-lw-1975-qa-4.txt) | *Lonergan Workshop 1975 Q&A Session 4* | `85200DTE070` / `TC 852 A&B` | June 19, 1975 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 37,394 | 429 | 6,502 | `a53059387a944fa26310a1bab90d7ee1795c6a4e28be471402310691e5db65a4` |
| [`bla-85400dte070-lw-1975-qa-5.txt`](lectures/bla-85400dte070-lw-1975-qa-5.txt) | *Lonergan Workshop 1975 Q&A Session 5* | `85400DTE070` / `TC 854 A&B` | June 20, 1975 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 29,876 | 346 | 5,198 | `1d5013c1f2ff20ba53cfe20dab455798e4747a68a5e66ff492fcd0765acfc6a9` |
| [`bla-91800dte070-lw-1977-qa-natural-right.txt`](lectures/bla-91800dte070-lw-1977-qa-natural-right.txt) | *Q&A following Natural Right and Historical Mindedness* | `91800DTE070` / `TC 918 A transcription` | June 21, 1977 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 11,165 | 139 | 1,831 | `a389334a9727ae6cfdba55ea09cca75103163bffad52b40c762c30b6885373ae` |
| [`bla-96300dte070-lw-1979-qa-1.txt`](lectures/bla-96300dte070-lw-1979-qa-1.txt) | *Lonergan Workshop 1979 Q&A Session 1* | `96300DTE070` / `TC 963 A&B` | June 19, 1979 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 33,372 | 387 | 5,782 | `3913732fbf9a3e65fa62ca07fa40a505e2963f6584ed631eb21d85221ba639ec` |
| [`bla-96400dte070-lw-1979-qa-2.txt`](lectures/bla-96400dte070-lw-1979-qa-2.txt) | *Lonergan Workshop 1979 Q&A Session 2* | `96400DTE070` / `TC 964 A&B transcription` | June 21, 1979 (Lonergan Workshop, Boston College) | `bla_tier1a_pdf` | 31,676 | 369 | 5,458 | `7b035b785a3f88db859c068921a4cd7dcc9d93b803240db1c3b283107f68ac58` |
| [`bla-2966adte070-method-1979-qa.txt`](lectures/bla-2966adte070-method-1979-qa.txt) | *Method in Theology 1979 Course Q&A (Part 1)* | `2966ADTE070` / `966_M10A` | November 8, 1979 (Boston College) | `bla_tier1a_pdf` | 28,394 | 373 | 4,675 | `2e0aa9b5470f53be87831020c1b6db91f9eb2899fc28ce1436bd2290d0fef0f3` |

## Archival Notes (`corpus/notes/`)

| File | Work | Archive SKU / Ref | Date / Venue | Tier | Bytes | Lines | Words | SHA-256 |
|---|---|---|---|---|---:|---:|---:|---|
| [`bla-9a000d0e040-types-of-economic-law.txt`](notes/bla-9a000d0e040-types-of-economic-law.txt) | *Types of Economic Law* | `9A000D0E040` / `A9a` | 1940s archival note | `bla_tier1a_inline` | 3,064 | 42 | 462 | `39713d578d324a46b6f78582b6eb5ade304ecf05cb2e6d3340d5942262ffb4d5` |
| [`bla-8730adte060-mediation-notes.txt`](notes/bla-8730adte060-mediation-notes.txt) | *Mediation (Georgetown Institute Notes)* | `8730ADTE060` / `A 873` | 1960s (Georgetown Institute on Method) | `bla_tier1a_pdf` | 7,155 | 134 | 1,019 | `c04d9dfc91118e3cb85942345ccbe302351b5e2b80b53e69cce9893b868c114b` |
| [`bla-52700dtel60-two-apprehensions-of-man.txt`](notes/bla-52700dtel60-two-apprehensions-of-man.txt) | *Two Apprehensions of Man (Method in Theology Draft)* | `52700DTEL60` / `A527` | 1960s archival draft | `bla_tier1a_inline` | 11,167 | 50 | 1,795 | `0fe28753402715006be0aba88f24277eb061e8d52072fe86541222c4076838d5` |
| [`bla-472a0dte060-method-internal-problem-rejected-page.txt`](notes/bla-472a0dte060-method-internal-problem-rejected-page.txt) | *Method in Theology — Internal Problem (Rejected Page)* | `472A0DTE060` / `A472a V72` | 1964 (Georgetown Lectures draft) | `bla_tier1a_inline` | 5,746 | 40 | 853 | `4a253816c47fd6bdb50b30b9302e9afa85ff7845214947e5f87a91024ed71a8b` |
| [`bla-35100dte050-practical-value-of-insight-fragment.txt`](notes/bla-35100dte050-practical-value-of-insight-fragment.txt) | *Practical Value of Insight (Pre-Publication Fragment)* | `35100DTE050` / `A351` | 1950s archival draft fragment | `bla_tier1a_inline` | 5,497 | 30 | 847 | `01555fc958e723231cfb2ea163a1043e7ca86f717f3b73ccdf1c5d8a1effff23` |
| [`bla-38100dte050-insight-ch10-s8-deleted-fragment.txt`](notes/bla-38100dte050-insight-ch10-s8-deleted-fragment.txt) | *Insight Chapter 10 Section 8 Deleted Fragment* | `38100DTE050` / `A381` | 1953–1954 (deleted 1953 typescript sheaves) | `bla_tier1a_inline` | 14,826 | 50 | 2,144 | `03853a7193baa184e83a941f82adda16dec3f6c563af4108aacdf818d13fa502` |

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

### Bernard Lonergan Archive Pilot Items (`corpus/manifests/pilot-v1.json`)

Normalized UTF-8 LF plain texts generated by [`scripts/ingest_archive.py`](../scripts/ingest_archive.py) from verified `PASS_TIER1A` sources on `bernardlonergan.com` (copyrighted local-only research copies; raw PDFs and fetch receipts stored in gitignored `corpus/_raw/bla/`). Each file separates local provenance metadata (`frontmatter`), any verbatim archive/transcriber header (`editors_preface`), and Lonergan's text (`body`).

#### `lectures/bla-85300dte070-healing-and-creating-in-history.txt`
- **Archive provenance:** SKU `85300DTE070` (`TC 853 A&b`), `https://bernardlonergan.com/archive/85300dte070/`, June 19, 1975 Lonergan Workshop lecture transcription.
- **Extraction & gate metrics:** `PASS_TIER1A` born-digital PDF (`Microsoft® Office Word 2007`, 7 pp., `TrueType` / `CID TrueType` fonts, OOV `0.28%`, `0` OCR artifacts); `pdftotext` extraction with form feeds and running page numbers stripped; raw PDF SHA-256 `95068ab2a93aa48d6b11e342f6d1673cc9e64d7d5e47a9aaad258446b9b35f26`.
- **Structure & CWL note:** `frontmatter` L1–L14, `editors_preface` L15–L17 (`853A` session banner), `body` L18–L324 (continuous lecture + closing `Question:` / `Lonergan:` Q&A). Later published in CWL 16 (*A Third Collection*) `[not yet locally ingested]`.

#### `lectures/bla-87100dte070-ongoing-genesis-of-methods.txt`
- **Archive provenance:** SKU `87100DTE070` (`TC 871 A&B`), `https://bernardlonergan.com/archive/87100dte070/`, March 4, 1976 Mathers Lecture 3 transcription.
- **Extraction & gate metrics:** `PASS_TIER1A` born-digital PDF (`Microsoft Word - 87100DTE070.doc` / `ScanSoft PDF Create! 6`, 16 pp., `TrueType` fonts, OOV `0.84%`, `0` OCR artifacts); `pdftotext` extraction; raw PDF SHA-256 `c340879fe1f5db008debf773b821a960fbc83019467172ceaf0b554c7c74d54e`.
- **Structure & CWL note:** `frontmatter` L1–L14, `body` L15–L690 (Introduction, numbered sections 1–7, and closing `Questions` Q&A). Later published in CWL 16 (*A Third Collection*) `[not yet locally ingested]`.

#### `lectures/bla-94700dte070-interview-on-mathematics.txt`
- **Archive provenance:** SKU `94700DTE070` (`A947`), `https://bernardlonergan.com/archive/94700dte070/`, August 30, 1976 interview with Paul Manning at Boston College.
- **Extraction & gate metrics:** `PASS_TIER1A` born-digital PDF (`Microsoft® Word 2013`, 12 pp., `TrueType` / `CID TrueType` fonts, OOV `1.54%`, `0` OCR artifacts); `pdftotext` extraction; raw PDF SHA-256 `b51f91e411dd53287a8388511d9a38c5ef97c3e15f798a654394c2f9e839b433`.
- **Structure & speaker discipline:** `frontmatter` L1–L14, `editors_preface` L15–L23 (7-line transcriber/RD header), `body` L24–L424 with verbatim `Q:`/`A:` speaker turns intact. Never attribute interviewer (`Q:`) premises to Lonergan (`A:`). Unpublished archival transcript.

#### `notes/bla-9a000d0e040-types-of-economic-law.txt`
- **Archive provenance:** SKU `9A000D0E040` (`A9a`), `https://bernardlonergan.com/archive/9a000d0e040/`, 1940s archival note on economic law.
- **Extraction & gate metrics:** `PASS_TIER1A` inline HTML transcription (`bla_tier1a_inline`, `2,367` clean chars, `0` Doran collation-note hits); deterministic HTML unescaping; raw inline HTML SHA-256 `b88478890da908bbe5a94520e35a0eec010ba23f9f2deb91d98440259a196876`.
- **Structure & CWL note:** `frontmatter` L1–L14, `editors_preface` L15–L23 (archive call-number & RD manuscript provenance note), `body` L24–L42 (`[Fragment A:]` / `§5` and `[fragment B:]` / `§13`–`§15`). Early 1940s draft material related to CWL 21 (*For a New Political Economy*) `[not yet locally ingested]`.

#### Held-for-Review Gate Test: `23640DTE070` (*Insight Revisited*)
- **Status:** `held_for_review` (`REVIEW_TIER2A`) — **NOT promoted** to `corpus/essays/` and **NOT indexed** in `corpus/structure.json`.
- **Gate findings:** `ScanSoft OmniPage 16` OCR layer (`15` pp., `9` unembedded `Type 1` fonts, raw PDF SHA-256 `fa2f128fe7c5a171435013bc85c9a235edac98e6742989c232b96c6060bda0f9`, recorded in [`corpus/manifests/pilot-v1.json`](manifests/pilot-v1.json)). Held out of primary citation corpus pending dedicated Tier 2A proofreading/re-OCR QC. Later published in CWL 13 (*A Second Collection*) `[not yet locally ingested]`.

### Bernard Lonergan Archive Wave 1 Items (`corpus/manifests/wave-1.json`)

Batch acquisition of 24 curated sole-Lonergan archive SKUs executed on `2026-12-12` via [`scripts/ingest_archive.py`](../scripts/ingest_archive.py) (`23` promoted as `PASS_TIER1A`; `1` held at `REOCR_TIER2B`). Full per-SKU PDF/inline metrics, URLs, and raw SHA-256 checksums are recorded in [`corpus/manifests/wave-1.json`](manifests/wave-1.json); all full texts and raw PDFs remain strictly gitignored.

#### Promoted Major Lectures (`corpus/lectures/`)
- **`lectures/bla-86700dte070-religious-experience.txt` (`86700DTE070`, Mathers Lecture 1, March 2, 1976):** Born-digital PDF (`Microsoft Word` / `ScanSoft PDF Create! 6`, `11` pp., OOV `0.60%`, `0` artifacts; raw SHA-256 `0565fb66b00210357db34d39fbb3978a617257e01f2b0b54e58586f1555ac694`). `frontmatter` L1–L14, `body` L15–L499 (`intro`, sections 1–3, closing `Questions`). Completes the 1976 Mathers trilogy alongside `86900DTE070` and `87100DTE070`; later published in CWL 16 (*A Third Collection*) `[not yet locally ingested]`.
- **`lectures/bla-86900dte070-religious-knowledge.txt` (`86900DTE070`, Mathers Lecture 2, March 3, 1976):** Born-digital PDF (`Microsoft Word` / `ScanSoft PDF Create! 6`, `14` pp., OOV `0.36%`, `0` artifacts; raw SHA-256 `a8a07339d41f74a6afda1bf9742521ec9df5f50ed17bcd04d86aec187d3c9e72`). `frontmatter` L1–L14, `body` L15–L586 (`intro`, sections 1–5, closing `Questions`). Later published in CWL 16 (*A Third Collection*) `[not yet locally ingested]`.
- **`lectures/bla-814a0dte070-sacralization-and-secularization.txt` (`814A0DTE070`, Lonergan Workshop, June 20, 1974):** Born-digital PDF (`Microsoft® Office Word 2007`, `22` pp., OOV `1.80%`, `0` artifacts; raw SHA-256 `c0cab1dbc5175695b9bddee3106e1631e4c973f26bfd57f5925996de45b20144`). `frontmatter` L1–L14, `editors_preface` L15–L18 (`814 A&B` / delivery banner), `body` L19–L605 (`intro`, sections 1–5). Later published in CWL 17 (*Philosophical and Theological Papers 1965–1980*) `[not yet locally ingested]`.

#### Promoted Q&A & Interview Transcripts (`corpus/lectures/` — Speaker-Turn Discipline)
- **Strict attribution rule:** All 15 Wave 1 Q&A/interview transcripts preserve verbatim questioner/interviewer turns alongside Lonergan's replies in `body` (with archival session banners separated into `editors_preface`). Never attribute questioner premises, paraphrases, or moderator transitions to Lonergan.
- **Interviews & standalone Q&As:** `bla-99100dte080-morfin-interview-excerpt.txt` (`99100DTE080`, `2` pp., OOV `0.24%`, `Lonergan:` / `Question:` turns; `editors_preface` L14–L18); `bla-43200dte060-qa-dimensions-of-meaning.txt` (`43200DTE060`, `6` pp., OOV `0.53%`, `frontmatter` L1–L13, `body` L14–L238 — **note:** alternating questioner/Lonergan paragraphs appear without explicit speaker prefixes, so verify speaker identity from context before citing); `bla-91800dte070-lw-1977-qa-natural-right.txt` (`91800DTE070`, `4` pp., OOV `0.76%`, `Question:` / `Lonergan:` turns; `editors_preface` L14–L18).
- **1974 Lonergan Workshop Q&A Sessions 1–5 (`809A0DTE070`, `810A0DTE070`, `812A0DTE070`, `813A0ATE070`, `815A0DTE070`):** Born-digital `Microsoft® Office Word 2007` PDFs (`10–11` pp. each, OOV `0.64%–1.51%`, `0` artifacts), all zoned cleanly into `frontmatter`, `editors_preface` (workshop date/tape headers), and `body` (`Question:` / `Questions:` / `Lonergan:` turns). Note two upstream archive catalog quirks: `810A0DTE070` carries `TC 809 A&B` in the Elasticsearch `archivalnum` field while its transcript header correctly identifies `Audio Files 810 A & B`, and `813A0ATE070` retains an `ATE` code despite being a born-digital PDF.
- **1975 Lonergan Workshop Q&A Sessions 1, 2, 4, 5 (`84900DTE070`, `85000DTE070`, `85200DTE070`, `85400DTE070`):** Born-digital Word / `PDF Create! 6` PDFs (`7–10` pp., OOV `0.50%–0.80%`, `0` artifacts), zoned into `frontmatter`, `editors_preface`, and `body` (`Question:` / `Lonergan:` turns). For `85200DTE070`, deterministic normalization in `scripts/ingest_archive.py` stripped Microsoft Word's per-page margin line-number columns (`1..45` on pp. 1–9, `1..33` on p. 10) without altering any transcript text.
- **1979 Boston College Q&As (`96300DTE070`, `96400DTE070`, `2966ADTE070`):** Born-digital Word / `PDF Create! 6` PDFs (`9–10` pp., OOV `0.41%–0.93%`, `0` artifacts), zoned into `frontmatter`, `editors_preface` (SKU/date headers), and `body` (`Question:` / `Lonergan:` turns).

#### Promoted Archival Notes & Pre-Publication Draft Witnesses (`corpus/notes/`)
- **`notes/bla-8730adte060-mediation-notes.txt` (`8730ADTE060`, *Mediation*, 1960s Georgetown Institute Notes):** Born-digital PDF (`Microsoft Word` / `ScanSoft PDF Create! 6`, `4` pp., `TrueType` fonts, `0` OCR artifacts; raw SHA-256 `aca25212841907687cabf95030a3aef72622e0dc42d2968c867637ccf6ec79cc`; OOV `0.31%` with verified Latin/Greek/French/Lonergan scholarly vocabulary). `frontmatter` L1–L14, `editors_preface` L15–L19 (SKU & transcriber line), `body` L20–L134 (`intro` + numbered sections 1–8). Related to CWL 22 (*Early Works on Theological Method I*) `[not yet locally ingested]`.
- **`notes/bla-52700dtel60-two-apprehensions-of-man.txt` (`52700DTEL60`, `A527`, 1960s):** `PASS_TIER1A` inline HTML transcription (`10,426` clean chars, `0` collation hits; raw SHA-256 `eaa2ce932efa8a252daa320af694c75ed43333e936a9f73c80b926d12de31822`). `frontmatter` L1–L14, `editors_preface` L15–L17, `body` L18–L50. Early draft witness related to *Method in Theology* (`method-in-theology-1973` / CWL 14 `[not yet locally ingested]`); cite explicitly as an archival draft witness.
- **`notes/bla-472a0dte060-method-internal-problem-rejected-page.txt` (`472A0DTE060`, `A472a V72`, 1964):** `PASS_TIER1A` inline HTML transcription (`5,008` clean chars, `0` collation hits; raw SHA-256 `59d13e7910dbff6bccfe2f96207e8aa085b8178812062ec6785380eee7a7dae2`). `frontmatter` L1–L14, `editors_preface` L15–L23 (transcriber/manuscript note ending `A472a reads as follows:`), `body` L24–L40. **Stratum caution:** Rejected pre-breakthrough draft page witness related to CWL 22 `[not yet locally ingested]`; L25 embeds an inline bracketed editorial gloss (`[RD: ...]`) and L40 carries a closing archival editorial comment—never attribute either editorial remark to Lonergan.
- **`notes/bla-35100dte050-practical-value-of-insight-fragment.txt` (`35100DTE050`, `A351`, 1950s):** `PASS_TIER1A` inline HTML transcription (`4,844` clean chars, `0` collation hits; raw SHA-256 `188d25fbee4513f83025564c98fa08a436024bd7c0d9e41da533139839e134e6`). `frontmatter` L1–L14, `body` L15–L30. **Stratum caution:** Pre-publication draft fragment witness related to `cwl-03-insight` (never conflate with published CWL 3); L23 contains an archive editorial bridge noting reverse-side typescript material and L30 retains the source inline HTML's trailing database copyright line—treat both as editorial apparatus, not Lonergan prose.
- **`notes/bla-38100dte050-insight-ch10-s8-deleted-fragment.txt` (`38100DTE050`, `A381`, 1953–1954):** `PASS_TIER1A` inline HTML transcription (`14,124` clean chars, `0` collation hits; raw SHA-256 `6e5dfb89098f15053047d1d51f09f2c27042563ce09d37b0469655e6b1651de9`). `frontmatter` L1–L14, `editors_preface` L15–L17 (`The item reads as follows:`), `body` L18–L50. Deleted 1953–1954 typescript sheaves related to `cwl-03-insight` Chapter 10 §8; always cite explicitly as a deleted pre-publication draft witness.

#### Held-for-Review Wave 1 Item: `8630ADTE060` (*History*, Georgetown Institute Notes)
- **Status:** `held_for_review` (`REOCR_TIER2B`) — **NOT promoted** to `corpus/notes/` and **NOT indexed** in `corpus/structure.json`.
- **Gate findings:** Born-digital PDF (`Microsoft Word - 86300DTE060.doc` / `ScanSoft PDF Create! 6`, `22` pp., `3` `TrueType` / `CID TrueType` fonts, `0` OCR artifacts, raw PDF SHA-256 `2ed9e1e94795808f632b7c8951456ae87d876548ad40edcf25294b23cb517c44`), but held automatically by the Stage 3 English OOV gate (`13.33%` OOV, `685 / 5,138` evaluated words `> 6%`) because pages 12 and 18–21 include multi-page German historical-theology quotations alongside Latin and French terminology. Preserved in [`corpus/manifests/wave-1.json`](manifests/wave-1.json) pending multilingual/non-English gate handling rather than lowering English OOV thresholds. Related to CWL 22 (*Early Works on Theological Method I*) `[not yet locally ingested]`.

## Broader Lonergan Oeuvre (Not Yet Locally Ingested)

The 31 locally ingested texts above (4 full books plus 27 archival lectures, Q&As, and notes) are anchor works within a much larger body of published and archival writings. Interpretive claims, developmental syntheses, and statements about gaps in Lonergan's thought must remain strictly scoped to the works actually inspected and treat uningested volumes below as open checkpoints.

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

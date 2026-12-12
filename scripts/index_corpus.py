#!/usr/bin/env python3
"""Deterministic structural indexer for the Lonergan primary-text corpus.

Parses the four plain-text primary works in ``corpus/books/`` (read-only)
and any promoted archival works registered in ``corpus/manifests/indexed_works.json``
(under ``corpus/{essays,lectures,notes}/``, read-only) into ``corpus/structure.json``
(Schema v2) with:
  - Per-work metadata, collection, source tier, archive provenance, and SHA-256 checksums
  - Contiguous, non-overlapping zone partitions covering lines 1..total_lines
  - Hierarchical section trees inside ``body`` (and ``appendix`` where present),
    cross-checked against each book's embedded table of contents.

Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys
from typing import Any, Callable

SCHEMA_VERSION = 2

VALID_ZONES = (
    "frontmatter",
    "editors_preface",
    "body",
    "appendix",
    "lexicon",
    "editorial_notes",
    "index",
    "endnotes",
)

VALID_COLLECTIONS = (
    "books",
    "essays",
    "lectures",
    "notes",
)

VALID_SOURCE_TIERS = (
    "published_book",
    "bla_tier1a_pdf",
    "bla_tier1a_inline",
    "bla_tier2a_qc",
    "bla_tier2b_reocr_qc",
)

BOOK_SPECS: list[dict[str, Any]] = [
    {
        "book_id": "cwl-02-verbum",
        "filename": "cwl-02-verbum.txt",
        "rel_path": "corpus/books/cwl-02-verbum.txt",
        "collection": "books",
        "source_tier": "published_book",
        "archive_sku": None,
        "archive_url": None,
        "raw_sha256": None,
        "title": "Verbum: Word and Idea in Aquinas",
        "edition": "CWL Vol. 2 (1997, repr. 2005)",
        "parser": "verbum",
    },
    {
        "book_id": "cwl-03-insight",
        "filename": "cwl-03-insight.txt",
        "rel_path": "corpus/books/cwl-03-insight.txt",
        "collection": "books",
        "source_tier": "published_book",
        "archive_sku": None,
        "archive_url": None,
        "raw_sha256": None,
        "title": "Insight: A Study of Human Understanding",
        "edition": "CWL Vol. 3, 5th ed. rev. & aug. (1992, repr. 2005)",
        "parser": "insight",
    },
    {
        "book_id": "cwl-15-macroeconomic-dynamics",
        "filename": "cwl-15-macroeconomic-dynamics.txt",
        "rel_path": "corpus/books/cwl-15-macroeconomic-dynamics.txt",
        "collection": "books",
        "source_tier": "published_book",
        "archive_sku": None,
        "archive_url": None,
        "raw_sha256": None,
        "title": "Macroeconomic Dynamics: An Essay in Circulation Analysis",
        "edition": "CWL Vol. 15 (1999, repr. 2005)",
        "parser": "macroeconomic_dynamics",
    },
    {
        "book_id": "method-in-theology-1973",
        "filename": "method-in-theology-1973.txt",
        "rel_path": "corpus/books/method-in-theology-1973.txt",
        "collection": "books",
        "source_tier": "published_book",
        "archive_sku": None,
        "archive_url": None,
        "raw_sha256": None,
        "title": "Method in Theology",
        "edition": "2nd ed. (1973; UTP paperback repr. 2007, pre-CWL 14)",
        "parser": "method",
    },
]

_SMALL_WORDS = {
    "a",
    "an",
    "and",
    "as",
    "at",
    "by",
    "for",
    "from",
    "in",
    "into",
    "nor",
    "of",
    "on",
    "or",
    "per",
    "the",
    "to",
    "vs",
    "with",
}


def repo_root() -> pathlib.Path:
    return pathlib.Path(__file__).resolve().parent.parent


def read_book(path: pathlib.Path) -> tuple[str, list[str]]:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    lines = raw.decode("utf-8").splitlines()
    return digest, lines


def find_line(
    lines: list[str],
    predicate: Callable[[str, int], bool],
    start: int = 1,
    end: int | None = None,
    label: str = "target",
) -> int:
    stop = len(lines) if end is None else min(end, len(lines))
    for ln in range(max(1, start), stop + 1):
        if predicate(lines[ln - 1].strip(), ln):
            return ln
    raise ValueError(f"Could not find {label} in lines {start}..{stop}")


def next_nonempty(lines: list[str], after_line: int, limit: int) -> tuple[int, str]:
    for ln in range(after_line + 1, limit + 1):
        s = lines[ln - 1].strip()
        if s:
            return ln, s
    raise ValueError(f"No non-empty line found after line {after_line} (limit {limit})")


def build_zones(starts: list[tuple[str, int]], total_lines: int) -> list[dict[str, Any]]:
    if not starts or starts[0][1] != 1:
        raise ValueError("Zones must start at line 1")
    zones: list[dict[str, Any]] = []
    for idx, (name, start_line) in enumerate(starts):
        end_line = starts[idx + 1][1] - 1 if idx + 1 < len(starts) else total_lines
        if start_line > end_line:
            raise ValueError(
                f"Invalid zone range for {name!r}: {start_line}..{end_line}"
            )
        zones.append(
            {
                "name": name,
                "start_line": start_line,
                "end_line": end_line,
            }
        )
    return zones


def finalize_sections(
    sections: list[dict[str, Any]],
    zones: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    zone_bounds = {z["name"]: (z["start_line"], z["end_line"]) for z in zones}
    for i, sec in enumerate(sections):
        z_start, z_end = zone_bounds[sec["zone"]]
        end_line = z_end
        for j in range(i + 1, len(sections)):
            nxt = sections[j]
            if nxt["zone"] != sec["zone"]:
                continue
            if nxt["level"] <= sec["level"]:
                end_line = nxt["start_line"] - 1
                break
        if not (z_start <= sec["start_line"] <= end_line <= z_end):
            raise ValueError(
                f"Section {sec['id']!r} has out-of-bounds span "
                f"{sec['start_line']}..{end_line} in zone {sec['zone']!r} ({z_start}..{z_end})"
            )
        sec["end_line"] = end_line
    return sections


def title_case_caps(text: str) -> str:
    """Convert an ALL-CAPS heading into readable Title Case."""
    words = text.split()
    out: list[str] = []
    after_colon = False
    for idx, word in enumerate(words):
        prefix = ""
        suffix = ""
        core = word
        while core and core[0] in '“"‘\'(':
            prefix += core[0]
            core = core[1:]
        while core and core[-1] in '”"’\'):,.;!?':
            suffix = core[-1] + suffix
            core = core[:-1]

        def cap_piece(piece: str, force_cap: bool) -> str:
            if not piece:
                return piece
            low = piece.lower()
            if not force_cap and low in _SMALL_WORDS:
                return low
            if "’" in low:
                left, right = low.split("’", 1)
                return left.capitalize() + "’" + right
            return low.capitalize()

        force = idx == 0 or idx == len(words) - 1 or after_colon
        if "-" in core:
            parts = core.split("-")
            rendered = "-".join(
                cap_piece(p, force or p_idx == 0 or p_idx == len(parts) - 1)
                for p_idx, p in enumerate(parts)
            )
        else:
            rendered = cap_piece(core, force)
        out.append(f"{prefix}{rendered}{suffix}")
        after_colon = suffix.endswith(":")
    return " ".join(out)


def _alnum_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def parse_verbum(lines: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    total = len(lines)
    contents_ln = find_line(lines, lambda s, _: s == "Contents", label="Contents")
    editors_ln = find_line(
        lines,
        lambda s, _: s == "Editors’ Preface",
        start=contents_ln + 1,
        label="Editors’ Preface",
    )
    body_ln = find_line(
        lines,
        lambda s, _: bool(re.match(r"^Introduction: Subject and Soul[a-z]?$", s)),
        start=editors_ln + 1,
        label="Introduction: Subject and Soul",
    )
    appendix_ln = find_line(
        lines,
        lambda s, _: s == "Appendix",
        start=body_ln + 1,
        label="Appendix",
    )
    ed_notes_ln = find_line(
        lines,
        lambda s, _: s == "Editorial Notes",
        start=appendix_ln + 1,
        label="Editorial Notes",
    )
    index_ln = find_line(
        lines,
        lambda s, _: s == "Index of Concepts and Names",
        start=ed_notes_ln + 1,
        label="Index of Concepts and Names",
    )
    lexicon_ln = find_line(
        lines,
        lambda s, _: s == "Lexicon of Latin and Greek Words and Phrases",
        start=index_ln + 1,
        label="Lexicon of Latin and Greek Words and Phrases",
    )
    endnotes_ln = find_line(
        lines,
        lambda s, ln: (
            s == "1"
            and ln >= 3
            and not lines[ln - 2].strip()
            and not lines[ln - 3].strip()
            and ln + 2 <= total
            and not lines[ln].strip()
            and bool(lines[ln + 1].strip())
        ),
        start=lexicon_ln + 1,
        label="endnotes start",
    )

    zones = build_zones(
        [
            ("frontmatter", 1),
            ("editors_preface", editors_ln),
            ("body", body_ln),
            ("appendix", appendix_ln),
            ("editorial_notes", ed_notes_ln),
            ("index", index_ln),
            ("lexicon", lexicon_ln),
            ("endnotes", endnotes_ln),
        ],
        total,
    )

    # Extract TOC titles between Introduction and Appendix
    toc_intro_ln = find_line(
        lines,
        lambda s, _: s == "Introduction: Subject and Soul",
        start=contents_ln + 1,
        end=editors_ln - 1,
        label="TOC Introduction",
    )
    toc_appendix_ln = find_line(
        lines,
        lambda s, _: s == "Appendix",
        start=toc_intro_ln + 1,
        end=editors_ln - 1,
        label="TOC Appendix",
    )
    toc_nonempty = [
        lines[ln - 1].strip()
        for ln in range(toc_intro_ln, toc_appendix_ln)
        if lines[ln - 1].strip()
    ]
    toc_entries: list[tuple[str | None, str]] = [(None, toc_nonempty[0])]
    idx = 1
    while idx < len(toc_nonempty):
        num_s = toc_nonempty[idx]
        if not re.match(r"^\d+$", num_s) or idx + 1 >= len(toc_nonempty):
            raise ValueError(f"Unexpected Verbum TOC token at index {idx}: {num_s!r}")
        toc_entries.append((num_s, toc_nonempty[idx + 1]))
        idx += 2

    # Parse body headings
    body_end = appendix_ln - 1
    body_raw: list[tuple[int, str, str | None, str, int]] = []
    # (start_line, kind, number, raw_title, gap)
    body_raw.append((body_ln, "introduction", None, lines[body_ln - 1].strip(), 0))
    ln = body_ln + 1
    while ln <= body_end:
        s = lines[ln - 1].strip()
        if re.match(r"^\d+$", s):
            nxt_ln, nxt_s = next_nonempty(lines, ln, body_end)
            gap = nxt_ln - ln - 1
            if gap >= 3:
                body_raw.append((ln, "chapter", s, nxt_s, gap))
            elif gap == 2:
                body_raw.append((ln, "section", s, nxt_s, gap))
            else:
                raise ValueError(
                    f"Unexpected standalone number at Verbum L{ln}: {s!r} (gap={gap})"
                )
            ln = nxt_ln
        ln += 1

    if len(body_raw) != len(toc_entries):
        raise ValueError(
            f"Verbum TOC/body heading count mismatch: TOC={len(toc_entries)}, body={len(body_raw)}"
        )

    sections: list[dict[str, Any]] = []
    current_ch_id: str | None = None
    for (toc_num, toc_title), (start_ln, kind, body_num, raw_title, _) in zip(
        toc_entries, body_raw
    ):
        if toc_num != body_num:
            raise ValueError(
                f"Verbum heading number mismatch at L{start_ln}: TOC={toc_num!r}, body={body_num!r}"
            )
        if kind == "introduction":
            sections.append(
                {
                    "id": "intro",
                    "zone": "body",
                    "kind": "introduction",
                    "number": None,
                    "title": toc_title,
                    "raw_heading": raw_title,
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        elif kind == "chapter":
            ch_num = int(body_num or "0")
            current_ch_id = f"ch-{ch_num:02d}"
            sections.append(
                {
                    "id": current_ch_id,
                    "zone": "body",
                    "kind": "chapter",
                    "number": str(ch_num),
                    "title": f"Chapter {ch_num}: {toc_title}",
                    "raw_heading": f"{body_num} {raw_title}",
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        else:
            if current_ch_id is None:
                raise ValueError(f"Verbum section before first chapter at L{start_ln}")
            sec_kind = "epilogue" if toc_title == "Epilogue" else "section"
            sections.append(
                {
                    "id": f"{current_ch_id}-s-{body_num}",
                    "zone": "body",
                    "kind": sec_kind,
                    "number": body_num,
                    "title": f"{body_num}. {toc_title}",
                    "raw_heading": f"{body_num} {raw_title}",
                    "level": 2,
                    "parent": current_ch_id,
                    "start_line": start_ln,
                }
            )

    # Parse appendix sections
    app_end = ed_notes_ln - 1
    sections.append(
        {
            "id": "appendix",
            "zone": "appendix",
            "kind": "appendix",
            "number": None,
            "title": "Appendix",
            "raw_heading": lines[appendix_ln - 1].strip(),
            "level": 1,
            "parent": None,
            "start_line": appendix_ln,
        }
    )
    app_sub_idx = 0
    for ln in range(appendix_ln + 1, app_end + 1):
        s = lines[ln - 1].strip()
        if not s:
            continue
        if s == "Editors’ Introduction":
            app_sub_idx += 1
            sections.append(
                {
                    "id": f"appendix-s-{app_sub_idx}",
                    "zone": "appendix",
                    "kind": "subsection",
                    "number": None,
                    "title": s,
                    "raw_heading": s,
                    "level": 2,
                    "parent": "appendix",
                    "start_line": ln,
                }
            )
        elif re.match(r"^\[\d+\]\s+[A-Z]", s) and len(s) < 80 and not s.endswith("."):
            app_sub_idx += 1
            clean_s = s.replace("Verbum Veruni", "Verbum Verum")
            sections.append(
                {
                    "id": f"appendix-s-{app_sub_idx}",
                    "zone": "appendix",
                    "kind": "subsection",
                    "number": None,
                    "title": clean_s,
                    "raw_heading": s,
                    "level": 2,
                    "parent": "appendix",
                    "start_line": ln,
                }
            )
        elif s == "NOTES TO APPENDIX":
            app_sub_idx += 1
            sections.append(
                {
                    "id": f"appendix-s-{app_sub_idx}",
                    "zone": "appendix",
                    "kind": "subsection",
                    "number": None,
                    "title": "Notes to Appendix",
                    "raw_heading": s,
                    "level": 2,
                    "parent": "appendix",
                    "start_line": ln,
                }
            )

    finalize_sections(sections, zones)
    return zones, sections


def parse_insight(lines: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    total = len(lines)
    contents_ln = find_line(lines, lambda s, _: s == "Contents", label="Contents")
    toc_index_ln = find_line(
        lines,
        lambda s, _: s == "Index",
        start=contents_ln + 1,
        label="TOC Index",
    )
    editors_ln = find_line(
        lines,
        lambda s, _: s == "Editors’ Preface",
        start=toc_index_ln + 1,
        label="Editors’ Preface",
    )
    body_ln = find_line(
        lines,
        lambda s, _: bool(re.match(r"^Preface[a-z]?$", s)),
        start=editors_ln + 1,
        label="Preface",
    )
    lexicon_ln = find_line(
        lines,
        lambda s, _: s == "Lexicon of Latin and Greek Words and Phrases",
        start=body_ln + 1,
        label="Lexicon",
    )
    ed_notes_ln = find_line(
        lines,
        lambda s, _: s.startswith("Editorial Notes"),
        start=lexicon_ln + 1,
        label="Editorial Notes",
    )
    index_ln = find_line(
        lines,
        lambda s, _: s == "Index",
        start=ed_notes_ln + 1,
        label="Index",
    )
    index_z_ln = find_line(
        lines,
        lambda s, _: s.startswith("Zeno,"),
        start=index_ln + 1,
        label="Index Z entries",
    )
    endnotes_ln = find_line(
        lines,
        lambda s, _: bool(re.match(r"^1 [A-Z]", s)),
        start=index_z_ln + 1,
        label="endnotes start",
    )

    zones = build_zones(
        [
            ("frontmatter", 1),
            ("editors_preface", editors_ln),
            ("body", body_ln),
            ("lexicon", lexicon_ln),
            ("editorial_notes", ed_notes_ln),
            ("index", index_ln),
            ("endnotes", endnotes_ln),
        ],
        total,
    )

    # Extract TOC entries between Preface and Epilogue
    toc_pref_ln = find_line(
        lines,
        lambda s, _: s == "Preface",
        start=contents_ln + 1,
        end=toc_index_ln,
        label="TOC Preface",
    )
    toc_epi_ln = find_line(
        lines,
        lambda s, _: s == "Epilogue",
        start=toc_pref_ln + 1,
        end=toc_index_ln,
        label="TOC Epilogue",
    )
    toc_entries = [
        lines[ln - 1].strip()
        for ln in range(toc_pref_ln, toc_epi_ln + 1)
        if lines[ln - 1].strip()
    ]

    # Parse body headings
    body_end = lexicon_ln - 1
    body_items: list[tuple[int, str, str | None, str]] = []
    # (start_line, kind, number, raw_heading)
    sec_re = re.compile(
        r"^(\d+(?:\.\d+)*)[a-z]?\s+(.+?)\s*\[\s*\d+(?:\s*[–—-]\s*\d+)?\s*\]$"
    )
    for ln in range(body_ln, body_end + 1):
        s = lines[ln - 1].strip()
        if not s:
            continue
        if ln == body_ln and re.match(r"^Preface[a-z]?$", s):
            body_items.append((ln, "preface", None, s))
        elif s == "Introduction":
            body_items.append((ln, "introduction", None, s))
        elif s in ("PART ONE", "PART TWO"):
            _, sub = next_nonempty(lines, ln, body_end)
            part_num = "1" if s == "PART ONE" else "2"
            body_items.append((ln, "part", part_num, f"{s}: {sub}"))
        elif re.match(r"^\d{1,2}$", s) and 1 <= int(s) <= 20:
            _, ch_title = next_nonempty(lines, ln, body_end)
            body_items.append((ln, "chapter", s, f"{s} {ch_title}"))
        elif s == "Epilogue":
            body_items.append((ln, "epilogue", None, s))
        else:
            m = sec_re.match(s)
            if m:
                num_str = m.group(1)
                depth = len(num_str.split("."))
                kind = {1: "section", 2: "subsection", 3: "subsubsection"}.get(
                    depth, "subsubsection"
                )
                body_items.append((ln, kind, num_str, s))

    if len(body_items) != len(toc_entries):
        raise ValueError(
            f"Insight TOC/body heading count mismatch: TOC={len(toc_entries)}, body={len(body_items)}"
        )

    sections: list[dict[str, Any]] = []
    current_part_id: str | None = None
    current_ch_id: str | None = None
    current_s_id: str | None = None
    current_ss_id: str | None = None

    for toc_entry, (start_ln, kind, num_str, raw_heading) in zip(
        toc_entries, body_items
    ):
        # Cross-check alphanumeric prefix match between TOC and body
        body_clean_cmp = re.sub(r"\s*\[\s*\d+.*?\]$", "", raw_heading).strip()
        if not (
            _alnum_key(body_clean_cmp).startswith(_alnum_key(toc_entry))
            or (
                num_str
                and _alnum_key(body_clean_cmp).startswith(
                    _alnum_key(num_str)
                )
                and _alnum_key(toc_entry[len(num_str) :]) in _alnum_key(body_clean_cmp)
            )
        ):
            raise ValueError(
                f"Insight TOC/body mismatch at L{start_ln}: TOC={toc_entry!r}, body={raw_heading!r}"
            )

        if kind == "preface":
            sections.append(
                {
                    "id": "preface",
                    "zone": "body",
                    "kind": "preface",
                    "number": None,
                    "title": toc_entry,
                    "raw_heading": raw_heading,
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        elif kind == "introduction":
            sections.append(
                {
                    "id": "intro",
                    "zone": "body",
                    "kind": "introduction",
                    "number": None,
                    "title": toc_entry,
                    "raw_heading": raw_heading,
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        elif kind == "part":
            current_part_id = f"part-{num_str}"
            current_ch_id = None
            current_s_id = None
            current_ss_id = None
            part_label = "Part One" if num_str == "1" else "Part Two"
            part_sub = raw_heading.split(":", 1)[1].strip()
            sections.append(
                {
                    "id": current_part_id,
                    "zone": "body",
                    "kind": "part",
                    "number": num_str,
                    "title": f"{part_label}: {part_sub}",
                    "raw_heading": raw_heading,
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        elif kind == "chapter":
            ch_num = int(num_str or "0")
            current_ch_id = f"ch-{ch_num:02d}"
            current_s_id = None
            current_ss_id = None
            ch_title = re.sub(r"^\d+\s+", "", toc_entry).strip()
            sections.append(
                {
                    "id": current_ch_id,
                    "zone": "body",
                    "kind": "chapter",
                    "number": str(ch_num),
                    "title": f"Chapter {ch_num}: {ch_title}",
                    "raw_heading": raw_heading,
                    "level": 2,
                    "parent": current_part_id,
                    "start_line": start_ln,
                }
            )
        elif kind == "epilogue":
            current_part_id = None
            current_ch_id = None
            current_s_id = None
            current_ss_id = None
            sections.append(
                {
                    "id": "epilogue",
                    "zone": "body",
                    "kind": "epilogue",
                    "number": None,
                    "title": toc_entry,
                    "raw_heading": raw_heading,
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        else:
            assert num_str is not None and current_ch_id is not None
            sec_title = re.sub(r"^\d+(?:\.\d+)*\s+", "", toc_entry).strip()
            depth = len(num_str.split("."))
            slug = num_str.replace(".", "-")
            sec_id = f"{current_ch_id}-s-{slug}"
            if depth == 1:
                parent_id = current_ch_id
                level = 3
                current_s_id = sec_id
                current_ss_id = None
            elif depth == 2:
                parent_id = current_s_id
                level = 4
                current_ss_id = sec_id
            else:
                parent_id = current_ss_id
                level = 5
            sections.append(
                {
                    "id": sec_id,
                    "zone": "body",
                    "kind": kind,
                    "number": num_str,
                    "title": f"{num_str}. {sec_title}",
                    "raw_heading": raw_heading,
                    "level": level,
                    "parent": parent_id,
                    "start_line": start_ln,
                }
            )

    finalize_sections(sections, zones)
    return zones, sections


def _clean_macro_heading(raw_body: str, toc_entry: str) -> str:
    """Strip glued trailing footnote digits while preserving body Roman numerals."""
    # Check if raw_body ends with digits not present at the end of toc_entry
    m_digits = re.search(r"(\d+)$", raw_body)
    cleaned = raw_body
    if m_digits:
        # Compare normalized bases to determine how many trailing digits are footnote numbers.
        # E.g. 'Additional Note to Section 624' vs TOC 'Additional Note to Section 6' -> strip '24'.
        toc_tail_digits = re.search(r"(\d+)$", toc_entry)
        expected_tail = toc_tail_digits.group(1) if toc_tail_digits else ""
        body_tail = m_digits.group(1)
        if expected_tail and body_tail.startswith(expected_tail) and len(body_tail) > len(expected_tail):
            cleaned = raw_body[: m_digits.start() + len(expected_tail)]
        elif not expected_tail:
            cleaned = raw_body[: m_digits.start()]
    # Normalize OCR missing space before '(' in 'Circuit Acceleration(1)' -> 'Circuit Acceleration (I)'
    cleaned = re.sub(r"Acceleration\(1\)$", "Acceleration (I)", cleaned)
    # Normalize capitalization 'Additional Note To Section' -> 'Additional Note to Section'
    cleaned = re.sub(r"^Additional Note To Section\b", "Additional Note to Section", cleaned)
    return cleaned.strip()


def parse_macroeconomic_dynamics(
    lines: list[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    total = len(lines)
    contents_ln = find_line(lines, lambda s, _: s == "Contents", label="Contents")
    toc_index_ln = find_line(
        lines,
        lambda s, _: s == "Index",
        start=contents_ln + 1,
        label="TOC Index",
    )
    editors_ln = find_line(
        lines,
        lambda s, _: s == "General Editors’ Preface",
        start=toc_index_ln + 1,
        label="General Editors’ Preface",
    )
    body_ln = find_line(
        lines,
        lambda s, _: bool(re.match(r"^Preface\d*$", s)),
        start=editors_ln + 1,
        label="Preface",
    )
    appendix_ln = find_line(
        lines,
        lambda s, _: s.startswith("Appendix: History of the Diagram"),
        start=body_ln + 1,
        label="Appendix: History of the Diagram",
    )
    lexicon_ln = find_line(
        lines,
        lambda s, _: s == "Glossary of Symbols",
        start=appendix_ln + 1,
        label="Glossary of Symbols",
    )
    index_ln = find_line(
        lines,
        lambda s, _: s == "Index",
        start=lexicon_ln + 1,
        label="Index",
    )
    index_w_ln = find_line(
        lines,
        lambda s, _: s.startswith("Windfall,"),
        start=index_ln + 1,
        label="Index end (Windfall)",
    )
    endnotes_ln = find_line(
        lines,
        lambda s, _: bool(re.match(r"^1 [A-Z]", s)),
        start=index_w_ln + 1,
        label="endnotes start",
    )

    zones = build_zones(
        [
            ("frontmatter", 1),
            ("editors_preface", editors_ln),
            ("body", body_ln),
            ("appendix", appendix_ln),
            ("lexicon", lexicon_ln),
            ("index", index_ln),
            ("endnotes", endnotes_ln),
        ],
        total,
    )

    # Extract TOC entries between Preface and Appendix
    toc_pref_ln = find_line(
        lines,
        lambda s, _: s == "Preface",
        start=contents_ln + 1,
        end=toc_index_ln,
        label="TOC Preface",
    )
    toc_app_ln = find_line(
        lines,
        lambda s, _: s.startswith("Appendix: History of the Diagram"),
        start=toc_pref_ln + 1,
        end=toc_index_ln,
        label="TOC Appendix",
    )
    toc_entries = [
        lines[ln - 1].strip()
        for ln in range(toc_pref_ln, toc_app_ln)
        if lines[ln - 1].strip()
    ]

    # Parse body headings
    body_end = appendix_ln - 1
    body_items: list[tuple[int, str, str | None, str]] = []
    for ln in range(body_ln, body_end + 1):
        s = lines[ln - 1].strip()
        if not s:
            continue
        if ln == body_ln and re.match(r"^Preface\d*$", s):
            body_items.append((ln, "preface", None, s))
        elif s == "Summary of the Argument":
            body_items.append((ln, "summary", None, s))
        elif re.match(r"^PART\s+(ONE|TWO|THREE)\d*$", s):
            m_part = re.match(r"^PART\s+(ONE|TWO|THREE)", s)
            assert m_part is not None
            word = m_part.group(1)
            part_num = {"ONE": "1", "TWO": "2", "THREE": "3"}[word]
            if word == "TWO":
                _, sub = next_nonempty(lines, ln, body_end)
                body_items.append((ln, "part", part_num, f"PART TWO: {sub}"))
            else:
                body_items.append((ln, "part", part_num, s))
        elif re.match(r"^(\d{1,2})\s+[A-Z]", s) and not s.endswith("."):
            num_str = s.split(None, 1)[0]
            body_items.append((ln, "section", num_str, s))
        elif re.match(r"^(Additional Note [Tt]o Section|Appendix to Section)\s+\d+", s):
            if s.endswith(":"):
                _, sub = next_nonempty(lines, ln, body_end)
                body_items.append((ln, "subsection", None, f"{s} {sub}"))
            else:
                body_items.append((ln, "subsection", None, s))

    if len(body_items) != len(toc_entries):
        raise ValueError(
            f"Macroeconomic Dynamics TOC/body count mismatch: TOC={len(toc_entries)}, body={len(body_items)}"
        )

    sections: list[dict[str, Any]] = []
    current_part_id: str | None = None
    current_sec_id: str | None = None

    for toc_entry, (start_ln, kind, num_str, raw_heading) in zip(
        toc_entries, body_items
    ):
        cleaned = _clean_macro_heading(raw_heading, toc_entry)
        if kind == "preface":
            sections.append(
                {
                    "id": "preface",
                    "zone": "body",
                    "kind": "preface",
                    "number": None,
                    "title": "Preface",
                    "raw_heading": raw_heading,
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        elif kind == "summary":
            sections.append(
                {
                    "id": "summary",
                    "zone": "body",
                    "kind": "summary",
                    "number": None,
                    "title": cleaned,
                    "raw_heading": raw_heading,
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        elif kind == "part":
            current_part_id = f"part-{num_str}"
            current_sec_id = None
            if num_str == "1":
                part_title = "Part One"
            elif num_str == "2":
                part_title = "Part Two: " + cleaned.split(":", 1)[1].strip()
            else:
                part_title = "Part Three"
            sections.append(
                {
                    "id": current_part_id,
                    "zone": "body",
                    "kind": "part",
                    "number": num_str,
                    "title": part_title,
                    "raw_heading": raw_heading,
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        elif kind == "section":
            assert num_str is not None and current_part_id is not None
            sec_num = int(num_str)
            current_sec_id = f"sec-{sec_num:02d}"
            sec_title = re.sub(r"^\d+\s+", "", cleaned).strip()
            sections.append(
                {
                    "id": current_sec_id,
                    "zone": "body",
                    "kind": "section",
                    "number": str(sec_num),
                    "title": f"§{sec_num}. {sec_title}",
                    "raw_heading": raw_heading,
                    "level": 2,
                    "parent": current_part_id,
                    "start_line": start_ln,
                }
            )
        else:
            assert current_sec_id is not None
            suffix = "appendix" if cleaned.startswith("Appendix") else "note"
            sections.append(
                {
                    "id": f"{current_sec_id}-{suffix}",
                    "zone": "body",
                    "kind": "subsection",
                    "number": None,
                    "title": cleaned,
                    "raw_heading": raw_heading,
                    "level": 3,
                    "parent": current_sec_id,
                    "start_line": start_ln,
                }
            )

    # Parse appendix sections (History of the Diagram, A..H)
    app_end = lexicon_ln - 1
    sections.append(
        {
            "id": "appendix",
            "zone": "appendix",
            "kind": "appendix",
            "number": None,
            "title": lines[appendix_ln - 1].strip(),
            "raw_heading": lines[appendix_ln - 1].strip(),
            "level": 1,
            "parent": None,
            "start_line": appendix_ln,
        }
    )
    for ln in range(appendix_ln + 1, app_end + 1):
        s = lines[ln - 1].strip()
        m_sub = re.match(r"^([A-H])\s+(The\s+.+)$", s)
        if m_sub:
            letter, rest = m_sub.group(1), m_sub.group(2)
            sections.append(
                {
                    "id": f"appendix-{letter.lower()}",
                    "zone": "appendix",
                    "kind": "subsection",
                    "number": letter,
                    "title": f"{letter}. {rest}",
                    "raw_heading": s,
                    "level": 2,
                    "parent": "appendix",
                    "start_line": ln,
                }
            )

    finalize_sections(sections, zones)
    return zones, sections


def parse_method(lines: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    total = len(lines)
    contents_ln = find_line(lines, lambda s, _: s == "CONTENTS", label="CONTENTS")
    toc_index_ln = find_line(
        lines,
        lambda s, _: s == "INDEX",
        start=contents_ln + 1,
        label="TOC INDEX",
    )
    body_ln = find_line(
        lines,
        lambda s, _: s == "PREFACE",
        start=toc_index_ln + 1,
        label="PREFACE",
    )
    index_ln = find_line(
        lines,
        lambda s, _: s == "INDEX",
        start=body_ln + 1,
        label="INDEX",
    )
    index_z_ln = find_line(
        lines,
        lambda s, _: s.startswith("Zusammenhang"),
        start=index_ln + 1,
        label="Index Z end",
    )
    endnotes_ln = find_line(
        lines,
        lambda s, _: bool(re.match(r"^1 [A-Z]", s)),
        start=index_z_ln + 1,
        label="endnotes start",
    )

    zones = build_zones(
        [
            ("frontmatter", 1),
            ("body", body_ln),
            ("index", index_ln),
            ("endnotes", endnotes_ln),
        ],
        total,
    )

    # Extract TOC entries between PREFACE and INDEX
    toc_pref_ln = find_line(
        lines,
        lambda s, _: s == "PREFACE",
        start=contents_ln + 1,
        end=toc_index_ln,
        label="TOC PREFACE",
    )
    toc_entries = [
        lines[ln - 1].strip()
        for ln in range(toc_pref_ln, toc_index_ln)
        if lines[ln - 1].strip()
    ]

    # Parse body headings
    body_end = index_ln - 1
    body_items: list[tuple[int, str, str | None, str]] = []
    sec_re = re.compile(r"^(\d+)\.\s+([A-Z“][A-Z0-9\s\-’':,“”]+)$")
    subsec_re = re.compile(r"^(\d+)[\.\s](\d+)\.\s+([A-Z][A-Z0-9\s\-’':,“”]+)$")

    for ln in range(body_ln, body_end + 1):
        s = lines[ln - 1].strip()
        if not s:
            continue
        if s == "PREFACE":
            body_items.append((ln, "preface", None, s))
        elif s == "INTRODUCTION":
            body_items.append((ln, "introduction", None, s))
        elif s.startswith("PART ONE"):
            body_items.append((ln, "part", "1", s))
        elif s.startswith("PART TWO"):
            body_items.append((ln, "part", "2", s))
        elif re.match(r"^\d{1,2}$", s) and 1 <= int(s) <= 14:
            _, ch_title = next_nonempty(lines, ln, body_end)
            body_items.append((ln, "chapter", s, f"{s}. {ch_title}"))
        else:
            m_sub = subsec_re.match(s)
            if m_sub:
                num_str = f"{m_sub.group(1)}.{m_sub.group(2)}"
                body_items.append((ln, "subsection", num_str, s))
                continue
            m_sec = sec_re.match(s)
            if m_sec:
                body_items.append((ln, "section", m_sec.group(1), s))

    non_sub_items = [item for item in body_items if item[1] != "subsection"]
    if len(non_sub_items) != len(toc_entries):
        raise ValueError(
            f"Method TOC/body count mismatch: TOC={len(toc_entries)}, body(non-sub)={len(non_sub_items)}"
        )

    sections: list[dict[str, Any]] = []
    current_part_id: str | None = None
    current_ch_id: str | None = None
    current_sec_id: str | None = None
    toc_idx = 0

    for start_ln, kind, num_str, raw_heading in body_items:
        if kind == "subsection":
            assert num_str is not None and current_ch_id is not None and current_sec_id is not None
            raw_title = re.sub(r"^\d+[\.\s]\d+\.\s+", "", raw_heading).strip()
            clean_title = title_case_caps(raw_title)
            slug = num_str.replace(".", "-")
            sections.append(
                {
                    "id": f"{current_ch_id}-s-{slug}",
                    "zone": "body",
                    "kind": "subsection",
                    "number": num_str,
                    "title": f"{num_str}. {clean_title}",
                    "raw_heading": raw_heading,
                    "level": 4,
                    "parent": current_sec_id,
                    "start_line": start_ln,
                }
            )
            continue

        toc_entry = toc_entries[toc_idx]
        toc_idx += 1

        # Cross-check TOC against body (allowing trailing glued digits on body)
        body_no_digits = re.sub(r"\d+$", "", raw_heading).strip()
        if _alnum_key(toc_entry) != _alnum_key(body_no_digits):
            raise ValueError(
                f"Method TOC/body mismatch at L{start_ln}: TOC={toc_entry!r}, body={raw_heading!r}"
            )

        if kind == "preface":
            sections.append(
                {
                    "id": "preface",
                    "zone": "body",
                    "kind": "preface",
                    "number": None,
                    "title": "Preface",
                    "raw_heading": raw_heading,
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        elif kind == "introduction":
            sections.append(
                {
                    "id": "intro",
                    "zone": "body",
                    "kind": "introduction",
                    "number": None,
                    "title": "Introduction",
                    "raw_heading": raw_heading,
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        elif kind == "part":
            current_part_id = f"part-{num_str}"
            current_ch_id = None
            current_sec_id = None
            part_title = title_case_caps(toc_entry)
            sections.append(
                {
                    "id": current_part_id,
                    "zone": "body",
                    "kind": "part",
                    "number": num_str,
                    "title": part_title,
                    "raw_heading": raw_heading,
                    "level": 1,
                    "parent": None,
                    "start_line": start_ln,
                }
            )
        elif kind == "chapter":
            assert num_str is not None and current_part_id is not None
            ch_num = int(num_str)
            current_ch_id = f"ch-{ch_num:02d}"
            current_sec_id = None
            ch_raw_title = re.sub(r"^\d+\.\s+", "", toc_entry).strip()
            sections.append(
                {
                    "id": current_ch_id,
                    "zone": "body",
                    "kind": "chapter",
                    "number": str(ch_num),
                    "title": f"Chapter {ch_num}: {title_case_caps(ch_raw_title)}",
                    "raw_heading": raw_heading,
                    "level": 2,
                    "parent": current_part_id,
                    "start_line": start_ln,
                }
            )
        else:
            assert num_str is not None and current_ch_id is not None
            sec_title = re.sub(r"^\d+\.\s+", "", toc_entry).strip()
            # Fix known TOC OCR split ('Inter subjective' -> 'Intersubjective') when body has single word
            if "Inter subjective" in sec_title and "INTERSUBJECTIVE" in raw_heading:
                sec_title = sec_title.replace("Inter subjective", "Intersubjective")
            current_sec_id = f"{current_ch_id}-s-{num_str}"
            sections.append(
                {
                    "id": current_sec_id,
                    "zone": "body",
                    "kind": "section",
                    "number": num_str,
                    "title": f"{num_str}. {sec_title}",
                    "raw_heading": raw_heading,
                    "level": 3,
                    "parent": current_ch_id,
                    "start_line": start_ln,
                }
            )

    finalize_sections(sections, zones)
    return zones, sections


def parse_archival_document(
    lines: list[str],
    spec: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Deterministically parse a normalized archival document into zones and body sections."""
    total = len(lines)
    if total == 0:
        raise ValueError(f"{spec['book_id']}: empty archival document")

    sep_ln = find_line(
        lines,
        lambda s, _: s == "---",
        start=1,
        end=min(total, 80),
        label="header separator '---'",
    )
    if sep_ln >= total:
        raise ValueError(f"{spec['book_id']}: no body lines found after separator at L{sep_ln}")

    ed_ln: int | None = None
    for ln in range(2, sep_ln):
        if lines[ln - 1].strip() == "[Editorial / Transcriber Header]":
            ed_ln = ln
            break

    body_ln = sep_ln + 1
    zone_starts: list[tuple[str, int]] = [("frontmatter", 1)]
    if ed_ln is not None:
        zone_starts.append(("editors_preface", ed_ln))
    zone_starts.append(("body", body_ln))
    zones = build_zones(zone_starts, total)

    # Detect clean ascending numbered top-level headings (e.g., "1 Learning: Modern Style", "2 Foundations", ...)
    numbered_candidates: list[tuple[int, int, str, str]] = []
    expected_num = 1
    heading_re = re.compile(r"^(\d{1,2})\.?\s+([A-Z][^\n]{1,75})$")
    speaker_re = re.compile(r"^(?:Q|A|Question|Lonergan|Interviewer|Questioner)\s*:")
    for ln in range(body_ln, total + 1):
        s = lines[ln - 1].strip()
        if not s or speaker_re.match(s):
            continue
        if s.endswith((".", ",", ";", "?", "!", ":")):
            continue
        m = heading_re.match(s)
        if not m:
            continue
        num = int(m.group(1))
        heading_title = m.group(2).strip()
        if num == expected_num:
            numbered_candidates.append((ln, num, heading_title, s))
            expected_num += 1

    sections: list[dict[str, Any]] = []
    if len(numbered_candidates) >= 2:
        first_num_ln = numbered_candidates[0][0]
        if first_num_ln > body_ln:
            sections.append(
                {
                    "id": "intro",
                    "zone": "body",
                    "kind": "introduction",
                    "number": None,
                    "title": "Introduction",
                    "raw_heading": lines[body_ln - 1].strip(),
                    "level": 1,
                    "parent": None,
                    "start_line": body_ln,
                }
            )
        for ln, num, heading_title, raw_s in numbered_candidates:
            sections.append(
                {
                    "id": f"sec-{num:02d}",
                    "zone": "body",
                    "kind": "section",
                    "number": str(num),
                    "title": f"{num}. {heading_title}",
                    "raw_heading": raw_s,
                    "level": 1,
                    "parent": None,
                    "start_line": ln,
                }
            )
        # Optional trailing Q&A / Questions heading after the last numbered section
        last_num_ln = numbered_candidates[-1][0]
        for ln in range(last_num_ln + 1, total + 1):
            s = lines[ln - 1].strip()
            if re.match(r"^Questions(?:\s*\(|$)", s) and len(s) <= 100:
                sections.append(
                    {
                        "id": "questions",
                        "zone": "body",
                        "kind": "section",
                        "number": None,
                        "title": "Questions",
                        "raw_heading": s,
                        "level": 1,
                        "parent": None,
                        "start_line": ln,
                    }
                )
                break
    else:
        sections.append(
            {
                "id": "body",
                "zone": "body",
                "kind": "section",
                "number": None,
                "title": str(spec["title"]),
                "raw_heading": lines[body_ln - 1].strip(),
                "level": 1,
                "parent": None,
                "start_line": body_ln,
            }
        )

    finalize_sections(sections, zones)
    return zones, sections


PARSERS: dict[str, Callable[[list[str]], tuple[list[dict[str, Any]], list[dict[str, Any]]]]] = {
    "verbum": parse_verbum,
    "insight": parse_insight,
    "macroeconomic_dynamics": parse_macroeconomic_dynamics,
    "method": parse_method,
}


def load_archival_specs(registry_path: pathlib.Path | None) -> list[dict[str, Any]]:
    if registry_path is None or not registry_path.is_file():
        return []
    raw = json.loads(registry_path.read_text(encoding="utf-8"))
    works = raw.get("works", []) if isinstance(raw, dict) else []
    specs: list[dict[str, Any]] = []
    for entry in works:
        collection = entry.get("collection")
        source_tier = entry.get("source_tier")
        if collection not in VALID_COLLECTIONS:
            raise ValueError(f"Invalid collection {collection!r} in {registry_path}")
        if source_tier not in VALID_SOURCE_TIERS:
            raise ValueError(f"Invalid source_tier {source_tier!r} in {registry_path}")
        spec = dict(entry)
        spec.setdefault("parser", "archival_document")
        specs.append(spec)
    return specs


def validate_book_structure(book: dict[str, Any]) -> None:
    book_id = book["book_id"]
    if "collection" in book and book["collection"] not in VALID_COLLECTIONS:
        raise ValueError(f"{book_id}: invalid collection {book['collection']!r}")
    if "source_tier" in book and book["source_tier"] not in VALID_SOURCE_TIERS:
        raise ValueError(f"{book_id}: invalid source_tier {book['source_tier']!r}")
    total = book["total_lines"]
    zones = book["zones"]
    if not zones:
        raise ValueError(f"{book_id}: no zones defined")

    seen_zones: set[str] = set()
    expected_start = 1
    zone_map: dict[str, tuple[int, int]] = {}
    for z in zones:
        name = z["name"]
        if name not in VALID_ZONES:
            raise ValueError(f"{book_id}: invalid zone name {name!r}")
        if name in seen_zones:
            raise ValueError(f"{book_id}: duplicate zone {name!r}")
        seen_zones.add(name)
        s_ln, e_ln = z["start_line"], z["end_line"]
        if s_ln != expected_start:
            raise ValueError(
                f"{book_id}: zone {name!r} starts at {s_ln}, expected {expected_start}"
            )
        if s_ln > e_ln:
            raise ValueError(f"{book_id}: zone {name!r} has start {s_ln} > end {e_ln}")
        zone_map[name] = (s_ln, e_ln)
        expected_start = e_ln + 1

    if expected_start - 1 != total:
        raise ValueError(
            f"{book_id}: zones end at {expected_start - 1}, expected total_lines={total}"
        )

    sec_by_id: dict[str, dict[str, Any]] = {}
    last_start_by_zone: dict[str, int] = {}
    siblings_by_key: dict[tuple[str, int, str | None], list[tuple[int, int]]] = {}

    for sec in book["sections"]:
        sid = sec["id"]
        if sid in sec_by_id:
            raise ValueError(f"{book_id}: duplicate section id {sid!r}")
        sec_by_id[sid] = sec

        z_name = sec["zone"]
        if z_name not in zone_map:
            raise ValueError(f"{book_id}: section {sid!r} references missing zone {z_name!r}")
        z_start, z_end = zone_map[z_name]
        s_ln, e_ln = sec["start_line"], sec["end_line"]
        if not (z_start <= s_ln <= e_ln <= z_end):
            raise ValueError(
                f"{book_id}: section {sid!r} ({s_ln}..{e_ln}) outside zone {z_name!r} ({z_start}..{z_end})"
            )
        if z_name in last_start_by_zone and s_ln < last_start_by_zone[z_name]:
            raise ValueError(
                f"{book_id}: section {sid!r} start_line {s_ln} out of order in {z_name!r}"
            )
        last_start_by_zone[z_name] = s_ln

        parent_id = sec["parent"]
        if parent_id is not None:
            if parent_id not in sec_by_id:
                raise ValueError(f"{book_id}: section {sid!r} references unknown parent {parent_id!r}")
            parent = sec_by_id[parent_id]
            if parent["zone"] != z_name:
                raise ValueError(f"{book_id}: section {sid!r} parent {parent_id!r} in different zone")
            if parent["level"] >= sec["level"]:
                raise ValueError(f"{book_id}: section {sid!r} level not deeper than parent {parent_id!r}")
            if not (parent["start_line"] <= s_ln <= e_ln <= parent["end_line"]):
                raise ValueError(
                    f"{book_id}: section {sid!r} ({s_ln}..{e_ln}) not enclosed by parent {parent_id!r} "
                    f"({parent['start_line']}..{parent['end_line']})"
                )

        sib_key = (z_name, sec["level"], parent_id)
        sibs = siblings_by_key.setdefault(sib_key, [])
        if sibs and s_ln <= sibs[-1][1]:
            raise ValueError(
                f"{book_id}: overlapping sibling sections at {sib_key}: {sibs[-1]} vs {(s_ln, e_ln)}"
            )
        sibs.append((s_ln, e_ln))


def _parse_work_entry(
    spec: dict[str, Any],
    work_path: pathlib.Path,
) -> dict[str, Any]:
    digest, lines = read_book(work_path)
    parser_name = spec["parser"]
    if parser_name == "archival_document":
        zones, sections = parse_archival_document(lines, spec)
    else:
        parser = PARSERS[parser_name]
        zones, sections = parser(lines)

    book_obj: dict[str, Any] = {
        "book_id": spec["book_id"],
        "filename": spec["filename"],
        "rel_path": spec["rel_path"],
        "collection": spec["collection"],
        "source_tier": spec["source_tier"],
        "archive_sku": spec.get("archive_sku"),
        "archive_url": spec.get("archive_url"),
        "raw_sha256": spec.get("raw_sha256"),
        "title": spec["title"],
        "edition": spec["edition"],
        "sha256": digest,
        "total_lines": len(lines),
        "zones": zones,
        "sections": sections,
    }
    validate_book_structure(book_obj)
    return book_obj


def default_registry_path() -> pathlib.Path:
    return repo_root() / "corpus" / "manifests" / "indexed_works.json"


def build_structure(
    corpus_dir: pathlib.Path,
    registry_path: pathlib.Path | None = None,
    *,
    allow_missing_archival: bool = False,
) -> dict[str, Any]:
    root = repo_root()
    if registry_path is None:
        registry_path = default_registry_path()

    books_data: list[dict[str, Any]] = []
    for spec in BOOK_SPECS:
        book_path = corpus_dir / spec["filename"]
        if not book_path.is_file():
            raise FileNotFoundError(f"Missing corpus file: {book_path}")
        books_data.append(_parse_work_entry(spec, book_path))

    for spec in load_archival_specs(registry_path):
        work_path = root / spec["rel_path"]
        if not work_path.is_file():
            if allow_missing_archival:
                continue
            raise FileNotFoundError(
                f"Missing archival corpus file: {work_path} "
                f"(pass --allow-missing-archival if checking without local gitignored archive texts)"
            )
        books_data.append(_parse_work_entry(spec, work_path))

    return {
        "schema_version": SCHEMA_VERSION,
        "corpus_dir": "corpus/books",
        "books": books_data,
    }


def serialize_structure(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def cmd_write(
    corpus_dir: pathlib.Path,
    output_path: pathlib.Path,
    registry_path: pathlib.Path | None = None,
) -> int:
    data = build_structure(corpus_dir, registry_path=registry_path, allow_missing_archival=False)
    rendered = serialize_structure(data)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")
    for b in data["books"]:
        body_secs = sum(1 for s in b["sections"] if s["zone"] == "body")
        app_secs = sum(1 for s in b["sections"] if s["zone"] == "appendix")
        print(
            f"Indexed {b['book_id']} [{b['collection']}]: {b['total_lines']} lines, "
            f"{len(b['zones'])} zones, {body_secs} body sections"
            + (f", {app_secs} appendix sections" if app_secs else "")
        )
    print(f"Wrote {output_path}")
    return 0


def cmd_check(
    corpus_dir: pathlib.Path,
    output_path: pathlib.Path,
    registry_path: pathlib.Path | None = None,
    *,
    allow_missing_archival: bool = False,
) -> int:
    if not output_path.is_file():
        print(f"ERROR: Missing index file: {output_path}", file=sys.stderr)
        return 1

    try:
        stored_text = output_path.read_text(encoding="utf-8")
        stored = json.loads(stored_text)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: Could not read {output_path}: {exc}", file=sys.stderr)
        return 1

    if stored.get("schema_version") != SCHEMA_VERSION:
        print(
            f"ERROR: {output_path} has schema_version={stored.get('schema_version')}, "
            f"expected {SCHEMA_VERSION}. Run 'python3 scripts/index_corpus.py --write'.",
            file=sys.stderr,
        )
        return 1

    fresh = build_structure(
        corpus_dir,
        registry_path=registry_path,
        allow_missing_archival=allow_missing_archival,
    )
    fresh_text = serialize_structure(fresh)

    # Explicitly check SHA-256 digests first for crisp error reporting
    stored_books = {b.get("book_id"): b for b in stored.get("books", []) if isinstance(b, dict)}
    for fb in fresh["books"]:
        bid = fb["book_id"]
        sb = stored_books.get(bid)
        if sb is None:
            print(f"ERROR: Work {bid!r} missing from {output_path}", file=sys.stderr)
            return 1
        if sb.get("sha256") != fb["sha256"]:
            print(
                f"ERROR: SHA-256 mismatch for {bid}: stored={sb.get('sha256')} fresh={fb['sha256']}",
                file=sys.stderr,
            )
            return 1

    if allow_missing_archival:
        # Validate structural invariants of every stored entry and exact parity for all locally present works
        fresh_by_id = {fb["book_id"]: fb for fb in fresh["books"]}
        for sb in stored.get("books", []):
            validate_book_structure(sb)
            bid = sb["book_id"]
            if bid in fresh_by_id and sb != fresh_by_id[bid]:
                print(
                    f"ERROR: {output_path} entry for {bid!r} is out of date with fresh parse.",
                    file=sys.stderr,
                )
                return 1
        skipped = len(stored.get("books", [])) - len(fresh["books"])
        print(
            f"OK: {output_path} matches fresh parse and SHA-256 digests for {len(fresh['books'])} "
            f"present work(s) ({skipped} missing gitignored archival work(s) schema-verified)."
        )
        return 0

    if stored != fresh or stored_text != fresh_text:
        print(
            f"ERROR: {output_path} is out of date with fresh parse. "
            f"Run 'python3 scripts/index_corpus.py --write' to regenerate.",
            file=sys.stderr,
        )
        return 1

    print(
        f"OK: {output_path} matches fresh parse and SHA-256 digests for all {len(fresh['books'])} works."
    )
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    root = repo_root()
    parser = argparse.ArgumentParser(
        description="Build or verify the deterministic Lonergan corpus structural index."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--write",
        action="store_true",
        help="Parse corpus/books/ and registered archival works, writing corpus/structure.json.",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="Verify corpus/structure.json matches fresh parse and SHA-256s for all indexed works.",
    )
    parser.add_argument(
        "--corpus-dir",
        type=pathlib.Path,
        default=root / "corpus" / "books",
        help="Path to corpus books directory (default: corpus/books).",
    )
    parser.add_argument(
        "--registry",
        type=pathlib.Path,
        default=root / "corpus" / "manifests" / "indexed_works.json",
        help="Path to archival works registry JSON (default: corpus/manifests/indexed_works.json).",
    )
    parser.add_argument(
        "--output",
        type=pathlib.Path,
        default=root / "corpus" / "structure.json",
        help="Path to structure.json (default: corpus/structure.json).",
    )
    parser.add_argument(
        "--allow-missing-archival",
        action="store_true",
        help="In --check mode, allow missing gitignored archival .txt files (still validates stored structure and all present files).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.write:
            return cmd_write(args.corpus_dir, args.output, registry_path=args.registry)
        return cmd_check(
            args.corpus_dir,
            args.output,
            registry_path=args.registry,
            allow_missing_archival=args.allow_missing_archival,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

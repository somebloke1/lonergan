#!/usr/bin/env python3
"""Citation, outline, search, and reference-verification CLI for the Lonergan corpus.

Reads ``corpus/structure.json`` and the unmodified texts in ``corpus/books/``.
Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
from typing import Any

COLON_REF_RE = re.compile(r"^([a-z0-9-]+):L(\d+)(?:-L(\d+))?$")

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


def repo_root() -> pathlib.Path:
    return pathlib.Path(__file__).resolve().parent.parent


def load_structure(structure_path: pathlib.Path) -> dict[str, Any]:
    if not structure_path.is_file():
        raise FileNotFoundError(
            f"Structure index not found at {structure_path}. "
            f"Run 'python3 scripts/index_corpus.py --write' first."
        )
    return json.loads(structure_path.read_text(encoding="utf-8"))


def get_books_map(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {b["book_id"]: b for b in data["books"]}


def resolve_book(books: dict[str, dict[str, Any]], book_id: str) -> dict[str, Any]:
    if book_id in books:
        return books[book_id]
    valid = ", ".join(sorted(books.keys()))
    raise ValueError(f"Unknown book_id {book_id!r}. Valid book IDs: {valid}")


def read_book_lines(corpus_dir: pathlib.Path, book: dict[str, Any]) -> list[str]:
    default_books_dir = (repo_root() / "corpus" / "books").resolve()
    rel_path = book.get("rel_path")
    if rel_path and corpus_dir.resolve() == default_books_dir:
        book_path = repo_root() / rel_path
    else:
        book_path = corpus_dir / book["filename"]
    if not book_path.is_file():
        raise FileNotFoundError(f"Corpus text not found: {book_path}")
    return book_path.read_text(encoding="utf-8").splitlines()


def zone_for_line(book: dict[str, Any], line_no: int) -> str:
    for z in book["zones"]:
        if z["start_line"] <= line_no <= z["end_line"]:
            return z["name"]
    raise ValueError(
        f"Line {line_no} is out of range for {book['book_id']} (1..{book['total_lines']})"
    )


def zones_for_span(book: dict[str, Any], start_line: int, end_line: int) -> list[str]:
    touched: list[str] = []
    for z in book["zones"]:
        if z["end_line"] >= start_line and z["start_line"] <= end_line:
            touched.append(z["name"])
    return touched


def section_chain_for_line(
    book: dict[str, Any], line_no: int, zone_name: str | None = None
) -> list[dict[str, Any]]:
    if zone_name is None:
        zone_name = zone_for_line(book, line_no)
    matches = [
        sec
        for sec in book["sections"]
        if sec["zone"] == zone_name and sec["start_line"] <= line_no <= sec["end_line"]
    ]
    matches.sort(key=lambda s: (s["level"], s["start_line"]))
    return matches


def format_breadcrumb(chain: list[dict[str, Any]]) -> str:
    if not chain:
        return "(unsectioned)"
    return " > ".join(sec["title"] for sec in chain)


def validate_span(
    book: dict[str, Any], start_line: int, end_line: int | None
) -> tuple[int, int]:
    end = start_line if end_line is None else end_line
    total = book["total_lines"]
    if start_line < 1 or end < 1 or start_line > total or end > total:
        raise ValueError(
            f"Line span L{start_line}-L{end} is out of range for "
            f"{book['book_id']} (valid: 1..{total})"
        )
    if end < start_line:
        raise ValueError(
            f"Invalid line span L{start_line}-L{end}: end_line ({end}) < start_line ({start_line})"
        )
    return start_line, end


def parse_ref_args(
    ref_or_book: str, start_line: int | None, end_line: int | None
) -> tuple[str, int, int | None]:
    if ":" in ref_or_book:
        if start_line is not None or end_line is not None:
            raise ValueError(
                f"Do not pass positional line numbers alongside colon reference {ref_or_book!r}."
            )
        m = COLON_REF_RE.match(ref_or_book)
        if not m:
            raise ValueError(
                f"Invalid reference syntax {ref_or_book!r}; expected '<book_id>:L<start>' or '<book_id>:L<start>-L<end>'."
            )
        book_id = m.group(1)
        parsed_start = int(m.group(2))
        parsed_end = int(m.group(3)) if m.group(3) is not None else None
        return book_id, parsed_start, parsed_end

    if start_line is None:
        raise ValueError(
            "Missing start_line (pass '<book_id> <start> [end]' or '<book_id>:L<start>[-L<end>]')."
        )
    return ref_or_book, start_line, end_line


def describe_span(
    book: dict[str, Any], start_line: int, end_line: int
) -> tuple[list[str], str]:
    touched = zones_for_span(book, start_line, end_line)
    start_zone = touched[0]
    end_zone = touched[-1]
    start_bc = format_breadcrumb(section_chain_for_line(book, start_line, start_zone))
    end_bc = format_breadcrumb(section_chain_for_line(book, end_line, end_zone))
    if start_bc == end_bc:
        breadcrumb = start_bc
    else:
        breadcrumb = f"{start_bc} .. {end_bc}"
    return touched, breadcrumb


def citation_header(
    book_id: str,
    zones: list[str],
    breadcrumb: str,
    start_line: int,
    end_line: int,
) -> str:
    zone_label = " -> ".join(zones)
    return f"{book_id} | {zone_label} | {breadcrumb} | L{start_line}-L{end_line}"


def make_snippet(
    line: str, match_start: int, match_end: int, max_width: int = 240
) -> str:
    if len(line) <= max_width:
        return line
    pad = max(40, (max_width - (match_end - match_start)) // 2)
    win_start = max(0, match_start - pad)
    win_end = min(len(line), match_end + pad)
    if win_end - win_start < max_width:
        deficit = max_width - (win_end - win_start)
        if win_start == 0:
            win_end = min(len(line), win_end + deficit)
        elif win_end == len(line):
            win_start = max(0, win_start - deficit)

    if win_start > 0:
        space_pos = line.find(" ", win_start, match_start)
        if space_pos != -1 and space_pos < match_start:
            win_start = space_pos + 1
    if win_end < len(line):
        space_pos = line.rfind(" ", match_end, win_end)
        if space_pos != -1 and space_pos > match_end:
            win_end = space_pos

    prefix = "..." if win_start > 0 else ""
    suffix = "..." if win_end < len(line) else ""
    return f"{prefix}{line[win_start:win_end]}{suffix}"


def trim_context_line(line: str, max_width: int = 240) -> str:
    if len(line) <= max_width:
        return line
    cut = line.rfind(" ", 0, max_width)
    if cut < max_width // 2:
        cut = max_width
    return line[:cut] + "..."


def cmd_outline(args: argparse.Namespace, data: dict[str, Any]) -> int:
    books = get_books_map(data)
    book = resolve_book(books, args.book_id)

    sections = book["sections"]
    if args.zone:
        if args.zone not in VALID_ZONES:
            raise ValueError(
                f"Unknown zone {args.zone!r}. Valid zones: {', '.join(VALID_ZONES)}"
            )
        sections = [s for s in sections if s["zone"] == args.zone]
    if args.max_level is not None:
        sections = [s for s in sections if s["level"] <= args.max_level]

    if args.json:
        out = {
            "book_id": book["book_id"],
            "title": book["title"],
            "edition": book["edition"],
            "collection": book.get("collection", "books"),
            "source_tier": book.get("source_tier"),
            "archive_sku": book.get("archive_sku"),
            "archive_url": book.get("archive_url"),
            "total_lines": book["total_lines"],
            "zones": book["zones"],
            "sections": sections,
        }
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    print(f"{book['book_id']} | {book['title']}")
    print(f"Edition: {book['edition']}")
    if book.get("collection"):
        print(f"Collection: {book['collection']}")
    if book.get("archive_sku"):
        print(f"Archive SKU: {book['archive_sku']}")
    if book.get("archive_url"):
        print(f"Archive URL: {book['archive_url']}")
    print(f"Lines: {book['total_lines']} | SHA-256: {book['sha256']}")
    print()
    print("Zones:")
    for z in book["zones"]:
        span_len = z["end_line"] - z["start_line"] + 1
        print(
            f"  {z['name']:<16} L{z['start_line']}-L{z['end_line']} ({span_len} lines)"
        )

    zone_order: list[str] = []
    for s in sections:
        if s["zone"] not in zone_order:
            zone_order.append(s["zone"])

    for z_name in zone_order:
        print()
        print(f"Sections ({z_name}):")
        for s in sections:
            if s["zone"] != z_name:
                continue
            indent = "  " * s["level"]
            print(f"{indent}{s['title']} [L{s['start_line']}-L{s['end_line']}]")

    return 0


def cmd_search(
    args: argparse.Namespace, data: dict[str, Any], corpus_dir: pathlib.Path
) -> int:
    if args.context < 0:
        raise ValueError("--context must be >= 0")
    if args.limit < 0:
        raise ValueError("--limit must be >= 0")

    books_map = get_books_map(data)
    if args.book:
        target_ids: list[str] = []
        for entry in args.book:
            for item in entry.split(","):
                item = item.strip()
                if item:
                    resolve_book(books_map, item)
                    if item not in target_ids:
                        target_ids.append(item)
        target_books = [books_map[bid] for bid in target_ids]
    else:
        target_books = list(data["books"])

    if args.collection:
        allowed_collections: set[str] = set()
        for entry in args.collection:
            for item in entry.split(","):
                col = item.strip()
                if not col:
                    continue
                if col not in VALID_COLLECTIONS:
                    raise ValueError(
                        f"Unknown collection {col!r}. Valid collections: {', '.join(VALID_COLLECTIONS)}"
                    )
                allowed_collections.add(col)
        target_books = [
            b for b in target_books if b.get("collection", "books") in allowed_collections
        ]

    raw_zones = [z.strip() for z in args.zones.split(",") if z.strip()]
    if not raw_zones:
        raise ValueError("--zones cannot be empty")
    if raw_zones == ["all"]:
        allowed_zones = set(VALID_ZONES)
    else:
        for z in raw_zones:
            if z not in VALID_ZONES:
                raise ValueError(
                    f"Unknown zone {z!r}. Valid zones: {', '.join(VALID_ZONES)}, all"
                )
        allowed_zones = set(raw_zones)

    flags = 0 if args.case_sensitive else re.IGNORECASE
    pattern_text = args.query if args.regex else re.escape(args.query)
    try:
        pattern = re.compile(pattern_text, flags)
    except re.error as exc:
        raise ValueError(f"Invalid regex {args.query!r}: {exc}") from exc

    total_matches = 0
    results: list[dict[str, Any]] = []
    limit = args.limit

    for book in target_books:
        active_zones = [z for z in book["zones"] if z["name"] in allowed_zones]
        if not active_zones:
            continue
        lines = read_book_lines(corpus_dir, book)
        total_lines = len(lines)
        for z in active_zones:
            z_name = z["name"]
            for ln in range(z["start_line"], z["end_line"] + 1):
                line = lines[ln - 1]
                m = pattern.search(line)
                if not m:
                    continue
                total_matches += 1
                if limit != 0 and len(results) >= limit:
                    continue
                chain = section_chain_for_line(book, ln, z_name)
                breadcrumb = format_breadcrumb(chain)
                snippet = (
                    line
                    if args.full_lines
                    else make_snippet(line, m.start(), m.end())
                )
                ctx_lines: list[dict[str, Any]] = []
                if args.context > 0:
                    c_start = max(1, ln - args.context)
                    c_end = min(total_lines, ln + args.context)
                    for cln in range(c_start, c_end + 1):
                        raw_c = lines[cln - 1]
                        if cln == ln:
                            disp = snippet
                        elif args.full_lines:
                            disp = raw_c
                        else:
                            disp = trim_context_line(raw_c)
                        ctx_lines.append(
                            {
                                "line": cln,
                                "is_match": cln == ln,
                                "text": disp,
                            }
                        )
                results.append(
                    {
                        "book_id": book["book_id"],
                        "zone": z_name,
                        "section": breadcrumb,
                        "line": ln,
                        "snippet": snippet,
                        "context": ctx_lines,
                    }
                )

    if args.json:
        print(
            json.dumps(
                {
                    "query": args.query,
                    "zones": sorted(allowed_zones),
                    "total_matches": total_matches,
                    "shown": len(results),
                    "matches": results,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    if not results:
        print("No matches found.")
        return 0

    for item in results:
        print(
            f"{item['book_id']} | {item['zone']} | {item['section']} | L{item['line']}"
        )
        if args.context > 0:
            for cl in item["context"]:
                marker = ">" if cl["is_match"] else " "
                print(f"  {marker} {cl['line']:5d} | {cl['text']}")
        else:
            print(f"  {item['snippet']}")

    if total_matches > len(results):
        print(
            f"\nShowing {len(results)} of {total_matches} matches (use --limit 0 for all)."
        )
    else:
        noun = "match" if total_matches == 1 else "matches"
        print(f"\nFound {total_matches} {noun}.")
    return 0


def cmd_show(
    args: argparse.Namespace, data: dict[str, Any], corpus_dir: pathlib.Path
) -> int:
    book_id, raw_start, raw_end = parse_ref_args(
        args.book_id, args.start_line, args.end_line
    )
    books = get_books_map(data)
    book = resolve_book(books, book_id)
    start_ln, end_ln = validate_span(book, raw_start, raw_end)
    zones, breadcrumb = describe_span(book, start_ln, end_ln)
    lines = read_book_lines(corpus_dir, book)

    print(citation_header(book["book_id"], zones, breadcrumb, start_ln, end_ln))
    print("-" * 72)
    for ln in range(start_ln, end_ln + 1):
        if args.no_line_numbers:
            print(lines[ln - 1])
        else:
            print(f"{ln:5d} | {lines[ln - 1]}")
    return 0


def cmd_verify_ref(args: argparse.Namespace, data: dict[str, Any]) -> int:
    book_id, raw_start, raw_end = parse_ref_args(
        args.book_id, args.start_line, args.end_line
    )
    books = get_books_map(data)
    book = resolve_book(books, book_id)
    start_ln, end_ln = validate_span(book, raw_start, raw_end)
    zones, breadcrumb = describe_span(book, start_ln, end_ln)

    if args.body_only and zones != ["body"]:
        msg = (
            f"ERROR: Reference {book['book_id']} L{start_ln}-L{end_ln} overlaps "
            f"non-body zone(s): {', '.join(zones)}"
        )
        if args.json:
            print(
                json.dumps(
                    {
                        "valid": False,
                        "book_id": book["book_id"],
                        "start_line": start_ln,
                        "end_line": end_ln,
                        "zones": zones,
                        "section": breadcrumb,
                        "error": msg,
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
        else:
            print(msg, file=sys.stderr)
        return 1

    if args.json:
        print(
            json.dumps(
                {
                    "valid": True,
                    "book_id": book["book_id"],
                    "start_line": start_ln,
                    "end_line": end_ln,
                    "zones": zones,
                    "section": breadcrumb,
                    "citation": citation_header(
                        book["book_id"], zones, breadcrumb, start_ln, end_ln
                    ),
                },
                indent=2,
                ensure_ascii=False,
            )
        )
    else:
        print(
            f"OK: {citation_header(book['book_id'], zones, breadcrumb, start_ln, end_ln)}"
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    root = repo_root()
    parser = argparse.ArgumentParser(
        description="Structural outline, search, passage display, and citation verification for the Lonergan corpus."
    )
    parser.add_argument(
        "--structure",
        type=pathlib.Path,
        default=root / "corpus" / "structure.json",
        help="Path to corpus/structure.json.",
    )
    parser.add_argument(
        "--corpus-dir",
        type=pathlib.Path,
        default=root / "corpus" / "books",
        help="Path to corpus/books/.",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    p_outline = sub.add_parser(
        "outline", help="List zones and body/appendix outline for a book."
    )
    p_outline.add_argument("book_id", help="Book identifier (e.g., cwl-03-insight).")
    p_outline.add_argument(
        "--zone",
        help="Restrict listed sections to a single zone (e.g., body or appendix).",
    )
    p_outline.add_argument(
        "--max-level",
        type=int,
        default=None,
        help="Maximum heading depth to display (1=top-level, 2=chapters/sections, etc.).",
    )
    p_outline.add_argument(
        "--json", action="store_true", help="Output outline as JSON."
    )

    p_search = sub.add_parser(
        "search", help="Search corpus text with zone filtering and section breadcrumbs."
    )
    p_search.add_argument("query", help="Search string or regular expression.")
    p_search.add_argument(
        "--book",
        action="append",
        help="Limit search to one or more work/book IDs (repeatable or comma-separated).",
    )
    p_search.add_argument(
        "--collection",
        action="append",
        help="Limit search to one or more collections: books, essays, lectures, notes (repeatable or comma-separated).",
    )
    p_search.add_argument(
        "--zones",
        default="body,appendix",
        help="Comma-separated zones to search, or 'all' (default: body,appendix).",
    )
    p_search.add_argument(
        "--regex", action="store_true", help="Interpret query as a Python regex."
    )
    p_search.add_argument(
        "--case-sensitive",
        action="store_true",
        help="Perform case-sensitive matching (default: case-insensitive).",
    )
    p_search.add_argument(
        "--context",
        type=int,
        default=0,
        help="Number of lines of context before and after each match (default: 0).",
    )
    p_search.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Maximum number of matches to display; 0 for unlimited (default: 50).",
    )
    p_search.add_argument(
        "--full-lines",
        action="store_true",
        help="Do not truncate long lines in snippets.",
    )
    p_search.add_argument(
        "--json", action="store_true", help="Output search results as JSON."
    )

    p_show = sub.add_parser(
        "show", help="Display an exact line or line range with canonical citation header."
    )
    p_show.add_argument(
        "book_id",
        help="Book identifier or canonical reference (<book_id>:L<start>[-L<end>]).",
    )
    p_show.add_argument(
        "start_line",
        type=int,
        nargs="?",
        default=None,
        help="1-based starting line number (omit when using <book_id>:L<start>[-L<end>]).",
    )
    p_show.add_argument(
        "end_line",
        type=int,
        nargs="?",
        default=None,
        help="Optional 1-based ending line number (defaults to start_line).",
    )
    p_show.add_argument(
        "--no-line-numbers",
        action="store_true",
        help="Omit line numbers when printing passage text.",
    )

    p_verify = sub.add_parser(
        "verify-ref",
        help="Verify that a book line reference is valid and resolve its zone and section.",
    )
    p_verify.add_argument(
        "book_id",
        help="Book identifier or canonical reference (<book_id>:L<start>[-L<end>]).",
    )
    p_verify.add_argument(
        "start_line",
        type=int,
        nargs="?",
        default=None,
        help="1-based starting line number (omit when using <book_id>:L<start>[-L<end>]).",
    )
    p_verify.add_argument(
        "end_line",
        type=int,
        nargs="?",
        default=None,
        help="Optional 1-based ending line number (defaults to start_line).",
    )
    p_verify.add_argument(
        "--body-only",
        action="store_true",
        help="Fail if any part of the line span falls outside the 'body' zone.",
    )
    p_verify.add_argument(
        "--json", action="store_true", help="Output verification result as JSON."
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        data = load_structure(args.structure)
        if args.command == "outline":
            return cmd_outline(args, data)
        if args.command == "search":
            return cmd_search(args, data, args.corpus_dir)
        if args.command == "show":
            return cmd_show(args, data, args.corpus_dir)
        if args.command == "verify-ref":
            return cmd_verify_ref(args, data)
        raise ValueError(f"Unsupported command: {args.command}")
    except BrokenPipeError:
        try:
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, sys.stdout.fileno())
            os.close(devnull)
        except OSError:
            pass
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Unit tests for the Lonergan corpus structural indexer and citation CLI."""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
CORPUS_DIR = REPO_ROOT / "corpus" / "books"
STRUCTURE_PATH = REPO_ROOT / "corpus" / "structure.json"
CATALOG_PATH = REPO_ROOT / "corpus" / "CATALOG.md"
INDEX_SCRIPT = SCRIPTS_DIR / "index_corpus.py"
CITE_SCRIPT = SCRIPTS_DIR / "cite.py"

sys.path.insert(0, str(SCRIPTS_DIR))
import index_corpus  # noqa: E402


def run_cli(script: pathlib.Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


class CorpusStructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.structure = json.loads(STRUCTURE_PATH.read_text(encoding="utf-8"))
        cls.books_by_id = {b["book_id"]: b for b in cls.structure["books"]}

    def test_all_four_books_present_and_catalog_sha256_match(self) -> None:
        expected_ids = {
            "cwl-02-verbum",
            "cwl-03-insight",
            "cwl-15-macroeconomic-dynamics",
            "method-in-theology-1973",
        }
        self.assertEqual(set(self.books_by_id.keys()), expected_ids)

        catalog_text = CATALOG_PATH.read_text(encoding="utf-8")
        catalog_hashes = dict(
            re.findall(
                r"\|\s*\[`([^`]+)`\]\([^)]+\)\s*\|[^|]+\|[^|]+\|[^|]+\|[^|]+\|[^|]+\|\s*`([0-9a-f]{64})`\s*\|",
                catalog_text,
            )
        )
        self.assertEqual(len(catalog_hashes), 4)

        for book in self.structure["books"]:
            book_path = CORPUS_DIR / book["filename"]
            self.assertTrue(book_path.is_file(), f"Missing {book_path}")
            actual_sha = hashlib.sha256(book_path.read_bytes()).hexdigest()
            self.assertEqual(book["sha256"], actual_sha)
            self.assertEqual(catalog_hashes[book["filename"]], actual_sha)

    def test_zones_partition_every_book_without_gaps_or_overlaps(self) -> None:
        for book in self.structure["books"]:
            index_corpus.validate_book_structure(book)
            zones = book["zones"]
            self.assertGreater(len(zones), 0)
            self.assertEqual(zones[0]["start_line"], 1)
            self.assertEqual(zones[-1]["end_line"], book["total_lines"])
            for prev_z, next_z in zip(zones, zones[1:]):
                self.assertEqual(
                    prev_z["end_line"] + 1,
                    next_z["start_line"],
                    f"{book['book_id']}: gap/overlap between {prev_z['name']} and {next_z['name']}",
                )
            # Verify actual file line count matches total_lines
            actual_lines = len(
                (CORPUS_DIR / book["filename"]).read_text(encoding="utf-8").splitlines()
            )
            self.assertEqual(book["total_lines"], actual_lines)

    def test_verbum_body_counts_and_zones(self) -> None:
        book = self.books_by_id["cwl-02-verbum"]
        zone_names = [z["name"] for z in book["zones"]]
        self.assertEqual(
            zone_names,
            [
                "frontmatter",
                "editors_preface",
                "body",
                "appendix",
                "editorial_notes",
                "index",
                "lexicon",
                "endnotes",
            ],
        )
        body_secs = [s for s in book["sections"] if s["zone"] == "body"]
        chapters = [s for s in body_secs if s["kind"] == "chapter"]
        intros = [s for s in body_secs if s["kind"] == "introduction"]
        epilogues = [s for s in body_secs if s["kind"] == "epilogue"]
        self.assertEqual(len(chapters), 5)
        self.assertEqual(len(intros), 1)
        self.assertEqual(len(epilogues), 1)
        self.assertEqual(intros[0]["title"], "Introduction: Subject and Soul")
        self.assertEqual(epilogues[0]["title"], "6. Epilogue")
        # Ensure glued footnote letters & OCR typo were cleaned
        self.assertEqual(
            chapters[0]["title"], "Chapter 1: Verbum: Definition and Understanding"
        )
        ch5_s4 = next(s for s in body_secs if s["id"] == "ch-05-s-4")
        self.assertEqual(ch5_s4["title"], "4. Amor Procedens")

    def test_insight_body_counts_and_parts(self) -> None:
        book = self.books_by_id["cwl-03-insight"]
        zone_names = [z["name"] for z in book["zones"]]
        self.assertEqual(
            zone_names,
            [
                "frontmatter",
                "editors_preface",
                "body",
                "lexicon",
                "editorial_notes",
                "index",
                "endnotes",
            ],
        )
        body_secs = [s for s in book["sections"] if s["zone"] == "body"]
        parts = [s for s in body_secs if s["kind"] == "part"]
        chapters = [s for s in body_secs if s["kind"] == "chapter"]
        prefaces = [s for s in body_secs if s["kind"] == "preface"]
        intros = [s for s in body_secs if s["kind"] == "introduction"]
        epilogues = [s for s in body_secs if s["kind"] == "epilogue"]
        self.assertEqual(len(parts), 2)
        self.assertEqual(len(chapters), 20)
        self.assertEqual(len(prefaces), 1)
        self.assertEqual(len(intros), 1)
        self.assertEqual(len(epilogues), 1)
        part1_chs = [c for c in chapters if c["parent"] == "part-1"]
        part2_chs = [c for c in chapters if c["parent"] == "part-2"]
        self.assertEqual(len(part1_chs), 10)
        self.assertEqual(len(part2_chs), 10)
        # Verify tricky glued footnote letter 's' on 'Evidence' was stripped via TOC
        sec_276 = next(s for s in body_secs if s["id"] == "ch-06-s-2-7-6")
        self.assertEqual(sec_276["title"], "2.7.6. A Piece of Evidence")

    def test_macroeconomic_dynamics_body_counts_and_parts(self) -> None:
        book = self.books_by_id["cwl-15-macroeconomic-dynamics"]
        zone_names = [z["name"] for z in book["zones"]]
        self.assertEqual(
            zone_names,
            [
                "frontmatter",
                "editors_preface",
                "body",
                "appendix",
                "lexicon",
                "index",
                "endnotes",
            ],
        )
        body_secs = [s for s in book["sections"] if s["zone"] == "body"]
        parts = [s for s in body_secs if s["kind"] == "part"]
        numbered_secs = [s for s in body_secs if s["kind"] == "section"]
        subsections = [s for s in body_secs if s["kind"] == "subsection"]
        self.assertEqual(len(parts), 3)
        self.assertEqual(len(numbered_secs), 31)
        self.assertEqual(len(subsections), 5)
        self.assertEqual(parts[2]["title"], "Part Three")
        app_15 = next(s for s in subsections if s["id"] == "sec-15-appendix")
        self.assertEqual(app_15["title"], "Appendix to Section 15")
        app_secs = [s for s in book["sections"] if s["zone"] == "appendix"]
        self.assertEqual(len(app_secs), 9)  # Top appendix + A..H

    def test_method_body_counts_and_parts(self) -> None:
        book = self.books_by_id["method-in-theology-1973"]
        zone_names = [z["name"] for z in book["zones"]]
        self.assertEqual(zone_names, ["frontmatter", "body", "index", "endnotes"])
        body_secs = [s for s in book["sections"] if s["zone"] == "body"]
        parts = [s for s in body_secs if s["kind"] == "part"]
        chapters = [s for s in body_secs if s["kind"] == "chapter"]
        prefaces = [s for s in body_secs if s["kind"] == "preface"]
        intros = [s for s in body_secs if s["kind"] == "introduction"]
        subsections = [s for s in body_secs if s["kind"] == "subsection"]
        self.assertEqual(len(parts), 2)
        self.assertEqual(len(chapters), 14)
        self.assertEqual(len(prefaces), 1)
        self.assertEqual(len(intros), 1)
        self.assertEqual(len(subsections), 4)  # 10.1 .. 10.4 in Ch. 3
        part1_chs = [c for c in chapters if c["parent"] == "part-1"]
        part2_chs = [c for c in chapters if c["parent"] == "part-2"]
        self.assertEqual(len(part1_chs), 5)
        self.assertEqual(len(part2_chs), 9)

    def test_index_corpus_check_passes_and_detects_drift(self) -> None:
        res = run_cli(INDEX_SCRIPT, "--check")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("OK:", res.stdout)

        with tempfile.TemporaryDirectory() as tmpdir:
            drifted = pathlib.Path(tmpdir) / "structure.json"
            corrupted = json.loads(STRUCTURE_PATH.read_text(encoding="utf-8"))
            corrupted["books"][0]["sha256"] = "0" * 64
            drifted.write_text(json.dumps(corrupted, indent=2), encoding="utf-8")
            bad = run_cli(INDEX_SCRIPT, "--check", "--output", str(drifted))
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("SHA-256 mismatch", bad.stderr)


class CiteCliTests(unittest.TestCase):
    def _search_json(self, *args: str) -> dict:
        res = run_cli(CITE_SCRIPT, "search", *args, "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout)

    def test_search_pure_conjugates_in_insight_body_only(self) -> None:
        payload = self._search_json("pure conjugates", "--book", "cwl-03-insight")
        self.assertGreater(payload["total_matches"], 0)
        self.assertTrue(all(m["zone"] == "body" for m in payload["matches"]))
        self.assertTrue(
            all(m["book_id"] == "cwl-03-insight" for m in payload["matches"])
        )
        self.assertIn("Chapter 3", payload["matches"][0]["section"])

    def test_search_basic_stage_in_macroeconomic_dynamics(self) -> None:
        payload = self._search_json(
            "basic stage", "--book", "cwl-15-macroeconomic-dynamics"
        )
        self.assertGreater(payload["total_matches"], 0)
        self.assertTrue(
            all(m["zone"] in ("body", "appendix") for m in payload["matches"])
        )
        body_hits = [m for m in payload["matches"] if m["zone"] == "body"]
        self.assertGreater(len(body_hits), 0)
        self.assertIn("§8.", body_hits[0]["section"])
        # Restricting to --zones body excludes appendix hits
        body_only = self._search_json(
            "basic stage",
            "--book",
            "cwl-15-macroeconomic-dynamics",
            "--zones",
            "body",
        )
        self.assertGreater(body_only["total_matches"], 0)
        self.assertTrue(all(m["zone"] == "body" for m in body_only["matches"]))

    def test_search_functional_specialties_in_method(self) -> None:
        payload = self._search_json(
            "functional specialties", "--book", "method-in-theology-1973"
        )
        self.assertGreater(payload["total_matches"], 0)
        self.assertTrue(all(m["zone"] == "body" for m in payload["matches"]))
        sections = [m["section"] for m in payload["matches"]]
        self.assertTrue(any("Chapter 5: Functional Specialties" in s for s in sections))

    def test_search_inner_word_in_verbum(self) -> None:
        payload = self._search_json("inner word", "--book", "cwl-02-verbum")
        self.assertGreater(payload["total_matches"], 0)
        self.assertTrue(all(m["zone"] == "body" for m in payload["matches"]))
        self.assertIn("Chapter 1", payload["matches"][0]["section"])

    def test_search_flags_regex_case_context_limit_zones(self) -> None:
        # Regex + limit + context
        payload = self._search_json(
            r"pure\s+conjugates",
            "--book",
            "cwl-03-insight",
            "--regex",
            "--context",
            "2",
            "--limit",
            "2",
        )
        self.assertEqual(payload["shown"], 2)
        self.assertGreater(payload["total_matches"], 2)
        self.assertEqual(len(payload["matches"][0]["context"]), 5)

        # Case-sensitive vs case-insensitive
        cs_miss = self._search_json(
            "PURE CONJUGATES", "--book", "cwl-03-insight", "--case-sensitive"
        )
        self.assertEqual(cs_miss["total_matches"], 0)

        # Explicit index zone override finds index hit
        idx_hits = self._search_json(
            "pure conjugates", "--book", "cwl-03-insight", "--zones", "index"
        )
        self.assertGreater(idx_hits["total_matches"], 0)
        self.assertTrue(all(m["zone"] == "index" for m in idx_hits["matches"]))

    def test_outline_subcommand(self) -> None:
        res = run_cli(CITE_SCRIPT, "outline", "cwl-03-insight", "--max-level", "2")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("Part One: Insight as Activity", res.stdout)
        self.assertIn("Chapter 20: Special Transcendent Knowledge", res.stdout)
        self.assertIn("Zones:", res.stdout)

    def test_show_subcommand_and_errors(self) -> None:
        res = run_cli(CITE_SCRIPT, "show", "cwl-03-insight", "1629", "1631")
        self.assertEqual(res.returncode, 0, res.stderr)
        header = res.stdout.splitlines()[0]
        self.assertIn("cwl-03-insight | body |", header)
        self.assertIn("4.1. Classical Laws", header)
        self.assertIn("| L1629-L1631", header)
        self.assertIn("pure conjugates", res.stdout)

        # Single-line show
        single = run_cli(CITE_SCRIPT, "show", "cwl-02-verbum", "408")
        self.assertEqual(single.returncode, 0, single.stderr)
        self.assertIn("Introduction: Subject and Soul", single.stdout)

        # Invalid range fails
        bad = run_cli(CITE_SCRIPT, "show", "cwl-02-verbum", "999999")
        self.assertNotEqual(bad.returncode, 0)

    def test_verify_ref_valid_invalid_and_body_only(self) -> None:
        # Valid body span
        ok = run_cli(
            CITE_SCRIPT, "verify-ref", "cwl-03-insight", "1629", "1631", "--body-only"
        )
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn("OK: cwl-03-insight | body |", ok.stdout)
        self.assertIn("4.1. Classical Laws", ok.stdout)

        # Valid index span without --body-only
        idx_ok = run_cli(CITE_SCRIPT, "verify-ref", "cwl-03-insight", "7000", "7005")
        self.assertEqual(idx_ok.returncode, 0, idx_ok.stderr)
        self.assertIn("OK: cwl-03-insight | index |", idx_ok.stdout)

        # Index span rejected with --body-only
        idx_rej = run_cli(
            CITE_SCRIPT, "verify-ref", "cwl-03-insight", "7000", "7005", "--body-only"
        )
        self.assertNotEqual(idx_rej.returncode, 0)
        self.assertIn("non-body zone", idx_rej.stderr)

        # Span straddling body -> appendix rejected with --body-only
        straddle = run_cli(
            CITE_SCRIPT, "verify-ref", "cwl-02-verbum", "1470", "1475", "--body-only"
        )
        self.assertNotEqual(straddle.returncode, 0)
        self.assertIn("body, appendix", straddle.stderr)

        # Out-of-range and inverted spans rejected
        oor = run_cli(CITE_SCRIPT, "verify-ref", "cwl-02-verbum", "0")
        self.assertNotEqual(oor.returncode, 0)
        inv = run_cli(CITE_SCRIPT, "verify-ref", "cwl-02-verbum", "500", "490")
        self.assertNotEqual(inv.returncode, 0)
        unk = run_cli(CITE_SCRIPT, "verify-ref", "nonexistent-book", "10")
        self.assertNotEqual(unk.returncode, 0)

        # Canonical colon ref form (<book-id>:L<start>[-L<end>]) for verify-ref and show
        colon_ok = run_cli(
            CITE_SCRIPT, "verify-ref", "cwl-03-insight:L1021-L1030", "--body-only"
        )
        self.assertEqual(colon_ok.returncode, 0, colon_ok.stderr)
        self.assertIn("2.8. Implicit Definition", colon_ok.stdout)

        colon_single = run_cli(
            CITE_SCRIPT, "verify-ref", "cwl-02-verbum:L408", "--body-only"
        )
        self.assertEqual(colon_single.returncode, 0, colon_single.stderr)

        colon_show = run_cli(CITE_SCRIPT, "show", "cwl-03-insight:L1021-L1023")
        self.assertEqual(colon_show.returncode, 0, colon_show.stderr)
        self.assertIn("Implicit Definition", colon_show.stdout)

        # Malformed or ambiguous colon forms rejected
        for bad_args in (
            ("verify-ref", "cwl-03-insight:1021-1030"),
            ("verify-ref", "cwl-03-insight:L1021-L1030", "10"),
            ("verify-ref", "cwl-03-insight"),
        ):
            bad_res = run_cli(CITE_SCRIPT, *bad_args)
            self.assertNotEqual(bad_res.returncode, 0)


class WorkspaceIntegrityTests(unittest.TestCase):
    CANONICAL_REF_RE = re.compile(
        r"\b(cwl-\d{2}-[a-z0-9-]+|method-in-theology-\d{4}):L(\d+)(?:-L(\d+))?\b"
    )
    MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
    SKIP_LINK_PREFIXES = ("http://", "https://", "mailto:", "#", "t3-thread://")

    @classmethod
    def setUpClass(cls) -> None:
        cls.structure = json.loads(STRUCTURE_PATH.read_text(encoding="utf-8"))
        cls.books_by_id = {b["book_id"]: b for b in cls.structure["books"]}
        cls.ingested_book_ids = set(cls.books_by_id.keys())

    @staticmethod
    def _strip_fenced_code_blocks(text: str) -> str:
        out_lines: list[str] = []
        in_fence = False
        for line in text.splitlines():
            if re.match(r"^\s*```", line):
                in_fence = not in_fence
                continue
            if not in_fence:
                out_lines.append(line)
        return "\n".join(out_lines)

    @staticmethod
    def _parse_frontmatter_list(text: str, key: str) -> list[str] | None:
        if not text.startswith("---\n"):
            return None
        end_idx = text.find("\n---", 4)
        if end_idx == -1:
            return None
        fm_lines = text[4:end_idx].splitlines()
        for i, line in enumerate(fm_lines):
            m = re.match(rf"^{re.escape(key)}:\s*(.*)$", line)
            if not m:
                continue
            rest = m.group(1).strip()
            if rest == "[]":
                return []
            if rest.startswith("[") and rest.endswith("]"):
                inner = rest[1:-1].strip()
                if not inner:
                    return []
                return [item.strip().strip("'\"") for item in inner.split(",")]
            items: list[str] = []
            for sub in fm_lines[i + 1 :]:
                item_m = re.match(r"^\s+-\s+(.+?)\s*$", sub)
                if item_m:
                    items.append(item_m.group(1).strip().strip("'\""))
                elif sub.strip() == "":
                    continue
                else:
                    break
            return items
        return None

    @staticmethod
    def _tracked_markdown_files() -> list[pathlib.Path]:
        files: list[pathlib.Path] = [
            REPO_ROOT / "README.md",
            REPO_ROOT / "AGENTS.md",
            REPO_ROOT / "scripts" / "README.md",
            REPO_ROOT / "corpus" / "CATALOG.md",
        ]
        for folder in ("docs", "interpretations", "phenomena", "correlations"):
            folder_path = REPO_ROOT / folder
            if folder_path.is_dir():
                files.extend(sorted(folder_path.glob("*.md")))
        return [p for p in files if p.is_file()]

    def test_markdown_relative_links_resolve(self) -> None:
        md_files = self._tracked_markdown_files()
        self.assertGreater(len(md_files), 0)
        broken: list[str] = []
        checked_links = 0

        for md_path in md_files:
            cleaned = self._strip_fenced_code_blocks(
                md_path.read_text(encoding="utf-8")
            )
            for match in self.MD_LINK_RE.finditer(cleaned):
                raw_target = match.group(1).strip()
                if not raw_target or raw_target.startswith(self.SKIP_LINK_PREFIXES):
                    continue
                target_no_frag = raw_target.split("#", 1)[0]
                if not target_no_frag:
                    continue
                resolved = (md_path.parent / target_no_frag).resolve()
                try:
                    rel_to_repo = resolved.relative_to(REPO_ROOT.resolve())
                except ValueError:
                    broken.append(
                        f"{md_path.relative_to(REPO_ROOT)} -> {raw_target} (escapes repo)"
                    )
                    continue
                if rel_to_repo.parts[:2] == ("corpus", "books") and not CORPUS_DIR.exists():
                    continue
                checked_links += 1
                if not resolved.exists():
                    broken.append(
                        f"{md_path.relative_to(REPO_ROOT)} -> {raw_target} (missing {rel_to_repo})"
                    )

        self.assertGreater(checked_links, 0)
        self.assertEqual(broken, [], f"Broken relative Markdown links:\n" + "\n".join(broken))

    def test_corpus_citations_valid_and_exclude_index_and_frontmatter(self) -> None:
        disallowed_zones = {"index", "frontmatter"}
        failures: list[str] = []
        checked_refs = 0

        for folder in ("docs", "interpretations", "phenomena", "correlations"):
            folder_path = REPO_ROOT / folder
            if not folder_path.is_dir():
                continue
            for md_path in sorted(folder_path.glob("*.md")):
                text = md_path.read_text(encoding="utf-8")
                rel_path = md_path.relative_to(REPO_ROOT)
                for m in self.CANONICAL_REF_RE.finditer(text):
                    checked_refs += 1
                    book_id = m.group(1)
                    start_line = int(m.group(2))
                    end_line = int(m.group(3)) if m.group(3) else start_line
                    if book_id not in self.ingested_book_ids:
                        failures.append(
                            f"{rel_path}: uningested or unknown book_id {book_id} in {m.group(0)}"
                        )
                        continue
                    book = self.books_by_id[book_id]
                    total = book["total_lines"]
                    if not (1 <= start_line <= end_line <= total):
                        failures.append(
                            f"{rel_path}: out-of-range citation {m.group(0)} (total_lines={total})"
                        )
                        continue
                    overlapping = [
                        z["name"]
                        for z in book["zones"]
                        if z["start_line"] <= end_line and z["end_line"] >= start_line
                    ]
                    bad_zones = [z for z in overlapping if z in disallowed_zones]
                    if bad_zones:
                        failures.append(
                            f"{rel_path}: citation {m.group(0)} overlaps disallowed zone(s) {bad_zones}"
                        )

        self.assertGreater(checked_refs, 0)
        self.assertEqual(failures, [], "Invalid corpus citations:\n" + "\n".join(failures))

    def test_register_terms_belong_to_canonical_register(self) -> None:
        register_path = REPO_ROOT / "interpretations" / "register.md"
        self.assertTrue(register_path.is_file(), "Missing interpretations/register.md")
        register_text = register_path.read_text(encoding="utf-8")

        canonical_ids = set(
            re.findall(
                r"^\|\s*\d+\.\s+[^|]+\|\s*`([a-z0-9-]+)`\s*\|",
                register_text,
                flags=re.MULTILINE,
            )
        )
        self.assertGreater(len(canonical_ids), 0, "No canonical register_id entries parsed")

        unknown: list[str] = []
        checked_notes = 0
        for folder in ("interpretations", "phenomena", "correlations"):
            folder_path = REPO_ROOT / folder
            if not folder_path.is_dir():
                continue
            for md_path in sorted(folder_path.glob("*.md")):
                text = md_path.read_text(encoding="utf-8")
                terms = self._parse_frontmatter_list(text, "register_terms")
                if terms is None:
                    continue
                checked_notes += 1
                rel_path = md_path.relative_to(REPO_ROOT)
                for term in terms:
                    if term not in canonical_ids:
                        unknown.append(f"{rel_path}: unknown register_term '{term}'")

        self.assertGreaterEqual(checked_notes, 5)
        self.assertEqual(unknown, [], "Unknown register_terms:\n" + "\n".join(unknown))


if __name__ == "__main__":
    unittest.main()

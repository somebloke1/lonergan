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
import ingest_archive  # noqa: E402
import qc_tier2  # noqa: E402

MANIFEST_PATH = REPO_ROOT / "corpus" / "manifests" / "pilot-v1.json"
WAVE1_MANIFEST_PATH = REPO_ROOT / "corpus" / "manifests" / "wave-1.json"
TIER2_MANIFEST_PATH = REPO_ROOT / "corpus" / "manifests" / "tier2-qc-pilot.json"
TIER2_WAVE1_MANIFEST_PATH = REPO_ROOT / "corpus" / "manifests" / "tier2-qc-wave1.json"
REGISTRY_PATH = REPO_ROOT / "corpus" / "manifests" / "indexed_works.json"
PILOT_PROMOTED_IDS = (
    "bla-85300dte070-healing-and-creating-in-history",
    "bla-87100dte070-ongoing-genesis-of-methods",
    "bla-94700dte070-interview-on-mathematics",
    "bla-9a000d0e040-types-of-economic-law",
)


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
        self.assertEqual(self.structure["schema_version"], 2)
        expected_book_ids = {
            "cwl-02-verbum",
            "cwl-03-insight",
            "cwl-15-macroeconomic-dynamics",
            "method-in-theology-1973",
        }
        self.assertTrue(expected_book_ids.issubset(set(self.books_by_id.keys())))
        for pid in PILOT_PROMOTED_IDS:
            self.assertIn(pid, self.books_by_id)

        catalog_text = CATALOG_PATH.read_text(encoding="utf-8")
        # Matches both 7-column Books table and 9-column Archival tables (File ... | `sha256` |)
        catalog_hashes = dict(
            re.findall(
                r"\|\s*\[`([^`]+)`\]\([^)]+\)\s*\|[^\n]*\|\s*`([0-9a-f]{64})`\s*\|",
                catalog_text,
            )
        )
        self.assertGreaterEqual(len(catalog_hashes), 8)

        for work in self.structure["books"]:
            # Schema v2 required fields
            for key in ("rel_path", "collection", "source_tier", "archive_sku", "archive_url", "raw_sha256"):
                self.assertIn(key, work, f"{work['book_id']}: missing Schema v2 field {key}")

            work_path = REPO_ROOT / work["rel_path"]
            self.assertIn(work["filename"], catalog_hashes)
            if work["collection"] == "books":
                self.assertTrue(work_path.is_file(), f"Missing {work_path}")
                self.assertEqual(work["source_tier"], "published_book")
                self.assertIsNone(work["archive_sku"])
                self.assertIsNone(work["archive_url"])
                self.assertIsNone(work["raw_sha256"])
            elif not work_path.is_file():
                # Gracefully allow missing gitignored archival texts in clean public CI checkouts
                self.assertEqual(catalog_hashes[work["filename"]], work["sha256"])
                continue

            actual_sha = hashlib.sha256(work_path.read_bytes()).hexdigest()
            self.assertEqual(work["sha256"], actual_sha)
            self.assertEqual(catalog_hashes[work["filename"]], actual_sha)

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
            # Verify actual file line count matches total_lines when locally present
            work_path = REPO_ROOT / book["rel_path"] if "rel_path" in book else CORPUS_DIR / book["filename"]
            if work_path.is_file():
                actual_lines = len(work_path.read_text(encoding="utf-8").splitlines())
                self.assertEqual(book["total_lines"], actual_lines)

    def test_pilot_archival_works_zones_and_sections(self) -> None:
        # 1. Healing and Creating in History (lecture, PDF Tier 1A)
        hc = self.books_by_id["bla-85300dte070-healing-and-creating-in-history"]
        self.assertEqual(hc["collection"], "lectures")
        self.assertEqual(hc["source_tier"], "bla_tier1a_pdf")
        self.assertEqual(hc["archive_sku"], "85300DTE070")
        self.assertEqual([z["name"] for z in hc["zones"]], ["frontmatter", "editors_preface", "body"])
        self.assertEqual([s["id"] for s in hc["sections"]], ["body"])

        # 2. The Ongoing Genesis of Methods (lecture, PDF Tier 1A, numbered sections + Questions)
        ogm = self.books_by_id["bla-87100dte070-ongoing-genesis-of-methods"]
        self.assertEqual(ogm["collection"], "lectures")
        self.assertEqual(ogm["source_tier"], "bla_tier1a_pdf")
        self.assertEqual(ogm["archive_sku"], "87100DTE070")
        self.assertEqual([z["name"] for z in ogm["zones"]], ["frontmatter", "body"])
        self.assertEqual(
            [s["id"] for s in ogm["sections"]],
            ["intro", "sec-01", "sec-02", "sec-03", "sec-04", "sec-05", "sec-06", "sec-07", "questions"],
        )

        # 3. Interview on Mathematics (lecture Q&A, PDF Tier 1A, RD header in editors_preface)
        im = self.books_by_id["bla-94700dte070-interview-on-mathematics"]
        self.assertEqual(im["collection"], "lectures")
        self.assertEqual(im["source_tier"], "bla_tier1a_pdf")
        self.assertEqual(im["archive_sku"], "94700DTE070")
        self.assertEqual([z["name"] for z in im["zones"]], ["frontmatter", "editors_preface", "body"])
        im_path = REPO_ROOT / im["rel_path"]
        if im_path.is_file():
            im_lines = im_path.read_text(encoding="utf-8").splitlines()
            body_zone = next(z for z in im["zones"] if z["name"] == "body")
            body_slice = im_lines[body_zone["start_line"] - 1 : body_zone["end_line"]]
            self.assertTrue(any(ln.startswith("Q:") for ln in body_slice))
            self.assertTrue(any(ln.startswith("A:") for ln in body_slice))

        # 4. Types of Economic Law (archival note, inline HTML Tier 1A)
        tel = self.books_by_id["bla-9a000d0e040-types-of-economic-law"]
        self.assertEqual(tel["collection"], "notes")
        self.assertEqual(tel["source_tier"], "bla_tier1a_inline")
        self.assertEqual(tel["archive_sku"], "9A000D0E040")
        self.assertEqual([z["name"] for z in tel["zones"]], ["frontmatter", "editors_preface", "body"])
        self.assertEqual([s["id"] for s in tel["sections"]], ["body"])

    def test_tier2a_gate_hold_not_promoted(self) -> None:
        self.assertTrue(MANIFEST_PATH.is_file(), f"Missing {MANIFEST_PATH}")
        manifest_text = MANIFEST_PATH.read_text(encoding="utf-8")
        # Public-repo copyright hygiene: no copied Robert Doran 2017 description notice in manifest
        for notice in qc_tier2.DORAN_COPYRIGHT_SUBSTRINGS:
            self.assertNotIn(notice, manifest_text.lower())

        manifest = json.loads(manifest_text)
        items_by_sku = {item["sku"]: item for item in manifest["items"]}
        self.assertIn("23640DTE070", items_by_sku)
        ir = items_by_sku["23640DTE070"]
        # Immutable Stage 3 pilot-v1.json record must STILL prove ingest_archive.py held 23640DTE070
        self.assertEqual(ir["gate_verdict"], "REVIEW_TIER2A")
        self.assertEqual(ir["ingest_status"], "held_for_review")
        self.assertIsNone(ir["rel_path"])
        self.assertIsNone(ir["text_sha256"])

        # Subsequent promotion is governed strictly by corpus/manifests/tier2-qc-pilot.json
        self.assertTrue(TIER2_MANIFEST_PATH.is_file(), f"Missing {TIER2_MANIFEST_PATH}")
        tier2_manifest = json.loads(TIER2_MANIFEST_PATH.read_text(encoding="utf-8"))
        t2_by_sku = {item["sku"]: item for item in tier2_manifest["items"]}
        self.assertIn("23640DTE070", t2_by_sku)
        t2_ir = t2_by_sku["23640DTE070"]
        self.assertEqual(t2_ir["source_tier"], "bla_tier2a_qc")
        self.assertEqual(t2_ir["ingest_status"], "promoted")
        self.assertTrue(t2_ir["qc_summary"]["second_pass_verified"])

        cid = "bla-23640dte070-insight-revisited"
        expected_rel = "corpus/essays/bla-23640dte070-insight-revisited.txt"
        self.assertIn(cid, self.books_by_id)
        self.assertEqual(self.books_by_id[cid]["collection"], "essays")
        self.assertEqual(self.books_by_id[cid]["source_tier"], "bla_tier2a_qc")
        self.assertEqual(self.books_by_id[cid]["rel_path"], expected_rel)
        self.assertEqual(self.books_by_id[cid]["sha256"], t2_ir["text_sha256"])

        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        reg_by_id = {w["book_id"]: w for w in registry["works"]}
        self.assertIn(cid, reg_by_id)
        self.assertEqual(reg_by_id[cid]["collection"], "essays")
        self.assertEqual(reg_by_id[cid]["source_tier"], "bla_tier2a_qc")
        self.assertEqual(reg_by_id[cid]["rel_path"], expected_rel)

        ir_path = REPO_ROOT / expected_rel
        if (REPO_ROOT / "corpus" / "essays").is_dir():
            self.assertTrue(ir_path.is_file(), f"Missing promoted local file {ir_path}")
            self.assertEqual(hashlib.sha256(ir_path.read_bytes()).hexdigest(), t2_ir["text_sha256"])

    def test_tier2_qc_pilot_manifest_hygiene_and_promotion_boundary(self) -> None:
        self.assertTrue(TIER2_MANIFEST_PATH.is_file(), f"Missing {TIER2_MANIFEST_PATH}")
        manifest_text = TIER2_MANIFEST_PATH.read_text(encoding="utf-8")
        manifest_lower = manifest_text.lower()
        for notice in qc_tier2.DORAN_COPYRIGHT_SUBSTRINGS:
            self.assertNotIn(notice, manifest_lower, f"Doran copyright text leaked in {TIER2_MANIFEST_PATH.name}")

        manifest = json.loads(manifest_text)
        items_by_sku = {item["sku"]: item for item in manifest["items"]}
        forbidden_keys = set(qc_tier2.FORBIDDEN_MANIFEST_ITEM_KEYS) | {
            "full_text",
            "body_text",
            "raw_ocr_text",
        }
        for item in manifest["items"]:
            self.assertTrue(
                set(item.keys()).isdisjoint(forbidden_keys),
                f"Forbidden text/snippet key in {item.get('sku')}: {set(item.keys()) & forbidden_keys}",
            )

        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        reg_by_id = {w["book_id"]: w for w in registry["works"]}

        expected_specs = (
            (
                "23640DTE070",
                "bla-23640dte070-insight-revisited",
                "bla_tier2a_qc",
                "essays",
                "corpus/essays/bla-23640dte070-insight-revisited.txt",
                "L22-L28",
            ),
            (
                "18420DTE050",
                "bla-18420dte050-general-character-of-mathematical-logic",
                "bla_tier2b_reocr_qc",
                "notes",
                "corpus/notes/bla-18420dte050-general-character-of-mathematical-logic.txt",
                "L31-L35",
            ),
        )
        for sku, cid, tier, collection, expected_rel, body_span in expected_specs:
            self.assertIn(sku, items_by_sku)
            item = items_by_sku[sku]
            self.assertEqual(item["corpus_id"], cid)
            self.assertEqual(item["source_tier"], tier)
            self.assertEqual(item["collection"], collection)
            self.assertEqual(item["ingest_status"], "promoted")
            self.assertTrue(item["qc_summary"]["second_pass_verified"])
            self.assertEqual(item["qc_summary"]["post_qc_artifact_hits"], 0)

            self.assertIn(cid, reg_by_id)
            reg_entry = reg_by_id[cid]
            self.assertEqual(reg_entry["rel_path"], expected_rel)
            self.assertEqual(reg_entry["collection"], collection)
            self.assertEqual(reg_entry["source_tier"], tier)
            self.assertEqual(reg_entry["archive_sku"], sku)
            self.assertEqual(reg_entry["raw_sha256"], item["raw_sha256"])

            self.assertIn(cid, self.books_by_id)
            struct_entry = self.books_by_id[cid]
            self.assertEqual(struct_entry["rel_path"], expected_rel)
            self.assertEqual(struct_entry["collection"], collection)
            self.assertEqual(struct_entry["source_tier"], tier)
            self.assertEqual(struct_entry["sha256"], item["text_sha256"])

            local_path = REPO_ROOT / expected_rel
            if local_path.is_file():
                self.assertEqual(hashlib.sha256(local_path.read_bytes()).hexdigest(), item["text_sha256"])

            ok = run_cli(CITE_SCRIPT, "verify-ref", f"{cid}:{body_span}", "--body-only")
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn(f"OK: {cid} | body |", ok.stdout)

            rej = run_cli(CITE_SCRIPT, "verify-ref", f"{cid}:L1-L5", "--body-only")
            self.assertNotEqual(rej.returncode, 0)
            self.assertIn("non-body zone", rej.stderr)

    def test_tier2_qc_wave1_manifest_hygiene_and_promotion_boundary(self) -> None:
        self.assertTrue(
            TIER2_WAVE1_MANIFEST_PATH.is_file(), f"Missing {TIER2_WAVE1_MANIFEST_PATH}"
        )
        manifest_text = TIER2_WAVE1_MANIFEST_PATH.read_text(encoding="utf-8")
        manifest_lower = manifest_text.lower()
        for notice in qc_tier2.DORAN_COPYRIGHT_SUBSTRINGS:
            self.assertNotIn(
                notice,
                manifest_lower,
                f"Doran copyright text leaked in {TIER2_WAVE1_MANIFEST_PATH.name}",
            )

        manifest = json.loads(manifest_text)
        self.assertEqual(manifest["wave"], "tier2-qc-wave1")
        items = manifest["items"]
        self.assertEqual(len(items), 7)

        tier_counts: dict[str, int] = {}
        for item in items:
            tier_counts[item["source_tier"]] = tier_counts.get(item["source_tier"], 0) + 1
        self.assertEqual(
            tier_counts,
            {"bla_tier2a_qc": 4, "bla_tier2b_reocr_qc": 3},
        )

        items_by_sku = {item["sku"]: item for item in items}
        forbidden_keys = set(qc_tier2.FORBIDDEN_MANIFEST_ITEM_KEYS) | {
            "full_text",
            "body_text",
            "raw_ocr_text",
        }
        for item in items:
            self.assertTrue(
                set(item.keys()).isdisjoint(forbidden_keys),
                f"Forbidden text/snippet key in {item.get('sku')}: {set(item.keys()) & forbidden_keys}",
            )

        # Corpus and registry total counts after Tier 2 QC Wave 1 (99 total; 95 archival)
        self.assertEqual(len(self.structure["books"]), 99)
        col_counts: dict[str, int] = {}
        for work in self.structure["books"]:
            col_counts[work["collection"]] = col_counts.get(work["collection"], 0) + 1
        self.assertEqual(
            col_counts,
            {"books": 4, "essays": 3, "lectures": 79, "notes": 13},
        )

        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(registry["works"]), 95)
        reg_by_id = {w["book_id"]: w for w in registry["works"]}

        expected_specs = (
            (
                "28690DTE070",
                "bla-28690dte070-natural-right-and-historical-mindedness",
                "bla_tier2a_qc",
                "essays",
                "corpus/essays/bla-28690dte070-natural-right-and-historical-mindedness.txt",
                ["frontmatter", "body"],
            ),
            (
                "23680DTE070",
                "bla-23680dte070-dialectic-of-authority",
                "bla_tier2a_qc",
                "essays",
                "corpus/essays/bla-23680dte070-dialectic-of-authority.txt",
                ["frontmatter", "body"],
            ),
            (
                "34930DTE070",
                "bla-34930dte070-intro-to-1979-macroeconomics-course",
                "bla_tier2a_qc",
                "notes",
                "corpus/notes/bla-34930dte070-intro-to-1979-macroeconomics-course.txt",
                ["frontmatter", "editors_preface", "body"],
            ),
            (
                "33980DTE080",
                "bla-33980dte080-circulation-analysis-gpke-references",
                "bla_tier2a_qc",
                "notes",
                "corpus/notes/bla-33980dte080-circulation-analysis-gpke-references.txt",
                ["frontmatter", "editors_preface", "body"],
            ),
            (
                "13120DTE070",
                "bla-13120dte070-functional-specialties-1312",
                "bla_tier2b_reocr_qc",
                "notes",
                "corpus/notes/bla-13120dte070-functional-specialties-1312.txt",
                ["frontmatter", "editors_preface", "body"],
            ),
            (
                "18440DTE050",
                "bla-18440dte050-development-of-mathematical-logic",
                "bla_tier2b_reocr_qc",
                "notes",
                "corpus/notes/bla-18440dte050-development-of-mathematical-logic.txt",
                ["frontmatter", "editors_preface", "body"],
            ),
            (
                "18430DTE050",
                "bla-18430dte050-mathematical-logic-last-four-days",
                "bla_tier2b_reocr_qc",
                "notes",
                "corpus/notes/bla-18430dte050-mathematical-logic-last-four-days.txt",
                ["frontmatter", "editors_preface", "body"],
            ),
        )

        for sku, cid, tier, collection, expected_rel, expected_zones in expected_specs:
            self.assertIn(sku, items_by_sku)
            item = items_by_sku[sku]
            self.assertEqual(item["corpus_id"], cid)
            self.assertEqual(item["source_tier"], tier)
            self.assertEqual(item["collection"], collection)
            self.assertEqual(item["license_status"], "copyrighted_local_only")
            self.assertEqual(item["ingest_status"], "promoted")
            self.assertTrue(item["qc_summary"]["second_pass_verified"])
            self.assertEqual(item["qc_summary"]["post_qc_artifact_hits"], 0)

            self.assertIn(cid, reg_by_id)
            reg_entry = reg_by_id[cid]
            self.assertEqual(reg_entry["rel_path"], expected_rel)
            self.assertEqual(reg_entry["collection"], collection)
            self.assertEqual(reg_entry["source_tier"], tier)
            self.assertEqual(reg_entry["archive_sku"], sku)
            self.assertEqual(reg_entry["raw_sha256"], item["raw_sha256"])

            self.assertIn(cid, self.books_by_id)
            struct_entry = self.books_by_id[cid]
            self.assertEqual(struct_entry["rel_path"], expected_rel)
            self.assertEqual(struct_entry["collection"], collection)
            self.assertEqual(struct_entry["source_tier"], tier)
            self.assertEqual(struct_entry["sha256"], item["text_sha256"])
            self.assertEqual([z["name"] for z in struct_entry["zones"]], expected_zones)

            local_path = REPO_ROOT / expected_rel
            if local_path.is_file():
                self.assertEqual(
                    hashlib.sha256(local_path.read_bytes()).hexdigest(),
                    item["text_sha256"],
                )

            ledger_path = REPO_ROOT / "corpus" / "_qc" / "bla" / sku / "qc_ledger.json"
            if ledger_path.is_file():
                self.assertEqual(
                    hashlib.sha256(ledger_path.read_bytes()).hexdigest(),
                    item["qc_ledger_sha256"],
                )
                ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
                audit = ledger["second_pass_audit"]
                self.assertTrue(audit["verified"])
                self.assertEqual(audit["discrepancies_reopened"], 0)
                pass2_reviewer = str(audit["reviewer"]).strip()
                self.assertTrue(pass2_reviewer)
                for hs in ledger["hotspots"]:
                    adjudicator = str(hs.get("adjudicator") or "").strip()
                    hs_reviewer = str(hs.get("second_pass_reviewer") or "").strip()
                    self.assertTrue(adjudicator)
                    self.assertNotEqual(adjudicator, pass2_reviewer)
                    if hs_reviewer:
                        self.assertNotEqual(adjudicator, hs_reviewer)

            zones_by_name = {z["name"]: z for z in struct_entry["zones"]}
            body_start = zones_by_name["body"]["start_line"]
            ok = run_cli(
                CITE_SCRIPT,
                "verify-ref",
                f"{cid}:L{body_start}-L{body_start + 3}",
                "--body-only",
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn(f"OK: {cid} | body |", ok.stdout)

            rej_fm = run_cli(CITE_SCRIPT, "verify-ref", f"{cid}:L1-L5", "--body-only")
            self.assertNotEqual(rej_fm.returncode, 0)
            self.assertIn("non-body zone", rej_fm.stderr)
            self.assertIn("frontmatter", rej_fm.stderr)

            if "editors_preface" in zones_by_name:
                ep_start = zones_by_name["editors_preface"]["start_line"]
                rej_ep = run_cli(
                    CITE_SCRIPT, "verify-ref", f"{cid}:L{ep_start}", "--body-only"
                )
                self.assertNotEqual(rej_ep.returncode, 0)
                self.assertIn("non-body zone", rej_ep.stderr)
                self.assertIn("editors_preface", rej_ep.stderr)

    def test_wave_manifests_hygiene_and_promotion_boundary(self) -> None:
        wave_paths = sorted((REPO_ROOT / "corpus" / "manifests").glob("wave-*.json"))
        self.assertGreaterEqual(len(wave_paths), 2, "Expected wave-1.json and wave-2.json manifests")

        latest_by_id: dict[str, dict] = {}
        for wave_path in wave_paths:
            manifest_text = wave_path.read_text(encoding="utf-8")
            # Public-repo copyright hygiene: zero copied Robert M. Doran 2017 description notices
            self.assertNotIn("Copyright 2017 by Robert M. Doran", manifest_text, f"Doran notice leaked in {wave_path.name}")

            manifest = json.loads(manifest_text)
            items = manifest["items"]
            self.assertGreater(len(items), 0, f"Empty manifest {wave_path.name}")
            for item in items:
                status = item["ingest_status"]
                if status == "promoted":
                    self.assertEqual(item["gate_verdict"], "PASS_TIER1A")
                    self.assertIsNotNone(item["rel_path"])
                    self.assertIsNotNone(item["text_sha256"])
                else:
                    self.assertIn(status, ("held_for_review", "rejected"))
                    self.assertNotEqual(item["gate_verdict"], "PASS_TIER1A")
                    self.assertIsNone(item["rel_path"])
                    self.assertIsNone(item["text_sha256"])
                latest_by_id[item["corpus_id"]] = item

        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        reg_by_id = {w["book_id"]: w for w in registry["works"]}

        promoted_count = 0
        non_promoted_count = 0
        for cid, item in latest_by_id.items():
            status = item["ingest_status"]
            if status == "promoted":
                promoted_count += 1
                self.assertIn(cid, reg_by_id, f"Promoted item {cid} missing from indexed_works.json")
                self.assertIn(cid, self.books_by_id, f"Promoted item {cid} missing from structure.json")
                self.assertEqual(self.books_by_id[cid]["sha256"], item["text_sha256"])
            else:
                non_promoted_count += 1
                self.assertNotIn(cid, reg_by_id, f"Non-promoted item {cid} leaked into indexed_works.json")
                self.assertNotIn(cid, self.books_by_id, f"Non-promoted item {cid} leaked into structure.json")
                for folder in ("essays", "lectures", "notes"):
                    self.assertFalse(
                        (REPO_ROOT / "corpus" / folder / f"{cid}.txt").exists(),
                        f"Non-promoted item {cid} leaked into corpus/{folder}/",
                    )

        self.assertGreater(promoted_count, 0)
        self.assertGreaterEqual(non_promoted_count, 0)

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

    def test_archival_outline_search_collection_show_and_verify_ref(self) -> None:
        # Outline displays Collection, Archive SKU, and Archive URL
        out = run_cli(
            CITE_SCRIPT, "outline", "bla-85300dte070-healing-and-creating-in-history"
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("Collection: lectures", out.stdout)
        self.assertIn("Archive SKU: 85300DTE070", out.stdout)
        self.assertIn("https://bernardlonergan.com/archive/85300dte070/", out.stdout)

        # verify-ref --body-only passes on body and rejects frontmatter / editors_preface
        for bid, body_span, header_span in (
            ("bla-85300dte070-healing-and-creating-in-history", "L18-L25", "L1-L16"),
            ("bla-87100dte070-ongoing-genesis-of-methods", "L55-L65", "L1-L10"),
            ("bla-94700dte070-interview-on-mathematics", "L24-L35", "L15-L22"),
            ("bla-9a000d0e040-types-of-economic-law", "L28-L35", "L15-L22"),
        ):
            ok = run_cli(CITE_SCRIPT, "verify-ref", f"{bid}:{body_span}", "--body-only")
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn(f"OK: {bid} | body |", ok.stdout)

            rej = run_cli(CITE_SCRIPT, "verify-ref", f"{bid}:{header_span}", "--body-only")
            self.assertNotEqual(rej.returncode, 0)
            self.assertIn("non-body zone", rej.stderr)

        # Search --collection lectures and show (when local gitignored archival texts exist)
        lectures_dir = REPO_ROOT / "corpus" / "lectures"
        notes_dir = REPO_ROOT / "corpus" / "notes"
        if lectures_dir.is_dir():
            lec_hits = self._search_json("healing", "--collection", "lectures")
            self.assertGreater(lec_hits["total_matches"], 0)
            self.assertTrue(
                all(m["book_id"].startswith("bla-") for m in lec_hits["matches"])
            )
            show_res = run_cli(
                CITE_SCRIPT, "show", "bla-94700dte070-interview-on-mathematics:L24-L28"
            )
            self.assertEqual(show_res.returncode, 0, show_res.stderr)
            self.assertIn("Q:", show_res.stdout)
            self.assertIn("A:", show_res.stdout)
        if notes_dir.is_dir():
            note_hits = self._search_json("antecedent", "--collection", "notes")
            self.assertGreater(note_hits["total_matches"], 0)
            self.assertEqual(
                note_hits["matches"][0]["book_id"],
                "bla-9a000d0e040-types-of-economic-law",
            )

        # Unknown collection fails cleanly
        bad_col = run_cli(CITE_SCRIPT, "search", "insight", "--collection", "audio")
        self.assertNotEqual(bad_col.returncode, 0)


class ArchiveIngestQualityGateTests(unittest.TestCase):
    def test_sole_lonergan_author_filter_and_student_note_rejection(self) -> None:
        for ok_author in ("Lonergan, B.", "B. Lonergan", "Bernard Lonergan", "Lonergan, B", "  Lonergan,   B. "):
            self.assertTrue(ingest_archive.is_sole_lonergan_author(ok_author))
        for bad_author in (
            "Crowe, F. and Lonergan, B.",
            "Martin O'Hara/B. Lonergan",
            "Thomas Aquinas",
            "Unknown",
            "",
            None,
        ):
            self.assertFalse(ingest_archive.is_sole_lonergan_author(bad_author))

        ok, _ = ingest_archive.check_author_and_provenance(
            {
                "author": "Lonergan, B.",
                "title": "Course Notes",
                "description": "There do not seem to be extant notes from Lonergan's own pen.",
            }
        )
        self.assertFalse(ok)

    def test_parse_pdffonts_handles_spaces_in_font_names(self) -> None:
        sample = (
            "name                                 type              encoding         emb sub uni object ID\n"
            "------------------------------------ ----------------- ---------------- --- --- --- ---------\n"
            "Times New Roman                      TrueType          WinAnsi          no  no  no       5  0\n"
            "Times New Roman,Bold                 CID TrueType      Identity-H       yes no  yes      9  0\n"
            "Courier                              Type 1            WinAnsi          no  no  yes     10  0\n"
        )
        fonts = ingest_archive.parse_pdffonts(sample)
        self.assertEqual(len(fonts), 3)
        self.assertEqual(fonts[0]["name"], "Times New Roman")
        self.assertEqual(fonts[0]["type"], "TrueType")
        self.assertFalse(fonts[0]["emb"])
        self.assertEqual(fonts[1]["type"], "CID TrueType")
        self.assertTrue(fonts[1]["emb"])
        self.assertEqual(fonts[2]["type"], "Type 1")
        self.assertFalse(fonts[2]["emb"])

    def test_classify_pdf_metrics_all_four_verdicts(self) -> None:
        # 1. PASS_TIER1A (born-digital Word PDF with TrueType/CID fonts, clean text)
        t1a = ingest_archive.classify_pdf_metrics(
            {
                "creator": "Microsoft® Word 2013",
                "producer": "Microsoft® Word 2013",
                "pages": 10,
                "total_fonts": 4,
                "embedded_fonts": 2,
                "truetype_or_cid_fonts": 4,
                "embedded_tt_or_cid_fonts": 2,
                "unembedded_type1_fonts": 0,
                "non_ws_chars_per_page": 2100.0,
                "empty_page_ratio": 0.0,
                "oov_rate": 0.012,
                "artifact_hits": 0,
            }
        )
        self.assertEqual(t1a["verdict"], "PASS_TIER1A")

        # 2. REVIEW_TIER2A (clean OmniPage 16 scan with unembedded Type 1 overlay, moderate OOV)
        t2a = ingest_archive.classify_pdf_metrics(
            {
                "creator": "",
                "producer": "ScanSoft OmniPage 16",
                "pages": 15,
                "total_fonts": 9,
                "embedded_fonts": 0,
                "truetype_or_cid_fonts": 0,
                "embedded_tt_or_cid_fonts": 0,
                "unembedded_type1_fonts": 9,
                "non_ws_chars_per_page": 1750.0,
                "empty_page_ratio": 0.0,
                "oov_rate": 0.035,
                "artifact_hits": 1,
            }
        )
        self.assertEqual(t2a["verdict"], "REVIEW_TIER2A")

        # 3. REOCR_TIER2B (degraded OmniPage 16 scan with high OOV and artifact hits)
        t2b = ingest_archive.classify_pdf_metrics(
            {
                "creator": "",
                "producer": "ScanSoft OmniPage 16",
                "pages": 5,
                "total_fonts": 3,
                "embedded_fonts": 0,
                "truetype_or_cid_fonts": 0,
                "embedded_tt_or_cid_fonts": 0,
                "unembedded_type1_fonts": 3,
                "non_ws_chars_per_page": 1800.0,
                "empty_page_ratio": 0.0,
                "oov_rate": 0.092,
                "artifact_hits": 4,
            }
        )
        self.assertEqual(t2b["verdict"], "REOCR_TIER2B")

        # 4. REJECT_TIER3 (image-only scan with zero fonts and < 100 chars/page)
        t3 = ingest_archive.classify_pdf_metrics(
            {
                "creator": "",
                "producer": "Scanner",
                "pages": 8,
                "total_fonts": 0,
                "embedded_fonts": 0,
                "truetype_or_cid_fonts": 0,
                "embedded_tt_or_cid_fonts": 0,
                "unembedded_type1_fonts": 0,
                "non_ws_chars_per_page": 0.0,
                "empty_page_ratio": 1.0,
                "oov_rate": 0.0,
                "artifact_hits": 0,
            }
        )
        self.assertEqual(t3["verdict"], "REJECT_TIER3")

    def test_text_quality_metrics_artifacts_and_page_break_safety(self) -> None:
        # Page break "\x0c10\n\nThis..." must NOT trigger bad_list_prefix
        clean_with_page10 = "First page content about human understanding.\x0c10\n\nSecond page starts cleanly."
        m_clean = ingest_archive.compute_text_quality_metrics(clean_with_page10, page_count=2)
        self.assertEqual(m_clean["artifact_hits"], 0)

        # Real OmniPage artifacts DO trigger
        garbled = "This was attempted°\nAo General Character\nBo Second item\nBad\uFFFDchar"
        m_bad = ingest_archive.compute_text_quality_metrics(garbled, page_count=1)
        self.assertEqual(m_bad["artifact_breakdown"]["degree_after_alpha"], 1)
        self.assertEqual(m_bad["artifact_breakdown"]["bad_list_prefix"], 2)
        self.assertEqual(m_bad["artifact_breakdown"]["num10_prefix"], 0)
        self.assertEqual(m_bad["artifact_breakdown"]["replacement_char"], 1)
        self.assertEqual(m_bad["artifact_hits"], 4)

    def test_num10_heading_born_digital_passes_while_omnipage_penalized(self) -> None:
        # Born-digital chapter heading "10 Foundations" must pass PASS_TIER1A on a Word PDF
        # while still counting toward OCR artifacts on an OmniPage scan.
        sample_page = (
            "10 Foundations\n"
            + (
                "We come to our fifth functional specialty, foundations, distinguishing "
                "mediating and mediated theology in concrete historical method. "
            )
            * 12
        )
        tm = ingest_archive.compute_text_quality_metrics(sample_page, page_count=1)
        self.assertEqual(tm["artifact_hits"], 0)
        self.assertEqual(tm["artifact_breakdown"]["num10_prefix"], 1)

        born_digital = {
            **tm,
            "creator": "Microsoft Word - 608BCDTE070",
            "producer": "ScanSoft PDF Create! 4",
            "pages": 13,
            "total_fonts": 3,
            "embedded_fonts": 0,
            "truetype_or_cid_fonts": 3,
            "embedded_tt_or_cid_fonts": 0,
            "unembedded_type1_fonts": 0,
        }
        res_bd = ingest_archive.classify_pdf_metrics(born_digital)
        self.assertEqual(res_bd["verdict"], "PASS_TIER1A")

        # OmniPage scan with 1 num10_prefix hit across 13 pages -> REVIEW_TIER2A (artifact counted)
        omnipage_review = {
            **born_digital,
            "creator": "",
            "producer": "ScanSoft OmniPage 16",
            "truetype_or_cid_fonts": 0,
            "unembedded_type1_fonts": 3,
        }
        res_omni_review = ingest_archive.classify_pdf_metrics(omnipage_review)
        self.assertEqual(res_omni_review["verdict"], "REVIEW_TIER2A")
        self.assertTrue(
            any("1 OCR/control artifact" in r for r in res_omni_review["reasons"]),
            res_omni_review["reasons"],
        )

        # OmniPage scan with high num10_prefix density (1 hit on 2 pages = 0.5/page) -> REOCR_TIER2B
        omnipage_reocr = {
            **omnipage_review,
            "pages": 2,
        }
        res_omni_reocr = ingest_archive.classify_pdf_metrics(omnipage_reocr)
        self.assertEqual(res_omni_reocr["verdict"], "REOCR_TIER2B")
        self.assertTrue(
            any("artifact density" in r for r in res_omni_reocr["reasons"]),
            res_omni_reocr["reasons"],
        )

    def test_probe_inline_transcription_pass_short_and_collation_rejection(self) -> None:
        clean_html = "<p>" + ("Economic laws govern production and exchange in human society. " * 15) + "</p>"
        ok = ingest_archive.probe_inline_transcription(clean_html)
        self.assertEqual(ok["verdict"], "PASS_TIER1A")

        short = ingest_archive.probe_inline_transcription("<p>Corresponds to CWL 17 pp. 119-39.</p>")
        self.assertEqual(short["verdict"], "REJECT_TIER3")

        collation_html = (
            "<p>pt 748, l. 7 (ts 28): ts: omits the final clause; "
            + ("variant collation commentary on published text versus typescript. " * 12)
            + "</p>"
        )
        coll = ingest_archive.probe_inline_transcription(collation_html)
        self.assertEqual(coll["verdict"], "REJECT_TIER3")
        self.assertGreater(coll["metrics"]["collation_pt_hits"], 0)
        self.assertGreater(coll["metrics"]["collation_ts_hits"], 0)

    def test_split_editorial_header_wave1_inline_and_pdf_patterns(self) -> None:
        # 1. Inline transcription: A472a reads as follows:
        sample_472a = (
            "Transcription by R. Doran, September 10 2011\n\n"
            "472A0DTE060\n\n"
            "A472a is a rejected draft page.\n\n"
            "A472a reads as follows:\n\n"
            "Presently I shall attempt to sketch the differences."
        )
        ed, body = ingest_archive.split_editorial_header(sample_472a, "inline_transcription")
        self.assertEqual(ed[-1], "A472a reads as follows:")
        self.assertEqual(body, ["Presently I shall attempt to sketch the differences."])

        # 2. Inline transcription: 52700DTEL60 - transcription by R. Doran
        sample_527 = (
            "52700DTEL60 - transcription by R. Doran\n\n"
            "Two Apprehensions of Man\n\n"
            "The two apprehensions are the classical and the modern."
        )
        ed2, body2 = ingest_archive.split_editorial_header(sample_527, "inline_transcription")
        self.assertEqual(ed2, ["52700DTEL60 - transcription by R. Doran"])
        self.assertEqual(body2[0], "Two Apprehensions of Man")

        # 3. PDF Q&A banner before Question: / Questions: / Lonergan:
        sample_qa = (
            "Lonergan Workshop 1974 Q&A June 17-24\n"
            "June 18, Second Q&A, Audio Files 810 A & B\n"
            "Question: Why do you speak of quasi-operator?\n"
            "Lonergan: The operators are concerned with vertical finality."
        )
        ed3, body3 = ingest_archive.split_editorial_header(sample_qa, "pdf")
        self.assertEqual(len(ed3), 2)
        self.assertTrue(body3[0].startswith("Question:"))

        sample_morfin = (
            "99100A0E080\n"
            "Morfin Interview Clips on Insight\n"
            "34:50\n"
            "Lonergan: He has a plan."
        )
        ed4, body4 = ingest_archive.split_editorial_header(sample_morfin, "pdf")
        self.assertEqual(ed4, ["99100A0E080", "Morfin Interview Clips on Insight", "34:50"])
        self.assertEqual(body4, ["Lonergan: He has a plan."])

        # 4. PDF lecture delivery banner (814A0DTE070) and Transcription by R. Doran (8730ADTE060)
        sample_814 = (
            "Sacralization and Secularization 814 A&B\n"
            "Delivered June 20, 1974, Lonergan Workshop\n"
            "The title is 'Sacralization and Secularization.'"
        )
        ed5, body5 = ingest_archive.split_editorial_header(sample_814, "pdf")
        self.assertEqual(len(ed5), 2)
        self.assertTrue(body5[0].startswith("The title is"))

        sample_873 = (
            "8730AETE060\n"
            "Mediation\n"
            "Transcription by R. Doran of 87300DTE060\n"
            "Mediation\n"
            "1 Mediation is a term made popular by Hegel."
        )
        ed6, body6 = ingest_archive.split_editorial_header(sample_873, "pdf")
        self.assertEqual(ed6, ["8730AETE060", "Mediation", "Transcription by R. Doran of 87300DTE060"])
        self.assertEqual(body6[0], "Mediation")

    def test_clean_pdf_extracted_text_strips_word_margin_line_numbers(self) -> None:
        margin_nums = "\n".join(str(i) for i in range(1, 21))
        raw = f"1\n\n{margin_nums}\n\nLonergan Workshop 1975\nQuestion: Hello?\x0c2\n\n{margin_nums}\n\nLonergan: Answer.\x0c"
        cleaned = ingest_archive.clean_pdf_extracted_text(raw)
        self.assertEqual(cleaned, "Lonergan Workshop 1975\nQuestion: Hello?\n\nLonergan: Answer.")

    def test_unicode_diacritic_tokenization_and_mixed_case_garble(self) -> None:
        # Title-case German/French scholarly terms with diacritics must stay intact (not split
        # into fake ASCII fragments like "ttingen", "nchen", "rung") while lowercase diacritics
        # tokenize intact and mid-word mixed-case OCR garble still counts as OOV.
        text = (
            "Scholars in Göttingen, München, and Tübingen studied the Aufklärung and "
            "Säkularisierung alongside the problématique of human understanding. "
            "Meanwhile OCR garble like DesamtaaLlangli must still be flagged."
        )
        m = ingest_archive.compute_text_quality_metrics(text, page_count=1)
        sample_low = {w.lower() for w in m["sample_oov"]}
        for fake_fragment in ("ttingen", "nchen", "bingen", "rung", "matique"):
            self.assertNotIn(fake_fragment, sample_low)
        self.assertIn("problématique", sample_low)
        self.assertIn("DesamtaaLlangli", m["sample_oov"])
        self.assertGreater(m["multilingual_oov_share"], 0.0)

    def test_multilingual_born_digital_gate_vs_omnipage_and_tounicode_gibberish(self) -> None:
        # Build a realistic 5-page document: 4 clean English pages + 1 German/French/Latin quotation page
        en_page = (
            "Human understanding develops through attentive experience, intelligent inquiry, "
            "reasonable judgment, and responsible decision in concrete historical communities. "
        ) * 10
        de_page = (
            "Die Geschichte und das menschliche Verstehen sind nicht nur eine Frage der "
            "Methode, sondern auch eine Frage von Sinn und Wahrheit für alle Menschen durch "
            "die Zeit. La problématique historique est dans le monde pour les chercheurs avec "
            "des sources anciennes, quae autem neque propter igitur etiam aliud. "
        ) * 4
        multi_raw = f"{en_page}\x0c{en_page}\x0c{en_page}\x0c{en_page}\x0c{de_page}\x0c"
        tm = ingest_archive.compute_text_quality_metrics(multi_raw, page_count=5)
        self.assertGreater(tm["oov_rate"], 0.06)
        self.assertLessEqual(tm["oov_rate"], 0.20)
        self.assertLess(tm["median_page_oov_rate"], 0.03)
        self.assertGreaterEqual(tm["multilingual_oov_share"], 0.15)

        # 1. Born-digital Word PDF with TrueType/CID fonts & 0 artifacts -> PASS_TIER1A
        born_digital_metrics = {
            "creator": "Microsoft Word - 86300DTE060.doc",
            "producer": "ScanSoft PDF Create! 6",
            "pages": 5,
            "total_fonts": 3,
            "embedded_fonts": 1,
            "truetype_or_cid_fonts": 3,
            "embedded_tt_or_cid_fonts": 1,
            "unembedded_type1_fonts": 0,
            **tm,
        }
        res_pass = ingest_archive.classify_pdf_metrics(born_digital_metrics)
        self.assertEqual(res_pass["verdict"], "PASS_TIER1A")
        self.assertIn("multilingual", res_pass["reasons"][0].lower())

        # 2. OmniPage scan with IDENTICAL multilingual words -> STILL strictly REOCR_TIER2B
        omnipage_metrics = {
            **born_digital_metrics,
            "creator": "",
            "producer": "ScanSoft OmniPage 16",
            "embedded_fonts": 0,
            "truetype_or_cid_fonts": 0,
            "embedded_tt_or_cid_fonts": 0,
            "unembedded_type1_fonts": 3,
        }
        res_omni = ingest_archive.classify_pdf_metrics(omnipage_metrics)
        self.assertEqual(res_omni["verdict"], "REOCR_TIER2B")

        # 3a. Born-digital PDF with ToUnicode gibberish (high median page OOV) -> REOCR_TIER2B
        gibberish_high_median = {
            **born_digital_metrics,
            "oov_rate": 0.14,
            "median_page_oov_rate": 0.12,
            "multilingual_oov_share": 0.25,
        }
        res_gib1 = ingest_archive.classify_pdf_metrics(gibberish_high_median)
        self.assertEqual(res_gib1["verdict"], "REOCR_TIER2B")

        # 3b. Born-digital PDF with ToUnicode gibberish (low multilingual OOV share) -> REOCR_TIER2B
        gibberish_low_multi = {
            **born_digital_metrics,
            "oov_rate": 0.14,
            "median_page_oov_rate": 0.01,
            "multilingual_oov_share": 0.04,
        }
        res_gib2 = ingest_archive.classify_pdf_metrics(gibberish_low_multi)
        self.assertEqual(res_gib2["verdict"], "REOCR_TIER2B")

    def test_split_editorial_header_wave2_patterns(self) -> None:
        # 1. Bracketed archival note immediately following "Transcribed by R. Doran" (8630ADTE060)
        sample_863 = (
            "86300DTE060\n"
            "History\n"
            "Transcribed by R. Doran\n"
            "[19 pp. Further notes on history. First page had ‘History’ as title. Handwritten on\n"
            "first page is ‘See previous pages,’ referring to 860, 861, and 862.]\n"
            "1 - Distinguish (1) the history that is written about and (2) the history that is\n"
            "written."
        )
        ed_863, body_863 = ingest_archive.split_editorial_header(sample_863, "pdf")
        self.assertEqual(len(ed_863), 5)
        self.assertTrue(ed_863[-1].endswith("862.]"))
        self.assertTrue(body_863[0].startswith("1 - Distinguish"))

        # 2. BC70 archive SKU + session code banner (591BCDTE070)
        sample_bc70 = (
            "591BCDTE070\n"
            "BC70-1A Method1\n"
            "It is of course a pleasure for me to be here with you."
        )
        ed_bc70, body_bc70 = ingest_archive.split_editorial_header(sample_bc70, "pdf")
        self.assertEqual(ed_bc70, ["591BCDTE070", "BC70-1A Method1"])
        self.assertEqual(body_bc70, ["It is of course a pleasure for me to be here with you."])

        # 3. William Ryan interview header stopping before "Ryan’s prepared question (read by Lonergan):"
        sample_ryan = (
            "Interview with Bernard Lonergan by William Ryan, S.J.\n\n"
            "(Editorial note by H. Daniel Monsour ending in brackets.)\n"
            "Ryan’s prepared question (read by Lonergan): Do you consider E. Mackinnon's articles accurate?\n"
            "Lonergan: Well, I didn't read all of them."
        )
        ed_ryan, body_ryan = ingest_archive.split_editorial_header(sample_ryan, "pdf")
        self.assertEqual(ed_ryan[-1], "(Editorial note by H. Daniel Monsour ending in brackets.)")
        self.assertTrue(body_ryan[0].startswith("Ryan’s prepared question (read by Lonergan):"))

    def test_split_editorial_header_wave3_regis69_patterns(self) -> None:
        # 1. Parenthesized SKU + Regis69 session code on one line (51500DTE060)
        sample_515 = (
            "(51500DTE060) Regis69 1A1\n"
            "We begin with a diagnosis of the signs of the times."
        )
        ed_515, body_515 = ingest_archive.split_editorial_header(sample_515, "pdf")
        self.assertEqual(ed_515, ["(51500DTE060) Regis69 1A1"])
        self.assertEqual(body_515, ["We begin with a diagnosis of the signs of the times."])

        # 2. Regis 69 session code before parenthesized SKU (51700DTE060)
        sample_517 = (
            "Regis 69 2A1 (51700DTE060)\n"
            "The topic today is functional specialties."
        )
        ed_517, body_517 = ingest_archive.split_editorial_header(sample_517, "pdf")
        self.assertEqual(ed_517, ["Regis 69 2A1 (51700DTE060)"])
        self.assertEqual(body_517, ["The topic today is functional specialties."])

        # 3. Two-line SKU + Regis69 header separated by blank line (52600DTE060 / 53200DTE060)
        sample_532 = (
            "53200DTE060\n\n"
            "Regis69 101\n\n"
            "As written, this was chapter 3, but it has been transposed elsewhere."
        )
        ed_532, body_532 = ingest_archive.split_editorial_header(sample_532, "pdf")
        self.assertEqual(ed_532, ["53200DTE060", "", "Regis69 101"])
        self.assertEqual(
            body_532, ["As written, this was chapter 3, but it has been transposed elsewhere."]
        )

        # 4. Plain SKU + Regis 69 session code (53100DTE060)
        sample_531 = (
            "53100DTE060 Regis 69 91\n"
            "While dialectic and foundations differ in phase."
        )
        ed_531, body_531 = ingest_archive.split_editorial_header(sample_531, "pdf")
        self.assertEqual(ed_531, ["53100DTE060 Regis 69 91"])
        self.assertEqual(body_531, ["While dialectic and foundations differ in phase."])

    def test_trailing_blank_word_pages_pass_born_digital_but_fail_omnipage_or_interior(self) -> None:
        clean_page = (
            "Human understanding advances through attentive experience, intelligent inquiry, "
            "reasonable judgment, and responsible decision in concrete historical communities. "
        ) * 14

        # 11 clean pages + 2 trailing 0-char blank pages (13 total -> empty_page_ratio = 2/13 = 0.1538)
        trailing_raw = "\x0c".join([clean_page] * 11 + ["", ""]) + "\x0c"
        tm_trailing = ingest_archive.compute_text_quality_metrics(trailing_raw, page_count=13)
        self.assertEqual(tm_trailing["empty_pages"], 2)
        self.assertAlmostEqual(tm_trailing["empty_page_ratio"], 2 / 13, places=4)
        self.assertEqual(tm_trailing["trailing_blank_pages"], 2)
        self.assertEqual(tm_trailing["interior_empty_pages"], 0)
        self.assertEqual(tm_trailing["interior_empty_page_ratio"], 0.0)

        born_digital_trailing = {
            **tm_trailing,
            "creator": "Microsoft Word - 533R0DTE060",
            "producer": "ScanSoft PDF Create! 4",
            "total_fonts": 3,
            "embedded_fonts": 0,
            "truetype_or_cid_fonts": 3,
            "embedded_tt_or_cid_fonts": 0,
            "unembedded_type1_fonts": 0,
        }
        res_bd = ingest_archive.classify_pdf_metrics(born_digital_trailing)
        self.assertEqual(res_bd["verdict"], "PASS_TIER1A")

        # Identical metrics on an OmniPage scan -> STILL REOCR_TIER2B
        omnipage_trailing = {
            **born_digital_trailing,
            "creator": "",
            "producer": "ScanSoft OmniPage 16",
            "truetype_or_cid_fonts": 0,
            "unembedded_type1_fonts": 3,
        }
        res_omni = ingest_archive.classify_pdf_metrics(omnipage_trailing)
        self.assertEqual(res_omni["verdict"], "REOCR_TIER2B")
        self.assertTrue(any("Empty-page ratio" in r for r in res_omni["reasons"]))

        # Same born-digital Word PDF with 2 INTERIOR blank pages -> STILL REOCR_TIER2B
        interior_pages = [clean_page] * 3 + [""] + [clean_page] * 4 + [""] + [clean_page] * 4
        interior_raw = "\x0c".join(interior_pages) + "\x0c"
        tm_interior = ingest_archive.compute_text_quality_metrics(interior_raw, page_count=13)
        self.assertEqual(tm_interior["trailing_blank_pages"], 0)
        self.assertEqual(tm_interior["interior_empty_pages"], 2)
        self.assertAlmostEqual(tm_interior["interior_empty_page_ratio"], 2 / 13, places=4)
        born_digital_interior = {
            **born_digital_trailing,
            **tm_interior,
        }
        res_interior = ingest_archive.classify_pdf_metrics(born_digital_interior)
        self.assertEqual(res_interior["verdict"], "REOCR_TIER2B")
        self.assertTrue(any("Empty-page ratio" in r for r in res_interior["reasons"]))

    def test_split_editorial_header_wave4_method79_patterns(self) -> None:
        # 1. Lecture 1 Part 1 banner ending with "Recording at 2958AA0E060." (2958ADTE070)
        sample_2958a = (
            "2958ADTE060\n"
            "Beginning of first lecture: bibliography, introductory comments, opening of\n"
            "Introduction. September 6, 1979. Time: 31:57. Recording at 2958AA0E060.\n"
            "? Professor of Divinity at Cambridge in England gave four talks on BBC [on]"
        )
        ed_a, body_a = ingest_archive.split_editorial_header(sample_2958a, "pdf")
        self.assertEqual(len(ed_a), 3)
        self.assertTrue(ed_a[-1].endswith("Recording at 2958AA0E060."))
        self.assertTrue(body_a[0].startswith("? Professor of Divinity"))

        # 2. Lecture 1 Part 2 banner with (TC966_M1A) and "audio 2958BA0E070." (2958BDTE070)
        sample_2958b = (
            "1979 Seminar Boston College Method in Theology (TC966_M1A)\n"
            "This is part 3 of first lecture. Change skew number to 2958BDTE070 and make\n"
            "audio 2958BA0E070.\n"
            "... how to make a chocolate cake always results in a chocolate cake."
        )
        ed_b, body_b = ingest_archive.split_editorial_header(sample_2958b, "pdf")
        self.assertEqual(len(ed_b), 3)
        self.assertEqual(ed_b[-1], "audio 2958BA0E070.")
        self.assertTrue(body_b[0].startswith("... how to make a chocolate cake"))

        # 3. Bracketed tape-shift banner (2962BDTE070)
        sample_2962b = (
            "[Tape shifts to M5A, Lonergan is back to Aristotle.]\n"
            "He said, ‘Not in the vulgar notion of loving yourself’ in the sense of a selfish"
        )
        ed_62b, body_62b = ingest_archive.split_editorial_header(sample_2962b, "pdf")
        self.assertEqual(ed_62b, ["[Tape shifts to M5A, Lonergan is back to Aristotle.]"])
        self.assertTrue(body_62b[0].startswith("He said,"))

        # 4. Parenthetical continuation speaker turn "Lonergan (continuing response from ...)" (2966BDTE070)
        sample_2966b = (
            "2966BDTE070\n"
            "Continuation of Q&A from November 8, 1979\n"
            "Lonergan (continuing response from 2966ADTE070) But he (Voegelin) looks\n"
            "upon taking propositions seriously as a source of logomachy.\n"
            "Question repeated: If so, will the critical realist discern positions?\n"
            "Lonergan: Well, here there are two issues."
        )
        ed_66b, body_66b = ingest_archive.split_editorial_header(sample_2966b, "pdf")
        self.assertEqual(ed_66b, ["2966BDTE070", "Continuation of Q&A from November 8, 1979"])
        self.assertTrue(body_66b[0].startswith("Lonergan (continuing response from 2966ADTE070)"))


class WorkspaceIntegrityTests(unittest.TestCase):
    CANONICAL_REF_RE = re.compile(
        r"\b(cwl-\d{2}-[a-z0-9-]+|method-in-theology-\d{4}|bla-[a-z0-9-]+):L(\d+)(?:-L(\d+))?\b"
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
                if (
                    len(rel_to_repo.parts) >= 2
                    and rel_to_repo.parts[0] == "corpus"
                    and rel_to_repo.parts[1] in ("books", "essays", "lectures", "notes")
                    and not (REPO_ROOT / "corpus" / rel_to_repo.parts[1]).exists()
                ):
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


class Tier2QcWorkflowTests(unittest.TestCase):
    def _build_passing_fixture(
        self,
        tmp_root: pathlib.Path,
        *,
        sku: str,
        corpus_id: str,
        collection: str,
        tier: str,
        body_text: str,
        editorial_header: str = "",
        illegible_count: int = 0,
        notation_conventions: list[str] | None = None,
    ) -> tuple[pathlib.Path, pathlib.Path]:
        """Create a complete, self-consistent synthetic QC workspace ready to pass all 5 gates."""
        from PIL import Image

        raw_pdf_path, _ = qc_tier2.raw_sku_paths(tmp_root, sku)
        raw_pdf_path.parent.mkdir(parents=True, exist_ok=True)
        pdf_bytes = f"%PDF-1.4 synthetic {sku}\n".encode("utf-8")
        raw_pdf_path.write_bytes(pdf_bytes)
        pdf_sha = qc_tier2.sha256_bytes(pdf_bytes)

        sku_dir = qc_tier2.qc_sku_dir(tmp_root, sku)
        raw_pages_dir = sku_dir / "raw_pages"
        working_dir = sku_dir / "working_pages"
        strips_subdir = "strips" if tier == "bla_tier2a_qc" else "bands"
        strips_dir = sku_dir / strips_subdir
        cand_pages_dir = sku_dir / "candidate_pages"
        for d in (raw_pages_dir, working_dir, strips_dir, cand_pages_dir):
            d.mkdir(parents=True, exist_ok=True)

        raw_png = raw_pages_dir / "p-001.png"
        w1_png = working_dir / "p-001-masked-1x.png"
        w2_png = working_dir / "p-001-masked-2x.png"
        strip_name = "p001-h001.png" if tier == "bla_tier2a_qc" else "p-001-b1.png"
        strip_png = strips_dir / strip_name

        Image.new("L", (200, 300), color=255).save(raw_png, format="PNG")
        Image.new("L", (248, 348), color=255).save(w1_png, format="PNG")
        Image.new("L", (448, 648), color=255).save(w2_png, format="PNG")
        Image.new("L", (448, 120), color=255).save(strip_png, format="PNG")

        crop_manifest = {
            "schema_version": 1,
            "sku": sku,
            "raw_pdf_sha256": pdf_sha,
            "created_utc": "2026-12-12T00:00:00Z",
            "pdfinfo": {"creator": "", "producer": "ScanSoft OmniPage 16", "pages": 1},
            "pdffonts_summary": {"total_fonts": 1, "embedded_fonts": 0, "unembedded_type1_fonts": 1, "font_types": ["Type 1"]},
            "geometry_anomalies": [],
            "pages": [
                {
                    "page": 1,
                    "orig_size": [200, 300],
                    "crop_box": [0, 0, 200, 300],
                    "pad_px": 24,
                    "scale_factor": 2,
                    "extraction_mode": "pdfimages_native",
                    "raw_path": "raw_pages/p-001.png",
                    "raw_sha256": qc_tier2.sha256_bytes(raw_png.read_bytes()),
                    "working_1x_path": "working_pages/p-001-masked-1x.png",
                    "working_1x_sha256": qc_tier2.sha256_bytes(w1_png.read_bytes()),
                    "working_2x_path": "working_pages/p-001-masked-2x.png",
                    "working_2x_sha256": qc_tier2.sha256_bytes(w2_png.read_bytes()),
                }
            ],
        }
        crop_sha = qc_tier2._write_json(sku_dir / "crop_manifest.json", crop_manifest)

        metadata = {
            "schema_version": 1,
            "sku": sku,
            "corpus_id": corpus_id,
            "collection": collection,
            "source_tier": tier,
            "title": f"Synthetic Study {sku}",
            "archive_title": f"Synthetic Study {sku}",
            "author_raw": "Lonergan, B.",
            "archivalnum": "A9999",
            "decade": "1970s",
            "date_venue": "1972 typescript (A9999)",
            "edition": f"Bernard Lonergan Archive typescript (A9999; {tier})",
            "languages": ["English"],
            "media_type": "PDF",
            "archive_url": f"https://bernardlonergan.com/archive/{sku.lower()}/",
            "media_url": f"https://media.bernardlonergan.com/media/pdf/{sku}.pdf",
            "cwl_correspondence": "Synthetic test correspondence [not yet locally ingested]",
            "license_status": "copyrighted_local_only",
            "provenance_note": "Original synthetic test provenance note for unit verification.",
            "raw_pdf_sha256": pdf_sha,
            "raw_bytes": len(pdf_bytes),
            "pdf_pages": 1,
            "cached_pdf_reused": True,
            "crop_manifest_sha256": crop_sha,
            "prepared_utc": "2026-12-12T00:00:00Z",
        }
        qc_tier2._write_json(sku_dir / "metadata.json", metadata)

        (cand_pages_dir / "p-001.txt").write_text(body_text, encoding="utf-8")
        (sku_dir / "candidate_body.txt").write_text(body_text, encoding="utf-8")
        if editorial_header:
            (sku_dir / "editorial_header.txt").write_text(editorial_header, encoding="utf-8")

        hotspot_id = "p001-h001" if tier == "bla_tier2a_qc" else "p001-b1"
        hotspot_status = "verified_illegible" if (illegible_count == 1 and tier == "bla_tier2a_qc") else "resolved"
        illegible_entries = (
            [{"hotspot_id": hotspot_id, "page": 1, "reason": "Faded ink confirmed unreadable on raw scan"}]
            if (illegible_count > 0 and hotspot_status != "verified_illegible")
            else []
        )
        ledger = {
            "schema_version": 1,
            "sku": sku,
            "corpus_id": corpus_id,
            "tier": tier,
            "adjudication_mode": "native_multimodal_agent" if tier == "bla_tier2a_qc" else "native_multimodal_agent_banded",
            "raw_pdf_sha256": pdf_sha,
            "crop_manifest_sha256": crop_sha,
            "created_utc": "2026-12-12T00:00:00Z",
            "witness_engines": {
                "primary_embedded": "ScanSoft OmniPage 16",
                "secondary_ocr": "tesseract 5.5.0",
                "adjudication_mode": "native_multimodal_agent" if tier == "bla_tier2a_qc" else "native_multimodal_agent_banded",
            },
            "alignment_summary": {
                "pages": 1,
                "exact_token_agreement": 0.95,
                "norm_token_agreement": 0.98,
                "exact_line_agreement": 0.80,
                "total_lines": 10,
                "agreed_lines": 8,
            },
            "notation_conventions": notation_conventions or [],
            "hotspots": [
                {
                    "id": hotspot_id,
                    "page": 1,
                    "line_hint": 1,
                    "category": "engine_disagreement" if tier == "bla_tier2a_qc" else "band_transcription",
                    "categories": ["engine_disagreement"] if tier == "bla_tier2a_qc" else ["band_transcription"],
                    "strip_path": f"{strips_subdir}/{strip_name}",
                    "strip_sha256": qc_tier2.sha256_bytes(strip_png.read_bytes()),
                    "omni_text": "Loriergan" if tier == "bla_tier2a_qc" else None,
                    "tess_text": "Lonergan" if tier == "bla_tier2a_qc" else None,
                    "tess_1x_text": "Lonergan" if tier == "bla_tier2a_qc" else None,
                    "adjudicated_text": "Lonergan",
                    "resolution": "accepted_tess" if tier == "bla_tier2a_qc" else "transcribed_from_pixels",
                    "status": hotspot_status,
                    "evidence_note": "Verified directly against native 1x and 2x scan pixels.",
                    "adjudicator": "pass1-agent",
                    "adjudicated_utc": "2026-12-12T00:01:00Z",
                    "second_pass_status": "verified",
                    "second_pass_reviewer": "pass2-independent-auditor",
                    "second_pass_utc": "2026-12-12T00:02:00Z",
                }
            ],
            "verified_oov_whitelist": [],
            "verified_headings": [],
            "illegible_spans": illegible_entries,
            "second_pass_audit": {
                "verified": True,
                "reviewer": "pass2-independent-auditor",
                "verified_utc": "2026-12-12T00:02:00Z",
                "hotspots_checked": 1,
                "agreed_lines_spot_checked": 2 if tier == "bla_tier2a_qc" else 0,
                "discrepancies_reopened": 0,
                "notes": "Independent verification against raw_pages/p-001.png complete.",
            },
            "summary": {
                "total_hotspots": 1,
                "resolved_hotspots": 1,
                "unresolved_hotspots": 0,
                "dropped_margin_noise": 0,
                "illegible_spans": illegible_count,
            },
        }
        qc_tier2._write_json(sku_dir / "qc_ledger.json", ledger)
        return sku_dir, raw_pdf_path

    def test_gitignore_ignores_corpus_qc(self) -> None:
        proc = subprocess.run(
            ["git", "check-ignore", "-v", "corpus/_qc/x.png"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("corpus/_qc/", proc.stdout)

    def test_bounded_6pct_dark_band_masking_preserves_interior_ink(self) -> None:
        from PIL import Image, ImageDraw

        w, h = 1000, 1500
        img = Image.new("L", (w, h), color=255)
        draw = ImageDraw.Draw(img)
        # Solid black microfilm shadow bars inside the outer 4% right and 4% bottom margins
        draw.rectangle([w - 40, 0, w - 1, h - 1], fill=0)
        draw.rectangle([0, h - 60, w - 1, h - 1], fill=0)
        # Interior body ink block safely inside [150..850, 150..1350]
        draw.rectangle([150, 150, 850, 180], fill=0)

        masked_1x, masked_2x, crop_box = qc_tier2.mask_dark_border_bands(img, pad_px=24, scale_factor=2)
        x0, y0, x1, y1 = crop_box
        # Right and bottom shadow bars cropped off (<= 6% cap) without touching interior ink at x=850 / y=180
        self.assertEqual(x0, 0)
        self.assertEqual(y0, 0)
        self.assertLessEqual(x1, w - 40)
        self.assertGreaterEqual(x1, w - int(w * 0.06))
        self.assertLessEqual(y1, h - 60)
        self.assertGreaterEqual(y1, h - int(h * 0.06))

        # Verify 1x and 2x dimensions match exact crop + 24px white padding
        cw, ch = x1 - x0, y1 - y0
        self.assertEqual(masked_1x.size, (cw + 48, ch + 48))
        self.assertEqual(masked_2x.size, (cw * 2 + 48, ch * 2 + 48))

        # Outer border of masked_1x is pure white (255) and interior ink remains dark (< 64)
        self.assertEqual(masked_1x.getpixel((masked_1x.width - 5, masked_1x.height // 2)), 255)
        self.assertEqual(masked_1x.getpixel((masked_1x.width // 2, masked_1x.height - 5)), 255)
        self.assertLess(masked_1x.getpixel((24 + 500, 24 + 165)), 64)

    def test_tier2a_dual_witness_diff_and_hotspot_categories(self) -> None:
        omni_page = "\n".join(
            [
                "Insight Revisited by Bernard Loriergan.",
                "Human understanding develops through attentive experience.",
                "The scholastikate method was attempted° in this draft.",
                "47 ' )",
                "When p ⊃ q holds we infer q from p.",
                "The café discussion remained lively.",
            ]
        )
        tess_page = "\n".join(
            [
                "Insight Revisited by Bernard Lonergan.",
                "Human understanding develops through attentive experience.",
                "The scholastikate method was attempted° in this draft.",
                "When p ⊃ q holds we infer q from p.",
                "The café discussion remained lively.",
            ]
        )
        tess_1x = "\n".join(
            [
                "Insight Revisited by Bernard Lonergan.",
                "Human understanding develops through attentive experience.",
            ]
        )

        align, hotspots = qc_tier2.align_and_detect_tier2a_hotspots(
            [omni_page],
            [tess_page],
            [tess_1x],
        )
        self.assertEqual(align["pages"], 1)
        self.assertGreater(align["exact_token_agreement"], 0.80)
        self.assertGreater(align["norm_token_agreement"], 0.85)
        self.assertEqual(align["agreed_lines"], 4)

        all_cats = {cat for h in hotspots for cat in h["categories"]}
        for expected_cat in (
            "engine_disagreement",
            "oov_token",
            "ocr_artifact",
            "non_ascii_symbol",
            "margin_noise_line",
            "math_logic_symbol",
        ):
            self.assertIn(expected_cat, all_cats, f"Missing expected category {expected_cat}")

        # Clean agreed line ("Human understanding develops...") should NOT emit a hotspot
        self.assertFalse(any("attentive experience" in (h["omni_text"] or "") for h in hotspots))
        # Disagreement line captures 1x tie-breaker witness
        dis_h = next(h for h in hotspots if "Loriergan" in (h["omni_text"] or ""))
        self.assertEqual(dis_h["tess_text"], "Insight Revisited by Bernard Lonergan.")
        self.assertEqual(dis_h["tess_1x_text"], "Insight Revisited by Bernard Lonergan.")
        self.assertEqual(dis_h["status"], "unresolved")

    def test_adjudicate_check_and_promote_fail_closed_on_all_gate_violations(self) -> None:
        clean_body = (
            "Human understanding develops through attentive experience, intelligent inquiry, "
            "reasonable judgment, and responsible decision in concrete historical communities.\n"
        ) * 5

        def mutate_and_assert_blocked(mutator, expected_failed_gate: str) -> None:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_root = pathlib.Path(tmp)
                sku = "99001DTE070"
                cid = "bla-99001dte070-synthetic-fail-closed"
                sku_dir, raw_pdf = self._build_passing_fixture(
                    tmp_root,
                    sku=sku,
                    corpus_id=cid,
                    collection="essays",
                    tier="bla_tier2a_qc",
                    body_text=clean_body,
                )
                mutator(sku_dir, raw_pdf)
                manifest_out = tmp_root / "corpus" / "manifests" / "tier2-test.json"
                reg_out = tmp_root / "corpus" / "manifests" / "indexed_works.json"

                ok, report = qc_tier2.promote_sku(sku, tmp_root, manifest_out, reg_out)
                self.assertFalse(ok, f"Expected failure on {expected_failed_gate}")
                self.assertFalse(report["gates"][expected_failed_gate]["passed"], report["gates"][expected_failed_gate])
                # Zero files written on refusal
                self.assertFalse((tmp_root / "corpus" / "essays" / f"{cid}.txt").exists())
                self.assertFalse(manifest_out.exists())
                self.assertFalse(reg_out.exists())

        # 1. Unresolved hotspot
        def m_unresolved(sku_dir: pathlib.Path, _: pathlib.Path) -> None:
            lp = sku_dir / "qc_ledger.json"
            data = json.loads(lp.read_text(encoding="utf-8"))
            data["hotspots"][0]["status"] = "unresolved"
            data["summary"]["resolved_hotspots"] = 0
            data["summary"]["unresolved_hotspots"] = 1
            qc_tier2._write_json(lp, data)

        mutate_and_assert_blocked(m_unresolved, "gate_1_zero_unresolved_hotspots")

        # 2. second_pass_audit.verified == False
        def m_unverified_pass2(sku_dir: pathlib.Path, _: pathlib.Path) -> None:
            lp = sku_dir / "qc_ledger.json"
            data = json.loads(lp.read_text(encoding="utf-8"))
            data["second_pass_audit"]["verified"] = False
            qc_tier2._write_json(lp, data)

        mutate_and_assert_blocked(m_unverified_pass2, "gate_3_independent_second_pass_audit")

        # 3. reviewer == adjudicator
        def m_same_reviewer(sku_dir: pathlib.Path, _: pathlib.Path) -> None:
            lp = sku_dir / "qc_ledger.json"
            data = json.loads(lp.read_text(encoding="utf-8"))
            data["second_pass_audit"]["reviewer"] = "pass1-agent"
            data["hotspots"][0]["second_pass_reviewer"] = "pass1-agent"
            qc_tier2._write_json(lp, data)

        mutate_and_assert_blocked(m_same_reviewer, "gate_3_independent_second_pass_audit")

        # 4. Post-QC artifact_hits > 0
        def m_artifact_hit(sku_dir: pathlib.Path, _: pathlib.Path) -> None:
            (sku_dir / "candidate_body.txt").write_text(
                clean_body + "This was attempted° with a residual OCR artifact.\n",
                encoding="utf-8",
            )

        mutate_and_assert_blocked(m_artifact_hit, "gate_2_clean_post_qc_metrics")

        # 5. [illegible] count mismatch
        def m_illegible_mismatch(sku_dir: pathlib.Path, _: pathlib.Path) -> None:
            (sku_dir / "candidate_body.txt").write_text(
                clean_body + "An unaccounted [illegible] span appeared here.\n",
                encoding="utf-8",
            )

        mutate_and_assert_blocked(m_illegible_mismatch, "gate_4_illegible_span_accounting")

        # 6. Hash drift on raw PDF
        def m_hash_drift(_: pathlib.Path, raw_pdf: pathlib.Path) -> None:
            raw_pdf.write_bytes(raw_pdf.read_bytes() + b"tampered")

        mutate_and_assert_blocked(m_hash_drift, "gate_5_immutable_hash_chain")

    def test_synthetic_promote_tier2a_and_tier2b_index_parity_and_zero_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = pathlib.Path(tmp)
            manifest_out = tmp_root / "corpus" / "manifests" / "tier2-qc-pilot.json"
            reg_out = tmp_root / "corpus" / "manifests" / "indexed_works.json"

            body_2a = (
                "1 First Section\n\n"
                + (
                    "Human understanding develops through attentive experience, intelligent inquiry, "
                    "reasonable judgment, and responsible decision in concrete historical communities. "
                )
                * 4
                + "\n\n2 Second Section\n\n"
                + "Self-appropriation grounds methodological clarity across empirical and human sciences.\n"
            )
            body_2b = (
                "General Character of Mathematical Logic\n\n"
                "If p ⊃ q and p, then q; formal deductive systems isolate symbolic operations "
                "without replacing intelligent insight into concrete empirical problems.\n"
            )

            self._build_passing_fixture(
                tmp_root,
                sku="23640DTE070",
                corpus_id="bla-23640dte070-insight-revisited",
                collection="essays",
                tier="bla_tier2a_qc",
                body_text=body_2a,
            )
            self._build_passing_fixture(
                tmp_root,
                sku="18420DTE050",
                corpus_id="bla-18420dte050-general-character-of-mathematical-logic",
                collection="notes",
                tier="bla_tier2b_reocr_qc",
                body_text=body_2b,
                editorial_header="Archival header note (1957 Boston College)",
                notation_conventions=["Typed horseshoe rendered as Unicode '⊃' matching scan ink"],
            )

            ok_2a, res_2a = qc_tier2.promote_sku("23640DTE070", tmp_root, manifest_out, reg_out)
            self.assertTrue(ok_2a, res_2a)
            ok_2b, res_2b = qc_tier2.promote_sku("18420DTE050", tmp_root, manifest_out, reg_out)
            self.assertTrue(ok_2b, res_2b)

            # Verify Schema v2 indexing parity via index_corpus.load_archival_specs + parse_archival_document
            specs = index_corpus.load_archival_specs(reg_out)
            self.assertEqual(len(specs), 2)
            self.assertEqual({s["source_tier"] for s in specs}, {"bla_tier2a_qc", "bla_tier2b_reocr_qc"})

            for spec in specs:
                txt_path = tmp_root / spec["rel_path"]
                self.assertTrue(txt_path.is_file())
                digest, lines = index_corpus.read_book(txt_path)
                zones, sections = index_corpus.parse_archival_document(lines, spec)
                book_obj = {
                    "book_id": spec["book_id"],
                    "filename": spec["filename"],
                    "rel_path": spec["rel_path"],
                    "collection": spec["collection"],
                    "source_tier": spec["source_tier"],
                    "archive_sku": spec["archive_sku"],
                    "archive_url": spec["archive_url"],
                    "raw_sha256": spec["raw_sha256"],
                    "title": spec["title"],
                    "edition": spec["edition"],
                    "sha256": digest,
                    "total_lines": len(lines),
                    "zones": zones,
                    "sections": sections,
                }
                index_corpus.validate_book_structure(book_obj)
                if spec["source_tier"] == "bla_tier2b_reocr_qc":
                    self.assertEqual([z["name"] for z in zones], ["frontmatter", "editors_preface", "body"])
                    self.assertTrue(any(ln.startswith("Notation Note:") for ln in lines[:20]))
                else:
                    self.assertEqual([z["name"] for z in zones], ["frontmatter", "body"])
                    self.assertEqual([s["id"] for s in sections], ["sec-01", "sec-02"])

            # Verify metadata-only manifest hygiene: zero Doran 2017 descriptions, zero full text/OCR snippets
            manifest_raw = manifest_out.read_text(encoding="utf-8")
            self.assertNotIn("Copyright 2017 by Robert M. Doran", manifest_raw)
            self.assertNotIn("attentive experience", manifest_raw)
            self.assertNotIn("If p ⊃ q", manifest_raw)
            manifest_data = json.loads(manifest_raw)
            self.assertEqual(len(manifest_data["items"]), 2)
            for item in manifest_data["items"]:
                self.assertEqual(item["ingest_status"], "promoted")
                self.assertEqual(item["license_status"], "copyrighted_local_only")
                self.assertTrue(item["qc_summary"]["second_pass_verified"])
                self.assertTrue(set(item.keys()).isdisjoint(qc_tier2.FORBIDDEN_MANIFEST_ITEM_KEYS))


if __name__ == "__main__":
    unittest.main()

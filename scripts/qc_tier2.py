#!/usr/bin/env python3
"""Tier 2A/2B pixel-grounded proofread and re-OCR QC workflow for scanned archive typescripts.

Implements Stages 1–6 and all four CLI subcommands defined in
``docs/TIER2_OCR_QC_WORKFLOW.md``:
  - ``prepare``: polite fetch (or cached raw PDF reuse), scan geometry audit,
    untouched native raster extraction, deterministic 6% dark-band border masking
    (emitting 1x and 2x working rasters), and ``crop_manifest.json`` / ``metadata.json``.
  - ``diff``: Tier 2A dual-witness alignment (OmniPage 16 vs. border-masked Tesseract 5.5.0)
    with deduplicated line-level hotspots & context PNG strips, OR Tier 2B overlapping
    3-band visual prep with non-authoritative OCR hints.
  - ``adjudicate-check``: 5 fail-closed deterministic promotion gates without mutating ``corpus/``.
  - ``promote``: unconditionally re-runs ``adjudicate-check``, writes canonical normalized
    ``.txt`` into gitignored ``corpus/{essays,lectures,notes}/``, upserts metadata-only
    manifest, and merges into ``corpus/manifests/indexed_works.json``.

All working rasters, strips, bands, hints, and ledgers remain strictly under gitignored
``corpus/_qc/bla/<SKU>/``.
"""

from __future__ import annotations

import argparse
import difflib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any

from PIL import Image

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from ingest_archive import (  # noqa: E402
    ARCHIVE_ITEM_BASE,
    ARCHIVE_MEDIA_BASE,
    ARTIFACT_BAD_LIST_PREFIX_RE,
    ARTIFACT_DEGREE_ALPHA_RE,
    ARTIFACT_NUM10_PREFIX_RE,
    ARTIFACT_REPLACEMENT_CHAR_RE,
    ARTIFACT_STRAY_CONTROL_RE,
    EUROPEAN_DIACRITIC_CHARS,
    MIN_REQUEST_INTERVAL_SECONDS,
    MULTILINGUAL_SCHOLARLY_FUNCTION_WORDS,
    SCHOLARLY_EXTRA_WORDS,
    SOLE_LONERGAN_AUTHORS,
    VALID_COLLECTIONS,
    PoliteFetchAbortError,
    PoliteFetcher,
    _evaluate_text_oov,
    check_author_and_provenance,
    compute_text_quality_metrics,
    load_english_wordlist,
    merge_registry,
    parse_pdffonts,
    parse_pdfinfo,
    sha256_bytes,
    slugify_title,
    utc_now_iso,
)

# ---------------------------------------------------------------------------
# Constants & Shared Helpers
# ---------------------------------------------------------------------------

TIER_ALIASES: dict[str, str] = {
    "2a": "bla_tier2a_qc",
    "2b": "bla_tier2b_reocr_qc",
    "bla_tier2a_qc": "bla_tier2a_qc",
    "bla_tier2b_reocr_qc": "bla_tier2b_reocr_qc",
}

VALID_RESOLVED_STATUSES = frozenset(
    {
        "resolved",
        "dropped_margin_noise",
        "verified_illegible",
    }
)

HOTSPOT_CATEGORY_PRIORITY: tuple[str, ...] = (
    "ocr_artifact",
    "margin_noise_line",
    "math_logic_symbol",
    "oov_token",
    "non_ascii_symbol",
    "engine_disagreement",
)

DORAN_COPYRIGHT_SUBSTRINGS = (
    "copyright 2017 by robert m. doran",
    "© copyright 2017",
    "copyright 2017 by robert doran",
)

FORBIDDEN_MANIFEST_ITEM_KEYS = frozenset(
    {
        "description",
        "body",
        "text",
        "raw_text",
        "ocr_text",
        "omni_text",
        "tess_text",
        "hotspots",
        "transcription",
    }
)

ILLEGIBLE_MARKER_RE = re.compile(r"\[illegible\]")
MATH_LOGIC_CHARS_RE = re.compile(r"[⊃≡¬∨∧∀∃⊢∈∉⊂⊆∅≠≤≥↔→⇒⇔∼·~=<>\u2200-\u22FF]")
MATH_LOGIC_SUSPICIOUS_RE = re.compile(
    r"(?:\bv[a-z]{3,}v\b|\b0{2,}[0-9]{2,}\b|\b\d{3,4}[)\]]|\.{1,2}::|::[A-Za-z])"
)
VALID_LIST_LABEL_RE = re.compile(r"^(?:\(?[A-Za-z0-9]{1,2}[.)]|[IVX]{1,4}\.?)$")
ROMAN_PAGE_RE = re.compile(r"^[ivxlcdm]{1,6}$", re.IGNORECASE)


def repo_root() -> pathlib.Path:
    return pathlib.Path(__file__).resolve().parent.parent


def normalize_tier(raw_tier: str) -> str:
    key = raw_tier.strip().lower()
    if key not in TIER_ALIASES:
        raise ValueError(f"Unsupported tier {raw_tier!r}; expected one of 2a, 2b, bla_tier2a_qc, bla_tier2b_reocr_qc")
    return TIER_ALIASES[key]


def qc_sku_dir(root: pathlib.Path, sku: str) -> pathlib.Path:
    return root / "corpus" / "_qc" / "bla" / sku.strip().upper()


def raw_sku_paths(root: pathlib.Path, sku: str) -> tuple[pathlib.Path, pathlib.Path]:
    clean_sku = sku.strip().upper()
    raw_dir = root / "corpus" / "_raw" / "bla"
    return raw_dir / f"{clean_sku}.pdf", raw_dir / f"{clean_sku}.receipt.json"


def _write_json(path: pathlib.Path, payload: Any) -> str:
    rendered = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(rendered, encoding="utf-8")
    return sha256_bytes(rendered.encode("utf-8"))


def _safe_child_path(base_dir: pathlib.Path, rel_path: str) -> pathlib.Path:
    resolved_base = base_dir.resolve()
    candidate = (resolved_base / rel_path).resolve()
    try:
        candidate.relative_to(resolved_base)
    except ValueError as exc:
        raise ValueError(f"Path {rel_path!r} escapes QC directory {base_dir}") from exc
    return candidate


def _get_tool_version(cmd: list[str]) -> str:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        return out[0].strip() if out else ""
    except OSError:
        return ""


# ---------------------------------------------------------------------------
# Stage 1 & 2 — Scan Geometry Audit & Deterministic 6% Dark-Band Masking
# ---------------------------------------------------------------------------


def parse_pdfimages_list(output: str) -> list[dict[str, Any]]:
    """Parse ``pdfimages -list`` output into structured per-image descriptors."""
    entries: list[dict[str, Any]] = []
    started = False
    for raw_line in output.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        if stripped.startswith("---"):
            started = True
            continue
        if not started:
            continue
        parts = stripped.split()
        if len(parts) < 14:
            continue
        try:
            page = int(parts[0])
            num = int(parts[1])
            width = int(parts[3])
            height = int(parts[4])
            comp = int(parts[6])
            bpc = int(parts[7])
            x_ppi = int(parts[12])
            y_ppi = int(parts[13])
        except ValueError:
            continue
        entries.append(
            {
                "page": page,
                "num": num,
                "type": parts[2],
                "width": width,
                "height": height,
                "color": parts[5],
                "comp": comp,
                "bpc": bpc,
                "enc": parts[8],
                "interp": parts[9],
                "object_id": f"{parts[10]} {parts[11]}",
                "x_ppi": x_ppi,
                "y_ppi": y_ppi,
                "size": parts[14] if len(parts) > 14 else "",
                "ratio": parts[15] if len(parts) > 15 else "",
            }
        )
    return entries


def mask_dark_border_bands(
    img: Image.Image,
    *,
    pad_px: int = 24,
    scale_factor: int = 2,
    max_side_frac: float = 0.06,
    max_top_frac: float = 0.05,
    edge_frac: float = 0.015,
    band_dark_threshold: float = 0.25,
    edge_dark_threshold: float = 0.05,
    safety_trim_px: int = 6,
    dark_pixel_cutoff: int = 128,
) -> tuple[Image.Image, Image.Image, list[int]]:
    """Deterministically detect and crop dark microfilm border bands within bounded outer windows.

    Scans strictly within:
      - outer ``max_side_frac`` (6%) left/right/bottom and ``max_top_frac`` (5%) top
        for solid dark shadow bands (``row_dark >= 0.25`` or ``col_dark >= 0.25``), OR
      - outer ``edge_frac`` (1.5%) edge frame streaks (``>= 0.05``).
    Steps past the innermost detected band plus ``safety_trim_px`` (6 px), hard-capped
    at the outer window bound so body text lines are never clipped.

    Returns ``(masked_1x, masked_2x, [x0, y0, x1, y1])`` where both working rasters
    include a clean ``pad_px`` (24 px) white border.
    """
    gray = img.convert("L")
    w, h = gray.size
    if w <= 2 or h <= 2:
        padded_1x = Image.new("L", (w + 2 * pad_px, h + 2 * pad_px), color=255)
        padded_1x.paste(gray, (pad_px, pad_px))
        up = gray.resize((w * scale_factor, h * scale_factor), Image.Resampling.LANCZOS)
        padded_2x = Image.new("L", (up.width + 2 * pad_px, up.height + 2 * pad_px), color=255)
        padded_2x.paste(up, (pad_px, pad_px))
        return padded_1x, padded_2x, [0, 0, w, h]

    # Binary dark map (1 for dark pixel < cutoff, 0 for light) for fast C-level sum()
    lut = [1 if i < dark_pixel_cutoff else 0 for i in range(256)]
    dark_bytes = gray.point(lut).tobytes()

    max_left = int(w * max_side_frac)
    max_right = int(w * max_side_frac)
    max_bottom = int(h * max_side_frac)
    max_top = int(h * max_top_frac)
    edge_x = max(1, int(w * edge_frac))
    edge_y = max(1, int(h * edge_frac))

    # Left margin
    innermost_left = -1
    for x in range(max_left):
        col_dark = sum(dark_bytes[x::w]) / h
        if col_dark >= band_dark_threshold or (x < edge_x and col_dark >= edge_dark_threshold):
            innermost_left = x
    x0 = min(max_left, innermost_left + 1 + safety_trim_px) if innermost_left >= 0 else 0

    # Right margin
    innermost_right = -1
    for d in range(max_right):
        x = w - 1 - d
        col_dark = sum(dark_bytes[x::w]) / h
        if col_dark >= band_dark_threshold or (d < edge_x and col_dark >= edge_dark_threshold):
            innermost_right = d
    trim_r = min(max_right, innermost_right + 1 + safety_trim_px) if innermost_right >= 0 else 0
    x1 = w - trim_r

    # Top margin
    innermost_top = -1
    for y in range(max_top):
        row_start = y * w
        row_dark = sum(dark_bytes[row_start : row_start + w]) / w
        if row_dark >= band_dark_threshold or (y < edge_y and row_dark >= edge_dark_threshold):
            innermost_top = y
    y0 = min(max_top, innermost_top + 1 + safety_trim_px) if innermost_top >= 0 else 0

    # Bottom margin
    innermost_bottom = -1
    for d in range(max_bottom):
        y = h - 1 - d
        row_start = y * w
        row_dark = sum(dark_bytes[row_start : row_start + w]) / w
        if row_dark >= band_dark_threshold or (d < edge_y and row_dark >= edge_dark_threshold):
            innermost_bottom = d
    trim_b = min(max_bottom, innermost_bottom + 1 + safety_trim_px) if innermost_bottom >= 0 else 0
    y1 = h - trim_b

    # Safety fallback if synthetic image is extraordinarily narrow
    if x1 <= x0:
        x0, x1 = 0, w
    if y1 <= y0:
        y0, y1 = 0, h

    cropped = gray.crop((x0, y0, x1, y1))
    cw, ch = cropped.size

    masked_1x = Image.new("L", (cw + 2 * pad_px, ch + 2 * pad_px), color=255)
    masked_1x.paste(cropped, (pad_px, pad_px))

    upscaled = cropped.resize((cw * scale_factor, ch * scale_factor), Image.Resampling.LANCZOS)
    masked_2x = Image.new("L", (upscaled.width + 2 * pad_px, upscaled.height + 2 * pad_px), color=255)
    masked_2x.paste(upscaled, (pad_px, pad_px))

    return masked_1x, masked_2x, [x0, y0, x1, y1]


def _extract_raw_pages(
    pdf_path: pathlib.Path,
    page_count: int,
    images_info: list[dict[str, Any]],
    raw_pages_dir: pathlib.Path,
) -> dict[int, tuple[pathlib.Path, str, list[dict[str, Any]]]]:
    """Extract untouched native page rasters via ``pdfimages -png`` or ``pdftoppm`` fallback."""
    raw_pages_dir.mkdir(parents=True, exist_ok=True)
    by_page: dict[int, list[dict[str, Any]]] = {p: [] for p in range(1, page_count + 1)}
    for entry in images_info:
        if entry["page"] in by_page:
            by_page[entry["page"]].append(entry)

    uniform_single_raster = (
        page_count > 0
        and len(images_info) == page_count
        and all(
            len(by_page[p]) == 1 and by_page[p][0]["type"] == "image"
            for p in range(1, page_count + 1)
        )
    )

    results: dict[int, tuple[pathlib.Path, str, list[dict[str, Any]]]] = {}

    if uniform_single_raster:
        with tempfile.TemporaryDirectory(prefix="pdfimages_") as tmp:
            tmp_dir = pathlib.Path(tmp)
            prefix = tmp_dir / "img"
            subprocess.run(
                ["pdfimages", "-png", str(pdf_path), str(prefix)],
                capture_output=True,
                text=True,
                check=True,
            )
            extracted = sorted(tmp_dir.glob("img-*.png"))
            if len(extracted) == page_count:
                for page_num, src_png in enumerate(extracted, start=1):
                    dst_png = raw_pages_dir / f"p-{page_num:03d}.png"
                    shutil.move(str(src_png), str(dst_png))
                    results[page_num] = (dst_png, "pdfimages_native", by_page[page_num])
                return results

    # Per-page extraction: native pdfimages when page has exactly 1 image & no masks, else pdftoppm 300 DPI
    for page_num in range(1, page_count + 1):
        dst_png = raw_pages_dir / f"p-{page_num:03d}.png"
        page_imgs = by_page.get(page_num, [])
        if len(page_imgs) == 1 and page_imgs[0]["type"] == "image":
            with tempfile.TemporaryDirectory(prefix=f"pdfimg_p{page_num}_") as tmp:
                tmp_dir = pathlib.Path(tmp)
                prefix = tmp_dir / "img"
                subprocess.run(
                    ["pdfimages", "-png", "-f", str(page_num), "-l", str(page_num), str(pdf_path), str(prefix)],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                extracted = sorted(tmp_dir.glob("img-*.png"))
                if len(extracted) == 1:
                    shutil.move(str(extracted[0]), str(dst_png))
                    results[page_num] = (dst_png, "pdfimages_native", page_imgs)
                    continue

        with tempfile.TemporaryDirectory(prefix=f"pdftoppm_p{page_num}_") as tmp:
            tmp_dir = pathlib.Path(tmp)
            prefix = tmp_dir / "page"
            subprocess.run(
                [
                    "pdftoppm",
                    "-png",
                    "-r",
                    "300",
                    "-f",
                    str(page_num),
                    "-l",
                    str(page_num),
                    str(pdf_path),
                    str(prefix),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            rendered = sorted(tmp_dir.glob("page-*.png"))
            if not rendered:
                raise RuntimeError(f"pdftoppm produced no PNG for page {page_num} of {pdf_path}")
            shutil.move(str(rendered[0]), str(dst_png))
            results[page_num] = (dst_png, "pdftoppm_300dpi", page_imgs)

    return results


def cmd_prepare(args: argparse.Namespace, root: pathlib.Path) -> int:
    sku = args.sku.strip().upper()
    source_tier = normalize_tier(args.tier)
    collection = str(args.collection or "notes").strip()
    if collection not in VALID_COLLECTIONS:
        raise ValueError(f"Invalid collection {collection!r}; expected one of {sorted(VALID_COLLECTIONS)}")

    fetcher = PoliteFetcher(min_interval=args.delay)
    record, _ = fetcher.fetch_archive_record(sku)
    author_ok, author_reason = check_author_and_provenance(record)
    if not author_ok:
        raise PermissionError(f"Rejected SKU {sku}: {author_reason}")

    author_raw = str(record.get("author") or "").strip()
    archive_title = str(record.get("title") or "").strip()
    title = str(args.title or archive_title or sku).strip()
    archivalnum = str(record.get("archivalnum") or "").strip()
    decade = str(record.get("decade") or "").strip()
    languages = record.get("language") or []
    if isinstance(languages, str):
        languages = [languages]
    media_type = str(record.get("media_type") or "").strip()
    media_path = str(record.get("media_path") or "").strip()
    archive_url = f"{ARCHIVE_ITEM_BASE}{sku.lower()}/"

    corpus_id = str(args.corpus_id or f"bla-{sku.lower()}-{slugify_title(title)}").strip()
    date_venue = str(args.date_venue or decade or "").strip()
    edition = str(
        args.edition
        or f"Bernard Lonergan Archive typescript ({archivalnum or sku}; Tier 2 QC)"
    ).strip()
    cwl_correspondence = args.cwl.strip() if args.cwl else None
    provenance_note = str(
        args.provenance_note
        or f"Bernard Lonergan Archive scanned typescript ({archivalnum or sku}, {decade or 'undated'}), prepared for pixel-grounded Tier 2 QC."
    ).strip()

    for bad_sub in DORAN_COPYRIGHT_SUBSTRINGS:
        if bad_sub in provenance_note.lower() or bad_sub in edition.lower():
            raise ValueError("Refusing to store Doran copyright catalog description text in provenance metadata.")

    raw_pdf_path, receipt_path = raw_sku_paths(root, sku)
    cached_pdf_reused = False
    media_url: str | None = None

    if raw_pdf_path.is_file() and receipt_path.is_file() and not args.force_fetch:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        pdf_bytes = raw_pdf_path.read_bytes()
        actual_sha = sha256_bytes(pdf_bytes)
        expected_sha = receipt.get("raw_sha256")
        if not expected_sha or expected_sha != actual_sha:
            raise ValueError(
                f"Cached PDF hash mismatch for {sku}: receipt={expected_sha}, disk={actual_sha}. "
                f"Re-run with --force-fetch if the cache was corrupted."
            )
        raw_pdf_sha256 = actual_sha
        media_url = str(receipt.get("url") or "")
        cached_pdf_reused = True
    else:
        if not media_path:
            raise ValueError(f"Archive record for {sku} has no media_path for PDF download")
        media_url, _ = fetcher.resolve_media_url(media_path, media_type)
        pdf_resp = fetcher.request(media_url, method="GET", expect_binary=True)
        pdf_bytes = pdf_resp["body"]
        raw_pdf_sha256 = sha256_bytes(pdf_bytes)
        receipt = {
            "sku": sku,
            "source_mode": "pdf",
            "url": pdf_resp["url"],
            "archive_url": archive_url,
            "retrieved_utc": pdf_resp["retrieved_utc"],
            "http_status": pdf_resp["status"],
            "content_type": pdf_resp["content_type"],
            "etag": pdf_resp["etag"],
            "last_modified": pdf_resp["last_modified"],
            "raw_bytes": len(pdf_bytes),
            "raw_sha256": raw_pdf_sha256,
        }
        raw_pdf_path.parent.mkdir(parents=True, exist_ok=True)
        raw_pdf_path.write_bytes(pdf_bytes)
        _write_json(receipt_path, receipt)
        media_url = pdf_resp["url"]

    # Stage 1 geometry audit
    info_proc = subprocess.run(["pdfinfo", str(raw_pdf_path)], capture_output=True, text=True, check=True)
    fonts_proc = subprocess.run(["pdffonts", str(raw_pdf_path)], capture_output=True, text=True, check=True)
    imgs_proc = subprocess.run(["pdfimages", "-list", str(raw_pdf_path)], capture_output=True, text=True, check=True)

    pdfinfo_data = parse_pdfinfo(info_proc.stdout)
    fonts_data = parse_pdffonts(fonts_proc.stdout)
    images_data = parse_pdfimages_list(imgs_proc.stdout)
    page_count = int(pdfinfo_data.get("pages") or 0)
    if page_count <= 0:
        raise RuntimeError(f"pdfinfo reported {page_count} pages for {raw_pdf_path}")

    sku_qc_dir = qc_sku_dir(root, sku)
    raw_pages_dir = sku_qc_dir / "raw_pages"
    working_pages_dir = sku_qc_dir / "working_pages"
    working_pages_dir.mkdir(parents=True, exist_ok=True)

    # Stage 2 extraction & deterministic 6% dark-band masking
    extracted_pages = _extract_raw_pages(raw_pdf_path, page_count, images_data, raw_pages_dir)

    crop_pages: list[dict[str, Any]] = []
    geometry_anomalies: list[str] = []
    pad_px = 24
    scale_factor = 2

    for page_num in range(1, page_count + 1):
        raw_png_path, extraction_mode, page_imgs = extracted_pages[page_num]
        if extraction_mode != "pdfimages_native":
            geometry_anomalies.append(
                f"Page {page_num}: used {extraction_mode} fallback ({len(page_imgs)} embedded image entries)"
            )
        raw_sha = sha256_bytes(raw_png_path.read_bytes())

        with Image.open(raw_png_path) as raw_img:
            orig_size = [raw_img.width, raw_img.height]
            img_1x, img_2x, crop_box = mask_dark_border_bands(
                raw_img,
                pad_px=pad_px,
                scale_factor=scale_factor,
            )

        w1_rel = f"working_pages/p-{page_num:03d}-masked-1x.png"
        w2_rel = f"working_pages/p-{page_num:03d}-masked-2x.png"
        w1_path = sku_qc_dir / w1_rel
        w2_path = sku_qc_dir / w2_rel
        img_1x.save(w1_path, format="PNG")
        img_2x.save(w2_path, format="PNG")

        w1_sha = sha256_bytes(w1_path.read_bytes())
        w2_sha = sha256_bytes(w2_path.read_bytes())

        crop_pages.append(
            {
                "page": page_num,
                "orig_size": orig_size,
                "crop_box": crop_box,
                "pad_px": pad_px,
                "scale_factor": scale_factor,
                "extraction_mode": extraction_mode,
                "embedded_images": page_imgs,
                "raw_path": f"raw_pages/p-{page_num:03d}.png",
                "raw_sha256": raw_sha,
                "working_1x_path": w1_rel,
                "working_1x_size": [img_1x.width, img_1x.height],
                "working_1x_sha256": w1_sha,
                "working_2x_path": w2_rel,
                "working_2x_size": [img_2x.width, img_2x.height],
                "working_2x_sha256": w2_sha,
            }
        )

    crop_manifest = {
        "schema_version": 1,
        "sku": sku,
        "raw_pdf_sha256": raw_pdf_sha256,
        "created_utc": utc_now_iso(),
        "pdfinfo": {
            "creator": pdfinfo_data.get("creator", ""),
            "producer": pdfinfo_data.get("producer", ""),
            "pages": page_count,
        },
        "pdffonts_summary": {
            "total_fonts": len(fonts_data),
            "embedded_fonts": sum(1 for f in fonts_data if f["emb"]),
            "unembedded_type1_fonts": sum(
                1 for f in fonts_data if (not f["emb"]) and ("type 1" in f["type"].lower())
            ),
            "font_types": sorted({f["type"] for f in fonts_data}),
        },
        "geometry_anomalies": geometry_anomalies,
        "pages": crop_pages,
    }
    crop_manifest_sha = _write_json(sku_qc_dir / "crop_manifest.json", crop_manifest)

    metadata_doc = {
        "schema_version": 1,
        "sku": sku,
        "corpus_id": corpus_id,
        "collection": collection,
        "source_tier": source_tier,
        "title": title,
        "archive_title": archive_title,
        "author_raw": author_raw,
        "archivalnum": archivalnum,
        "decade": decade,
        "date_venue": date_venue,
        "edition": edition,
        "languages": languages,
        "media_type": media_type,
        "archive_url": archive_url,
        "media_url": media_url,
        "cwl_correspondence": cwl_correspondence,
        "license_status": "copyrighted_local_only",
        "provenance_note": provenance_note,
        "raw_pdf_sha256": raw_pdf_sha256,
        "raw_bytes": len(pdf_bytes),
        "pdf_pages": page_count,
        "cached_pdf_reused": cached_pdf_reused,
        "crop_manifest_sha256": crop_manifest_sha,
        "prepared_utc": utc_now_iso(),
    }
    _write_json(sku_qc_dir / "metadata.json", metadata_doc)

    print(
        json.dumps(
            {
                "status": "prepared",
                "sku": sku,
                "corpus_id": corpus_id,
                "source_tier": source_tier,
                "pages": page_count,
                "cached_pdf_reused": cached_pdf_reused,
                "raw_pdf_sha256": raw_pdf_sha256,
                "crop_manifest_sha256": crop_manifest_sha,
                "geometry_anomalies": geometry_anomalies,
                "qc_dir": str(sku_qc_dir),
            },
            indent=2,
        )
    )
    return 0


# ---------------------------------------------------------------------------
# Stage 3 — Dual-Witness Diff (Tier 2A) & Overlapping Band Prep (Tier 2B)
# ---------------------------------------------------------------------------


def _norm_ws(text: str) -> str:
    return " ".join(text.strip().split())


def _norm_alnum_tokens(text: str) -> list[str]:
    out: list[str] = []
    for tok in text.split():
        cleaned = re.sub(r"[^a-z0-9]", "", tok.lower())
        if cleaned:
            out.append(cleaned)
    return out


def _is_margin_noise_line(line: str, page_num: int) -> bool:
    st = line.strip()
    if not st:
        return False
    non_ws = re.sub(r"\s+", "", st)
    if not non_ws:
        return False
    # Exclude valid page numbers near current page
    m_page = re.fullmatch(r"[-–—]?(\d{1,3})[-–—]?", non_ws)
    if m_page and abs(int(m_page.group(1)) - page_num) <= 3:
        return False
    if ROMAN_PAGE_RE.fullmatch(non_ws) and len(non_ws) <= 4:
        return False
    # Exclude standard list / section labels
    if VALID_LIST_LABEL_RE.fullmatch(non_ws):
        return False
    if len(non_ws) <= 4:
        return True
    # Short punctuation/fragment garbage lines with no real word (<= 8 non-ws chars, no 2+ consecutive letters)
    if len(non_ws) <= 8 and not re.search(r"[A-Za-z]{2,}", non_ws):
        return True
    return False


def _has_ocr_artifact(text: str) -> bool:
    if not text:
        return False
    return bool(
        ARTIFACT_DEGREE_ALPHA_RE.search(text)
        or ARTIFACT_BAD_LIST_PREFIX_RE.search(text)
        or ARTIFACT_NUM10_PREFIX_RE.search(text)
        or ARTIFACT_REPLACEMENT_CHAR_RE.search(text)
        or ARTIFACT_STRAY_CONTROL_RE.search(text)
    )


def _has_non_ascii(text: str) -> bool:
    return any(ord(ch) > 127 for ch in text)


def _has_math_logic_symbol(text: str) -> bool:
    if not text:
        return False
    return bool(MATH_LOGIC_CHARS_RE.search(text) or MATH_LOGIC_SUSPICIOUS_RE.search(text))


def _align_replace_block(
    omni_block: list[str],
    tess_block: list[str],
) -> list[tuple[int | None, str, str]]:
    """Pair lines inside a SequenceMatcher replace block by normalized text similarity.

    Returns list of ``(omni_offset_or_none, omni_line, tess_line)``.
    """
    n_o = len(omni_block)
    n_t = len(tess_block)
    if n_o == n_t:
        return [(idx, omni_block[idx], tess_block[idx]) for idx in range(n_o)]

    # Align by normalized lowercase alphanumeric strings first via SequenceMatcher on best matches
    used_t: set[int] = set()
    assigned_t: dict[int, int] = {}

    # Greedy monotonic pairing using similarity scores
    cursor_t = 0
    for i, o_ln in enumerate(omni_block):
        o_key = re.sub(r"[^a-z0-9 ]", "", o_ln.lower())
        best_j: int | None = None
        best_score = 0.0
        for j in range(cursor_t, n_t):
            if j in used_t:
                continue
            t_key = re.sub(r"[^a-z0-9 ]", "", tess_block[j].lower())
            score = difflib.SequenceMatcher(None, o_key, t_key).ratio()
            if score > best_score:
                best_score = score
                best_j = j
        if best_j is not None and best_score >= 0.35:
            assigned_t[i] = best_j
            used_t.add(best_j)
            cursor_t = best_j + 1

    pairs: list[tuple[int | None, str, str]] = []
    emitted_t: set[int] = set()
    next_unmatched_t = 0

    for i, o_ln in enumerate(omni_block):
        if i in assigned_t:
            target_j = assigned_t[i]
            while next_unmatched_t < target_j:
                if next_unmatched_t not in used_t and next_unmatched_t not in emitted_t:
                    pairs.append((None, "", tess_block[next_unmatched_t]))
                    emitted_t.add(next_unmatched_t)
                next_unmatched_t += 1
            pairs.append((i, o_ln, tess_block[target_j]))
            emitted_t.add(target_j)
            next_unmatched_t = max(next_unmatched_t, target_j + 1)
        else:
            # Pair with an immediate unused tess line if available before next matched anchor
            next_anchor_t = n_t
            for k in range(i + 1, n_o):
                if k in assigned_t:
                    next_anchor_t = assigned_t[k]
                    break
            chosen_j = None
            for cand_j in range(next_unmatched_t, next_anchor_t):
                if cand_j not in used_t and cand_j not in emitted_t:
                    chosen_j = cand_j
                    break
            if chosen_j is not None:
                pairs.append((i, o_ln, tess_block[chosen_j]))
                emitted_t.add(chosen_j)
                next_unmatched_t = chosen_j + 1
            else:
                pairs.append((i, o_ln, ""))

    for j in range(n_t):
        if j not in emitted_t:
            pairs.append((None, "", tess_block[j]))

    return pairs


def _match_best_line(target: str, candidates: list[str], approx_idx: int) -> str:
    if not candidates or not target.strip():
        return ""
    t_key = re.sub(r"[^a-z0-9 ]", "", target.lower())
    best_line = ""
    best_score = 0.0
    total = max(1, len(candidates))
    for idx, cand in enumerate(candidates):
        c_key = re.sub(r"[^a-z0-9 ]", "", cand.lower())
        sim = difflib.SequenceMatcher(None, t_key, c_key).ratio()
        dist_penalty = abs(idx - approx_idx) / total * 0.15
        score = sim - dist_penalty
        if score > best_score and sim >= 0.40:
            best_score = score
            best_line = cand
    return best_line


def align_and_detect_tier2a_hotspots(
    omni_pages: list[str],
    tess_2x_pages: list[str],
    tess_1x_pages: list[str] | None = None,
    wordlist: frozenset[str] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Align OmniPage 16 and border-masked Tesseract 5.5.0 per page and emit deduplicated hotspots.

    Importable helper for both ``diff`` CLI and deterministic unit tests.
    """
    if wordlist is None:
        wordlist = load_english_wordlist()

    page_count = max(len(omni_pages), len(tess_2x_pages))
    omni_padded = list(omni_pages) + [""] * (page_count - len(omni_pages))
    tess_padded = list(tess_2x_pages) + [""] * (page_count - len(tess_2x_pages))
    tess_1x_padded = (
        list(tess_1x_pages) + [""] * (page_count - len(tess_1x_pages))
        if tess_1x_pages is not None
        else [""] * page_count
    )

    exact_tok_matched = 0
    exact_tok_total = 0
    norm_tok_matched = 0
    norm_tok_total = 0
    total_omni_lines = 0
    total_tess_lines = 0
    agreed_lines = 0

    hotspots: list[dict[str, Any]] = []

    for page_idx in range(page_count):
        page_num = page_idx + 1
        omni_text = omni_padded[page_idx]
        tess_text = tess_padded[page_idx]
        tess_1x_text = tess_1x_padded[page_idx]

        # Token-level agreement metrics
        o_toks = omni_text.split()
        t_toks = tess_text.split()
        sm_exact = difflib.SequenceMatcher(None, o_toks, t_toks, autojunk=False)
        exact_tok_matched += sum(block.size for block in sm_exact.get_matching_blocks())
        exact_tok_total += len(o_toks) + len(t_toks)

        o_ntoks = _norm_alnum_tokens(omni_text)
        t_ntoks = _norm_alnum_tokens(tess_text)
        sm_norm = difflib.SequenceMatcher(None, o_ntoks, t_ntoks, autojunk=False)
        norm_tok_matched += sum(block.size for block in sm_norm.get_matching_blocks())
        norm_tok_total += len(o_ntoks) + len(t_ntoks)

        # Non-empty normalized lines
        omni_lines = [_norm_ws(ln) for ln in omni_text.splitlines() if ln.strip()]
        tess_lines = [_norm_ws(ln) for ln in tess_text.splitlines() if ln.strip()]
        tess_1x_lines = [_norm_ws(ln) for ln in tess_1x_text.splitlines() if ln.strip()]

        total_omni_lines += len(omni_lines)
        total_tess_lines += len(tess_lines)

        sm_lines = difflib.SequenceMatcher(None, omni_lines, tess_lines, autojunk=False)
        aligned_rows: list[tuple[int, str, str]] = []  # (1-based line_hint, omni_line, tess_line)

        for tag, i1, i2, j1, j2 in sm_lines.get_opcodes():
            if tag == "equal":
                agreed_lines += i2 - i1
                for offset in range(i2 - i1):
                    aligned_rows.append((i1 + offset + 1, omni_lines[i1 + offset], tess_lines[j1 + offset]))
            elif tag == "delete":
                for idx in range(i1, i2):
                    aligned_rows.append((idx + 1, omni_lines[idx], ""))
            elif tag == "insert":
                hint = min(max(1, i1 + 1), max(1, len(omni_lines)))
                for jdx in range(j1, j2):
                    aligned_rows.append((hint, "", tess_lines[jdx]))
            elif tag == "replace":
                paired = _align_replace_block(omni_lines[i1:i2], tess_lines[j1:j2])
                for o_off, o_ln, t_ln in paired:
                    hint = (i1 + o_off + 1) if o_off is not None else min(max(1, i1 + 1), max(1, len(omni_lines)))
                    aligned_rows.append((hint, o_ln, t_ln))

        hotspot_seq = 0
        for line_hint, o_ln, t_ln in aligned_rows:
            cats: list[str] = []
            if o_ln != t_ln:
                cats.append("engine_disagreement")

            # Check OOV tokens on primary line (and tess line if omni empty)
            oov_probe_text = o_ln if o_ln else t_ln
            _, oov_cnt, _, oov_samples = _evaluate_text_oov(oov_probe_text, wordlist, collect_samples=True)
            if oov_cnt > 0:
                cats.append("oov_token")

            if _has_ocr_artifact(o_ln) or _has_ocr_artifact(t_ln):
                cats.append("ocr_artifact")

            if _has_non_ascii(o_ln) or _has_non_ascii(t_ln):
                cats.append("non_ascii_symbol")

            if (o_ln and _is_margin_noise_line(o_ln, page_num)) or (
                not o_ln and t_ln and _is_margin_noise_line(t_ln, page_num)
            ):
                cats.append("margin_noise_line")

            if _has_math_logic_symbol(o_ln) or _has_math_logic_symbol(t_ln):
                cats.append("math_logic_symbol")

            if not cats:
                continue

            hotspot_seq += 1
            ordered_cats = [c for c in HOTSPOT_CATEGORY_PRIORITY if c in cats]
            primary_cat = ordered_cats[0]
            ref_for_1x = o_ln or t_ln
            t1x_ln = _match_best_line(ref_for_1x, tess_1x_lines, line_hint - 1) if tess_1x_lines else ""

            hotspots.append(
                {
                    "id": f"p{page_num:03d}-h{hotspot_seq:03d}",
                    "page": page_num,
                    "line_hint": line_hint,
                    "page_total_lines": max(1, len(omni_lines)),
                    "category": primary_cat,
                    "categories": ordered_cats,
                    "oov_tokens": oov_samples,
                    "strip_path": "",
                    "strip_sha256": "",
                    "omni_text": o_ln,
                    "tess_text": t_ln,
                    "tess_1x_text": t1x_ln,
                    "adjudicated_text": None,
                    "resolution": None,
                    "status": "unresolved",
                    "evidence_note": "",
                    "adjudicator": "",
                    "adjudicated_utc": None,
                    "second_pass_status": "pending",
                    "second_pass_reviewer": "",
                    "second_pass_utc": None,
                }
            )

    exact_tok_agreement = (2.0 * exact_tok_matched / exact_tok_total) if exact_tok_total > 0 else 1.0
    norm_tok_agreement = (2.0 * norm_tok_matched / norm_tok_total) if norm_tok_total > 0 else 1.0
    total_lines_both = total_omni_lines + total_tess_lines
    exact_line_agreement = (2.0 * agreed_lines / total_lines_both) if total_lines_both > 0 else 1.0

    alignment_summary = {
        "pages": page_count,
        "exact_token_agreement": round(exact_tok_agreement, 4),
        "norm_token_agreement": round(norm_tok_agreement, 4),
        "exact_line_agreement": round(exact_line_agreement, 4),
        "total_lines": total_omni_lines,
        "agreed_lines": agreed_lines,
    }
    return alignment_summary, hotspots


def _run_tesseract_text(img_path: pathlib.Path, dpi: int) -> str:
    proc = subprocess.run(
        [
            "tesseract",
            str(img_path),
            "stdout",
            "-l",
            "eng",
            "--oem",
            "1",
            "--psm",
            "3",
            "--dpi",
            str(dpi),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout


def _run_tesseract_tsv_lines(img_path: pathlib.Path, dpi: int = 300) -> list[dict[str, Any]]:
    """Run Tesseract TSV output and aggregate word bounding boxes into ordered line boxes."""
    proc = subprocess.run(
        [
            "tesseract",
            str(img_path),
            "stdout",
            "-l",
            "eng",
            "--oem",
            "1",
            "--psm",
            "3",
            "--dpi",
            str(dpi),
            "tsv",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    lines_map: dict[tuple[int, int, int], dict[str, Any]] = {}
    order: list[tuple[int, int, int]] = []
    for raw in proc.stdout.splitlines()[1:]:
        cols = raw.split("\t")
        if len(cols) < 12:
            continue
        try:
            level = int(cols[0])
            block_num = int(cols[2])
            par_num = int(cols[3])
            line_num = int(cols[4])
            left = int(cols[6])
            top = int(cols[7])
            width = int(cols[8])
            height = int(cols[9])
        except ValueError:
            continue
        word = cols[11].strip()
        if level != 5 or not word or width <= 0 or height <= 0:
            continue
        key = (block_num, par_num, line_num)
        right = left + width
        bottom = top + height
        if key not in lines_map:
            order.append(key)
            lines_map[key] = {
                "left": left,
                "top": top,
                "right": right,
                "bottom": bottom,
                "words": [word],
            }
        else:
            rec = lines_map[key]
            rec["left"] = min(rec["left"], left)
            rec["top"] = min(rec["top"], top)
            rec["right"] = max(rec["right"], right)
            rec["bottom"] = max(rec["bottom"], bottom)
            rec["words"].append(word)

    line_boxes: list[dict[str, Any]] = []
    for key in order:
        rec = lines_map[key]
        line_boxes.append(
            {
                "left": rec["left"],
                "top": rec["top"],
                "right": rec["right"],
                "bottom": rec["bottom"],
                "text": " ".join(rec["words"]),
            }
        )
    line_boxes.sort(key=lambda b: (b["top"], b["left"]))
    return line_boxes


def _slice_hotspot_strip(
    working_2x_img: Image.Image,
    tsv_lines: list[dict[str, Any]],
    hotspot: dict[str, Any],
    out_path: pathlib.Path,
) -> str:
    """Slice a generous horizontal context strip (±1 line vertically, full width) from working_2x."""
    w, h = working_2x_img.size
    query_text = hotspot.get("tess_text") or hotspot.get("omni_text") or ""
    q_key = re.sub(r"[^a-z0-9 ]", "", query_text.lower())
    line_hint = int(hotspot.get("line_hint") or 1)
    total_lines = max(1, int(hotspot.get("page_total_lines") or len(tsv_lines) or 1))
    expected_frac = (line_hint - 0.5) / total_lines

    matched_idx: int | None = None
    best_score = 0.0
    if q_key and tsv_lines:
        for idx, box in enumerate(tsv_lines):
            b_key = re.sub(r"[^a-z0-9 ]", "", box["text"].lower())
            if not b_key:
                continue
            sim = difflib.SequenceMatcher(None, q_key, b_key).ratio()
            box_frac = ((box["top"] + box["bottom"]) / 2.0) / max(1, h)
            score = sim - abs(box_frac - expected_frac) * 0.25
            if sim >= 0.42 and score > best_score:
                best_score = score
                matched_idx = idx

    if matched_idx is not None:
        box = tsv_lines[matched_idx]
        line_h = max(24, box["bottom"] - box["top"])
        if matched_idx > 0:
            prev_top = tsv_lines[matched_idx - 1]["top"]
            y0 = min(box["top"] - int(line_h * 0.6), prev_top - 12)
            # Cap expansion if previous line is far away (e.g., paragraph gap)
            y0 = max(y0, box["top"] - int(line_h * 3.0))
        else:
            y0 = box["top"] - int(line_h * 1.5)

        if matched_idx + 1 < len(tsv_lines):
            next_bot = tsv_lines[matched_idx + 1]["bottom"]
            y1 = max(box["bottom"] + int(line_h * 0.6), next_bot + 12)
            y1 = min(y1, box["bottom"] + int(line_h * 3.0))
        else:
            y1 = box["bottom"] + int(line_h * 1.5)
    else:
        center_y = int(expected_frac * h)
        est_line_h = max(48, int(h / max(12, total_lines)))
        band_half = max(90, int(est_line_h * 1.8))
        y0 = center_y - band_half
        y1 = center_y + band_half

    y0 = max(0, min(h - 1, int(y0)))
    y1 = max(y0 + 1, min(h, int(y1)))

    strip = working_2x_img.crop((0, y0, w, y1))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    strip.save(out_path, format="PNG")
    return sha256_bytes(out_path.read_bytes())


def _split_pdftotext_pages(raw_text: str, page_count: int) -> list[str]:
    pages = raw_text.split("\x0c")
    if len(pages) > page_count and pages[-1].strip() == "":
        pages = pages[:-1]
    if len(pages) < page_count:
        pages.extend([""] * (page_count - len(pages)))
    return pages[:page_count]


def _compute_ledger_summary(hotspots: list[dict[str, Any]], illegible_spans_field: list[Any] | None = None) -> dict[str, int]:
    total = len(hotspots)
    resolved = sum(1 for h in hotspots if h.get("status") in VALID_RESOLVED_STATUSES)
    unresolved = total - resolved
    dropped = sum(1 for h in hotspots if h.get("status") == "dropped_margin_noise")
    verified_illegible_hotspots = sum(1 for h in hotspots if h.get("status") == "verified_illegible")
    explicit_spans = len(illegible_spans_field) if isinstance(illegible_spans_field, list) else 0
    illegible_count = max(verified_illegible_hotspots, explicit_spans)
    return {
        "total_hotspots": total,
        "resolved_hotspots": resolved,
        "unresolved_hotspots": unresolved,
        "dropped_margin_noise": dropped,
        "illegible_spans": illegible_count,
    }


def cmd_diff(args: argparse.Namespace, root: pathlib.Path) -> int:
    sku = args.sku.strip().upper()
    sku_qc_dir = qc_sku_dir(root, sku)
    meta_path = sku_qc_dir / "metadata.json"
    crop_path = sku_qc_dir / "crop_manifest.json"
    if not meta_path.is_file() or not crop_path.is_file():
        raise FileNotFoundError(
            f"Missing metadata.json or crop_manifest.json in {sku_qc_dir}. Run 'prepare --sku {sku}' first."
        )

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    crop_bytes = crop_path.read_bytes()
    crop_manifest_sha = sha256_bytes(crop_bytes)
    crop = json.loads(crop_bytes.decode("utf-8"))

    raw_pdf_path, _ = raw_sku_paths(root, sku)
    if not raw_pdf_path.is_file():
        raise FileNotFoundError(f"Missing raw PDF: {raw_pdf_path}")
    actual_pdf_sha = sha256_bytes(raw_pdf_path.read_bytes())
    if actual_pdf_sha != crop.get("raw_pdf_sha256"):
        raise ValueError(
            f"Raw PDF hash drift for {sku}: disk={actual_pdf_sha}, crop_manifest={crop.get('raw_pdf_sha256')}"
        )

    source_tier = meta["source_tier"]
    pages_spec = crop["pages"]
    page_count = len(pages_spec)

    # Extract OmniPage embedded text via pdftotext
    omni_proc = subprocess.run(["pdftotext", str(raw_pdf_path), "-"], capture_output=True, text=True, check=True)
    omni_pages = _split_pdftotext_pages(omni_proc.stdout, page_count)

    pdftotext_ver = _get_tool_version(["pdftotext", "-v"])
    tess_ver = _get_tool_version(["tesseract", "--version"])
    producer = (crop.get("pdfinfo") or {}).get("producer") or "Embedded OCR"

    candidate_pages_dir = sku_qc_dir / "candidate_pages"
    candidate_pages_dir.mkdir(parents=True, exist_ok=True)

    if source_tier == "bla_tier2a_qc":
        strips_dir = sku_qc_dir / "strips"
        strips_dir.mkdir(parents=True, exist_ok=True)

        tess_2x_pages: list[str] = []
        tess_1x_pages: list[str] = []
        tsv_by_page: dict[int, list[dict[str, Any]]] = {}

        for p_spec in pages_spec:
            p_num = int(p_spec["page"])
            w2_path = sku_qc_dir / p_spec["working_2x_path"]
            w1_path = sku_qc_dir / p_spec["working_1x_path"]
            tess_2x_pages.append(_run_tesseract_text(w2_path, dpi=300))
            tess_1x_pages.append(_run_tesseract_text(w1_path, dpi=150))
            tsv_by_page[p_num] = _run_tesseract_tsv_lines(w2_path, dpi=300)

        wordlist = load_english_wordlist()
        alignment_summary, hotspots = align_and_detect_tier2a_hotspots(
            omni_pages,
            tess_2x_pages,
            tess_1x_pages,
            wordlist=wordlist,
        )

        # Slice context PNG strips for every hotspot from working_2x images
        page_spec_map = {int(p["page"]): p for p in pages_spec}
        hotspots_by_page: dict[int, list[dict[str, Any]]] = {}
        for h in hotspots:
            hotspots_by_page.setdefault(int(h["page"]), []).append(h)

        for p_num, p_hotspots in hotspots_by_page.items():
            w2_path = sku_qc_dir / page_spec_map[p_num]["working_2x_path"]
            with Image.open(w2_path) as w2_img:
                for h in p_hotspots:
                    strip_rel = f"strips/{h['id']}.png"
                    strip_sha = _slice_hotspot_strip(
                        w2_img,
                        tsv_by_page.get(p_num, []),
                        h,
                        sku_qc_dir / strip_rel,
                    )
                    h["strip_path"] = strip_rel
                    h["strip_sha256"] = strip_sha

        # Remove internal-only helper field before serializing
        for h in hotspots:
            h.pop("page_total_lines", None)

        # Write per-page initial drafts & assembled candidate_body.txt
        cleaned_page_drafts: list[str] = []
        for idx, o_page in enumerate(omni_pages, start=1):
            lines = [ln.rstrip() for ln in o_page.replace("\r\n", "\n").replace("\r", "\n").splitlines()]
            while lines and not lines[0].strip():
                lines.pop(0)
            while lines and not lines[-1].strip():
                lines.pop()
            draft_text = "\n".join(lines)
            (candidate_pages_dir / f"p-{idx:03d}.txt").write_text(
                draft_text + ("\n" if draft_text else ""),
                encoding="utf-8",
            )
            if draft_text:
                cleaned_page_drafts.append(draft_text)

        (sku_qc_dir / "candidate_body.txt").write_text(
            "\n\n".join(cleaned_page_drafts) + ("\n" if cleaned_page_drafts else ""),
            encoding="utf-8",
        )

        ledger = {
            "schema_version": 1,
            "sku": sku,
            "corpus_id": meta["corpus_id"],
            "tier": "bla_tier2a_qc",
            "adjudication_mode": "native_multimodal_agent",
            "raw_pdf_sha256": actual_pdf_sha,
            "crop_manifest_sha256": crop_manifest_sha,
            "created_utc": utc_now_iso(),
            "witness_engines": {
                "primary_embedded": f"{producer} ({pdftotext_ver or 'pdftotext'})",
                "secondary_ocr": f"{tess_ver or 'tesseract'} (-l eng --oem 1 --psm 3 --dpi 300 on 6%-masked 2x LANCZOS)",
                "tiebreaker_ocr": f"{tess_ver or 'tesseract'} (-l eng --oem 1 --psm 3 --dpi 150 on 6%-masked 1x native)",
                "adjudication_mode": "native_multimodal_agent",
            },
            "alignment_summary": alignment_summary,
            "notation_conventions": [],
            "hotspots": hotspots,
            "verified_oov_whitelist": [],
            "verified_headings": [],
            "illegible_spans": [],
            "second_pass_audit": {
                "verified": False,
                "reviewer": "",
                "verified_utc": None,
                "hotspots_checked": 0,
                "agreed_lines_spot_checked": 0,
                "discrepancies_reopened": 0,
                "notes": "",
            },
            "summary": _compute_ledger_summary(hotspots, []),
        }
        ledger_sha = _write_json(sku_qc_dir / "qc_ledger.json", ledger)

        cat_counts: dict[str, int] = {}
        for h in hotspots:
            c = h["category"]
            cat_counts[c] = cat_counts.get(c, 0) + 1

        print(
            json.dumps(
                {
                    "status": "diffed",
                    "sku": sku,
                    "tier": "bla_tier2a_qc",
                    "alignment_summary": alignment_summary,
                    "total_hotspots": len(hotspots),
                    "hotspots_by_primary_category": cat_counts,
                    "qc_ledger_sha256": ledger_sha,
                },
                indent=2,
            )
        )
        return 0

    if source_tier == "bla_tier2b_reocr_qc":
        bands_dir = sku_qc_dir / "bands"
        hints_dir = sku_qc_dir / "ocr_hints"
        bands_dir.mkdir(parents=True, exist_ok=True)
        hints_dir.mkdir(parents=True, exist_ok=True)

        tess_2x_pages = []
        band_hotspots: list[dict[str, Any]] = []
        full_hint_parts: list[str] = [
            "# NON-AUTHORITATIVE OCR HINTS (TIER 2B)",
            "# Treat OmniPage 16 and Tesseract 5.5.0 outputs strictly as non-authoritative hints.",
            "# Transcribe every line and mathematical logic symbol directly from bands/ and raw_pages/ pixels.",
            "",
        ]

        # 3 overlapping horizontal bands: [0.00, 0.42], [0.29, 0.71], [0.58, 1.00]
        # Each band is 42% of page height with 13% vertical overlap across adjacent bands.
        band_fractions = ((0.00, 0.42), (0.29, 0.71), (0.58, 1.00))

        for idx, p_spec in enumerate(pages_spec):
            p_num = int(p_spec["page"])
            w2_path = sku_qc_dir / p_spec["working_2x_path"]
            tess_text = _run_tesseract_text(w2_path, dpi=300)
            tess_2x_pages.append(tess_text)
            omni_text = omni_pages[idx] if idx < len(omni_pages) else ""

            with Image.open(w2_path) as w2_img:
                w, h = w2_img.size
                for b_idx, (f0, f1) in enumerate(band_fractions, start=1):
                    y0 = int(round(f0 * h))
                    y1 = int(round(f1 * h)) if b_idx < len(band_fractions) else h
                    band_rel = f"bands/p-{p_num:03d}-b{b_idx}.png"
                    band_path = sku_qc_dir / band_rel
                    band_crop = w2_img.crop((0, y0, w, y1))
                    band_crop.save(band_path, format="PNG")
                    band_sha = sha256_bytes(band_path.read_bytes())
                    band_hotspots.append(
                        {
                            "id": f"p{p_num:03d}-b{b_idx}",
                            "page": p_num,
                            "band": b_idx,
                            "line_hint": b_idx,
                            "band_box": [0, y0, w, y1],
                            "category": "band_transcription",
                            "categories": ["band_transcription"],
                            "strip_path": band_rel,
                            "strip_sha256": band_sha,
                            "omni_text": None,
                            "tess_text": None,
                            "tess_1x_text": None,
                            "adjudicated_text": None,
                            "resolution": None,
                            "status": "unresolved",
                            "evidence_note": "",
                            "adjudicator": "",
                            "adjudicated_utc": None,
                            "second_pass_status": "pending",
                            "second_pass_reviewer": "",
                            "second_pass_utc": None,
                        }
                    )

            hint_block = (
                f"=== PAGE {p_num} (NON-AUTHORITATIVE OCR HINTS — VERIFY AGAINST BANDS/RAW PIXELS) ===\n\n"
                f"--- [NON-AUTHORITATIVE HINT: Embedded {producer} / pdftotext] ---\n"
                f"{omni_text.strip()}\n\n"
                f"--- [NON-AUTHORITATIVE HINT: Cropped 2x Tesseract 5.5.0] ---\n"
                f"{tess_text.strip()}\n"
            )
            (hints_dir / f"p-{p_num:03d}-hints.txt").write_text(hint_block, encoding="utf-8")
            full_hint_parts.append(hint_block)
            # Initialize empty candidate page draft (never pre-populate degraded OCR as base truth)
            (candidate_pages_dir / f"p-{p_num:03d}.txt").write_text("", encoding="utf-8")

        (hints_dir / "full-nonauthoritative-hints.txt").write_text(
            "\n".join(full_hint_parts),
            encoding="utf-8",
        )
        (sku_qc_dir / "candidate_body.txt").write_text("", encoding="utf-8")

        # Diagnostic alignment summary between the two non-authoritative hint engines
        alignment_summary, _ = align_and_detect_tier2a_hotspots(
            omni_pages,
            tess_2x_pages,
            wordlist=load_english_wordlist(),
        )

        ledger = {
            "schema_version": 1,
            "sku": sku,
            "corpus_id": meta["corpus_id"],
            "tier": "bla_tier2b_reocr_qc",
            "adjudication_mode": "native_multimodal_agent_banded",
            "raw_pdf_sha256": actual_pdf_sha,
            "crop_manifest_sha256": crop_manifest_sha,
            "created_utc": utc_now_iso(),
            "witness_engines": {
                "primary_embedded": f"{producer} ({pdftotext_ver or 'pdftotext'}) [non-authoritative hint only]",
                "secondary_ocr": f"{tess_ver or 'tesseract'} (-l eng --oem 1 --psm 3 --dpi 300 on 6%-masked 2x LANCZOS) [non-authoritative hint only]",
                "adjudication_mode": "native_multimodal_agent_banded",
            },
            "alignment_summary": alignment_summary,
            "notation_conventions": [],
            "hotspots": band_hotspots,
            "verified_oov_whitelist": [],
            "verified_headings": [],
            "illegible_spans": [],
            "second_pass_audit": {
                "verified": False,
                "reviewer": "",
                "verified_utc": None,
                "hotspots_checked": 0,
                "agreed_lines_spot_checked": 0,
                "discrepancies_reopened": 0,
                "notes": "",
            },
            "summary": _compute_ledger_summary(band_hotspots, []),
        }
        ledger_sha = _write_json(sku_qc_dir / "qc_ledger.json", ledger)

        print(
            json.dumps(
                {
                    "status": "diffed",
                    "sku": sku,
                    "tier": "bla_tier2b_reocr_qc",
                    "pages": page_count,
                    "total_bands": len(band_hotspots),
                    "bands_per_page": len(band_fractions),
                    "hint_alignment_summary": alignment_summary,
                    "qc_ledger_sha256": ledger_sha,
                },
                indent=2,
            )
        )
        return 0

    raise ValueError(f"Unsupported source_tier in metadata.json: {source_tier!r}")


# ---------------------------------------------------------------------------
# Stage 5 — Mandatory Independent Second-Pass Audit & Deterministic Gates
# ---------------------------------------------------------------------------


def evaluate_adjudication_gates(
    qc_dir: pathlib.Path,
    raw_pdf_path: pathlib.Path,
    *,
    allow_high_illegible_rationale: str | None = None,
    wordlist: frozenset[str] | None = None,
) -> dict[str, Any]:
    """Evaluate all 5 fail-closed promotion gates without mutating ``corpus/``.

    Returns a machine-readable JSON-serializable report dict with ``passed: bool``.
    """
    ledger_path = qc_dir / "qc_ledger.json"
    crop_path = qc_dir / "crop_manifest.json"
    body_path = qc_dir / "candidate_body.txt"

    gates: dict[str, dict[str, Any]] = {
        "gate_1_zero_unresolved_hotspots": {"passed": False, "errors": [], "details": {}},
        "gate_2_clean_post_qc_metrics": {"passed": False, "errors": [], "details": {}},
        "gate_3_independent_second_pass_audit": {"passed": False, "errors": [], "details": {}},
        "gate_4_illegible_span_accounting": {"passed": False, "errors": [], "details": {}},
        "gate_5_immutable_hash_chain": {"passed": False, "errors": [], "details": {}},
    }

    if not ledger_path.is_file():
        for g in gates.values():
            g["errors"].append(f"Missing qc_ledger.json at {ledger_path}")
        return {"passed": False, "sku": qc_dir.name, "tier": None, "qc_ledger_sha256": None, "gates": gates}

    ledger_bytes = ledger_path.read_bytes()
    qc_ledger_sha = sha256_bytes(ledger_bytes)
    try:
        ledger = json.loads(ledger_bytes.decode("utf-8"))
    except json.JSONDecodeError as exc:
        for g in gates.values():
            g["errors"].append(f"Invalid JSON in qc_ledger.json: {exc}")
        return {"passed": False, "sku": qc_dir.name, "tier": None, "qc_ledger_sha256": qc_ledger_sha, "gates": gates}

    sku = str(ledger.get("sku") or qc_dir.name)
    tier = str(ledger.get("tier") or "")
    hotspots = ledger.get("hotspots")
    summary = ledger.get("summary") or {}

    # ------------------------------------------------------------------
    # Gate 1: Zero Unresolved Hotspots
    # ------------------------------------------------------------------
    g1 = gates["gate_1_zero_unresolved_hotspots"]
    if not isinstance(hotspots, list):
        g1["errors"].append("qc_ledger.hotspots must be a list")
        hotspots = []
    if tier == "bla_tier2b_reocr_qc" and len(hotspots) == 0:
        g1["errors"].append("Tier 2B ledger must contain at least one band_transcription hotspot")

    recomputed_resolved = 0
    recomputed_unresolved = 0
    recomputed_dropped = 0
    verified_illegible_ids: list[str] = []
    hotspot_by_id: dict[str, dict[str, Any]] = {}

    for idx, h in enumerate(hotspots):
        if not isinstance(h, dict):
            g1["errors"].append(f"Hotspot index {idx} is not an object")
            recomputed_unresolved += 1
            continue
        hid = str(h.get("id") or f"index-{idx}")
        if hid in hotspot_by_id:
            g1["errors"].append(f"Duplicate hotspot id {hid!r}")
        hotspot_by_id[hid] = h

        status = h.get("status")
        if status in VALID_RESOLVED_STATUSES:
            recomputed_resolved += 1
            if status == "dropped_margin_noise":
                recomputed_dropped += 1
            elif status == "verified_illegible":
                verified_illegible_ids.append(hid)
        else:
            recomputed_unresolved += 1
            g1["errors"].append(f"Hotspot {hid}: unresolved or invalid status {status!r}")

        if not str(h.get("evidence_note") or "").strip():
            g1["errors"].append(f"Hotspot {hid}: missing non-empty evidence_note")
        if not str(h.get("adjudicator") or "").strip():
            g1["errors"].append(f"Hotspot {hid}: missing non-empty adjudicator")

        strip_rel = str(h.get("strip_path") or "").strip()
        strip_sha = str(h.get("strip_sha256") or "").strip()
        if not strip_rel or not strip_sha:
            g1["errors"].append(f"Hotspot {hid}: missing strip_path or strip_sha256")
        else:
            try:
                strip_abs = _safe_child_path(qc_dir, strip_rel)
                if not strip_abs.is_file():
                    g1["errors"].append(f"Hotspot {hid}: missing strip file {strip_rel}")
                else:
                    disk_sha = sha256_bytes(strip_abs.read_bytes())
                    if disk_sha != strip_sha:
                        g1["errors"].append(
                            f"Hotspot {hid}: strip_sha256 mismatch (ledger={strip_sha}, disk={disk_sha})"
                        )
            except ValueError as exc:
                g1["errors"].append(f"Hotspot {hid}: {exc}")

    if summary.get("total_hotspots") != len(hotspots):
        g1["errors"].append(
            f"summary.total_hotspots ({summary.get('total_hotspots')}) != recomputed ({len(hotspots)})"
        )
    if summary.get("resolved_hotspots") != recomputed_resolved:
        g1["errors"].append(
            f"summary.resolved_hotspots ({summary.get('resolved_hotspots')}) != recomputed ({recomputed_resolved})"
        )
    if summary.get("unresolved_hotspots") != recomputed_unresolved or recomputed_unresolved != 0:
        g1["errors"].append(
            f"unresolved_hotspots must be 0 (summary={summary.get('unresolved_hotspots')}, recomputed={recomputed_unresolved})"
        )
    if summary.get("dropped_margin_noise") != recomputed_dropped:
        g1["errors"].append(
            f"summary.dropped_margin_noise ({summary.get('dropped_margin_noise')}) != recomputed ({recomputed_dropped})"
        )

    g1["details"] = {
        "total_hotspots": len(hotspots),
        "resolved_hotspots": recomputed_resolved,
        "unresolved_hotspots": recomputed_unresolved,
        "dropped_margin_noise": recomputed_dropped,
    }
    g1["passed"] = len(g1["errors"]) == 0

    # ------------------------------------------------------------------
    # Gate 2: Clean Post-QC Text Metrics
    # ------------------------------------------------------------------
    g2 = gates["gate_2_clean_post_qc_metrics"]
    body_text = ""
    post_qc_metrics: dict[str, Any] | None = None

    if not body_path.is_file():
        g2["errors"].append(f"Missing candidate_body.txt at {body_path}")
    else:
        body_text = body_path.read_text(encoding="utf-8")
        if not body_text.strip():
            g2["errors"].append("candidate_body.txt is empty")
        else:
            # Verify no provenance header or separator lines inside candidate_body.txt
            for ln_no, ln in enumerate(body_text.splitlines(), start=1):
                st = ln.strip()
                if st == "[Archival Provenance]":
                    g2["errors"].append(f"candidate_body.txt L{ln_no} contains forbidden '[Archival Provenance]' line")
                elif st == "---":
                    g2["errors"].append(f"candidate_body.txt L{ln_no} contains forbidden '---' separator line")

            base_wordlist = wordlist if wordlist is not None else load_english_wordlist()
            wl_entries = ledger.get("verified_oov_whitelist", [])
            extra_tokens: set[str] = set()
            if not isinstance(wl_entries, list):
                g2["errors"].append("verified_oov_whitelist must be a list")
            else:
                for i, item in enumerate(wl_entries):
                    if not isinstance(item, dict):
                        g2["errors"].append(f"verified_oov_whitelist[{i}] must be an object")
                        continue
                    tok = str(item.get("token") or "").strip().lower()
                    reason = str(item.get("reason") or "").strip()
                    if not tok or not reason:
                        g2["errors"].append(f"verified_oov_whitelist[{i}] requires non-empty token and reason")
                        continue
                    extra_tokens.add(tok)

            verified_headings_raw = ledger.get("verified_headings", [])
            verified_heading_lines: set[str] = set()
            if not isinstance(verified_headings_raw, list):
                g2["errors"].append("verified_headings must be a list")
            else:
                for i, item in enumerate(verified_headings_raw):
                    if not isinstance(item, dict):
                        g2["errors"].append(f"verified_headings[{i}] must be an object")
                        continue
                    h_line = str(item.get("line") or item.get("heading") or "").strip()
                    reason = str(item.get("reason") or "").strip()
                    if not h_line or not reason:
                        g2["errors"].append(f"verified_headings[{i}] requires non-empty line/heading and reason")
                        continue
                    verified_heading_lines.add(h_line)

            extended_wordlist = base_wordlist | frozenset(extra_tokens)
            pages_count = int((ledger.get("alignment_summary") or {}).get("pages") or 1)
            post_qc_metrics = compute_text_quality_metrics(
                body_text,
                page_count=pages_count,
                wordlist=extended_wordlist,
            )

            # If candidate_pages/ exists and is populated, compute page-level median OOV across pages
            # so legitimate multilingual quotations on one page can be evaluated cleanly.
            cand_pages_dir = qc_dir / "candidate_pages"
            if cand_pages_dir.is_dir():
                cand_page_files = sorted(cand_pages_dir.glob("p-*.txt"))
                cand_page_texts = [p.read_text(encoding="utf-8") for p in cand_page_files]
                if cand_page_texts and any(t.strip() for t in cand_page_texts):
                    paged_metrics = compute_text_quality_metrics(
                        "\x0c".join(cand_page_texts),
                        page_count=len(cand_page_texts),
                        wordlist=extended_wordlist,
                    )
                    post_qc_metrics["median_page_oov_rate"] = paged_metrics["median_page_oov_rate"]

            if post_qc_metrics["artifact_hits"] != 0:
                g2["errors"].append(
                    f"Post-QC artifact_hits must be 0 (got {post_qc_metrics['artifact_hits']}: "
                    f"{post_qc_metrics['artifact_breakdown']})"
                )

            # Check num10_prefix lines against verified_headings
            unverified_num10: list[str] = []
            for ln in body_text.splitlines():
                if ARTIFACT_NUM10_PREFIX_RE.match(ln):
                    if ln.strip() not in verified_heading_lines:
                        unverified_num10.append(ln.strip())
            if unverified_num10:
                g2["errors"].append(
                    f"Unverified num10_prefix line(s) not listed in verified_headings: {unverified_num10}"
                )

            oov_rate = float(post_qc_metrics["oov_rate"])
            median_oov = float(post_qc_metrics["median_page_oov_rate"])
            multi_share = float(post_qc_metrics["multilingual_oov_share"])
            multilingual_clean = oov_rate <= 0.20 and median_oov < 0.03 and multi_share >= 0.15
            if not (oov_rate < 0.03 or multilingual_clean):
                g2["errors"].append(
                    f"Post-QC OOV rate {oov_rate:.4f} >= 0.03 and does not satisfy multilingual quotation clean rule "
                    f"(median_page_oov={median_oov:.4f}, multilingual_share={multi_share:.4f}, "
                    f"samples={post_qc_metrics['sample_oov'][:10]})"
                )

            g2["details"] = {
                "oov_rate": oov_rate,
                "median_page_oov_rate": median_oov,
                "multilingual_oov_share": multi_share,
                "artifact_hits": post_qc_metrics["artifact_hits"],
                "num10_prefix_hits": post_qc_metrics["artifact_breakdown"]["num10_prefix"],
                "evaluated_words": post_qc_metrics["evaluated_words"],
                "oov_words": post_qc_metrics["oov_words"],
                "sample_oov": post_qc_metrics["sample_oov"][:10],
            }

    g2["passed"] = len(g2["errors"]) == 0

    # ------------------------------------------------------------------
    # Gate 3: Independent Second-Pass Audit
    # ------------------------------------------------------------------
    g3 = gates["gate_3_independent_second_pass_audit"]
    audit = ledger.get("second_pass_audit")
    if not isinstance(audit, dict):
        g3["errors"].append("Missing second_pass_audit object")
    else:
        verified = audit.get("verified")
        reviewer = str(audit.get("reviewer") or "").strip()
        discrepancies = audit.get("discrepancies_reopened")
        hotspots_checked = int(audit.get("hotspots_checked") or 0)
        agreed_spot = int(audit.get("agreed_lines_spot_checked") or 0)

        if verified is not True:
            g3["errors"].append(f"second_pass_audit.verified must be boolean true (got {verified!r})")
        if not reviewer:
            g3["errors"].append("second_pass_audit.reviewer must be non-empty")

        adjudicators = {
            str(h.get("adjudicator") or "").strip()
            for h in hotspots
            if isinstance(h, dict) and str(h.get("adjudicator") or "").strip()
        }
        if reviewer and reviewer in adjudicators:
            g3["errors"].append(
                f"second_pass_audit.reviewer ({reviewer!r}) must be distinct from all hotspot adjudicators ({sorted(adjudicators)})"
            )
        if discrepancies != 0:
            g3["errors"].append(
                f"second_pass_audit.discrepancies_reopened must be 0 (got {discrepancies!r})"
            )
        if hotspots_checked < len(hotspots):
            g3["errors"].append(
                f"second_pass_audit.hotspots_checked ({hotspots_checked}) < total hotspots ({len(hotspots)})"
            )

        for idx, h in enumerate(hotspots):
            if not isinstance(h, dict):
                continue
            hid = str(h.get("id") or f"index-{idx}")
            if h.get("second_pass_status") != "verified":
                g3["errors"].append(f"Hotspot {hid}: second_pass_status must be 'verified' (got {h.get('second_pass_status')!r})")
            if reviewer and str(h.get("second_pass_reviewer") or "").strip() != reviewer:
                g3["errors"].append(
                    f"Hotspot {hid}: second_pass_reviewer ({h.get('second_pass_reviewer')!r}) != audit reviewer ({reviewer!r})"
                )

        min_spot_required = 0
        if tier == "bla_tier2a_qc":
            agreed_total = int((ledger.get("alignment_summary") or {}).get("agreed_lines") or 0)
            min_spot_required = max(1, int(0.10 * agreed_total))
            if agreed_spot < min_spot_required:
                g3["errors"].append(
                    f"Tier 2A agreed_lines_spot_checked ({agreed_spot}) < required minimum ({min_spot_required})"
                )

        g3["details"] = {
            "verified": verified is True,
            "reviewer": reviewer,
            "adjudicators": sorted(adjudicators),
            "hotspots_checked": hotspots_checked,
            "agreed_lines_spot_checked": agreed_spot,
            "min_agreed_lines_spot_checked": min_spot_required,
            "discrepancies_reopened": discrepancies,
        }

    g3["passed"] = len(g3["errors"]) == 0

    # ------------------------------------------------------------------
    # Gate 4: Explicit [illegible] Span Accounting
    # ------------------------------------------------------------------
    g4 = gates["gate_4_illegible_span_accounting"]
    body_illegible_count = len(ILLEGIBLE_MARKER_RE.findall(body_text)) if body_text else 0
    total_words = len(body_text.split()) if body_text else 0
    illegible_ratio = (body_illegible_count / total_words) if total_words > 0 else 0.0
    summary_illegible = summary.get("illegible_spans")

    if summary_illegible != body_illegible_count:
        g4["errors"].append(
            f"summary.illegible_spans ({summary_illegible}) != literal [illegible] count in candidate_body.txt ({body_illegible_count})"
        )

    ledger_illegible_spans = ledger.get("illegible_spans", [])
    if not isinstance(ledger_illegible_spans, list):
        g4["errors"].append("qc_ledger.illegible_spans must be a list")
        ledger_illegible_spans = []

    if body_illegible_count == 0:
        if len(verified_illegible_ids) != 0:
            g4["errors"].append(
                f"Found {len(verified_illegible_ids)} verified_illegible hotspot(s) in ledger but 0 [illegible] markers in candidate_body.txt"
            )
        if len(ledger_illegible_spans) != 0:
            g4["errors"].append(
                f"Found {len(ledger_illegible_spans)} illegible_spans entries in ledger but 0 [illegible] markers in candidate_body.txt"
            )
    else:
        hotspot_link_ok = len(verified_illegible_ids) == body_illegible_count
        explicit_link_ok = False
        if len(ledger_illegible_spans) == body_illegible_count:
            all_valid = True
            for i, sp in enumerate(ledger_illegible_spans):
                if not isinstance(sp, dict):
                    g4["errors"].append(f"illegible_spans[{i}] must be an object")
                    all_valid = False
                    continue
                hid = str(sp.get("hotspot_id") or "").strip()
                reason = str(sp.get("reason") or "").strip()
                if not hid or hid not in hotspot_by_id:
                    g4["errors"].append(f"illegible_spans[{i}] references unknown hotspot_id {hid!r}")
                    all_valid = False
                elif hotspot_by_id[hid].get("status") not in VALID_RESOLVED_STATUSES:
                    g4["errors"].append(f"illegible_spans[{i}] hotspot {hid!r} is not resolved")
                    all_valid = False
                if not reason:
                    g4["errors"].append(f"illegible_spans[{i}] requires non-empty reason")
                    all_valid = False
            explicit_link_ok = all_valid

        if not (hotspot_link_ok or explicit_link_ok):
            g4["errors"].append(
                f"Illegible span linkage mismatch: body has {body_illegible_count} [illegible] marker(s), "
                f"verified_illegible hotspots={len(verified_illegible_ids)}, illegible_spans entries={len(ledger_illegible_spans)}"
            )

    if body_illegible_count > 0 and illegible_ratio >= 0.01:
        if not (allow_high_illegible_rationale and allow_high_illegible_rationale.strip()):
            g4["errors"].append(
                f"Illegible span ratio {illegible_ratio:.4%} >= 1.0% ({body_illegible_count}/{total_words} words); "
                f"pass --allow-high-illegible-rationale with an explicit scholarly justification to override."
            )

    g4["details"] = {
        "body_illegible_count": body_illegible_count,
        "summary_illegible_spans": summary_illegible,
        "verified_illegible_hotspots": len(verified_illegible_ids),
        "explicit_illegible_span_entries": len(ledger_illegible_spans),
        "total_words": total_words,
        "illegible_ratio": round(illegible_ratio, 6),
        "high_illegible_override_used": bool(
            body_illegible_count > 0 and illegible_ratio >= 0.01 and allow_high_illegible_rationale
        ),
    }
    g4["passed"] = len(g4["errors"]) == 0

    # ------------------------------------------------------------------
    # Gate 5: Immutable SHA-256 Hash Chain
    # ------------------------------------------------------------------
    g5 = gates["gate_5_immutable_hash_chain"]
    if not raw_pdf_path.is_file():
        g5["errors"].append(f"Missing raw PDF at {raw_pdf_path}")
        disk_pdf_sha = None
    else:
        disk_pdf_sha = sha256_bytes(raw_pdf_path.read_bytes())
        if disk_pdf_sha != ledger.get("raw_pdf_sha256"):
            g5["errors"].append(
                f"Raw PDF SHA-256 drift vs qc_ledger.json (disk={disk_pdf_sha}, ledger={ledger.get('raw_pdf_sha256')})"
            )

    if not crop_path.is_file():
        g5["errors"].append(f"Missing crop_manifest.json at {crop_path}")
        disk_crop_sha = None
    else:
        crop_bytes = crop_path.read_bytes()
        disk_crop_sha = sha256_bytes(crop_bytes)
        if disk_crop_sha != ledger.get("crop_manifest_sha256"):
            g5["errors"].append(
                f"crop_manifest.json SHA-256 drift vs qc_ledger.json (disk={disk_crop_sha}, ledger={ledger.get('crop_manifest_sha256')})"
            )
        try:
            crop_doc = json.loads(crop_bytes.decode("utf-8"))
        except json.JSONDecodeError as exc:
            g5["errors"].append(f"Invalid JSON in crop_manifest.json: {exc}")
            crop_doc = None

        if isinstance(crop_doc, dict):
            if disk_pdf_sha and crop_doc.get("raw_pdf_sha256") != disk_pdf_sha:
                g5["errors"].append(
                    f"Raw PDF SHA-256 drift vs crop_manifest.json (disk={disk_pdf_sha}, crop={crop_doc.get('raw_pdf_sha256')})"
                )
            for p_entry in crop_doc.get("pages", []):
                p_num = p_entry.get("page")
                for path_key, sha_key in (
                    ("raw_path", "raw_sha256"),
                    ("working_1x_path", "working_1x_sha256"),
                    ("working_2x_path", "working_2x_sha256"),
                ):
                    rel = p_entry.get(path_key)
                    expected = p_entry.get(sha_key)
                    if not rel or not expected:
                        g5["errors"].append(f"crop_manifest page {p_num}: missing {path_key} or {sha_key}")
                        continue
                    try:
                        abs_p = _safe_child_path(qc_dir, str(rel))
                        if not abs_p.is_file():
                            g5["errors"].append(f"crop_manifest page {p_num}: missing file {rel}")
                        else:
                            actual = sha256_bytes(abs_p.read_bytes())
                            if actual != expected:
                                g5["errors"].append(
                                    f"crop_manifest page {p_num} {rel}: SHA-256 drift (disk={actual}, manifest={expected})"
                                )
                    except ValueError as exc:
                        g5["errors"].append(f"crop_manifest page {p_num}: {exc}")

    g5["details"] = {
        "raw_pdf_sha256": disk_pdf_sha,
        "crop_manifest_sha256": disk_crop_sha,
        "qc_ledger_sha256": qc_ledger_sha,
    }
    g5["passed"] = len(g5["errors"]) == 0

    all_passed = all(g["passed"] for g in gates.values())
    return {
        "passed": all_passed,
        "sku": sku,
        "tier": tier,
        "qc_ledger_sha256": qc_ledger_sha,
        "post_qc_metrics": post_qc_metrics,
        "gates": gates,
    }


def cmd_adjudicate_check(args: argparse.Namespace, root: pathlib.Path) -> int:
    sku = args.sku.strip().upper()
    sku_qc_dir = qc_sku_dir(root, sku)
    raw_pdf_path, _ = raw_sku_paths(root, sku)
    report = evaluate_adjudication_gates(
        sku_qc_dir,
        raw_pdf_path,
        allow_high_illegible_rationale=args.allow_high_illegible_rationale,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["passed"] else 1


# ---------------------------------------------------------------------------
# Stage 6 — Canonical Normalization, Zero-Leak Manifest & Registry Promotion
# ---------------------------------------------------------------------------


def build_tier2_normalized_document(
    *,
    corpus_id: str,
    title: str,
    sku: str,
    author_raw: str,
    archivalnum: str,
    decade: str,
    date_venue: str,
    archive_url: str,
    media_url: str | None,
    source_tier: str,
    raw_sha256: str,
    qc_method: str,
    qc_ledger_sha256: str,
    unresolved_illegible_spans: int,
    notation_conventions: list[str] | None,
    cwl_correspondence: str | None,
    editorial_lines: list[str],
    body_text: str,
) -> str:
    """Emit canonical normalized plain text compatible with ``index_corpus.parse_archival_document``."""
    header_lines = [
        "[Archival Provenance]",
        f"Work: {title}",
        f"Author: Bernard Lonergan (Archive author field: {author_raw})",
        f"Corpus ID: {corpus_id}",
        f"Archive SKU: {sku}",
        f"Archival Ref: {archivalnum or '(unspecified)'}",
        f"Date / Venue: {date_venue or decade or '(unspecified)'}",
        f"Archive URL: {archive_url}",
        f"Media URL: {media_url or '(unspecified)'}",
        "Source Mode: pdf_ocr_qc",
        f"Source Tier: {source_tier}",
        f"Raw SHA-256: {raw_sha256}",
        f"QC Method: {qc_method}",
        f"QC Ledger SHA-256: {qc_ledger_sha256}",
        f"Unresolved Illegible Spans: {unresolved_illegible_spans}",
    ]
    if notation_conventions:
        cleaned_notes = [str(n).strip() for n in notation_conventions if str(n).strip()]
        if cleaned_notes:
            header_lines.append(f"Notation Note: {'; '.join(cleaned_notes)}")
    if cwl_correspondence:
        header_lines.append(f"CWL Correspondence: {cwl_correspondence}")

    out_parts: list[str] = ["\n".join(header_lines)]

    if editorial_lines:
        ed_block = "\n".join(editorial_lines).strip()
        if ed_block:
            out_parts.append("[Editorial / Transcriber Header]\n" + ed_block)

    body_block = body_text.strip()
    return "\n\n".join(out_parts) + "\n---\n" + body_block + "\n"


def _validate_zero_leak_manifest(manifest_doc: dict[str, Any]) -> None:
    for item in manifest_doc.get("items", []):
        forbidden = set(item.keys()) & FORBIDDEN_MANIFEST_ITEM_KEYS
        if forbidden:
            raise ValueError(f"Manifest item {item.get('sku')} contains forbidden text/description keys: {sorted(forbidden)}")
    serialized_low = json.dumps(manifest_doc, ensure_ascii=False).lower()
    for bad_sub in DORAN_COPYRIGHT_SUBSTRINGS:
        if bad_sub in serialized_low:
            raise ValueError(f"Manifest failed zero-leak copyright check: found {bad_sub!r}")


def promote_sku(
    sku: str,
    root: pathlib.Path,
    manifest_path: pathlib.Path,
    registry_path: pathlib.Path,
    *,
    allow_high_illegible_rationale: str | None = None,
    wordlist: frozenset[str] | None = None,
) -> tuple[bool, dict[str, Any]]:
    """Run Stage 5 gate check unconditionally; if all 5 pass, execute Stage 6 promotion."""
    clean_sku = sku.strip().upper()
    sku_qc_dir = qc_sku_dir(root, clean_sku)
    raw_pdf_path, _ = raw_sku_paths(root, clean_sku)

    gate_report = evaluate_adjudication_gates(
        sku_qc_dir,
        raw_pdf_path,
        allow_high_illegible_rationale=allow_high_illegible_rationale,
        wordlist=wordlist,
    )
    if not gate_report["passed"]:
        return False, gate_report

    meta_path = sku_qc_dir / "metadata.json"
    ledger_path = sku_qc_dir / "qc_ledger.json"
    body_path = sku_qc_dir / "candidate_body.txt"
    editorial_path = sku_qc_dir / "editorial_header.txt"

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    body_text = body_path.read_text(encoding="utf-8")
    editorial_lines = (
        editorial_path.read_text(encoding="utf-8").splitlines()
        if editorial_path.is_file() and editorial_path.read_text(encoding="utf-8").strip()
        else []
    )

    collection = str(meta["collection"]).strip()
    if collection not in VALID_COLLECTIONS:
        raise ValueError(f"Invalid collection {collection!r} in metadata.json")
    source_tier = normalize_tier(meta["source_tier"])
    corpus_id = str(meta["corpus_id"]).strip()

    adjudication_mode = str(
        ledger.get("adjudication_mode")
        or (ledger.get("witness_engines") or {}).get("adjudication_mode")
        or "native_multimodal_agent"
    ).strip()
    if source_tier == "bla_tier2a_qc":
        qc_method = "dual-witness-omnipage16-tesseract550+pixel-adjudication+independent-pass2"
    else:
        qc_method = f"banded-visual-transcription({adjudication_mode})+independent-pass2"

    summary = ledger.get("summary") or {}
    align = ledger.get("alignment_summary") or {}
    post_qc = gate_report.get("post_qc_metrics") or {}
    qc_ledger_sha = str(gate_report["qc_ledger_sha256"])

    normalized = build_tier2_normalized_document(
        corpus_id=corpus_id,
        title=str(meta["title"]),
        sku=clean_sku,
        author_raw=str(meta.get("author_raw") or ""),
        archivalnum=str(meta.get("archivalnum") or ""),
        decade=str(meta.get("decade") or ""),
        date_venue=str(meta.get("date_venue") or ""),
        archive_url=str(meta["archive_url"]),
        media_url=meta.get("media_url"),
        source_tier=source_tier,
        raw_sha256=str(ledger["raw_pdf_sha256"]),
        qc_method=qc_method,
        qc_ledger_sha256=qc_ledger_sha,
        unresolved_illegible_spans=int(summary.get("illegible_spans") or 0),
        notation_conventions=ledger.get("notation_conventions") or [],
        cwl_correspondence=meta.get("cwl_correspondence"),
        editorial_lines=editorial_lines,
        body_text=body_text,
    )

    norm_bytes = normalized.encode("utf-8")
    text_sha256 = sha256_bytes(norm_bytes)
    rel_path = f"corpus/{collection}/{corpus_id}.txt"
    out_txt_path = root / rel_path

    # Build metadata-only manifest item (strictly following docs/TIER2_OCR_QC_WORKFLOW.md §3 Stage 6)
    manifest_item: dict[str, Any] = {
        "sku": clean_sku,
        "corpus_id": corpus_id,
        "collection": collection,
        "title": str(meta["title"]),
        "author_raw": str(meta.get("author_raw") or ""),
        "archivalnum": str(meta.get("archivalnum") or ""),
        "date_venue": str(meta.get("date_venue") or ""),
        "archive_url": str(meta["archive_url"]),
        "media_url": meta.get("media_url"),
        "source_tier": source_tier,
        "cwl_correspondence": meta.get("cwl_correspondence"),
        "license_status": "copyrighted_local_only",
        "provenance_note": str(meta.get("provenance_note") or ""),
        "raw_sha256": str(ledger["raw_pdf_sha256"]),
        "crop_manifest_sha256": str(ledger["crop_manifest_sha256"]),
        "qc_ledger_sha256": qc_ledger_sha,
        "text_sha256": text_sha256,
        "qc_summary": {
            "pages": int(align.get("pages") or meta.get("pdf_pages") or 0),
            "exact_token_agreement": align.get("exact_token_agreement"),
            "norm_token_agreement": align.get("norm_token_agreement"),
            "exact_line_agreement": align.get("exact_line_agreement"),
            "total_hotspots": int(summary.get("total_hotspots") or 0),
            "resolved_hotspots": int(summary.get("resolved_hotspots") or 0),
            "dropped_margin_noise": int(summary.get("dropped_margin_noise") or 0),
            "illegible_spans": int(summary.get("illegible_spans") or 0),
            "post_qc_oov_rate": post_qc.get("oov_rate"),
            "post_qc_artifact_hits": post_qc.get("artifact_hits"),
            "second_pass_verified": True,
        },
        "ingest_status": "promoted",
    }

    existing_items: list[dict[str, Any]] = []
    if manifest_path.is_file():
        loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict) and isinstance(loaded.get("items"), list):
            existing_items = loaded["items"]

    by_sku: dict[str, dict[str, Any]] = {str(it["sku"]).upper(): it for it in existing_items}
    order: list[str] = [str(it["sku"]).upper() for it in existing_items]
    if clean_sku not in by_sku:
        order.append(clean_sku)
    by_sku[clean_sku] = manifest_item

    manifest_doc = {
        "schema_version": 1,
        "wave": manifest_path.stem,
        "generated_utc": utc_now_iso(),
        "policy": {
            "sole_lonergan_allowlist": sorted(SOLE_LONERGAN_AUTHORS),
            "public_repo_rule": "Metadata only; full texts, raw PDFs, and corpus/_qc/ working artifacts are strictly gitignored.",
        },
        "items": [by_sku[s] for s in order],
    }

    # Validate zero-leak copyright & text rules BEFORE writing any files
    _validate_zero_leak_manifest(manifest_doc)

    # Write promoted .txt, manifest, and registry
    out_txt_path.parent.mkdir(parents=True, exist_ok=True)
    out_txt_path.write_bytes(norm_bytes)
    _write_json(manifest_path, manifest_doc)

    registry_entry = {
        "book_id": corpus_id,
        "filename": f"{corpus_id}.txt",
        "rel_path": rel_path,
        "collection": collection,
        "title": str(meta["title"]),
        "edition": str(meta.get("edition") or f"Bernard Lonergan Archive ({meta.get('archivalnum') or clean_sku})"),
        "source_tier": source_tier,
        "archive_sku": clean_sku,
        "archive_url": str(meta["archive_url"]),
        "raw_sha256": str(ledger["raw_pdf_sha256"]),
        "parser": "archival_document",
    }
    registry_doc = merge_registry(registry_path, [registry_entry])
    _write_json(registry_path, registry_doc)

    result = {
        "status": "promoted",
        "sku": clean_sku,
        "corpus_id": corpus_id,
        "source_tier": source_tier,
        "rel_path": rel_path,
        "text_sha256": text_sha256,
        "qc_ledger_sha256": qc_ledger_sha,
        "manifest": str(manifest_path),
        "registry": str(registry_path),
        "next_steps": [
            "python3 scripts/index_corpus.py --write",
            "python3 scripts/index_corpus.py --check",
            f"python3 scripts/cite.py verify-ref {corpus_id}:L<start>-L<end> --body-only",
            "python3 -m unittest discover -s tests",
        ],
    }
    return True, result


def cmd_promote(args: argparse.Namespace, root: pathlib.Path) -> int:
    ok, payload = promote_sku(
        args.sku,
        root,
        args.manifest,
        args.registry,
        allow_high_illegible_rationale=args.allow_high_illegible_rationale,
    )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# CLI Argument Parser & Entrypoint
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    root = repo_root()
    parser = argparse.ArgumentParser(
        description="Tier 2A/2B pixel-grounded proofread and re-OCR QC workflow CLI."
    )
    parser.add_argument(
        "--root",
        type=pathlib.Path,
        default=root,
        help="Repository root directory (default: auto-detected workspace root).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # prepare
    p_prep = sub.add_parser(
        "prepare",
        help="Stage 1–2: polite fetch (or reuse raw cache), geometry audit, raster extraction, and 6%% dark-band masking.",
    )
    p_prep.add_argument("--sku", required=True, help="Bernard Lonergan Archive SKU (e.g., 23640DTE070).")
    p_prep.add_argument("--tier", required=True, choices=("2a", "2b", "bla_tier2a_qc", "bla_tier2b_reocr_qc"), help="QC track (2a or 2b).")
    p_prep.add_argument("--corpus-id", help="Canonical corpus work ID (e.g., bla-23640dte070-insight-revisited).")
    p_prep.add_argument("--collection", default="notes", choices=sorted(VALID_COLLECTIONS), help="Target corpus collection.")
    p_prep.add_argument("--title", help="Override work title.")
    p_prep.add_argument("--date-venue", help="Date / venue string.")
    p_prep.add_argument("--edition", help="Edition provenance label.")
    p_prep.add_argument("--cwl", help="Published CWL correspondence note (tag uningested works explicitly).")
    p_prep.add_argument("--provenance-note", help="Concise original provenance note (never copy Doran 2017 descriptions).")
    p_prep.add_argument(
        "--delay",
        type=float,
        default=MIN_REQUEST_INTERVAL_SECONDS,
        help=f"Minimum delay in seconds between HTTP requests (>= {MIN_REQUEST_INTERVAL_SECONDS}).",
    )
    p_prep.add_argument("--force-fetch", action="store_true", help="Re-download raw PDF even if cached.")

    # diff
    p_diff = sub.add_parser(
        "diff",
        help="Stage 3: run Tier 2A dual-witness diff + strip slicing OR Tier 2B 3-band visual prep + hints.",
    )
    p_diff.add_argument("--sku", required=True, help="Archive SKU prepared under corpus/_qc/bla/<SKU>/.")

    # adjudicate-check
    p_chk = sub.add_parser(
        "adjudicate-check",
        help="Stage 5: validate all 5 fail-closed promotion gates without mutating corpus/.",
    )
    p_chk.add_argument("--sku", required=True, help="Archive SKU under corpus/_qc/bla/<SKU>/.")
    p_chk.add_argument(
        "--allow-high-illegible-rationale",
        default=None,
        help="Explicit scholarly rationale permitting >= 1.0%% [illegible] span ratio.",
    )

    # promote
    p_prom = sub.add_parser(
        "promote",
        help="Stage 6: re-run adjudicate-check and promote verified text into corpus/ + metadata-only manifest + registry.",
    )
    p_prom.add_argument("--sku", required=True, help="Archive SKU under corpus/_qc/bla/<SKU>/.")
    p_prom.add_argument("--manifest", type=pathlib.Path, required=True, help="Output metadata-only manifest JSON path.")
    p_prom.add_argument(
        "--registry",
        type=pathlib.Path,
        default=root / "corpus" / "manifests" / "indexed_works.json",
        help="Declarative archival works registry JSON path.",
    )
    p_prom.add_argument(
        "--allow-high-illegible-rationale",
        default=None,
        help="Explicit scholarly rationale permitting >= 1.0%% [illegible] span ratio.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = args.root.resolve()

    try:
        if args.command == "prepare":
            return cmd_prepare(args, root)
        if args.command == "diff":
            return cmd_diff(args, root)
        if args.command == "adjudicate-check":
            return cmd_adjudicate_check(args, root)
        if args.command == "promote":
            return cmd_promote(args, root)
        parser.error(f"Unknown command: {args.command}")
        return 2
    except PoliteFetchAbortError as exc:
        print(f"ABORTED (polite fetch guardrail): {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

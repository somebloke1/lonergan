#!/usr/bin/env python3
"""Respectful, gated ingestion pipeline for Bernard Lonergan Archive primary texts.

Implements the 5-stage pipeline defined in docs/ARCHIVE_INGESTION_STRATEGY.md:
  1. Strict sole-Lonergan author & provenance filtering
  2. Polite single-threaded fetching (>= 1.5s spacing, hard-stop on 401/403/429/CAPTCHA)
     into gitignored corpus/_raw/bla/
  3. Deterministic quality-gate classification for PDFs (pdfinfo + pdffonts + pdftotext
     + English dictionary OOV + OmniPage artifact checks) and inline HTML transcriptions
  4. Deterministic plain-text normalization (PASS_TIER1A ONLY) with explicit
     frontmatter / editors_preface / body separation into gitignored
     corpus/{essays,lectures,notes}/
  5. Metadata-only Git-trackable manifest and indexed_works.json registry outputs
     (zero full texts and zero copied Robert Doran descriptions)

Standard library + Poppler CLI (pdfinfo, pdffonts, pdftotext) + /usr/share/dict/words.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import pathlib
import re
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

ARCHIVE_SEARCH_URL = "https://search.bernardlonergan.com/archive3/_search"
ARCHIVE_MEDIA_BASE = "https://media.bernardlonergan.com/media/"
ARCHIVE_ITEM_BASE = "https://bernardlonergan.com/archive/"

USER_AGENT = (
    "LonerganWorkspaceResearchBot/1.0 "
    "(private scholarly citation study; polite single-threaded >=1.5s spacing)"
)
MIN_REQUEST_INTERVAL_SECONDS = 1.5
REQUEST_TIMEOUT_SECONDS = 30

SOLE_LONERGAN_AUTHORS = frozenset(
    {
        "Lonergan, B.",
        "B. Lonergan",
        "Bernard Lonergan",
        "Lonergan, B",
    }
)

VALID_COLLECTIONS = frozenset({"essays", "lectures", "notes"})

BORN_DIGITAL_PRODUCER_RE = re.compile(
    r"(microsoft.{0,12}word|pdf\s+create!|libreoffice|openoffice|"
    r"writer|acrobat\s+distiller|wordperfect|quartz\s+pdfcontext|latex|pdftex|xelatex|lualatex)",
    re.IGNORECASE,
)
OMNIPAGE_RE = re.compile(r"omnipage", re.IGNORECASE)

# OmniPage & OCR corruption markers (horizontal whitespace only so page breaks like \x0c10\n\nWord do not false-positive)
ARTIFACT_DEGREE_ALPHA_RE = re.compile(r"[A-Za-z]°")
ARTIFACT_BAD_LIST_PREFIX_RE = re.compile(r"(?m)^[ \t]*(?:Ao|Bo)[ \t]+[A-Z]")
ARTIFACT_NUM10_PREFIX_RE = re.compile(r"(?m)^[ \t]*10[ \t]+[A-Z]")
ARTIFACT_REPLACEMENT_CHAR_RE = re.compile(r"\uFFFD")
ARTIFACT_STRAY_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0e-\x1f\x7f]")

# Doran editorial collation signatures in inline transcriptions
COLLATION_PT_LINE_RE = re.compile(r"\bpt\s+\d+,\s*l\.", re.IGNORECASE)
COLLATION_TS_PAREN_RE = re.compile(r"\(ts\s+\d+\)", re.IGNORECASE)

# Anti-bot / CAPTCHA detection on unexpected HTML responses
ANTIBOT_MARKERS = (
    "captcha",
    "cf-turnstile",
    "g-recaptcha",
    "hcaptcha",
    "verify you are human",
    "just a moment...",
    "attention required! | cloudflare",
    "access denied",
)

# Student-compiled / non-Lonergan-pen indicators
STUDENT_COMPILED_PATTERNS = (
    re.compile(r"do not seem to be extant notes from lonergan'?s own pen", re.IGNORECASE),
    re.compile(r"not from lonergan'?s own pen", re.IGNORECASE),
    re.compile(r"\bstudent[- ]compiled\b", re.IGNORECASE),
    re.compile(r"\bcompiled by students?\b", re.IGNORECASE),
    re.compile(r"\bstudent notes\b", re.IGNORECASE),
)
POSITIVE_PRIMARY_PROVENANCE_PATTERNS = (
    re.compile(r"\btranscription of (?:the )?(?:audio|tape|recording)\b", re.IGNORECASE),
    re.compile(r"\bbl'?s typescript\b", re.IGNORECASE),
    re.compile(r"\bbl'?s lecture notes\b", re.IGNORECASE),
    re.compile(r"\blonergan'?s typescript\b", re.IGNORECASE),
)

# Common Latin, Greek-transliterated, and Lonergan philosophical/economic vocabulary
# excluded from English OOV penalties (never alters source text).
SCHOLARLY_EXTRA_WORDS = frozenset(
    {
        # Lonergan / philosophy / theology / economics terms
        "lonergan",
        "lonerganian",
        "aquinas",
        "thomism",
        "thomist",
        "thomistic",
        "neothomism",
        "neothomist",
        "aristotelian",
        "platonic",
        "augustinian",
        "kantian",
        "hegelian",
        "husserlian",
        "heideggerian",
        "gadamerian",
        "wittgensteinian",
        "keynesian",
        "schumpeterian",
        "kaleckian",
        "marxist",
        "freudian",
        "cognitional",
        "epistemology",
        "epistemological",
        "heuristic",
        "heuristics",
        "dialectic",
        "dialectics",
        "dialectical",
        "historicity",
        "interiority",
        "transcendental",
        "transcendentals",
        "intentionality",
        "intersubjectivity",
        "intersubjective",
        "sublation",
        "sublate",
        "sublated",
        "sublating",
        "sublates",
        "polymorphism",
        "polymorphic",
        "counterposition",
        "counterpositions",
        "scotosis",
        "conceptualism",
        "conceptualist",
        "classicism",
        "classicist",
        "historicism",
        "historicist",
        "foundational",
        "methodological",
        "macroeconomic",
        "macroeconomics",
        "microeconomic",
        "microeconomics",
        "redistributive",
        "propaedeutic",
        "axiomatization",
        "axiomatize",
        "axiomatized",
        "formalization",
        "formalize",
        "formalized",
        "metalogic",
        "metamathematics",
        "thematic",
        "unthematic",
        "thematize",
        "thematized",
        "thematizing",
        "thematization",
        "objectify",
        "objectified",
        "objectifying",
        "objectification",
        "differentiated",
        "undifferentiated",
        "unconditioned",
        "unintelligibility",
        "intelligibility",
        "intelligibilities",
        "verifiability",
        "revisability",
        "christology",
        "christological",
        "soteriology",
        "soteriological",
        "ecclesiology",
        "ecclesiological",
        "eschatology",
        "eschatological",
        "pneumatology",
        "hermeneutics",
        "hermeneutical",
        "exegesis",
        "exegetical",
        "inculturation",
        "evangelization",
        "ecumenism",
        "ecumenical",
        "noetic",
        "noema",
        "noesis",
        "praxis",
        "phronesis",
        "techne",
        "episteme",
        "nous",
        "logos",
        "telos",
        "eidos",
        "dasein",
        "aufhebung",
        "verstehen",
        "weltanschauung",
        "transcultural",
        "metacultural",
        "interdisciplinary",
        "multidisciplinary",
        "transdisciplinary",
        "self-transcendence",
        "self-appropriation",
        "self-correcting",
        "self-understanding",
        "self-knowledge",
        "self-affirmation",
        "common-sense",
        "commonsense",
        "worldview",
        "worldviews",
        "lifeworld",
        "overpopulation",
        "underdevelopment",
        "devaluation",
        "monetization",
        "financialization",
        "disinflation",
        "stagflation",
        "multinational",
        "multinationals",
        "cybernetics",
        "algorithmic",
        "computational",
        "boolean",
        "deductive",
        "inductive",
        "non-euclidean",
        "euclidean",
        "riemannian",
        "hilbertian",
        "cantorian",
        "godelian",
        "cardinality",
        "isomorphism",
        "isomorphic",
        "homomorphism",
        "homeomorphism",
        "topological",
        "combinatorial",
        "transfinite",
        "infinitesimal",
        "infinitesimals",
        "differentials",
        "tensor",
        "tensors",
        "covariantly",
        "covariant",
        "invariance",
        "invariants",
        "spacetime",
        "quanta",
        "eigenvalue",
        "eigenvalues",
        "hamiltonian",
        "lagrangian",
        "relativistic",
        "indeterminacy",
        "complementarity",
        "superposition",
        # Common Latin philosophical / theological / scholarly terms
        "verbum",
        "intelligere",
        "intellectus",
        "agens",
        "possibilis",
        "phantasma",
        "phantasm",
        "phantasms",
        "quod",
        "quid",
        "sit",
        "esse",
        "ens",
        "ratio",
        "actus",
        "potentia",
        "forma",
        "materia",
        "species",
        "scientia",
        "sapientia",
        "prudentia",
        "habitus",
        "virtus",
        "gratia",
        "natura",
        "fides",
        "caritas",
        "amor",
        "voluntas",
        "substantia",
        "essentia",
        "existentia",
        "quidditas",
        "analogia",
        "intentio",
        "processio",
        "operatio",
        "anima",
        "corpus",
        "mens",
        "res",
        "causa",
        "finis",
        "principium",
        "ordo",
        "modus",
        "status",
        "quo",
        "priori",
        "posteriori",
        "per",
        "se",
        "de",
        "facto",
        "ipso",
        "ad",
        "hoc",
        "et",
        "al",
        "etc",
        "qua",
        "sub",
        "cum",
        "sine",
        "non",
        "est",
        "sunt",
        "ex",
        "pro",
        "ut",
        "vel",
        "aut",
        "sed",
        "nec",
        "enim",
        "ergo",
        "tamen",
        "quia",
        "sic",
        "omnis",
        "omnia",
        "nihil",
        "unum",
        "verum",
        "bonum",
        "pulchrum",
        "simpliciter",
        "secundum",
        "formaliter",
        "materialiter",
        "virtualiter",
        "actualiter",
        "potentialiter",
        "scilicet",
        "videlicet",
        "ceteris",
        "paribus",
        "mutatis",
        "mutandis",
        "sui",
        "generis",
        "prima",
        "facie",
        "fortiori",
        "reductio",
        "absurdum",
        "tabula",
        "rasa",
        "viva",
        "voce",
        "passim",
        "ibid",
        "ibidem",
        "idem",
        "infra",
        "supra",
        "circa",
        # Spoken transcript / Canadian-British conventions
        "okay",
        "yeah",
        "nope",
        "uh",
        "um",
        "ah",
        "oh",
        "hmm",
        "centre",
        "centres",
        "centred",
        "colour",
        "colours",
        "coloured",
        "behaviour",
        "behaviours",
        "behavioural",
        "favour",
        "favours",
        "favoured",
        "favourable",
        "honour",
        "honours",
        "honoured",
        "labour",
        "labours",
        "laboured",
        "labourer",
        "labourers",
        "neighbour",
        "neighbours",
        "neighbourhood",
        "vigour",
        "rigour",
        "humour",
        "rumour",
        "programme",
        "programmes",
        "analyse",
        "analysed",
        "analysing",
        "analyses",
        "realise",
        "realised",
        "realising",
        "recognise",
        "recognised",
        "recognising",
        "organise",
        "organised",
        "organising",
        "criticise",
        "criticised",
        "criticising",
        "characterise",
        "characterised",
        "characterising",
        "generalise",
        "generalised",
        "generalising",
        "specialise",
        "specialised",
        "specialising",
        "emphasise",
        "emphasised",
        "emphasising",
        "judgement",
        "judgements",
        "acknowledgement",
        "defence",
        "offence",
        "licence",
        "practise",
        "practised",
        "practising",
        "sceptic",
        "sceptics",
        "sceptical",
        "scepticism",
        "mediaeval",
        "dialogue",
        "dialogues",
        "catalogue",
        "catalogues",
        "analogue",
        "analogues",
        "cheque",
        "cheques",
        "grey",
        "fulfil",
        "fulfilment",
        "skilful",
        "wilful",
        "enrol",
        "enrolled",
        "enrolment",
        "labelled",
        "labelling",
        "modelled",
        "modelling",
        "travelled",
        "travelling",
        "cancelled",
        "cancelling",
        "counselled",
        "counselling",
        "counsellor",
        "marvellous",
        "manoeuvre",
        "encyclopaedia",
        # Additional verified Lonergan / Latin / Greek / French scholarly terms
        "religiosity",
        "versa",
        "proximate",
        "ultimacy",
        "indifferentiation",
        "socio",
        "extrinsicism",
        "inauthenticity",
        "quoad",
        "spirans",
        "amorem",
        "ecclesia",
        "flatus",
        "vocis",
        "secus",
        "nosse",
        "noverim",
        "didaskein",
        "akouein",
        "philosophie",
        "vulgarisation",
    }
)

# High-frequency German, French, and Latin scholarly function words used to distinguish
# embedded multilingual quotations in born-digital PDFs from ToUnicode/OCR gibberish.
MULTILINGUAL_SCHOLARLY_FUNCTION_WORDS = frozenset(
    {
        "der",
        "die",
        "das",
        "und",
        "ist",
        "nicht",
        "ein",
        "eine",
        "von",
        "mit",
        "zu",
        "für",
        "auf",
        "sich",
        "als",
        "auch",
        "des",
        "dem",
        "den",
        "dass",
        "daß",
        "wie",
        "aber",
        "noch",
        "nur",
        "oder",
        "sind",
        "wird",
        "durch",
        "keine",
        "immer",
        "sondern",
        "sei",
        "vom",
        "alle",
        "le",
        "la",
        "les",
        "un",
        "une",
        "de",
        "du",
        "et",
        "est",
        "que",
        "qui",
        "dans",
        "pour",
        "par",
        "sur",
        "aux",
        "pas",
        "plus",
        "sont",
        "avec",
        "non",
        "sed",
        "in",
        "ad",
        "ex",
        "per",
        "cum",
        "quod",
        "quia",
        "autem",
        "enim",
        "vel",
        "sunt",
        "esse",
        "hoc",
        "haec",
        "id",
        "ut",
        "si",
        "nec",
        "neque",
        "quae",
        "quem",
        "cuius",
        "quo",
        "qua",
        "inter",
        "secundum",
        "propter",
        "sine",
        "sub",
        "super",
        "ergo",
        "igitur",
        "tamen",
        "etiam",
        "nihil",
        "omnis",
        "omnia",
        "alia",
        "aliud",
    }
)
EUROPEAN_DIACRITIC_CHARS = frozenset("äöüßéèêëàâîïôùûçœæ")

# Bounded 4+1 pilot specification (docs/ARCHIVE_INGESTION_STRATEGY.md §6.2)
PILOT_V1_SPECS: list[dict[str, Any]] = [
    {
        "sku": "85300DTE070",
        "corpus_id": "bla-85300dte070-healing-and-creating-in-history",
        "collection": "lectures",
        "title": "Healing and Creating in History",
        "date_venue": "June 19, 1975 (Lonergan Workshop, Boston College)",
        "edition": "Bernard Lonergan Archive transcription (TC 853 A&b, June 19, 1975)",
        "source_mode": "pdf",
        "cwl_correspondence": "Later published in CWL 16 (A Third Collection) [not yet locally ingested]",
        "provenance_note": "Archive transcription PDF of Lonergan's 1975 lecture on the two vectors of human development (creating from below and healing from above).",
        "gate_only": False,
    },
    {
        "sku": "87100DTE070",
        "corpus_id": "bla-87100dte070-ongoing-genesis-of-methods",
        "collection": "lectures",
        "title": "The Ongoing Genesis of Methods",
        "date_venue": "March 4, 1976 (Mathers Lecture 3, Queen's University)",
        "edition": "Bernard Lonergan Archive transcription (TC 871 A&B, March 4, 1976)",
        "source_mode": "pdf",
        "cwl_correspondence": "Later published in CWL 16 (A Third Collection) [not yet locally ingested]",
        "provenance_note": "Archive transcription PDF of the third 1976 Mathers Lecture tracing the ongoing differentiation and genesis of scientific, scholarly, and philosophical methods.",
        "gate_only": False,
    },
    {
        "sku": "94700DTE070",
        "corpus_id": "bla-94700dte070-interview-on-mathematics",
        "collection": "lectures",
        "title": "Interview on Mathematics",
        "date_venue": "August 30, 1976 (Interview with Paul Manning)",
        "edition": "Bernard Lonergan Archive transcript (A947, August 30, 1976)",
        "source_mode": "pdf",
        "cwl_correspondence": "Unpublished archival interview transcript (A947)",
        "provenance_note": "Archive Q&A transcript PDF of Paul Manning's 1976 interview with Lonergan on mathematical training, formalization, and method; preserves verbatim Q:/A: speaker turns.",
        "gate_only": False,
    },
    {
        "sku": "9A000D0E040",
        "corpus_id": "bla-9a000d0e040-types-of-economic-law",
        "collection": "notes",
        "title": "Types of Economic Law",
        "date_venue": "1940s archival note (A9a)",
        "edition": "Bernard Lonergan Archive inline transcription (A9a, 1940s)",
        "source_mode": "inline_transcription",
        "cwl_correspondence": "Early 1940s economic manuscript note related to CWL 21 (For a New Political Economy) [not yet locally ingested]",
        "provenance_note": "Verbatim inline archive transcription of Lonergan's 1940s note distinguishing antecedent, functional, and technical types of economic law.",
        "gate_only": False,
    },
    {
        "sku": "23640DTE070",
        "corpus_id": "bla-23640dte070-insight-revisited",
        "collection": "essays",
        "title": "Insight Revisited",
        "date_venue": "1972/1973 typescript (A2364)",
        "edition": "Bernard Lonergan Archive scanned typescript (A2364, 1972/1973)",
        "source_mode": "pdf",
        "cwl_correspondence": "Later published in CWL 13 (A Second Collection) [not yet locally ingested]",
        "provenance_note": "Gate-verification hold test: OmniPage 16 scanned typescript probed to verify REVIEW_TIER2A classification and automatic non-promotion.",
        "gate_only": True,
    },
]


class PoliteFetchAbortError(RuntimeError):
    """Raised immediately on HTTP 401/403/429 or anti-bot/CAPTCHA responses."""


def repo_root() -> pathlib.Path:
    return pathlib.Path(__file__).resolve().parent.parent


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_author(author: str | None) -> str:
    if not author:
        return ""
    return " ".join(author.strip().split())


def is_sole_lonergan_author(author: str | None) -> bool:
    """Return True strictly for the 4 allowlisted sole-Lonergan author strings."""
    return normalize_author(author) in SOLE_LONERGAN_AUTHORS


def check_author_and_provenance(record: dict[str, Any]) -> tuple[bool, str]:
    """Validate sole-Lonergan authorship and reject student-compiled records."""
    author_raw = record.get("author")
    if not is_sole_lonergan_author(author_raw):
        return False, f"Author {author_raw!r} is outside the strict sole-Lonergan allowlist"

    desc = str(record.get("description") or "")
    title = str(record.get("title") or "")
    combined = f"{title}\n{desc}"
    has_student_marker = any(p.search(combined) for p in STUDENT_COMPILED_PATTERNS)
    has_positive_provenance = any(p.search(combined) for p in POSITIVE_PRIMARY_PROVENANCE_PATTERNS)
    if has_student_marker and not has_positive_provenance:
        return False, "Catalog metadata indicates student-compiled notes rather than Lonergan's own text/recording"

    return True, "Sole-Lonergan primary record"


def _detect_antibot_body(body: bytes, content_type: str) -> str | None:
    ct = content_type.lower()
    if "html" not in ct and "text" not in ct:
        return None
    snippet = body[:8192].decode("utf-8", errors="ignore").lower()
    for marker in ANTIBOT_MARKERS:
        if marker in snippet:
            return marker
    return None


class PoliteFetcher:
    """Single-threaded polite HTTP client with >= 1.5s spacing and hard-stop guardrails."""

    def __init__(self, min_interval: float = MIN_REQUEST_INTERVAL_SECONDS) -> None:
        if min_interval < MIN_REQUEST_INTERVAL_SECONDS:
            raise ValueError(
                f"Polite fetch interval must be >= {MIN_REQUEST_INTERVAL_SECONDS}s (got {min_interval})"
            )
        self.min_interval = min_interval
        self._last_request_monotonic: float | None = None

    def _wait_turn(self) -> None:
        if self._last_request_monotonic is not None:
            elapsed = time.monotonic() - self._last_request_monotonic
            remaining = self.min_interval - elapsed
            if remaining > 0:
                time.sleep(remaining)
        self._last_request_monotonic = time.monotonic()

    def request(
        self,
        url: str,
        *,
        method: str = "GET",
        data: bytes | None = None,
        headers: dict[str, str] | None = None,
        expect_binary: bool = False,
        max_retries: int = 2,
    ) -> dict[str, Any]:
        req_headers = {"User-Agent": USER_AGENT}
        if headers:
            req_headers.update(headers)

        attempt = 0
        while True:
            self._wait_turn()
            req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
                    status = int(resp.status)
                    resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                    body = b"" if method == "HEAD" else resp.read()
                    content_type = resp_headers.get("content-type", "")
                    if method != "HEAD":
                        antibot = _detect_antibot_body(body, content_type)
                        if antibot:
                            raise PoliteFetchAbortError(
                                f"Aborting fetch of {url}: detected anti-bot/CAPTCHA marker {antibot!r}"
                            )
                        if expect_binary and "html" in content_type.lower():
                            raise PoliteFetchAbortError(
                                f"Aborting binary fetch of {url}: unexpected HTML response ({content_type})"
                            )
                    return {
                        "url": resp.geturl(),
                        "status": status,
                        "headers": resp_headers,
                        "content_type": content_type,
                        "etag": resp_headers.get("etag"),
                        "last_modified": resp_headers.get("last-modified"),
                        "body": body,
                        "retrieved_utc": utc_now_iso(),
                    }
            except urllib.error.HTTPError as exc:
                status = int(exc.code)
                if status in (401, 403, 429):
                    raise PoliteFetchAbortError(
                        f"Hard-stop HTTP {status} from {url}; aborting immediately."
                    ) from exc
                if 500 <= status < 600 and attempt < max_retries:
                    attempt += 1
                    retry_after = exc.headers.get("Retry-After") if exc.headers else None
                    backoff = float(retry_after) if (retry_after and retry_after.isdigit()) else (2.0**attempt)
                    time.sleep(max(self.min_interval, backoff))
                    continue
                raise

    def fetch_archive_record(self, sku: str) -> tuple[dict[str, Any], dict[str, Any]]:
        """Query Elasticsearch archive3/_search by SKU and return exact matching _source + response metadata."""
        payload = json.dumps(
            {
                "query": {"match": {"sku": sku}},
                "size": 10,
            }
        ).encode("utf-8")
        resp = self.request(
            ARCHIVE_SEARCH_URL,
            method="POST",
            data=payload,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        parsed = json.loads(resp["body"].decode("utf-8"))
        hits = parsed.get("hits", {}).get("hits", [])
        target_upper = sku.strip().upper()
        for hit in hits:
            src = hit.get("_source", {})
            if str(src.get("sku", "")).strip().upper() == target_upper:
                return src, resp
        raise LookupError(f"SKU {sku!r} not found in {ARCHIVE_SEARCH_URL}")

    def resolve_media_url(self, media_path: str, media_type: str | None) -> tuple[str, list[str]]:
        """Build media CDN URL, handling missing .pdf suffixes via polite HEAD check."""
        notes: list[str] = []
        clean_path = media_path.strip().lstrip("/")
        base_url = urllib.parse.urljoin(ARCHIVE_MEDIA_BASE, urllib.parse.quote(clean_path, safe="/"))
        if (media_type or "").upper() == "PDF" and not clean_path.lower().endswith(".pdf"):
            candidate_pdf = f"{base_url}.pdf"
            try:
                head = self.request(candidate_pdf, method="HEAD")
                if 200 <= head["status"] < 300:
                    notes.append("Appended missing .pdf suffix verified via HTTP HEAD")
                    return candidate_pdf, notes
            except urllib.error.HTTPError as exc:
                if exc.code in (401, 403, 429):
                    raise PoliteFetchAbortError(
                        f"Hard-stop HTTP {exc.code} during HEAD check on {candidate_pdf}"
                    ) from exc
                notes.append(f"HEAD {candidate_pdf} returned HTTP {exc.code}; falling back to raw media_path")
        return base_url, notes


# ---------------------------------------------------------------------------
# Quality-Gate Classification (Stage 3) — cleanly importable & unit-testable
# ---------------------------------------------------------------------------


_WORDLIST_CACHE: frozenset[str] | None = None


def load_english_wordlist(path: pathlib.Path = pathlib.Path("/usr/share/dict/words")) -> frozenset[str]:
    """Load lowercase English dictionary words from /usr/share/dict/words."""
    global _WORDLIST_CACHE
    if path == pathlib.Path("/usr/share/dict/words") and _WORDLIST_CACHE is not None:
        return _WORDLIST_CACHE
    words: set[str] = set()
    if path.is_file():
        for raw_line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            w = raw_line.strip().lower()
            if w and w.isalpha():
                words.add(w)
    words.update(SCHOLARLY_EXTRA_WORDS)
    result = frozenset(words)
    if path == pathlib.Path("/usr/share/dict/words"):
        _WORDLIST_CACHE = result
    return result


def parse_pdfinfo(output: str) -> dict[str, Any]:
    """Parse `pdfinfo` stdout into a structured metadata dictionary."""
    info: dict[str, Any] = {"creator": "", "producer": "", "pages": 0, "raw": {}}
    for line in output.splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        k = key.strip()
        v = val.strip()
        info["raw"][k] = v
        k_low = k.lower()
        if k_low == "creator":
            info["creator"] = v
        elif k_low == "producer":
            info["producer"] = v
        elif k_low == "pages":
            try:
                info["pages"] = int(v)
            except ValueError:
                info["pages"] = 0
    return info


def parse_pdffonts(output: str) -> list[dict[str, Any]]:
    """Parse `pdffonts` stdout into a list of font descriptors."""
    fonts: list[dict[str, Any]] = []
    lines = output.splitlines()
    started = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("---"):
            started = True
            continue
        if not started:
            continue
        # Typical columns: name, type, encoding, emb, sub, uni, object ID.
        # Font names may contain spaces (e.g. "Times New Roman").
        m = re.match(
            r"^(?P<name>.+?)\s+"
            r"(?P<type>CID\s+TrueType|CID\s+Type\s+0C?|TrueType|Type\s+1C?|Type\s+3|Type\s+0)\s+"
            r"(?P<encoding>.+?)\s+"
            r"(?P<emb>yes|no)\s+"
            r"(?P<sub>yes|no)\s+"
            r"(?P<uni>yes|no)\s+"
            r"(?P<obj>\d+\s+\d+)\s*$",
            stripped,
        )
        if m:
            fonts.append(
                {
                    "name": m.group("name").strip(),
                    "type": " ".join(m.group("type").split()),
                    "encoding": m.group("encoding").strip(),
                    "emb": m.group("emb") == "yes",
                    "sub": m.group("sub") == "yes",
                    "uni": m.group("uni") == "yes",
                }
            )
    return fonts


def _is_known_word(word_low: str, wordlist: frozenset[str]) -> bool:
    if word_low in wordlist:
        return True
    # Common inflections & British/Canadian spelling normalizations (for lookup only)
    candidates: list[str] = []
    if word_low.endswith("s") and len(word_low) > 3:
        candidates.append(word_low[:-1])
    if word_low.endswith("es") and len(word_low) > 4:
        candidates.append(word_low[:-2])
    if word_low.endswith("ies") and len(word_low) > 4:
        candidates.append(word_low[:-3] + "y")
    if word_low.endswith("ed") and len(word_low) > 4:
        candidates.append(word_low[:-2])
        candidates.append(word_low[:-1])
    if word_low.endswith("ing") and len(word_low) > 5:
        candidates.append(word_low[:-3])
        candidates.append(word_low[:-3] + "e")
    if word_low.endswith("ly") and len(word_low) > 4:
        candidates.append(word_low[:-2])
    if word_low.endswith("ness") and len(word_low) > 6:
        candidates.append(word_low[:-4])
    if word_low.endswith("ity") and len(word_low) > 5:
        candidates.append(word_low[:-3])
        candidates.append(word_low[:-3] + "e")
    if "our" in word_low:
        candidates.append(word_low.replace("our", "or"))
    if word_low.endswith(("ise", "ised", "ises", "ising")):
        candidates.append(re.sub(r"is(e|ed|es|ing)$", r"iz\1", word_low))
    if word_low.endswith("re") and len(word_low) > 4:
        candidates.append(word_low[:-2] + "er")
    if any(c in wordlist for c in candidates):
        return True
    # Common productive prefixes
    for prefix in ("non", "un", "re", "pre", "post", "sub", "inter", "intra", "trans", "meta", "counter", "anti", "self", "over", "under", "co", "mis", "dis", "super", "pseudo", "quasi", "semi", "multi", "micro", "macro"):
        if word_low.startswith(prefix) and len(word_low) - len(prefix) >= 3:
            stem = word_low[len(prefix) :]
            if stem in wordlist:
                return True
    return False


def _evaluate_text_oov(
    text: str,
    wordlist: frozenset[str],
    *,
    collect_samples: bool = False,
) -> tuple[int, int, int, list[str]]:
    """Evaluate Unicode word tokens for English OOV rate and multilingual quotation signal."""
    joined = re.sub(
        r"([^\W\d_])-\s*\n\s*([^\W\d_])",
        lambda m: (m.group(1) + m.group(2)) if m.group(2).islower() else m.group(0),
        text,
    )
    raw_tokens = re.findall(r"[^\W\d_](?:[^\W\d_’'\-]*[^\W\d_])?", joined)

    evaluated_words = 0
    oov_words = 0
    multilingual_oov_hits = 0
    sample_oov: list[str] = []
    seen_oov: set[str] = set()

    for tok in raw_tokens:
        # Split hyphenated compounds and evaluate subparts
        subparts = [p for p in tok.split("-") if p]
        for sub in subparts:
            raw_clean = sub.replace("’", "'").strip("'")
            if not raw_clean:
                continue
            # Exclude common contractions (e.g., didn't, doesn't, haven't, isn't, you're, we'll)
            if re.match(r"^[A-Za-z]+'(?:t|s|re|ve|ll|d|m)$", raw_clean):
                stem = raw_clean.split("'", 1)[0]
                if stem.lower() in wordlist or stem.lower() in {
                    "don", "doesn", "didn", "won", "wouldn", "couldn", "shouldn",
                    "isn", "aren", "wasn", "weren", "hasn", "haven", "hadn", "can", "mustn", "needn", "ain",
                }:
                    continue
            # Exclude proper nouns with apostrophe or Mc/Mac/de prefixes (O'Connor, McShane, deMoivre)
            if re.match(r"^(?:O'[A-Z][a-z]+|Mc[A-Z][a-z]+|Mac[A-Z][a-z]+|de[A-Z][a-z]+)$", raw_clean):
                continue
            clean = raw_clean[:-2] if raw_clean.endswith("'s") else raw_clean
            clean = clean.replace("'", "")
            if len(clean) <= 2 or not clean.isalpha():
                continue
            # Exclude acronyms (all-uppercase)
            if clean.isupper():
                continue
            low = clean.lower()
            # Exclude Title-case proper nouns / capitalized words (e.g., Lonergan, Göttingen)
            # while still catching mid-word mixed-case OCR garble (e.g., DesamtaaLlangli).
            is_title_case = clean[0].isupper() and clean[1:].islower()
            if is_title_case:
                continue
            evaluated_words += 1
            if not _is_known_word(low, wordlist):
                oov_words += 1
                if (
                    low in MULTILINGUAL_SCHOLARLY_FUNCTION_WORDS
                    or any(ch in EUROPEAN_DIACRITIC_CHARS for ch in low)
                ):
                    multilingual_oov_hits += 1
                if collect_samples and low not in seen_oov and len(sample_oov) < 25:
                    seen_oov.add(low)
                    sample_oov.append(clean)

    return evaluated_words, oov_words, multilingual_oov_hits, sample_oov


def compute_text_quality_metrics(
    raw_text: str,
    page_count: int,
    wordlist: frozenset[str] | None = None,
) -> dict[str, Any]:
    """Compute text density, empty-page ratio, OOV rate, multilingual quotation metrics, and artifact metrics."""
    if wordlist is None:
        wordlist = load_english_wordlist()

    # Split by form feeds; pdftotext appends a trailing \x0c after the final page.
    pages_raw = raw_text.split("\x0c")
    if len(pages_raw) > 1 and pages_raw[-1].strip() == "":
        pages_raw = pages_raw[:-1]
    effective_pages = page_count if page_count > 0 else len(pages_raw)

    non_ws_chars = sum(1 for ch in raw_text if not ch.isspace())
    non_ws_chars_per_page = (non_ws_chars / effective_pages) if effective_pages > 0 else 0.0

    # Pad or align page count with pdfinfo Pages if needed
    page_char_counts = [sum(1 for ch in p if not ch.isspace()) for p in pages_raw]
    if effective_pages > len(page_char_counts):
        page_char_counts.extend([0] * (effective_pages - len(page_char_counts)))
    counts = page_char_counts[:effective_pages]
    empty_pages = sum(1 for c in counts if c < 50)
    empty_page_ratio = (empty_pages / effective_pages) if effective_pages > 0 else 1.0

    has_any_non_empty_page = effective_pages > 0 and any(c > 0 for c in counts)
    trailing_blank_pages = 0
    if has_any_non_empty_page:
        for c in reversed(counts):
            if c == 0:
                trailing_blank_pages += 1
            else:
                break
    interior_empty_pages = max(0, empty_pages - trailing_blank_pages)
    if not has_any_non_empty_page:
        interior_empty_page_ratio = 1.0
    else:
        interior_empty_page_ratio = interior_empty_pages / max(1, effective_pages - trailing_blank_pages)

    # Artifact counts on raw text (ignoring form feeds)
    degree_hits = len(ARTIFACT_DEGREE_ALPHA_RE.findall(raw_text))
    list_prefix_hits = len(ARTIFACT_BAD_LIST_PREFIX_RE.findall(raw_text))
    num10_prefix_hits = len(ARTIFACT_NUM10_PREFIX_RE.findall(raw_text))
    replacement_hits = len(ARTIFACT_REPLACEMENT_CHAR_RE.findall(raw_text))
    control_hits = len(ARTIFACT_STRAY_CONTROL_RE.findall(raw_text))
    artifact_hits = degree_hits + list_prefix_hits + replacement_hits + control_hits

    evaluated_words, oov_words, multilingual_oov_hits, sample_oov = _evaluate_text_oov(
        raw_text, wordlist, collect_samples=True
    )
    oov_rate = (oov_words / evaluated_words) if evaluated_words > 0 else 0.0

    # Per-page English OOV rates for pages with >= 50 evaluated words
    qualifying_page_oov_rates: list[float] = []
    for page_text in pages_raw:
        p_eval, p_oov, _, _ = _evaluate_text_oov(page_text, wordlist, collect_samples=False)
        if p_eval >= 50:
            qualifying_page_oov_rates.append(p_oov / p_eval)
    median_page_oov_rate = (
        statistics.median(qualifying_page_oov_rates)
        if qualifying_page_oov_rates
        else oov_rate
    )
    multilingual_oov_share = (
        (multilingual_oov_hits / oov_words) if oov_words > 0 else 0.0
    )

    return {
        "pages": effective_pages,
        "non_ws_chars": non_ws_chars,
        "non_ws_chars_per_page": round(non_ws_chars_per_page, 2),
        "empty_pages": empty_pages,
        "empty_page_ratio": round(empty_page_ratio, 4),
        "trailing_blank_pages": trailing_blank_pages,
        "interior_empty_pages": interior_empty_pages,
        "interior_empty_page_ratio": round(interior_empty_page_ratio, 4),
        "evaluated_words": evaluated_words,
        "oov_words": oov_words,
        "oov_rate": round(oov_rate, 4),
        "median_page_oov_rate": round(median_page_oov_rate, 4),
        "multilingual_oov_share": round(multilingual_oov_share, 4),
        "sample_oov": sample_oov,
        "artifact_hits": artifact_hits,
        "artifact_breakdown": {
            "degree_after_alpha": degree_hits,
            "bad_list_prefix": list_prefix_hits,
            "num10_prefix": num10_prefix_hits,
            "replacement_char": replacement_hits,
            "stray_control_chars": control_hits,
        },
    }


def classify_pdf_metrics(metrics: dict[str, Any]) -> dict[str, Any]:
    """Deterministically classify a PDF into PASS_TIER1A, REVIEW_TIER2A, REOCR_TIER2B, or REJECT_TIER3."""
    creator = str(metrics.get("creator") or "")
    producer = str(metrics.get("producer") or "")
    combined_meta = f"{creator} {producer}".strip()
    pages = int(metrics.get("pages") or 0)
    total_fonts = int(metrics.get("total_fonts") or 0)
    embedded_fonts = int(metrics.get("embedded_fonts") or 0)
    embedded_tt_or_cid = int(metrics.get("embedded_tt_or_cid_fonts") or 0)
    truetype_or_cid_fonts = int(metrics.get("truetype_or_cid_fonts") or 0)
    unembedded_type1_fonts = int(metrics.get("unembedded_type1_fonts") or 0)
    non_ws_per_page = float(metrics.get("non_ws_chars_per_page") or 0.0)
    empty_page_ratio = float(metrics.get("empty_page_ratio") or 0.0)
    trailing_blank_pages = int(metrics.get("trailing_blank_pages") or 0)
    oov_rate = float(metrics.get("oov_rate") or 0.0)
    median_page_oov_rate = (
        float(metrics["median_page_oov_rate"])
        if metrics.get("median_page_oov_rate") is not None
        else oov_rate
    )
    multilingual_oov_share = float(metrics.get("multilingual_oov_share") or 0.0)
    artifact_hits = int(metrics.get("artifact_hits") or 0)
    num10_prefix_hits = int((metrics.get("artifact_breakdown") or {}).get("num10_prefix", 0))

    is_omnipage = bool(OMNIPAGE_RE.search(combined_meta))
    is_born_digital = (not is_omnipage) and bool(BORN_DIGITAL_PRODUCER_RE.search(combined_meta))
    has_born_digital_fonts = (embedded_tt_or_cid > 0) or (
        embedded_fonts > 0 and unembedded_type1_fonts == 0
    ) or (is_born_digital and truetype_or_cid_fonts > 0 and unembedded_type1_fonts == 0)
    use_interior_empty = (
        is_born_digital
        and has_born_digital_fonts
        and non_ws_per_page >= 500.0
        and trailing_blank_pages < pages
        and "interior_empty_page_ratio" in metrics
    )
    effective_empty_page_ratio = (
        float(metrics["interior_empty_page_ratio"])
        if use_interior_empty
        else empty_page_ratio
    )
    effective_artifact_hits = (
        artifact_hits if (is_born_digital and has_born_digital_fonts) else (artifact_hits + num10_prefix_hits)
    )
    artifact_per_page = (effective_artifact_hits / pages) if pages > 0 else float(effective_artifact_hits)
    is_born_digital_multilingual_clean = (
        is_born_digital
        and has_born_digital_fonts
        and effective_artifact_hits == 0
        and non_ws_per_page >= 500.0
        and effective_empty_page_ratio <= 0.10
        and oov_rate <= 0.20
        and median_page_oov_rate < 0.03
        and multilingual_oov_share >= 0.15
    )

    reasons: list[str] = []

    # 1. REJECT_TIER3: image-only / empty / unextractable
    if pages <= 0:
        reasons.append("PDF reports 0 pages")
    if total_fonts == 0:
        reasons.append("No text fonts listed by pdffonts (likely image-only scan)")
    if non_ws_per_page < 100.0:
        reasons.append(f"Text density {non_ws_per_page:.1f} non-ws chars/page < 100")
    if effective_empty_page_ratio > 0.25:
        reasons.append(f"Empty-page ratio {effective_empty_page_ratio:.3f} > 0.25")
    if reasons:
        return {"verdict": "REJECT_TIER3", "reasons": reasons, "metrics": metrics}

    # 2. REOCR_TIER2B: severe OCR corruption / high OOV / frequent artifacts
    reocr_reasons: list[str] = []
    if oov_rate > 0.06 and not is_born_digital_multilingual_clean:
        reocr_reasons.append(f"English OOV rate {oov_rate:.4f} > 0.06")
    if effective_artifact_hits > 2:
        reocr_reasons.append(f"OmniPage/OCR artifact hits ({effective_artifact_hits}) > 2")
    elif effective_artifact_hits > 0 and artifact_per_page >= 0.5:
        reocr_reasons.append(
            f"OmniPage/OCR artifact density ({effective_artifact_hits}/{pages} = {artifact_per_page:.2f}/page) >= 0.5"
        )
    if effective_empty_page_ratio > 0.15:
        reocr_reasons.append(f"Empty-page ratio {effective_empty_page_ratio:.3f} > 0.15")
    if reocr_reasons:
        return {"verdict": "REOCR_TIER2B", "reasons": reocr_reasons, "metrics": metrics}

    # 3. PASS_TIER1A: born-digital Word/PDF Create! with TrueType/CID fonts & clean text
    tier1a_failures: list[str] = []
    if is_omnipage:
        tier1a_failures.append(f"PDF produced by OmniPage ({combined_meta!r}); requires OCR review")
    elif not is_born_digital:
        tier1a_failures.append(f"Creator/Producer ({combined_meta!r}) does not match born-digital allowlist")
    if not has_born_digital_fonts:
        tier1a_failures.append("No embedded TrueType/CID or Word TrueType fonts found (unembedded Type 1 overlay)")
    if non_ws_per_page < 500.0:
        tier1a_failures.append(f"Text density {non_ws_per_page:.1f} non-ws chars/page < 500")
    if effective_empty_page_ratio > 0.10:
        tier1a_failures.append(f"Empty-page ratio {effective_empty_page_ratio:.3f} > 0.10")
    if oov_rate >= 0.03 and not is_born_digital_multilingual_clean:
        tier1a_failures.append(f"English OOV rate {oov_rate:.4f} >= 0.03")
    if effective_artifact_hits > 0:
        tier1a_failures.append(f"Detected {effective_artifact_hits} OCR/control artifact hit(s)")

    if not tier1a_failures:
        if is_born_digital_multilingual_clean and oov_rate >= 0.03:
            return {
                "verdict": "PASS_TIER1A",
                "reasons": [
                    "Born-digital PDF with TrueType/CID fonts, embedded multilingual (German/French/Latin) scholarly quotations, clean English median page OOV (< 3%), and zero OCR artifacts"
                ],
                "metrics": metrics,
            }
        return {
            "verdict": "PASS_TIER1A",
            "reasons": [
                "Born-digital PDF with TrueType/CID fonts, high text density, low OOV rate, and zero OCR artifacts"
            ],
            "metrics": metrics,
        }

    # 4. REVIEW_TIER2A: readable OCR or borderline non-Tier1A text requiring QC before promotion
    return {
        "verdict": "REVIEW_TIER2A",
        "reasons": tier1a_failures,
        "metrics": metrics,
    }


def probe_pdf(
    pdf_path: pathlib.Path,
    wordlist: frozenset[str] | None = None,
) -> tuple[dict[str, Any], str]:
    """Run pdfinfo, pdffonts, and pdftotext on a PDF and classify its quality tier."""
    info_proc = subprocess.run(
        ["pdfinfo", str(pdf_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    fonts_proc = subprocess.run(
        ["pdffonts", str(pdf_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    text_proc = subprocess.run(
        ["pdftotext", str(pdf_path), "-"],
        capture_output=True,
        text=True,
        check=True,
    )

    pdfinfo_data = parse_pdfinfo(info_proc.stdout)
    fonts_data = parse_pdffonts(fonts_proc.stdout)
    raw_text = text_proc.stdout

    embedded_fonts = sum(1 for f in fonts_data if f["emb"])
    truetype_or_cid_fonts = sum(
        1 for f in fonts_data if ("truetype" in f["type"].lower() or "cid" in f["type"].lower())
    )
    embedded_tt_or_cid = sum(
        1
        for f in fonts_data
        if f["emb"] and ("truetype" in f["type"].lower() or "cid" in f["type"].lower())
    )
    unembedded_type1 = sum(
        1 for f in fonts_data if (not f["emb"]) and ("type 1" in f["type"].lower())
    )

    text_metrics = compute_text_quality_metrics(
        raw_text,
        page_count=pdfinfo_data["pages"],
        wordlist=wordlist,
    )

    metrics: dict[str, Any] = {
        "creator": pdfinfo_data["creator"],
        "producer": pdfinfo_data["producer"],
        "pages": pdfinfo_data["pages"],
        "total_fonts": len(fonts_data),
        "embedded_fonts": embedded_fonts,
        "truetype_or_cid_fonts": truetype_or_cid_fonts,
        "embedded_tt_or_cid_fonts": embedded_tt_or_cid,
        "unembedded_type1_fonts": unembedded_type1,
        "font_types": sorted({f["type"] for f in fonts_data}),
        **text_metrics,
    }
    classification = classify_pdf_metrics(metrics)
    return classification, raw_text


def clean_inline_html(raw_html: str) -> str:
    """Deterministically convert archive inline HTML transcription into clean plain text."""
    text = raw_html.replace("\r\n", "\n").replace("\r", "\n")
    # Preserve structural line breaks from block tags
    text = re.sub(r"(?i)<\s*br\s*/?\s*>", "\n", text)
    text = re.sub(r"(?i)</\s*(?:p|div|li|blockquote|h[1-6]|tr)\s*>", "\n\n", text)
    text = re.sub(r"(?i)<\s*(?:p|div|li|blockquote|h[1-6]|tr)(?:\s+[^>]*)?>", "", text)
    # Strip any remaining HTML tags
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = text.replace("\xa0", " ")
    # Normalize trailing whitespace per line and collapse excessive blank runs
    lines = [ln.rstrip() for ln in text.split("\n")]
    out: list[str] = []
    blank_run = 0
    for ln in lines:
        if ln == "":
            blank_run += 1
            if blank_run <= 1:
                out.append("")
        else:
            blank_run = 0
            out.append(ln)
    return "\n".join(out).strip()


def probe_inline_transcription(raw_html: str) -> dict[str, Any]:
    """Validate an archive inline HTML transcription against Tier 1A-HTML quality gates."""
    clean_text = clean_inline_html(raw_html or "")
    char_count = len(clean_text)
    word_count = len(clean_text.split())
    line_count = len(clean_text.splitlines()) if clean_text else 0

    pt_hits = len(COLLATION_PT_LINE_RE.findall(clean_text))
    ts_hits = len(COLLATION_TS_PAREN_RE.findall(clean_text))
    replacement_hits = len(ARTIFACT_REPLACEMENT_CHAR_RE.findall(clean_text))
    control_hits = len(ARTIFACT_STRAY_CONTROL_RE.findall(clean_text))

    metrics = {
        "char_count": char_count,
        "word_count": word_count,
        "line_count": line_count,
        "collation_pt_hits": pt_hits,
        "collation_ts_hits": ts_hits,
        "replacement_char_hits": replacement_hits,
        "stray_control_hits": control_hits,
    }

    reasons: list[str] = []
    if char_count < 500:
        reasons.append(f"Clean inline transcription length {char_count} < 500 chars")
    if pt_hits > 0 or ts_hits > 0:
        reasons.append(
            f"Detected Doran editorial collation signatures (pt_hits={pt_hits}, ts_hits={ts_hits})"
        )
    if replacement_hits > 0 or control_hits > 0:
        reasons.append(
            f"Detected encoding/control artifacts (replacement={replacement_hits}, control={control_hits})"
        )

    if reasons:
        return {
            "verdict": "REJECT_TIER3",
            "reasons": reasons,
            "metrics": metrics,
            "clean_text": clean_text,
        }

    return {
        "verdict": "PASS_TIER1A",
        "reasons": ["Verbatim inline HTML transcription >= 500 chars with no collation signatures"],
        "metrics": metrics,
        "clean_text": clean_text,
    }


# ---------------------------------------------------------------------------
# Stage 4 — Deterministic Plain-Text Normalization & Stratum Separation
# ---------------------------------------------------------------------------


def clean_pdf_extracted_text(raw_text: str) -> str:
    """Strip form feeds and standalone running page numbers without altering Lonergan's words."""
    pages = raw_text.split("\x0c")
    if len(pages) > 1 and pages[-1].strip() == "":
        pages = pages[:-1]

    cleaned_pages: list[str] = []
    for page_idx, page in enumerate(pages, start=1):
        lines = [ln.rstrip() for ln in page.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
        # Trim leading/trailing blank lines on each page before checking page numbers
        while lines and lines[0] == "":
            lines.pop(0)
        while lines and lines[-1] == "":
            lines.pop()

        # Strip standalone running page number at top or bottom of page if it matches a bare integer
        # (or '- N -' / 'Page N') near the current page number.
        def _is_running_page_num(s: str) -> bool:
            st = s.strip()
            m = re.match(r"^(?:[-–—]\s*)?(?:page\s+)?(\d{1,3})(?:\s*[-–—])?$", st, re.IGNORECASE)
            if not m:
                return False
            num = int(m.group(1))
            return abs(num - page_idx) <= 2

        if lines and _is_running_page_num(lines[0]):
            lines.pop(0)
            while lines and lines[0] == "":
                lines.pop(0)
        # Strip Microsoft Word margin line-number blocks (contiguous 1, 2, 3, ..., k with k >= 10)
        # emitted at the top of a page by pdftotext (e.g., 85200DTE070).
        margin_run = 0
        for ln in lines:
            if ln.strip() == str(margin_run + 1):
                margin_run += 1
            else:
                break
        if margin_run >= 10:
            lines = lines[margin_run:]
            while lines and lines[0] == "":
                lines.pop(0)
        if lines and _is_running_page_num(lines[-1]):
            lines.pop()
            while lines and lines[-1] == "":
                lines.pop()

        cleaned_pages.append("\n".join(lines))

    joined = "\n\n".join(p for p in cleaned_pages if p)
    # Collapse runs of 3+ blank lines to at most 1 blank line
    out_lines: list[str] = []
    blank_run = 0
    for ln in joined.split("\n"):
        if ln == "":
            blank_run += 1
            if blank_run <= 1:
                out_lines.append("")
        else:
            blank_run = 0
            out_lines.append(ln)
    return "\n".join(out_lines).strip()


def split_editorial_header(
    cleaned_text: str,
    source_mode: str,
) -> tuple[list[str], list[str]]:
    """Separate any verbatim editorial/transcriber banner from Lonergan's body text.

    Returns (editorial_lines, body_lines) without mutating any content words.
    """
    lines = cleaned_text.splitlines()
    if not lines:
        return [], []

    if source_mode == "inline_transcription":
        # 1) Common archive inline preamble: "... The item reads as follows:" / "A472a reads as follows:"
        for idx, ln in enumerate(lines[:20]):
            if re.search(
                r"(?:\bthe\s+item|\b[A-Z]\d+[a-z]?|\b\d+[A-Z0-9]{6,})\s+reads\s+as\s+follows:\s*$",
                ln.strip(),
                re.IGNORECASE,
            ):
                editorial = lines[: idx + 1]
                body = lines[idx + 1 :]
                while body and not body[0].strip():
                    body.pop(0)
                return editorial, body
        # 2) Archive call-number + transcriber note banner (e.g., "A0009a", "Transcription by RD/R. Doran...",
        #    bracketed editorial provenance note before Lonergan's text or "[Fragment A:]").
        inline_editorial_re = re.compile(
            r"(?:^A\d{2,5}[a-z]?$|^\d+[A-Z0-9]{6,}$|"
            r"transcription by\s+(?:rd|r\.\s*doran|robert(?:\s+m\.)?\s+doran)\b|"
            r"^\[(?:these are|this is|editorial|note:|from the reverse|transcribed))",
            re.IGNORECASE,
        )
        last_ed_idx = -1
        for idx, ln in enumerate(lines[:18]):
            st = ln.strip()
            if not st:
                continue
            if re.match(r"^\[Fragment\s+[A-Z]:?\]$", st, re.IGNORECASE) or re.match(r"^§\s*\d+", st):
                break
            if inline_editorial_re.search(st):
                last_ed_idx = idx
                continue
            if len(st) > 120 and not st.startswith("["):
                break
        if last_ed_idx >= 0:
            editorial = lines[: last_ed_idx + 1]
            while editorial and not editorial[-1].strip():
                editorial.pop()
            body = lines[last_ed_idx + 1 :]
            while body and not body[0].strip():
                body.pop(0)
            if body:
                return editorial, body
        return [], lines

    # PDF transcripts: inspect opening lines for transcriber/archive headers
    # (e.g., "Newly typed version RD ...", "Transcribed by ...", "TC 853 ...", "A947 ...",
    # "853A – June 19 1975 Lonergan Workshop", etc. before Q: or before Lonergan's text).
    # First check for explicit Q&A / speaker start (e.g., 94700DTE070, 1974–1979 LW Q&As, 99100DTE080)
    for idx, ln in enumerate(lines[:25]):
        st = ln.strip()
        if (
            re.match(r"^(?:Q|Questions?|Interviewer|Questioner|Lonergan)\s*[:.]\s*", st)
            or re.match(
                r"^(?:Manning|Paul Manning|Ryan(?:['’]s\s+prepared\s+question[^:]*)?)\s*:", st
            )
            or re.match(r"^Lonergan\s*\(continuing\s+response[^)]*\)", st, re.IGNORECASE)
        ):
            if idx > 0:
                editorial = lines[:idx]
                while editorial and not editorial[-1].strip():
                    editorial.pop()
                body = lines[idx:]
                return editorial, body
            break

    # Check for explicit transcriber/archival header lines in the first ~18 lines
    editorial_marker_re = re.compile(
        r"(transcri[bp]|newly typed|rd\s+\w+\s+\d+|robert\s+doran|audio\s+recording|"
        r"^tc\s*\d+|^a\d{2,5}\b|^\d{3,5}[A-Z]?\s*[–—-]\s*|^file\s+\d+|lonergan\s+research\s+institute|"
        r"marquette\s+lonergan|bernard\s+lonergan\s+archive|copyright\s+©|©\s*\d{4}|"
        r"\b\d{3,4}\s*A&B\b|^delivered\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|"
        r"^\d{3,5}[A-Z0-9]{5,}(?:\s*:.*)?$|^BC\d{2}-\d+[A-Z0-9]*\b|"
        r"^\(\d{3,5}[A-Z0-9]{5,}\)(?:\s|$)|\bRegis\s*\d{2}(?:[\s-]+\d+[A-Z0-9]*|[\s-]+Q&A\b)|"
        r"\b(?:recording\s+at|audio)\s+\d{3,5}[A-Z0-9]{5,}\b|\bTC\s*\d+_[A-Z0-9]+\b|^\[Tape\s+shifts\s+to\b)",
        re.IGNORECASE,
    )
    last_editorial_idx = -1
    for idx, ln in enumerate(lines[:18]):
        st = ln.strip()
        if not st:
            continue
        if editorial_marker_re.search(st):
            last_editorial_idx = idx
            continue
        # Stop scanning once we hit a substantial body paragraph (> 120 chars)
        if len(st) > 120:
            break

    if last_editorial_idx >= 0:
        # Include immediately following bracketed editorial description block(s) `[...]`
        # (e.g., 8630ADTE060's `[19 pp. Further notes on history. ...]`) before body text.
        while True:
            scan_idx = last_editorial_idx + 1
            while scan_idx < len(lines) and not lines[scan_idx].strip():
                scan_idx += 1
            if scan_idx >= len(lines):
                break
            first_after = lines[scan_idx].strip()
            if not first_after.startswith("[") or re.match(
                r"^\[Fragment\s+[A-Z]:?\]", first_after, re.IGNORECASE
            ):
                break
            bracket_end = -1
            for j in range(scan_idx, min(len(lines), scan_idx + 8)):
                st_j = lines[j].strip()
                if not st_j or re.match(r"^\d+\s*[.\-–—]\s+", st_j):
                    break
                if st_j.endswith("]"):
                    bracket_end = j
                    break
            if bracket_end >= scan_idx:
                last_editorial_idx = bracket_end
            else:
                break

        editorial = lines[: last_editorial_idx + 1]
        while editorial and not editorial[-1].strip():
            editorial.pop()
        body = lines[last_editorial_idx + 1 :]
        while body and not body[0].strip():
            body.pop(0)
        if body:
            return editorial, body

    return [], lines


def build_normalized_document(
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
    source_mode: str,
    source_tier: str,
    raw_sha256: str,
    cwl_correspondence: str | None,
    editorial_lines: list[str],
    body_lines: list[str],
) -> str:
    """Emit canonical normalized plain text with deterministic provenance/editorial/body separation."""
    header_lines = [
        "[Archival Provenance]",
        f"Work: {title}",
        f"Author: Bernard Lonergan (Archive author field: {author_raw})",
        f"Corpus ID: {corpus_id}",
        f"Archive SKU: {sku}",
        f"Archival Ref: {archivalnum or '(unspecified)'}",
        f"Date / Venue: {date_venue or decade or '(unspecified)'}",
        f"Archive URL: {archive_url}",
        f"Media URL: {media_url or '(inline transcription)'}",
        f"Source Mode: {source_mode}",
        f"Source Tier: {source_tier}",
        f"Raw SHA-256: {raw_sha256}",
    ]
    if cwl_correspondence:
        header_lines.append(f"CWL Correspondence: {cwl_correspondence}")

    out_parts: list[str] = ["\n".join(header_lines)]

    if editorial_lines:
        ed_block = "\n".join(editorial_lines).strip()
        if ed_block:
            out_parts.append("[Editorial / Transcriber Header]\n" + ed_block)

    body_block = "\n".join(body_lines).strip()
    return "\n\n".join(out_parts) + "\n---\n" + body_block + "\n"


def slugify_title(title: str, max_len: int = 48) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(slug) > max_len:
        slug = slug[:max_len].rstrip("-")
    return slug or "untitled"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def process_sku_item(
    spec: dict[str, Any],
    fetcher: PoliteFetcher,
    root: pathlib.Path,
    *,
    dry_run: bool = False,
    force_fetch: bool = False,
    wordlist: frozenset[str] | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Execute Stages 1–4 for one approved SKU.

    Returns (manifest_entry, registry_entry_or_none).
    NEVER promotes REVIEW_TIER2A, REOCR_TIER2B, or REJECT_TIER3 into corpus/{essays,lectures,notes}/.
    """
    sku = str(spec["sku"]).strip().upper()
    raw_dir = root / "corpus" / "_raw" / "bla"
    raw_pdf_path = raw_dir / f"{sku}.pdf"
    receipt_path = raw_dir / f"{sku}.receipt.json"

    record, search_resp = fetcher.fetch_archive_record(sku)
    author_ok, author_reason = check_author_and_provenance(record)
    author_raw = str(record.get("author") or "")
    archive_title = str(record.get("title") or "").strip()
    title = str(spec.get("title") or archive_title or sku).strip()
    archivalnum = str(record.get("archivalnum") or "").strip()
    decade = str(record.get("decade") or "").strip()
    languages = record.get("language") or []
    if isinstance(languages, str):
        languages = [languages]
    media_type = str(record.get("media_type") or "").strip()
    media_path = str(record.get("media_path") or "").strip()
    archive_url = f"{ARCHIVE_ITEM_BASE}{sku.lower()}/"

    collection = str(spec.get("collection") or "notes").strip()
    if collection not in VALID_COLLECTIONS:
        raise ValueError(f"Invalid collection {collection!r} for {sku}; expected one of {sorted(VALID_COLLECTIONS)}")

    corpus_id = str(spec.get("corpus_id") or f"bla-{sku.lower()}-{slugify_title(title)}")
    source_mode = str(spec.get("source_mode") or "pdf").strip()
    gate_only = bool(spec.get("gate_only", False))
    date_venue = str(spec.get("date_venue") or decade or "").strip()
    edition = str(spec.get("edition") or f"Bernard Lonergan Archive ({archivalnum or sku})").strip()
    cwl_correspondence = spec.get("cwl_correspondence")
    provenance_note = str(
        spec.get("provenance_note")
        or f"Bernard Lonergan Archive primary item ({archivalnum or sku}, {decade or 'undated'})."
    ).strip()

    base_entry: dict[str, Any] = {
        "sku": sku,
        "corpus_id": corpus_id,
        "collection": collection,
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
        "media_url": None,
        "source_mode": source_mode,
        "cwl_correspondence": cwl_correspondence,
        "license_status": "copyrighted_local_only",
        "provenance_note": provenance_note,
        "gate_only": gate_only,
    }

    if not author_ok:
        base_entry.update(
            {
                "gate_verdict": "REJECT_TIER3",
                "gate_reasons": [author_reason],
                "gate_metrics": {},
                "raw_sha256": None,
                "text_sha256": None,
                "ingest_status": "rejected",
            }
        )
        return base_entry, None

    # Stage 2 & 3 by source_mode
    if source_mode == "inline_transcription":
        raw_html = str(record.get("transcription") or "")
        raw_bytes = raw_html.encode("utf-8")
        raw_digest = sha256_bytes(raw_bytes)
        receipt = {
            "sku": sku,
            "source_mode": "inline_transcription",
            "url": ARCHIVE_SEARCH_URL,
            "archive_url": archive_url,
            "retrieved_utc": search_resp["retrieved_utc"],
            "http_status": search_resp["status"],
            "content_type": search_resp["content_type"],
            "etag": search_resp["etag"],
            "last_modified": search_resp["last_modified"],
            "raw_bytes": len(raw_bytes),
            "raw_sha256": raw_digest,
        }
        if not dry_run:
            raw_dir.mkdir(parents=True, exist_ok=True)
            receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

        gate = probe_inline_transcription(raw_html)
        verdict = gate["verdict"]
        source_tier = "bla_tier1a_inline"
        cleaned_text = gate["clean_text"]
        media_url = None
        if media_path:
            media_url = urllib.parse.urljoin(ARCHIVE_MEDIA_BASE, urllib.parse.quote(media_path.lstrip("/"), safe="/"))
        base_entry["media_url"] = media_url
        base_entry["raw_bytes"] = len(raw_bytes)
        base_entry["raw_sha256"] = raw_digest
        base_entry["gate_verdict"] = verdict
        base_entry["gate_reasons"] = gate["reasons"]
        base_entry["gate_metrics"] = gate["metrics"]
        base_entry["retrieved_utc"] = receipt["retrieved_utc"]
    else:
        # PDF mode
        if not media_path:
            base_entry.update(
                {
                    "gate_verdict": "REJECT_TIER3",
                    "gate_reasons": ["Archive record has no media_path for PDF download"],
                    "gate_metrics": {},
                    "raw_sha256": None,
                    "text_sha256": None,
                    "ingest_status": "rejected",
                }
            )
            return base_entry, None

        media_url, url_notes = fetcher.resolve_media_url(media_path, media_type)
        base_entry["media_url"] = media_url
        if url_notes:
            base_entry["url_resolution_notes"] = url_notes

        if raw_pdf_path.is_file() and receipt_path.is_file() and not force_fetch:
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
            pdf_bytes = raw_pdf_path.read_bytes()
            raw_digest = sha256_bytes(pdf_bytes)
            receipt["raw_sha256"] = raw_digest
            receipt["raw_bytes"] = len(pdf_bytes)
        else:
            pdf_resp = fetcher.request(media_url, method="GET", expect_binary=True)
            pdf_bytes = pdf_resp["body"]
            raw_digest = sha256_bytes(pdf_bytes)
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
                "raw_sha256": raw_digest,
            }
            if not dry_run:
                raw_dir.mkdir(parents=True, exist_ok=True)
                raw_pdf_path.write_bytes(pdf_bytes)
                receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

        if dry_run and not raw_pdf_path.is_file():
            # Probe via a temporary file in dry-run without leaving local artifacts
            import tempfile

            with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
                tmp.write(pdf_bytes)
                tmp.flush()
                gate, raw_pdf_text = probe_pdf(pathlib.Path(tmp.name), wordlist=wordlist)
        else:
            gate, raw_pdf_text = probe_pdf(raw_pdf_path, wordlist=wordlist)

        verdict = gate["verdict"]
        source_tier = "bla_tier1a_pdf"
        cleaned_text = clean_pdf_extracted_text(raw_pdf_text)
        base_entry["raw_bytes"] = len(pdf_bytes)
        base_entry["raw_sha256"] = raw_digest
        base_entry["gate_verdict"] = verdict
        base_entry["gate_reasons"] = gate["reasons"]
        base_entry["gate_metrics"] = gate["metrics"]
        base_entry["retrieved_utc"] = receipt["retrieved_utc"]

    # Stage 4 — Promote PASS_TIER1A ONLY (and never promote gate_only items)
    if verdict != "PASS_TIER1A" or gate_only:
        status = "held_for_review" if verdict in ("REVIEW_TIER2A", "REOCR_TIER2B") or gate_only else "rejected"
        base_entry.update(
            {
                "rel_path": None,
                "source_tier": (
                    "bla_tier2a_qc"
                    if verdict == "REVIEW_TIER2A"
                    else ("bla_tier2b_reocr" if verdict == "REOCR_TIER2B" else "bla_tier3_rejected")
                ),
                "text_bytes": None,
                "text_lines": None,
                "text_words": None,
                "text_sha256": None,
                "ingest_status": status,
            }
        )
        return base_entry, None

    editorial_lines, body_lines = split_editorial_header(cleaned_text, source_mode)
    normalized = build_normalized_document(
        corpus_id=corpus_id,
        title=title,
        sku=sku,
        author_raw=author_raw,
        archivalnum=archivalnum,
        decade=decade,
        date_venue=date_venue,
        archive_url=archive_url,
        media_url=base_entry["media_url"],
        source_mode=source_mode,
        source_tier=source_tier,
        raw_sha256=base_entry["raw_sha256"],
        cwl_correspondence=cwl_correspondence,
        editorial_lines=editorial_lines,
        body_lines=body_lines,
    )
    norm_bytes = normalized.encode("utf-8")
    norm_sha = sha256_bytes(norm_bytes)
    rel_path = f"corpus/{collection}/{corpus_id}.txt"
    out_path = root / rel_path

    if not dry_run:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(norm_bytes)

    line_count = len(normalized.splitlines())
    word_count = len(normalized.split())

    base_entry.update(
        {
            "rel_path": rel_path,
            "source_tier": source_tier,
            "text_bytes": len(norm_bytes),
            "text_lines": line_count,
            "text_words": word_count,
            "text_sha256": norm_sha,
            "editorial_header_lines": len(editorial_lines),
            "ingest_status": "promoted" if not dry_run else "would_promote",
        }
    )

    registry_entry = {
        "book_id": corpus_id,
        "filename": f"{corpus_id}.txt",
        "rel_path": rel_path,
        "collection": collection,
        "title": title,
        "edition": edition,
        "source_tier": source_tier,
        "archive_sku": sku,
        "archive_url": archive_url,
        "raw_sha256": base_entry["raw_sha256"],
        "parser": "archival_document",
    }
    return base_entry, registry_entry


def load_target_specs(args: argparse.Namespace) -> list[dict[str, Any]]:
    if args.manifest:
        raw = json.loads(args.manifest.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return raw
        if isinstance(raw, dict) and isinstance(raw.get("items"), list):
            return raw["items"]
        raise ValueError(f"Unsupported manifest structure in {args.manifest}")
    if args.skus:
        specs: list[dict[str, Any]] = []
        pilot_by_sku = {item["sku"]: item for item in PILOT_V1_SPECS}
        for chunk in args.skus:
            for sku in chunk.split(","):
                s = sku.strip().upper()
                if not s:
                    continue
                if s in pilot_by_sku:
                    specs.append(dict(pilot_by_sku[s]))
                else:
                    specs.append({"sku": s, "collection": "notes", "source_mode": "pdf"})
        return specs
    # Default: bounded 4+1 pilot
    return [dict(item) for item in PILOT_V1_SPECS]


def merge_registry(
    registry_path: pathlib.Path,
    new_entries: list[dict[str, Any]],
) -> dict[str, Any]:
    existing_works: list[dict[str, Any]] = []
    if registry_path.is_file():
        loaded = json.loads(registry_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict) and isinstance(loaded.get("works"), list):
            existing_works = loaded["works"]

    by_id: dict[str, dict[str, Any]] = {w["book_id"]: w for w in existing_works}
    order: list[str] = [w["book_id"] for w in existing_works]
    for entry in new_entries:
        bid = entry["book_id"]
        if bid not in by_id:
            order.append(bid)
        by_id[bid] = entry

    return {
        "schema_version": 1,
        "works": [by_id[bid] for bid in order],
    }


def build_parser() -> argparse.ArgumentParser:
    root = repo_root()
    parser = argparse.ArgumentParser(
        description="Polite, quality-gated ingestion pipeline for Bernard Lonergan Archive primary texts."
    )
    parser.add_argument(
        "--manifest",
        type=pathlib.Path,
        help="Input JSON manifest/spec file listing target SKUs.",
    )
    parser.add_argument(
        "--skus",
        action="append",
        help="Comma-separated or repeatable archive SKUs to process (defaults to bounded 4+1 pilot if neither --manifest nor --skus is passed).",
    )
    parser.add_argument(
        "--output-manifest",
        type=pathlib.Path,
        default=root / "corpus" / "manifests" / "pilot-v1.json",
        help="Path to write metadata-only acquisition manifest JSON.",
    )
    parser.add_argument(
        "--registry",
        type=pathlib.Path,
        default=root / "corpus" / "manifests" / "indexed_works.json",
        help="Path to write/update declarative registry for scripts/index_corpus.py.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=MIN_REQUEST_INTERVAL_SECONDS,
        help=f"Minimum delay in seconds between HTTP requests (>= {MIN_REQUEST_INTERVAL_SECONDS}).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Probe and classify without writing promoted texts, manifests, or registry.",
    )
    parser.add_argument(
        "--force-fetch",
        action="store_true",
        help="Re-download raw PDFs even if already cached in corpus/_raw/bla/.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = repo_root()

    try:
        specs = load_target_specs(args)
        fetcher = PoliteFetcher(min_interval=args.delay)
        wordlist = load_english_wordlist()

        manifest_items: list[dict[str, Any]] = []
        promoted_registry_entries: list[dict[str, Any]] = []

        for spec in specs:
            entry, reg_entry = process_sku_item(
                spec,
                fetcher,
                root,
                dry_run=args.dry_run,
                force_fetch=args.force_fetch,
                wordlist=wordlist,
            )
            manifest_items.append(entry)
            if reg_entry is not None:
                promoted_registry_entries.append(reg_entry)
            print(
                f"[{entry['gate_verdict']:<13}] {entry['sku']} -> {entry['ingest_status']}"
                + (f" ({entry['rel_path']})" if entry.get("rel_path") else "")
            )

        manifest_doc = {
            "schema_version": 1,
            "wave": args.output_manifest.stem,
            "generated_utc": utc_now_iso(),
            "policy": {
                "sole_lonergan_allowlist": sorted(SOLE_LONERGAN_AUTHORS),
                "min_request_interval_seconds": args.delay,
                "public_repo_rule": "Metadata only; full texts and raw PDFs are strictly gitignored.",
            },
            "items": manifest_items,
        }

        if not args.dry_run:
            args.output_manifest.parent.mkdir(parents=True, exist_ok=True)
            args.output_manifest.write_text(
                json.dumps(manifest_doc, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            registry_doc = merge_registry(args.registry, promoted_registry_entries)
            args.registry.parent.mkdir(parents=True, exist_ok=True)
            args.registry.write_text(
                json.dumps(registry_doc, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            print(f"Wrote manifest: {args.output_manifest}")
            print(f"Wrote registry: {args.registry} ({len(registry_doc['works'])} promoted works)")
        else:
            print("Dry run complete; no files written.")
        return 0
    except PoliteFetchAbortError as exc:
        print(f"ABORTED (polite fetch guardrail): {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

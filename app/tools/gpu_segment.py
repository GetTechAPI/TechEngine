"""Propose ``segment`` for graphics records from what their name states.

Run with ``python -m app.tools.gpu_segment <data dir> [--apply]``. Without
``--apply`` nothing is written: the helper prints how many records get each
value and lists the records it left alone because their name says two things.

The rules never guess. A value is proposed only when the name says it:

- **laptop**: "Laptop GPU", "Mobile", "Mobility", "Max-Q", "Max-P", GeForce "Go",
  or a trailing ``M`` on the model number of a family in :data:`TRAILING_M_FAMILIES`
  (``GeForce GTX 980M``, ``Radeon HD 7970M``, ``Arc A370M``).
- **workstation**: "Quadro", "RTX A<digits>", "RTX PRO", "Radeon Pro", "FirePro",
  "Arc Pro".
- **datacenter**: "Tesla", A100/H100/H200/B100/B200, "Instinct", "Data Center GPU".
- **desktop**: a consumer name (GeForce, Radeon, Arc A/B) with none of the
  markers above, when either
  - it belongs to a product line whose laptop parts all carry a marker
    (:data:`_DESKTOP_FAMILY`: GeForce GTX 9xx/10xx/16xx, RTX 20–50; Radeon RX
    400/500, Vega, 5000–9000; Arc A/B), so an unmarked name is the desktop card
    (OEM and regional names such as "D" or "GRE" included), except the models in
    :data:`LAPTOP_ONLY`, which were only ever laptop parts, and a suffix ending in
    ``M`` ("RTX 3070 TiM"); or
  - a cited Wikipedia link points at a desktop table (a section in
    :data:`DESKTOP_SECTIONS`).
  Otherwise: no value.

A name with markers of two segments ("Quadro P5200 Mobile"), or of an embedded or
automotive module ("Embedded", "DRIVE"), gets no value and is listed as unsure.
A record that already has a segment is never changed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

_LAPTOP = re.compile(
    r"\bLaptop GPU\b|\bMobile\b|\bMobility\b|\bMax-[QP]\b|\bGeForce\d? Go\b|\bGo ?\d", re.I
)
_WORKSTATION = re.compile(
    r"\bQuadro|\bRTX A\d+\b|\bRTX PRO\b|\bRadeon Pro\b|\bFirePro\b|\bArc Pro\b", re.I
)
_DATACENTER = re.compile(r"\bTesla\b|\b[ABH][12]00\b|\bInstinct\b|\bData Center GPU\b", re.I)
_EMBEDDED = re.compile(r"\bEmbedded\b|\bDRIVE\b")  # embedded and automotive modules

# Families whose model numbers mark a mobile part with a trailing "M"
# (GeForce GTX 980M, Radeon HD 7970M, Radeon RX 6800M, Arc A370M, Quadro K2000M).
# "Quadro M4000" or "Tesla M40" put the M in front: that is an architecture, not this.
TRAILING_M_FAMILIES = ("GeForce", "Radeon", "Mobility Radeon", "Arc", "Quadro", "FirePro")
_TRAILING_M = re.compile(
    r"^(?:" + "|".join(re.escape(f) for f in TRAILING_M_FAMILIES) + r")\b.*?"
    r"\b[A-Z]{0,3}\d{2,5}M\b"
)

# Consumer lines: a desktop part when a cited source files it in a desktop table.
_CONSUMER = re.compile(r"^(?:GeForce|Radeon|Arc [AB]\d)", re.I)

# Product lines in which every laptop part is named with a marker, so a name with
# none is the desktop card. "Radeon RX Vega M" is the integrated graphics of
# Kaby Lake-G, not an RX Vega card.
_DESKTOP_FAMILY = re.compile(
    r"^(?:GeForce (?:GTX (?:9\d\d|10\d0|16\d0)|RTX [2-5]0\d0)"
    r"|Radeon RX (?:[45]\d0D?|Vega(?! M\b)|[5679]\d{3})"  # 470D, 560D: China
    r"|Arc [AB]\d{3})\b"
)
# Models of those lines that were never sold as desktop cards, though named without
# a marker: the RTX 2050 and GTX 1650 Ti shipped in laptops only, and the Arc A350
# exists only as the A350M.
LAPTOP_ONLY = ("GeForce RTX 2050", "GeForce GTX 1650 Ti", "Arc A350")
_LAPTOP_ONLY = re.compile(
    r"^(?:" + "|".join(re.escape(n) for n in LAPTOP_ONLY) + r")(?![\w-])"
)
_M_SUFFIX = re.compile(r"\b(?!OEM\b)[A-Za-z]*[a-z]M\b")  # "3070 TiM"

# Sections of Wikipedia's GPU lists and articles that hold desktop cards only.
# Mobile parts sit in their own sections ("GeForce 900M (9xxM) series",
# "Radeon HD 7000M series", "Mobility Radeon …"), which are not listed here.
DESKTOP_SECTIONS = frozenset({
    "GeForce2 series", "GeForce2 MX", "GeForce4 MX",
    "GeForce FX (5xxx) series", "GeForce 6 (6xxx) series", "GeForce 7 (7xxx) series",
    "GeForce 7950 GX2", "GeForce 9 (9xxx) series", "GeForce 100 series",
    "GeForce 200 series", "GeForce 400 series", "GeForce 500 series",
    "GeForce 600 series", "GeForce 700 series", "GeForce 900 (9xx) series",
    "GeForce 10 series", "GeForce RTX 20 series", "GeForce RTX 30 series",
    "GeForce RTX 40 series", "GeForce RTX 50 series",
    "Radeon R100 series", "Radeon R200 series", "Radeon R200 (8xxx, 9xxx) series",
    "AGP (9000 series, X1000 series)", "AGP (X7xx, X8xx)",
    "PCIe (X3xx, X5xx, X6xx, X1000 series)", "PCIe (X5xx, X7xx, X8xx, X1000 series)",
    "Radeon X1000 series", "Radeon HD 2000 series", "Radeon HD 3000 series",
    "Radeon HD 4000 series", "Radeon HD 5000 series", "Radeon HD 6000 series",
    "Radeon HD 7000 series", "Radeon 200 series", "Radeon 300 series",
    "Radeon 400 series", "Radeon 500 series", "Radeon RX 6000 series",
    "Radeon RX 7000 series", "Radeon RX 9000 series",
})


@dataclass(frozen=True)
class Proposal:
    segment: str | None
    reason: str  # which rule decided, or why nothing was proposed


def wikipedia_sections(urls: list[str]) -> list[str]:
    """Section titles the record's Wikipedia links point at, decoded."""
    out = []
    for url in urls:
        parts = urlsplit(url)
        if parts.netloc.endswith("wikipedia.org") and parts.fragment:
            out.append(unquote(parts.fragment).replace("_", " "))
    return out


def name_segments(name: str) -> set[str]:
    """Every segment the name itself states."""
    found = set()
    if _LAPTOP.search(name) or _TRAILING_M.search(name):
        found.add("laptop")
    if _WORKSTATION.search(name):
        found.add("workstation")
    if _DATACENTER.search(name):
        found.add("datacenter")
    return found


def propose(record: dict[str, Any]) -> Proposal:
    name = str(record.get("name") or "")
    if _EMBEDDED.search(name):
        return Proposal(None, "unsure: embedded or automotive module")
    stated = name_segments(name)
    if len(stated) > 1:
        return Proposal(None, "unsure: name states " + " and ".join(sorted(stated)))
    if stated:
        return Proposal(stated.pop(), "name")
    if not _CONSUMER.search(name):
        return Proposal(None, "no marker")
    if _DESKTOP_FAMILY.search(name):
        if _LAPTOP_ONLY.search(name):
            return Proposal(None, "unsure: laptop-only model named without a marker")
        if _M_SUFFIX.search(name):
            return Proposal(None, "unsure: model suffix ends in M")
        return Proposal("desktop", "desktop family")
    sections = wikipedia_sections(list(record.get("source_urls") or []))
    if any(section in DESKTOP_SECTIONS for section in sections):
        return Proposal("desktop", "desktop table")
    return Proposal(None, "consumer, no desktop table cited")


def with_segment(record: dict[str, Any], segment: str) -> dict[str, Any]:
    """The record with ``segment`` placed after ``architecture`` (else at the end)."""
    out: dict[str, Any] = {}
    for key, value in record.items():
        out[key] = value
        if key == "architecture":
            out["segment"] = segment
    out.setdefault("segment", segment)
    return out


def run(data_dir: Path, apply: bool = False) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    unsure: list[tuple[str, str, str]] = []
    written = 0
    for path in sorted((data_dir / "gpu").rglob("*.json")):
        record = json.loads(path.read_text("utf-8"))
        if record.get("segment") is not None:
            counts["already set"] += 1
            continue
        proposal = propose(record)
        counts[proposal.segment or proposal.reason] += 1
        if proposal.reason.startswith("unsure"):
            unsure.append((str(record.get("slug")), str(record.get("name")), proposal.reason))
        if apply and proposal.segment is not None:
            text = json.dumps(with_segment(record, proposal.segment), indent=2,
                              ensure_ascii=False) + "\n"
            path.write_text(text, "utf-8")
            written += 1
    return {"counts": dict(counts), "unsure": unsure, "written": written}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Propose segment for GPU records by name")
    parser.add_argument("data_dir", type=Path, help="the TechAPI data directory")
    parser.add_argument("--apply", action="store_true", help="write the proposed values")
    args = parser.parse_args(argv)
    result = run(args.data_dir, apply=args.apply)
    for key, count in sorted(result["counts"].items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"{count:6d}  {key}")
    print(f"\nunsure ({len(result['unsure'])}):")
    for slug, name, reason in result["unsure"]:
        print(f"  {slug}\t{name}\t{reason}")
    if args.apply:
        print(f"\nwrote segment to {result['written']} records")
    return 0


if __name__ == "__main__":
    sys.exit(main())

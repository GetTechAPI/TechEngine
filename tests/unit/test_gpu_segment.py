"""GPU ``segment``: validator values, search column and the name-based helper."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app import validate
from app.static_api import search_fields, search_row
from app.tools import gpu_segment
from app.tools.gpu_segment import propose

SRC = ["https://example.com"]
BRAND = {"slug": "acme", "name": "Acme", "country": "US",
         "categories": ["gpu-designer"], "source_urls": SRC}
GPU = {"slug": "acme-g1", "name": "G1", "manufacturer": "acme", "architecture": None,
       "release_date": None, "memory_gb": None, "memory_type": None, "memory_bus_bit": None,
       "base_clock_mhz": None, "boost_clock_mhz": None, "tdp_w": None, "pcie_version": None,
       "verified": False, "source_urls": SRC}
GPU_REL = "gpu/acme/unknown/consumer/acme-g1.json"
NV = "https://en.wikipedia.org/wiki/List_of_Nvidia_graphics_processing_units"
AMD = "https://en.wikipedia.org/wiki/List_of_AMD_graphics_processing_units"


def _put(root: Path, rel: str, rec: dict[str, Any]) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")


def _errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rec: dict[str, Any]) -> list[str]:
    monkeypatch.setattr(validate, "DATA_DIR", tmp_path)
    _put(tmp_path, "brand/us/acme.json", BRAND)
    _put(tmp_path, GPU_REL, rec)
    return validate.validate()


@pytest.mark.parametrize("segment", [None, *sorted(validate.GPU_SEGMENTS)])
def test_validator_accepts_segments(tmp_path, monkeypatch, segment) -> None:
    assert _errors(tmp_path, monkeypatch, {**GPU, "segment": segment}) == []


def test_validator_accepts_missing_segment(tmp_path, monkeypatch) -> None:
    assert _errors(tmp_path, monkeypatch, GPU) == []


@pytest.mark.parametrize("segment", ["mobile", "server", "consumer", "Desktop", ""])
def test_validator_rejects_other_values(tmp_path, monkeypatch, segment) -> None:
    errors = _errors(tmp_path, monkeypatch, {**GPU, "segment": segment})
    assert len(errors) == 1 and "segment" in errors[0]


def test_search_column() -> None:
    fields = search_fields("gpus")
    assert fields[fields.index("memory_gb") + 1] == "segment"
    row = dict(zip(fields, search_row("gpus", {"slug": "g", "name": "G", "memory_gb": 8,
                                               "segment": "desktop"}), strict=True))
    assert row["segment"] == "desktop"
    assert dict(zip(fields, search_row("gpus", {"slug": "g"}), strict=True))["segment"] is None


@pytest.mark.parametrize(("name", "segment"), [
    ("GeForce RTX 4080 Laptop GPU", "laptop"),
    ("GeForce GTX 1650 Mobile", "laptop"),
    ("GeForce RTX 2070 Max-Q", "laptop"),
    ("GeForce GTX 1080 Max-P", "laptop"),
    ("Mobility Radeon HD 5730", "laptop"),
    ("GeForce Go 7600", "laptop"),
    ("GeForce4 Go 420", "laptop"),
    ("GeForce GTX 980M", "laptop"),
    ("GeForce 9400M G", "laptop"),
    ("Radeon HD 7970M", "laptop"),
    ("Radeon RX 6800M", "laptop"),
    ("Arc A370M", "laptop"),
    ("Quadro FX 4500", "workstation"),
    ("Quadro M4000", "workstation"),  # a leading M is the architecture
    ("RTX A6000", "workstation"),
    ("RTX PRO 6000 Blackwell", "workstation"),
    ("Radeon Pro W7900", "workstation"),
    ("FirePro V8700", "workstation"),
    ("Arc Pro A60", "workstation"),
    ("Tesla K80", "datacenter"),
    ("Tesla M40", "datacenter"),
    ("A100 PCIe 80 GB", "datacenter"),
    ("H100 SXM5 80 GB", "datacenter"),
    ("H200", "datacenter"),
    ("B200", "datacenter"),
    ("Radeon Instinct MI50", "datacenter"),
    ("Data Center GPU Max 1100", "datacenter"),
])
def test_name_rules(name, segment) -> None:
    assert propose({"name": name, "source_urls": SRC}) == gpu_segment.Proposal(segment, "name")


@pytest.mark.parametrize("name", [
    "Quadro P5200 Mobile",  # laptop and workstation
    "Radeon Pro 5500M",
    "Tesla M6 Mobile",  # datacenter and laptop
    "RTX A500 Embedded",
    "DRIVE A100 PROD",
])
def test_two_segments_or_embedded_is_unsure(name) -> None:
    proposal = propose({"name": name, "source_urls": [f"{NV}#GeForce_RTX_40_series"]})
    assert proposal.segment is None
    assert proposal.reason.startswith("unsure")


def test_desktop_needs_a_desktop_table() -> None:
    gtx = {"name": "GeForce GTX 780"}  # before the lines of the desktop family
    assert propose({**gtx, "source_urls": [f"{NV}#GeForce_700_series"]}).segment == "desktop"
    assert propose({**gtx, "source_urls": [NV]}).segment is None  # no section named
    assert propose({**gtx, "source_urls": ["https://example.com/#GeForce_700_series"]}
                   ).segment is None  # not Wikipedia
    hd = {"name": "Radeon HD 7570"}
    assert propose({**hd, "source_urls": [f"{AMD}#Radeon_HD_7000_series"]}).segment == "desktop"
    assert propose({**hd, "source_urls": [f"{AMD}#Radeon_HD_7000M_series"]}).segment is None
    agp = {"name": "Radeon 9800 XT",
           "source_urls": [f"{AMD}#AGP_%289000_series%2C_X1000_series%29"]}
    assert propose(agp).segment == "desktop"  # percent-encoded section title
    # A laptop name in a desktop table is still a laptop part.
    assert propose({"name": "GeForce GTX 1060 Max-Q",
                    "source_urls": [f"{NV}#GeForce_10_series"]}).segment == "laptop"


def test_other_names_get_nothing() -> None:
    for name in ("Voodoo3 3000 AGP", "UHD Graphics 770", "NVS 290", "Jetson Orin Nano 4 GB"):
        assert propose({"name": name, "source_urls": [f"{NV}#GeForce_RTX_40_series"]}) \
            == gpu_segment.Proposal(None, "no marker")


def test_run_dry_and_apply(tmp_path: Path, capsys) -> None:
    laptop = {**GPU, "slug": "g-m", "name": "GeForce GTX 980M", "architecture": "Maxwell"}
    desktop = {**GPU, "slug": "g-d", "name": "GeForce RTX 4090",
               "source_urls": [f"{NV}#GeForce_RTX_40_series"]}
    unsure = {**GPU, "slug": "g-u", "name": "Quadro P5200 Mobile"}
    kept = {**GPU, "slug": "g-k", "name": "GeForce GTX 980M", "segment": "desktop"}
    for rec in (laptop, desktop, unsure, kept):
        _put(tmp_path, f"gpu/acme/unknown/consumer/{rec['slug']}.json", rec)
    before = {p: p.read_text() for p in tmp_path.rglob("*.json")}

    assert gpu_segment.main([str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "1  laptop" in out and "1  desktop" in out and "1  already set" in out
    assert "g-u\tQuadro P5200 Mobile\tunsure: name states laptop and workstation" in out
    assert {p: p.read_text() for p in tmp_path.rglob("*.json")} == before  # dry run

    result = gpu_segment.run(tmp_path, apply=True)
    assert result["written"] == 2
    folder = tmp_path / "gpu" / "acme" / "unknown" / "consumer"
    written = json.loads((folder / "g-m.json").read_text())
    assert written["segment"] == "laptop"
    keys = list(written)
    assert keys[keys.index("architecture") + 1] == "segment"
    assert json.loads((folder / "g-d.json").read_text())["segment"] == "desktop"
    assert "segment" not in json.loads((folder / "g-u.json").read_text())
    assert json.loads((folder / "g-k.json").read_text())["segment"] == "desktop"  # never changed


@pytest.mark.parametrize("name", [
    "GeForce GTX 970", "GeForce GTX 980 Ti", "GeForce GTX 1060 6GB", "GeForce GTX 1660 Super",
    "GeForce RTX 2060 Super", "GeForce RTX 3060 OEM", "GeForce RTX 4090 D",
    "GeForce RTX 5090 D V2", "Radeon RX 480", "Radeon RX 560D", "Radeon RX Vega 64",
    "Radeon RX 5700 XT", "Radeon RX 6750 GRE 10 GB", "Radeon RX 7900 XTX",
    "Radeon RX 9070 XT", "Arc A770 16GB", "Arc B580",
])
def test_desktop_family_without_a_link(name) -> None:
    assert propose({"name": name, "source_urls": [NV]}) == \
        gpu_segment.Proposal("desktop", "desktop family")


@pytest.mark.parametrize(("name", "segment"), [
    ("GeForce RTX 4080 Laptop GPU", "laptop"),  # markers come first
    ("GeForce RTX 3080 Max-Q", "laptop"),
    ("GeForce GTX 1060 Mobile", "laptop"),
    ("GeForce GTX 980M", "laptop"),
    ("Radeon RX 6800M", "laptop"),
    ("Arc A370M", "laptop"),
    ("GeForce GTX 1650 Ti Max-Q", "laptop"),
])
def test_markers_beat_the_family(name, segment) -> None:
    assert propose({"name": name, "source_urls": [NV]}).segment == segment


@pytest.mark.parametrize(("name", "reason"), [
    ("GeForce RTX 2050", "unsure: laptop-only model named without a marker"),
    ("GeForce GTX 1650 Ti", "unsure: laptop-only model named without a marker"),
    ("Arc A350", "unsure: laptop-only model named without a marker"),
    ("GeForce RTX 3070 TiM", "unsure: model suffix ends in M"),
    ("Radeon RX Vega M GH", "consumer, no desktop table cited"),  # Kaby Lake-G graphics
    ("Radeon RX 6800S", "consumer, no desktop table cited"),  # S and X suffixes stay out
    ("Radeon RX 580X", "consumer, no desktop table cited"),
    ("GeForce MX450", "consumer, no desktop table cited"),
])
def test_family_exceptions(name, reason) -> None:
    assert propose({"name": name, "source_urls": [NV]}) == gpu_segment.Proposal(None, reason)


def test_family_keeps_other_lines_out() -> None:
    assert propose({"name": "GeForce GTX 1650 Super", "source_urls": []}).segment == "desktop"
    assert propose({"name": "GeForce GTX 780", "source_urls": []}).segment is None
    assert propose({"name": "Radeon R9 390", "source_urls": []}).segment is None
    assert propose({"name": "RTX A4000 Embedded", "source_urls": []}).segment is None

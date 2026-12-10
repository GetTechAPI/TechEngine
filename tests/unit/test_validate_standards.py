"""Validator rules for standards, and the CPU/GPU launch-price bounds."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app import validate

SRC = ["https://example.com"]
BRAND = {"slug": "acme", "name": "Acme", "country": "US",
         "categories": ["cpu-designer"], "source_urls": SRC}
STANDARD = {"slug": "ddr4-3200", "name": "DDR4-3200", "kind": "memory_speed_grade",
            "aliases": ["PC4-25600"],
            "specs": {"generation": "DDR4", "data_rate_mt_s": 3200, "memory_clock_mhz": 1600,
                      "timings": ["20-20-20", "22-22-22"], "voltage_v": None},
            "verified": False, "source_urls": SRC}
REL = "standard/memory_speed_grade/ddr4-3200.json"
CPU_REL = "cpu/acme/unknown/unknown/acme-c1.json"
GPU_REL = "gpu/acme/unknown/desktop/acme-g1.json"


def _put(root: Path, rel: str, rec: dict[str, Any]) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec), encoding="utf-8")


def _errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
            records: dict[str, dict[str, Any]], only: set[str] | None = None) -> list[str]:
    monkeypatch.setattr(validate, "DATA_DIR", tmp_path)
    _put(tmp_path, "brand/us/acme.json", BRAND)
    for rel, rec in records.items():
        _put(tmp_path, rel, rec)
    return validate.validate(only)


def _one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **changes: Any) -> list[str]:
    return _errors(tmp_path, monkeypatch, {REL: {**STANDARD, **changes}})


def test_valid_standard(tmp_path, monkeypatch) -> None:
    assert _errors(tmp_path, monkeypatch, {REL: STANDARD}) == []


def test_missing_or_empty_folder_is_an_empty_collection(tmp_path, monkeypatch) -> None:
    assert _errors(tmp_path, monkeypatch, {}) == []
    assert not (tmp_path / "standard").exists()
    (tmp_path / "standard" / "m2_key").mkdir(parents=True)
    assert validate.validate() == []


def test_specs_and_aliases_optional(tmp_path, monkeypatch) -> None:
    bare = {k: v for k, v in STANDARD.items() if k not in ("specs", "aliases")}
    assert _errors(tmp_path, monkeypatch, {REL: bare}) == []
    assert _one(tmp_path, monkeypatch, specs={}) == []


def test_kind_specific_values_may_sit_outside_specs(tmp_path, monkeypatch) -> None:
    flat = {k: v for k, v in STANDARD.items() if k != "specs"}
    assert _errors(tmp_path, monkeypatch, {REL: {**flat, "data_rate_mt_s": 3200,
                                                 "voltage_v": None}}) == []


def test_value_set_twice_rejected(tmp_path, monkeypatch) -> None:
    assert _one(tmp_path, monkeypatch, data_rate_mt_s=3200) == [
        f"{REL}: 'data_rate_mt_s' is set both in specs and outside it"
    ]


@pytest.mark.parametrize("field", ["slug", "name", "kind", "source_urls", "verified"])
def test_required_fields(tmp_path, monkeypatch, field) -> None:
    rec = {k: v for k, v in STANDARD.items() if k != field}
    errs = _errors(tmp_path, monkeypatch, {REL: rec})
    assert f"{REL}: missing required fields ['{field}']" in errs


@pytest.mark.parametrize("changes,message", [
    ({"verified": "no"}, "verified must be a boolean"),
    ({"source_urls": []}, "source_urls must be a non-empty list of http(s) URL strings"),
    ({"aliases": "PC4-25600"}, "aliases must be a list of non-empty strings"),
    ({"aliases": ["a", "a"]}, "aliases contains duplicates"),
    ({"specs": None}, "specs must be an object with non-empty keys"),
    ({"specs": [3200]}, "specs must be an object with non-empty keys"),
    ({"specs": {" ": 1}}, "specs must be an object with non-empty keys"),
])
def test_field_rules(tmp_path, monkeypatch, changes, message) -> None:
    assert _one(tmp_path, monkeypatch, **changes) == [f"{REL}: {message}"]


@pytest.mark.parametrize("kind", ["Memory", "memory-speed-grade", "memory speed", "", 7, None])
def test_kind_must_be_snake_case(tmp_path, monkeypatch, kind) -> None:
    errs = _one(tmp_path, monkeypatch, kind=kind)
    assert f"{REL}: invalid kind '{kind}' (must be snake_case)" in errs


def test_path_rules(tmp_path, monkeypatch) -> None:
    assert _errors(tmp_path, monkeypatch, {"standard/m2_key/ddr4-3200.json": STANDARD}) == [
        "standard/m2_key/ddr4-3200.json: lives in kind 'm2_key' but kind='memory_speed_grade'"
    ]


def test_path_depth_and_filename(tmp_path, monkeypatch) -> None:
    flat = "standard/ddr4-3200.json"
    assert _errors(tmp_path, monkeypatch, {flat: STANDARD}) == [
        f"{flat}: standards must live at 'standard/<kind>/<slug>.json'"
    ]


def test_filename_must_match_slug(tmp_path, monkeypatch) -> None:
    rel = "standard/memory_speed_grade/other.json"
    assert _errors(tmp_path, monkeypatch, {rel: STANDARD}) == [
        f"{rel}: filename must match slug 'ddr4-3200'"
    ]


def test_slug_is_unique_across_kinds(tmp_path, monkeypatch) -> None:
    other = "standard/m2_key/ddr4-3200.json"
    errs = _errors(tmp_path, monkeypatch, {
        REL: STANDARD, other: {**STANDARD, "kind": "m2_key"}})
    assert errs == [f"{REL}: duplicate standard slug 'ddr4-3200' (also in {other})"]


def test_scoped_run_reads_only_the_changed_standard(tmp_path, monkeypatch) -> None:
    broken = "standard/m2_key/m2-key-b.json"
    _put(tmp_path, broken, {"slug": "m2-key-b"})
    assert _errors(tmp_path, monkeypatch, {REL: STANDARD}, {REL}) == []
    assert any(e.startswith(broken) for e in validate.validate())


def _chip(category: str, **fields: Any) -> dict[str, Any]:
    slug = "acme-c1" if category == "cpu" else "acme-g1"
    return {"slug": slug, "name": slug, "manufacturer": "acme", "source_urls": SRC, **fields}


@pytest.mark.parametrize("category,rel,high", [("cpu", CPU_REL, 50000), ("gpu", GPU_REL, 100000)])
@pytest.mark.parametrize("price", [1, 10, 17, 19, 49])
def test_low_launch_price_accepted(tmp_path, monkeypatch, category, rel, high, price) -> None:
    """Atom Z3735F launched at $17 and Quark X1000 at $10."""
    assert _errors(tmp_path, monkeypatch, {rel: _chip(category, msrp_usd=price)}) == []
    assert _errors(tmp_path, monkeypatch, {rel: _chip(category, msrp_usd=high)}) == []


@pytest.mark.parametrize("category,rel,high", [("cpu", CPU_REL, 50000), ("gpu", GPU_REL, 100000)])
@pytest.mark.parametrize("price", [0, -5])
def test_launch_price_below_one_rejected(tmp_path, monkeypatch, category, rel, high, price) -> None:
    assert _errors(tmp_path, monkeypatch, {rel: _chip(category, msrp_usd=price)}) == [
        f"{rel}: msrp_usd={price} out of range [1, {high}]"
    ]
    assert _errors(tmp_path, monkeypatch, {rel: _chip(category, msrp_usd=high + 1)}) == [
        f"{rel}: msrp_usd={high + 1} out of range [1, {high}]"
    ]

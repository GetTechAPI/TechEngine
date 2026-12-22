"""Every response field is described, and docs/FIELDS.md matches the schemas."""

from __future__ import annotations

import re
from typing import Any

from app import fields_doc, validate
from app.categories import COLLECTIONS
from app.main import app
from app.schemas.field_docs import FIELDS, OVERRIDES


def _doc() -> dict[str, Any]:
    return app.openapi()


def test_every_response_field_has_a_description() -> None:
    missing = fields_doc.missing_descriptions(_doc())
    assert missing == [], (
        "add these to app/schemas/field_docs.py, then run python -m app.fields_doc: "
        + ", ".join(missing)
    )


def test_fields_md_is_up_to_date() -> None:
    expected = fields_doc.render(_doc())
    current = fields_doc.OUTPUT.read_text(encoding="utf-8")
    assert current == expected, "docs/FIELDS.md is out of date: run python -m app.fields_doc"


def test_every_collection_is_documented() -> None:
    text = fields_doc.render(_doc())
    for collection in COLLECTIONS.values():
        assert f"### {collection}\n" in text
    assert "### HybridRead" in text and "### ScoreRead" in text


def test_glossary_has_no_dead_entries() -> None:
    schemas = _doc()["components"]["schemas"]
    used = {name for schema in schemas.values() for name in schema.get("properties", {})}
    assert sorted(set(FIELDS) - used) == []
    for model, fields in OVERRIDES.items():
        assert model in schemas, model
        assert sorted(set(fields) - set(schemas[model]["properties"])) == [], model


def test_type_rendering() -> None:
    assert fields_doc.type_of({"anyOf": [{"type": "integer"}, {"type": "null"}]}) == (
        "integer or null"
    )
    assert fields_doc.type_of({"type": "array", "items": {"type": "string"}}) == (
        "list of string"
    )
    assert fields_doc.type_of({"$ref": "#/components/schemas/HybridRead"}) == (
        "[HybridRead](#hybridread)"
    )
    assert fields_doc.type_of(
        {"type": "object", "additionalProperties": {"type": "integer"}}
    ) == "object of integer"
    assert fields_doc.type_of({"type": "string", "format": "date-time"}) == "date-time"


def test_check_mode(capsys: Any) -> None:
    assert fields_doc.main(["--check"]) == 0


def _listed(description: str) -> set[str]:
    """The values a description lists in backticks, without `null`."""
    return set(re.findall(r"`([^`]+)`", description)) - {"null"}


def test_segment_descriptions_match_the_validator() -> None:
    assert _listed(FIELDS["segment"]) == validate.CPU_SEGMENTS  # shared entry: CPUs
    assert _listed(OVERRIDES["GPURead"]["segment"]) == validate.GPU_SEGMENTS
    assert _listed(OVERRIDES["ChipsetRead"]["segment"]) == validate.CHIPSET_SEGMENTS

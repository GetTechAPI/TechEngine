"""Render ``docs/FIELDS.md``, the field reference, from the API's own schema.

Every table comes from ``app.openapi()``: the detail response of each collection,
its score page, and every object they embed. Descriptions come from
``app/schemas/field_docs.py``. ``tests/unit/test_field_docs.py`` fails when a
field has no description or the file is out of date.

Run with: ``python -m app.fields_doc`` (writes ``docs/FIELDS.md``), or
``python -m app.fields_doc --check`` to only compare.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from app.categories import COLLECTIONS

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "FIELDS.md"
SKIPPED = {"HTTPValidationError", "ValidationError"}

HEADER = """\
# Field reference

Every field the API returns, per collection. This file is generated from the
response schemas by `python -m app.fields_doc`; edit the descriptions in
`app/schemas/field_docs.py`, not here. A test fails when a field has no
description or this file is out of date.

- A value nobody has a source for is `null`, never `0` or `""`. A list with no
  known items is `[]`.
- Units are in the field name: `_gb`, `_mb`, `_mhz`, `_ghz`, `_w`, `_g`, `_mah`,
  `_inch`, `_nm`, `_usd`, `_hz`.
- "Required" means the key is always present; its value may still be `null` when
  the type allows it.
- In the static dump every `url` is the absolute address of a JSON file
  (`https://gettechapi.github.io/TechAPI/v1/.../index.json`); the live API gives
  the path `/v1/...`.

## Scores

Smartphones, SoCs, CPUs and GPUs carry a `score` object, also served on its own
at `/v1/<collection>/<slug>/score`. Scores are computed by the engine from
benchmark results and specs (the raw benchmark numbers are not published). Each
compute axis has:

- `index`: an absolute capability index, 0–100, on a fixed scale shared by every
  era. Twice the index is not twice as fast; higher is faster.
- `percentile` and `tier`: the standing among parts of the same `era`
  (release-year band). Tiers: `S` ≥ 95, `A` ≥ 80, `B` ≥ 60, `C` ≥ 40, `D` ≥ 20,
  `E` ≥ 5, else `F`.
- `source`: which benchmark the index came from.

A score is `null` when its inputs are missing, never `0`. `algorithm_version`
changes whenever the formula or its scales change, so scores from different
versions are not comparable.
"""


def _ref_name(ref: str) -> str:
    return ref.rsplit("/", 1)[-1]


def _anchor(name: str) -> str:
    return name.lower()


def type_of(prop: dict[str, Any]) -> str:
    """A short, readable type for one OpenAPI property."""
    if "$ref" in prop:
        name = _ref_name(prop["$ref"])
        return f"[{name}](#{_anchor(name)})"
    if "allOf" in prop and len(prop["allOf"]) == 1:
        return type_of(prop["allOf"][0])
    if "anyOf" in prop:
        options = [o for o in prop["anyOf"] if o.get("type") != "null"]
        nullable = len(options) < len(prop["anyOf"])
        text = " or ".join(type_of(o) for o in options)
        return f"{text} or null" if nullable else text
    kind = prop.get("type")
    if kind == "array":
        return f"list of {type_of(prop.get('items', {}))}"
    if kind == "object":
        values = prop.get("additionalProperties")
        if isinstance(values, dict) and values.get("type"):
            return f"object of {type_of(values)}"
        return "object"
    fmt = prop.get("format")
    if fmt in ("date", "date-time"):
        return str(fmt)
    return str(kind or "any")


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def table(schema: dict[str, Any]) -> list[str]:
    required = set(schema.get("required", []))
    lines = ["| Field | Type | Required | Description |", "| --- | --- | --- | --- |"]
    for name, prop in schema.get("properties", {}).items():
        lines.append(
            f"| `{name}` | {_cell(type_of(prop))} | {'yes' if name in required else 'no'} "
            f"| {_cell(prop.get('description', ''))} |"
        )
    return lines


def _refs(schema: dict[str, Any]) -> list[str]:
    found: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if "$ref" in node:
                found.append(_ref_name(node["$ref"]))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(schema)
    return found


def _response_model(doc: dict[str, Any], path: str) -> str | None:
    operation = doc["paths"].get(path, {}).get("get")
    if not operation:
        return None
    content = operation["responses"]["200"]["content"]["application/json"]["schema"]
    return _ref_name(content["$ref"]) if "$ref" in content else None


def missing_descriptions(doc: dict[str, Any]) -> list[str]:
    """``Model.field`` for every response field without a description."""
    return [
        f"{model}.{name}"
        for model, schema in doc["components"]["schemas"].items()
        if model not in SKIPPED
        for name, prop in schema.get("properties", {}).items()
        if not prop.get("description")
    ]


def render(doc: dict[str, Any]) -> str:
    schemas = doc["components"]["schemas"]
    out = [HEADER]
    shared: list[str] = []
    out.append("## Collections\n")
    for collection in COLLECTIONS.values():
        detail = _response_model(doc, f"/v1/{collection}/{{slug}}")
        if detail is None:
            continue
        out.append(f"### {collection}\n")
        out.append(f"`GET /v1/{collection}/{{slug}}` returns `{detail}`.")
        listing = _response_model(doc, f"/v1/{collection}")
        if listing:
            out.append(f"The list `GET /v1/{collection}` returns [{listing}](#"
                       f"{_anchor(listing)}).")
        score = _response_model(doc, f"/v1/{collection}/{{slug}}/score")
        if score:
            out.append(f"The score page `GET /v1/{collection}/{{slug}}/score` returns "
                       f"[{score}](#{_anchor(score)}).")
        out.append("")
        out.extend(table(schemas[detail]))
        out.append("")
        for name in [*_refs(schemas[detail]), *(n for n in (listing, score) if n)]:
            if name not in shared and name not in SKIPPED:
                shared.append(name)

    out.append("## Embedded objects\n")
    index = 0
    while index < len(shared):
        name = shared[index]
        index += 1
        if any(_response_model(doc, f"/v1/{c}/{{slug}}") == name for c in COLLECTIONS.values()):
            continue  # already documented as a collection
        out.append(f"### {name}\n")
        description = schemas[name].get("description")
        if description:
            out.append(" ".join(description.split()) + "\n")
        out.extend(table(schemas[name]))
        out.append("")
        for ref in _refs(schemas[name]):
            if ref not in shared and ref not in SKIPPED:
                shared.append(ref)
    return "\n".join(out).rstrip() + "\n"


def build() -> str:
    from app.main import app

    return render(app.openapi())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate docs/FIELDS.md")
    parser.add_argument("--check", action="store_true", help="fail if the file is stale")
    args = parser.parse_args(argv)
    text = build()
    if args.check:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != text:
            print("docs/FIELDS.md is out of date: run python -m app.fields_doc")
            return 1
        return 0
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Turn live API responses into the files of the static site (``app.dump``).

The live API links records as ``/v1/<collection>/<slug>``. On the static site the
same record is the file ``<base>/v1/<collection>/<slug>/index.json``, where
``<base>`` is the public address the dump is published under (for GitHub Pages,
``https://gettechapi.github.io/TechAPI``). Everything here is a pure function of
a response and the base, so the live app is unaffected.
"""

from __future__ import annotations

import copy
from typing import Any

from app.config import settings

PREFIX = settings.api_version_prefix


def normalize_base(base_url: str | None) -> str:
    """``https://host/site/`` → ``https://host/site``; ``None`` → ``""`` (site root)."""
    return (base_url or "").strip().rstrip("/")


def static_url(base: str, path: str) -> str:
    """The address of an API path on the static site, always ending in a ``.json`` file."""
    if not path.endswith(".json"):
        path = f"{path.rstrip('/')}/index.json"
    return f"{base}{path}"


def rewrite_urls(data: Any, base: str) -> Any:
    """Rewrite every API self-link (a ``url`` key holding ``/v1/...``) to its static file.

    Other links (``image_url``, ``source_urls``, ``homepage_url``…) point outside the
    API and are left alone. The input is not modified.
    """
    if isinstance(data, dict):
        out: dict[str, Any] = {}
        for key, value in data.items():
            if key == "url" and isinstance(value, str) and value.startswith(f"{PREFIX}/"):
                out[key] = static_url(base, value)
            else:
                out[key] = rewrite_urls(value, base)
        return out
    if isinstance(data, list):
        return [rewrite_urls(item, base) for item in data]
    return data


# --- OpenAPI -------------------------------------------------------------------

_JSON_OBJECT = {"application/json": {"schema": {"type": "object"}}}


def _extra_paths(collections: list[str]) -> dict[str, Any]:
    """Paths that exist only on the static site (manifest, bulk, search, recent)."""
    def get(summary: str, description: str, tag: str | None = None) -> dict[str, Any]:
        operation: dict[str, Any] = {
            "summary": summary,
            "description": description,
            "responses": {"200": {"description": "OK", "content": _JSON_OBJECT}},
        }
        if tag:
            operation["tags"] = [tag]
        return {"get": operation}

    paths: dict[str, Any] = {
        f"{PREFIX}/index.json": get(
            "Manifest",
            "Every collection with its record count and the URLs of its list, bulk and "
            "search files; `generated_at` (UTC), the API `version` and the data "
            "release `data_version`.",
        ),
        f"{PREFIX}/recent.json": get(
            "Recently changed records",
            "The 100 most recently changed records across collections, newest first.",
        ),
    }
    for collection in collections:
        paths[f"{PREFIX}/{collection}/all.json"] = get(
            f"Every {collection} record",
            "Every full record in one file: `{\"count\", \"results\"}`. A collection too "
            "large for one file has `all/index.json` instead, listing one file per "
            "brand; the manifest gives the right URL.",
            collection,
        )
        paths[f"{PREFIX}/{collection}/search.json"] = get(
            f"Search index for {collection}",
            "One compact row per record: `fields` names the columns, `rows` holds one "
            "array per record in the same order. Read columns by name from `fields`: "
            "columns may be added in any minor release. Collections with model "
            "variants carry `base_model_slug` (the record's own slug for a base "
            "model) to group them by, and `msrp_usd`.",
            collection,
        )
    return paths


def static_openapi(
    schema: dict[str, Any], base: str, collections: list[str], scored: set[str]
) -> dict[str, Any]:
    """Describe the static site with the live app's OpenAPI document.

    Only the list, detail and score endpoints of the dumped collections are kept,
    each path ends in ``/index.json``, query parameters are dropped (a static file
    takes none), and ``servers`` points at the public base.
    """
    doc = copy.deepcopy(schema)
    kept: dict[str, Any] = {}
    for collection in collections:
        suffixes = ["", "/{slug}"] + (["/{slug}/score"] if collection in scored else [])
        for suffix in suffixes:
            live = f"{PREFIX}/{collection}{suffix}"
            item = doc.get("paths", {}).get(live)
            if item is None:
                continue
            for operation in item.values():
                if not isinstance(operation, dict):
                    continue
                params = [p for p in operation.get("parameters", []) if p.get("in") == "path"]
                if params:
                    operation["parameters"] = params
                else:
                    operation.pop("parameters", None)
                responses = operation.get("responses", {})
                responses.pop("422", None)  # no query string, nothing to reject
            kept[static_url("", live)] = item
    kept.update(_extra_paths(collections))
    doc["paths"] = kept
    doc["servers"] = [{"url": base or "/"}]
    for name in ("HTTPValidationError", "ValidationError"):
        doc.get("components", {}).get("schemas", {}).pop(name, None)
    return doc


# --- Search rows -----------------------------------------------------------------

BASE_FIELDS = ["slug", "name", "brand", "year"]
# Collections whose records are variants of a base model (memory, region…). Their
# rows lead with the model key, so a client can group variants into one result,
# and end with the launch price.
MODEL_KEY = "base_model_slug"
PRICE = "msrp_usd"
_MOBILE = ["soc", "ram_gb", "storage_options_gb", "battery_mah", "display.size_inch"]
EXTRA_FIELDS: dict[str, list[str]] = {
    "smartphones": [MODEL_KEY, *_MOBILE, PRICE],
    "tablets": [MODEL_KEY, *_MOBILE, PRICE],
    "watches": [MODEL_KEY, PRICE],
    "cpus": ["cores", "threads", "socket_slug"],
    "gpus": ["memory_gb", "segment"],
    "laptops": [MODEL_KEY, "cpu_name", "gpu_name", "ram_gb", PRICE],
}
_DATE_FIELDS = ("release_date", "launch_date")
_YEAR_FIELDS = ("release_year", "founded_year")


def search_fields(collection: str) -> list[str]:
    return BASE_FIELDS + EXTRA_FIELDS.get(collection, [])


def brand_of(record: dict[str, Any]) -> str | None:
    """Slug of the record's brand or manufacturer, if it has one."""
    for key in ("brand", "manufacturer"):
        ref = record.get(key)
        if isinstance(ref, dict) and isinstance(ref.get("slug"), str):
            return str(ref["slug"])
    return None


def year_of(record: dict[str, Any]) -> int | None:
    for key in _DATE_FIELDS:
        value = record.get(key)
        if isinstance(value, str) and len(value) >= 4 and value[:4].isdigit():
            return int(value[:4])
    for key in _YEAR_FIELDS:
        value = record.get(key)
        if isinstance(value, int):
            return value
    return None


def _field(record: dict[str, Any], name: str) -> Any:
    if name == MODEL_KEY:
        return record.get(MODEL_KEY) or record.get("slug")  # a base model is its own group
    value: Any = record
    for part in name.split("."):
        value = value.get(part) if isinstance(value, dict) else None
    if isinstance(value, dict) and "slug" in value:
        return value["slug"]  # a linked record (soc, cpu…) is searched by its slug
    return value


def search_row(collection: str, record: dict[str, Any]) -> list[Any]:
    """One row of ``search.json``, in the order of :func:`search_fields`."""
    row: list[Any] = [record.get("slug"), record.get("name"), brand_of(record), year_of(record)]
    row.extend(_field(record, name) for name in EXTRA_FIELDS.get(collection, []))
    return row

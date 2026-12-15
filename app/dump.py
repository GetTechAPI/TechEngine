"""Generate a static JSON dump from the database (§4.2 data flow, §16.1 dump-data.yml).

The live API responses are written to a tree of static files so a client can
fetch ``dump/v1/smartphones/galaxy-s25/index.json`` without any server. Because
the dump is produced by replaying the real endpoints through an in-process
client, the static files carry the live API's data — zero serialization drift.
The one difference is the links: every ``url`` becomes the address of the static
file (``<base>/v1/.../index.json``, see ``app.static_api``).

Besides the list and record pages, each collection gets ``all.json`` (every full
record) and ``search.json`` (one compact row per record), and ``v1/recent.json``
lists the most recently changed records.

Run with: ``python -m app.dump --base-url https://gettechapi.github.io/TechAPI
--data-version data-2026.12.11`` (writes to ``./dump`` by default).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.categories import COLLECTIONS as CATEGORY_COLLECTIONS
from app.static_api import (
    PREFIX,
    brand_of,
    normalize_base,
    rewrite_urls,
    search_fields,
    search_row,
    static_openapi,
    static_url,
)
from app.validate import changed_paths

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "dump"

# Collections that expose list + detail endpoints.
COLLECTIONS = list(CATEGORY_COLLECTIONS.values())
# Collections with a /score sub-resource (§8) and a `scored` manifest count.
SCORED = {"smartphones", "cpus", "gpus", "socs"}
PAGE_LIMIT = 100  # API max page size (§7.3)
# GitHub Pages refuses files over 100 MB; a bulk file over this is split by brand.
BULK_SPLIT_BYTES = 90_000_000
RECENT_LIMIT = 100
# Names the dump writes inside a collection folder next to the slug folders.
RESERVED_NAMES = frozenset({"all"})


def resolve_collections(
    exclude: list[str] | None = None, only: list[str] | None = None
) -> list[str]:
    """Return the collections to dump: just ``only`` if given, minus ``exclude``.

    Unknown names raise instead of being ignored, so a typo in a workflow fails
    loudly rather than silently dumping everything.
    """
    if only:
        unknown = sorted(set(only) - set(COLLECTIONS))
        if unknown:
            raise ValueError(
                f"unknown collection(s) {unknown}; valid names: {', '.join(COLLECTIONS)}"
            )
        return [r for r in COLLECTIONS if r in set(only) and r not in set(exclude or [])]
    if not exclude:
        return list(COLLECTIONS)
    unknown = sorted(set(exclude) - set(COLLECTIONS))
    if unknown:
        raise ValueError(
            f"unknown collection(s) {unknown}; valid names: {', '.join(COLLECTIONS)}"
        )
    return [resource for resource in COLLECTIONS if resource not in set(exclude)]


# Extra collections whose pages embed another category's data. ``None`` = everything.
# Scored collections (smartphones/cpus/gpus/socs) are always re-dumped whole: scores
# are partly relative to the population, so one record can move its neighbours.
DEPENDENTS: dict[str, list[str] | None] = {
    "brand": None,
    "soc": ["socs", "smartphones", "tablets", "watches", "pdas", "device-catalog"],
    "cpu": ["cpus", "laptops"],
    "gpu": ["gpus", "laptops"],
    "socket": ["sockets", "chipsets"],
}


def collections_for_changes(paths: set[str]) -> list[str]:
    """Collections a set of changed seed paths (``data/`` stripped) can affect."""
    affected: set[str] = set()
    for path in paths:
        category = path.split("/", 1)[0]
        if category not in CATEGORY_COLLECTIONS:
            continue  # e.g. _verify/: not part of the dump
        deps = DEPENDENTS.get(category, [CATEGORY_COLLECTIONS[category]])
        if deps is None:
            return list(COLLECTIONS)
        affected.update(deps)
    return [resource for resource in COLLECTIONS if resource in affected]


def _write_json(path: Path, data: object) -> None:
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    # Leave identical pages untouched: rewriting ~1M unchanged files resets
    # their mtimes, and git then rehashes the whole tree when committing.
    try:
        if path.read_text(encoding="utf-8") == text:
            return
    except FileNotFoundError:
        path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _prune_orphaned_pages(collection_dir: Path, valid_slugs: set[str]) -> list[str]:
    """Remove per-record page directories that no longer back a current record.

    The dump writes each record to ``<collection_dir>/<slug>/index.json`` (and,
    for scored collections, ``<slug>/score/index.json``). When a source record
    is deleted or renamed, its old ``<slug>/`` directory is otherwise left on
    disk forever. This deletes any immediate child *directory* of
    ``collection_dir`` whose name is not in ``valid_slugs``.

    Only per-slug subdirectories the dump itself owns are touched. The
    collection's own ``index.json`` list file (and any other non-directory
    entry) is left alone, so top-level manifests, ``openapi.json``, etc. are
    never at risk — this only ever runs inside a per-category directory.
    """
    if not collection_dir.is_dir():
        return []
    pruned: list[str] = []
    for child in collection_dir.iterdir():
        if not child.is_dir():
            continue
        if child.name in valid_slugs:
            continue
        shutil.rmtree(child)
        pruned.append(child.name)
    return pruned


def _fetch_all(client: TestClient, resource: str) -> tuple[int, list[dict[str, Any]]]:
    """Follow pagination to collect every list item for a resource."""
    items: list[dict[str, Any]] = []
    count = 0
    url: str | None = f"/v1/{resource}?limit={PAGE_LIMIT}"
    while url:
        page = client.get(url).json()
        count = page["count"]
        items.extend(page["results"])
        url = page["next"]
    return count, items


def _compact(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def _write_bytes(path: Path, data: bytes) -> None:
    """Write ``data`` unless the file already holds exactly these bytes."""
    try:
        if path.stat().st_size == len(data) and path.read_bytes() == data:
            return
    except FileNotFoundError:
        path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _write_compact(path: Path, data: object) -> None:
    """Like :func:`_write_json` without indentation, for the large derived files."""
    _write_bytes(path, (_compact(data) + "\n").encode("utf-8"))


def _split_key(record: dict[str, Any]) -> tuple[str, str]:
    """``(how, key)``: the part file a record of a split bulk collection goes to.

    Records are grouped by brand or manufacturer; a record without one is grouped
    by the first character of its slug.
    """
    brand = brand_of(record)
    if brand:
        return "brand", brand
    first = str(record["slug"])[:1]
    return "slug", first if first.isalnum() else "_"


class _BulkWriter:
    """Stream the full records of one collection to ``all.json`` (or ``all/`` parts).

    Records go to a scratch file as they are fetched, so a large collection is
    never held in memory. At the end the scratch file becomes ``all.json``, or,
    when that would be over :data:`BULK_SPLIT_BYTES`, one ``all/<brand>.json`` per
    brand with ``all/index.json`` listing them.
    """

    def __init__(self, collection_dir: Path, base: str, collection: str) -> None:
        self.dir = collection_dir
        self.base = base
        self.collection = collection
        self.dir.mkdir(parents=True, exist_ok=True)
        self.scratch = self.dir / ".all.tmp"
        self.file = self.scratch.open("wb")
        self.entries: list[tuple[tuple[str, str], int, int]] = []  # key, offset, length
        self.size = 0

    def add(self, record: dict[str, Any]) -> None:
        data = _compact(record).encode("utf-8")
        self.entries.append((_split_key(record), self.size, len(data)))
        self.file.write(data)
        self.size += len(data)

    @staticmethod
    def _document(records: list[bytes]) -> bytes:
        head = f'{{"count":{len(records)},"results":['.encode()
        return head + b",".join(records) + b"]}\n"

    def finish(self) -> str:
        """Write the bulk file(s); return the URL the manifest should give."""
        self.file.close()
        raw = self.scratch.read_bytes()
        self.scratch.unlink()
        records = [raw[offset:offset + size] for _, offset, size in self.entries]
        split_dir = self.dir / "all"
        whole = self._document(records)
        if len(whole) <= BULK_SPLIT_BYTES:
            _write_bytes(self.dir / "all.json", whole)
            if split_dir.is_dir():
                shutil.rmtree(split_dir)
            return static_url(self.base, f"{PREFIX}/{self.collection}/all.json")

        del whole
        groups: dict[str, list[bytes]] = {}
        how: set[str] = set()
        for ((kind, key), _, _), record in zip(self.entries, records, strict=True):
            how.add(kind)
            groups.setdefault(key, []).append(record)
        (self.dir / "all.json").unlink(missing_ok=True)
        parts = []
        for key in sorted(groups):
            document = self._document(groups[key])
            _write_bytes(split_dir / f"{key}.json", document)
            parts.append({
                "key": key,
                "count": len(groups[key]),
                "bytes": len(document),
                "url": static_url(self.base, f"{PREFIX}/{self.collection}/all/{key}.json"),
            })
        for stale in split_dir.glob("*.json"):
            if stale.stem not in groups and stale.name != "index.json":
                stale.unlink()
        _write_json(split_dir / "index.json", {
            "count": len(records),
            "split_by": " or ".join(sorted(how)),
            "parts": parts,
        })
        return static_url(self.base, f"{PREFIX}/{self.collection}/all/index.json")


def _recent(
    records: list[dict[str, Any]], previous: Path, dumped: set[str]
) -> list[dict[str, Any]]:
    """The :data:`RECENT_LIMIT` most recently changed records, newest first.

    A partial run keeps the previous file's entries for collections it did not dump.
    """
    merged = list(records)
    try:
        old = json.loads(previous.read_text(encoding="utf-8"))
        merged.extend(r for r in old.get("results", []) if r.get("collection") not in dumped)
    except (FileNotFoundError, json.JSONDecodeError, AttributeError):
        pass
    merged.sort(key=lambda r: (r["updated_at"], r["collection"], r["slug"]), reverse=True)
    return merged[:RECENT_LIMIT]


def generate(
    client: TestClient,
    output_dir: Path = OUTPUT_DIR,
    collections: list[str] | None = None,
    base_url: str | None = None,
    data_version: str | None = None,
) -> dict[str, int]:
    """Write the full static dump. Returns the number of detail files per collection.

    ``base_url`` is the public address the dump is served from; every API link in
    the written files becomes ``<base_url>/v1/.../index.json``. Without it the
    links are root-relative (``/v1/.../index.json``).
    """
    base = normalize_base(base_url)
    counts: dict[str, int] = {}
    manifest: dict[str, object] = {
        "version": "v1",
        "data_version": data_version or None,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "recent_url": static_url(base, "/v1/recent.json"),
        "collections": {},
    }
    if collections is not None and set(collections) != set(COLLECTIONS):
        # Partial run: keep the entries of collections we are not touching.
        try:
            previous = json.loads((output_dir / "v1" / "index.json").read_text(encoding="utf-8"))
            if isinstance(previous.get("collections"), dict):
                manifest["collections"] = previous["collections"]
        except (FileNotFoundError, json.JSONDecodeError):
            pass

    dumped = collections or COLLECTIONS
    changed: list[dict[str, Any]] = []
    for resource in dumped:
        collection_dir = output_dir / "v1" / resource
        count, items = _fetch_all(client, resource)
        # Combined list file (un-paginated, convenient for static consumers).
        _write_json(
            collection_dir / "index.json",
            {"count": count, "next": None, "previous": None,
             "results": rewrite_urls(items, base)},
        )
        bulk = _BulkWriter(collection_dir, base, resource)
        rows: list[list[Any]] = []
        scored = 0
        for item in items:
            slug = item["slug"]
            if slug in RESERVED_NAMES:
                raise ValueError(f"{resource}/{slug}: the slug is a reserved file name")
            detail = rewrite_urls(client.get(f"/v1/{resource}/{slug}").json(), base)
            _write_json(collection_dir / slug / "index.json", detail)
            bulk.add(detail)
            rows.append(search_row(resource, detail))
            if isinstance(detail.get("updated_at"), str):
                changed.append({
                    "slug": slug,
                    "name": detail.get("name"),
                    "collection": resource,
                    "url": static_url(base, f"/v1/{resource}/{slug}"),
                    "updated_at": detail["updated_at"],
                })
            if resource in SCORED:
                score = client.get(f"/v1/{resource}/{slug}/score").json()
                _write_json(
                    collection_dir / slug / "score" / "index.json", rewrite_urls(score, base)
                )
                if score.get("overall") is not None:
                    scored += 1
        bulk_url = bulk.finish()
        _write_compact(
            collection_dir / "search.json",
            {"count": len(rows), "fields": search_fields(resource), "rows": rows},
        )
        # Self-heal: drop any per-record page directory whose source record no
        # longer exists, so the dump stays a deterministic mirror of the data.
        valid_slugs = {item["slug"] for item in items} | RESERVED_NAMES
        _prune_orphaned_pages(collection_dir, valid_slugs)
        counts[resource] = len(items)
        manifest_collections = manifest["collections"]
        assert isinstance(manifest_collections, dict)
        entry: dict[str, object] = {
            "count": count,
            "url": static_url(base, f"/v1/{resource}/index.json"),
            "bulk_url": bulk_url,
            "search_url": static_url(base, f"/v1/{resource}/search.json"),
        }
        if resource in SCORED:
            entry["scored"] = scored
        manifest_collections[resource] = entry

    recent_file = output_dir / "v1" / "recent.json"
    recent = _recent(changed, recent_file, set(dumped))
    _write_json(recent_file, {"count": len(recent), "results": recent})
    _write_json(output_dir / "v1" / "index.json", manifest)

    # Static OpenAPI spec so the docs page (Scalar) works without a server.
    _write_json(
        output_dir / "openapi.json",
        static_openapi(client.get("/openapi.json").json(), base, list(COLLECTIONS), SCORED),
    )
    return counts


def run(
    output_dir: Path = OUTPUT_DIR,
    exclude: list[str] | None = None,
    only: list[str] | None = None,
    base_url: str | None = None,
    data_version: str | None = None,
) -> None:
    from sqlmodel import Session

    from app.database import create_db_and_tables, engine
    from app.main import app
    from app.seed import seed

    collections = resolve_collections(exclude, only)
    if not collections:
        print("Nothing to dump.")
        return

    create_db_and_tables()
    with Session(engine) as session:
        seed(session)
    with TestClient(app) as client:
        counts = generate(client, output_dir, collections, base_url, data_version)
    total = sum(counts.values())
    skipped = sorted(set(COLLECTIONS) - set(collections))
    suffix = f" (skipped: {', '.join(skipped)})" if skipped else ""
    print(f"Dumped {total} records to {output_dir}: {counts}{suffix}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the TechAPI static JSON dump (§4.2)")
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR, help="output directory")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="COLLECTION",
        help=(
            "collection to skip, repeatable (e.g. --exclude software). Useful when a "
            "consumer does not publish a large collection: skipping it avoids "
            "writing hundreds of thousands of files that are discarded anyway."
        ),
    )
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="COLLECTION",
        help="dump just this collection, repeatable; other manifest entries are kept",
    )
    parser.add_argument(
        "--base-url",
        default=os.environ.get("TECHAPI_BASE_URL"),
        help=(
            "public address the dump is served from, e.g. "
            "https://gettechapi.github.io/TechAPI (default: $TECHAPI_BASE_URL, else "
            "links are root-relative)"
        ),
    )
    parser.add_argument(
        "--data-version",
        default=os.environ.get("TECHAPI_DATA_VERSION"),
        help="data release written to the manifest, e.g. data-2026.12.11 "
        "(default: $TECHAPI_DATA_VERSION, else null)",
    )
    parser.add_argument(
        "--changed-since",
        metavar="BASE",
        help="dump only the collections affected by data changed since BASE",
    )
    args = parser.parse_args()
    only = args.only
    if args.changed_since:
        only = only + collections_for_changes(changed_paths(args.changed_since))
        if not only:
            print("No dump-relevant data changed.")
            raise SystemExit(0)
    run(args.output, args.exclude, only, args.base_url, args.data_version)

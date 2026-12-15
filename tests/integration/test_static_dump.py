"""The static site the dump writes: links, manifest, OpenAPI, bulk, search, recent."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine

from app import dump, validate
from app.database import get_session
from app.dump import COLLECTIONS, generate
from app.main import app
from app.seed import seed
from app.static_api import rewrite_urls

SRC = ["https://example.com"]
BASE = "https://example.github.io/Site"


def _write(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf-8")


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def site_client(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    """A small dataset: two makers, sockets, a chipset, CPUs (scored) and standards."""
    data = tmp_path / "data"
    for slug in ("example", "other"):
        _write(data / "brand" / "us" / f"{slug}.json", {
            "slug": slug, "name": slug.title(), "country": "US",
            "categories": ["cpu-designer"], "source_urls": SRC})
    part = {"verified": False, "source_urls": SRC}
    _write(data / "socket" / "ex1.json", {
        **part, "slug": "ex1", "name": "EX 1", "manufacturer": "example", "release_date": "2020"})
    _write(data / "socket" / "ot1.json", {
        **part, "slug": "ot1", "name": "OT 1", "manufacturer": "other"})
    _write(data / "chipset" / "example" / "example-a1.json", {
        **part, "slug": "example-a1", "name": "A1", "manufacturer": "example",
        "sockets": ["ex1"], "release_date": "2021-03"})
    _write(data / "cpu" / "example" / "2022" / "unknown" / "example-c1.json", {
        "slug": "example-c1", "name": "C1", "manufacturer": "example", "socket": "EX 1",
        "socket_slug": "ex1", "cores": 8, "threads": 16, "release_date": "2022-01-05",
        "source_urls": SRC})
    _write(data / "cpu" / "other" / "unknown" / "unknown" / "other-c2.json", {
        "slug": "other-c2", "name": "C2", "manufacturer": "other", "source_urls": SRC})
    _write(data / "standard" / "bus" / "bus-one.json", {
        **part, "slug": "bus-one", "name": "Bus One", "kind": "bus", "specs": {"year": 2001}})
    monkeypatch.setattr(validate, "DATA_DIR", data)
    assert validate.validate() == []

    engine = create_engine(
        f"sqlite:///{tmp_path / 'site.db'}", connect_args={"check_same_thread": False}
    )
    SQLModel.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            seed(session, data)

        def session_override() -> Iterator[Session]:
            with Session(engine) as session:
                yield session

        monkeypatch.setitem(app.dependency_overrides, get_session, session_override)
        yield client
    finally:
        engine.dispose()


def _urls(data: Any) -> Iterator[str]:
    if isinstance(data, dict):
        for key, value in data.items():
            if key.endswith("url") and isinstance(value, str) and value.startswith(BASE):
                yield value
            else:
                yield from _urls(value)
    elif isinstance(data, list):
        for item in data:
            yield from _urls(item)


def test_every_link_opens_as_written(site_client: TestClient, tmp_path: Path) -> None:
    out = tmp_path / "site"
    generate(site_client, out, base_url=BASE + "/")  # a trailing slash is dropped
    seen = 0
    for path in out.rglob("*.json"):
        if path.name == "openapi.json":
            continue
        for url in _urls(_load(path)):
            assert url.endswith(".json"), url
            assert (out / url.removeprefix(BASE + "/")).is_file(), f"{path}: {url}"
            seen += 1
    assert seen > 30
    # No API-style link is left anywhere.
    for path in out.rglob("*.json"):
        assert not re.search(r'"url": ?"/v1/', path.read_text("utf-8")), path

    detail = _load(out / "v1" / "chipsets" / "example-a1" / "index.json")
    assert detail["url"] == f"{BASE}/v1/chipsets/example-a1/index.json"
    assert detail["sockets"][0]["url"] == f"{BASE}/v1/sockets/ex1/index.json"
    assert detail["manufacturer"]["url"] == f"{BASE}/v1/brands/example/index.json"
    assert detail["source_urls"] == SRC  # links outside the API are untouched
    live = site_client.get("/v1/chipsets/example-a1").json()
    assert live["url"] == "/v1/chipsets/example-a1"  # the live app is unchanged
    assert detail == rewrite_urls(live, BASE)


def test_manifest(site_client: TestClient, tmp_path: Path) -> None:
    out = tmp_path / "site"
    generate(site_client, out, base_url=BASE, data_version="data-2026.12.11")
    manifest = _load(out / "v1" / "index.json")
    assert manifest["version"] == "v1"
    assert manifest["data_version"] == "data-2026.12.11"
    assert "api_version" not in manifest
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", manifest["generated_at"])
    assert manifest["recent_url"] == f"{BASE}/v1/recent.json"
    assert list(manifest["collections"]) == COLLECTIONS
    assert manifest["collections"]["cpus"] == {
        "count": 2,
        "url": f"{BASE}/v1/cpus/index.json",
        "bulk_url": f"{BASE}/v1/cpus/all.json",
        "search_url": f"{BASE}/v1/cpus/search.json",
        "scored": manifest["collections"]["cpus"]["scored"],
    }

    generate(site_client, out)
    manifest = _load(out / "v1" / "index.json")
    assert (manifest["version"], manifest["data_version"]) == ("v1", None)
    assert manifest["collections"]["cpus"]["url"] == "/v1/cpus/index.json"


def test_static_openapi(site_client: TestClient, tmp_path: Path) -> None:
    out = tmp_path / "site"
    generate(site_client, out, ["sockets"], base_url=BASE)
    doc = _load(out / "openapi.json")
    assert doc["servers"] == [{"url": BASE}]
    paths = doc["paths"]
    assert all(path.endswith(".json") for path in paths)
    for collection in COLLECTIONS:  # every collection, even in a partial run
        for name in ("index.json", "{slug}/index.json", "all.json", "search.json"):
            assert f"/v1/{collection}/{name}" in paths
    assert "/v1/cpus/{slug}/score/index.json" in paths
    assert "/v1/sockets/{slug}/score/index.json" not in paths
    assert {"/v1/index.json", "/v1/recent.json"} <= set(paths)
    assert not any("health" in path or "version" in path for path in paths)
    for item in paths.values():
        for operation in item.values():
            assert all(p["in"] == "path" for p in operation.get("parameters", []))
            assert "422" not in operation["responses"]
    assert "HTTPValidationError" not in doc["components"]["schemas"]

    live = site_client.get("/openapi.json").json()
    assert "servers" not in live
    assert "/v1/sockets" in live["paths"]
    assert any(p["in"] == "query" for p in live["paths"]["/v1/sockets"]["get"]["parameters"])


def test_bulk_file(site_client: TestClient, tmp_path: Path) -> None:
    out = tmp_path / "site"
    generate(site_client, out, ["cpus", "standards"], base_url=BASE)
    bulk = _load(out / "v1" / "cpus" / "all.json")
    assert bulk["count"] == 2
    assert [r["slug"] for r in bulk["results"]] == ["example-c1", "other-c2"]
    for record in bulk["results"]:
        assert record == _load(out / "v1" / "cpus" / record["slug"] / "index.json")
    assert "\n" not in (out / "v1" / "cpus" / "all.json").read_text("utf-8").rstrip("\n")
    assert _load(out / "v1" / "standards" / "all.json")["results"][0]["specs"] == {"year": 2001}


def test_large_bulk_file_is_split_by_brand(
    site_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "site"
    cpus = out / "v1" / "cpus"
    monkeypatch.setattr(dump, "BULK_SPLIT_BYTES", 100)
    generate(site_client, out, ["cpus", "standards"], base_url=BASE)
    assert not (cpus / "all.json").exists()
    index = _load(cpus / "all" / "index.json")
    assert index["count"] == 2
    assert index["split_by"] == "brand"
    assert [(p["key"], p["count"]) for p in index["parts"]] == [("example", 1), ("other", 1)]
    for part in index["parts"]:
        path = out / part["url"].removeprefix(BASE + "/")
        assert path.stat().st_size == part["bytes"]
        records = _load(path)["results"]
        assert {r["manufacturer"]["slug"] for r in records} == {part["key"]}
    manifest = _load(out / "v1" / "index.json")
    assert manifest["collections"]["cpus"]["bulk_url"] == f"{BASE}/v1/cpus/all/index.json"
    # Without a brand, records are grouped by the first character of the slug.
    assert _load(out / "v1" / "standards" / "all" / "index.json")["split_by"] == "slug"
    assert (out / "v1" / "standards" / "all" / "b.json").is_file()
    # The part folder survives the pruning of stale record folders.
    generate(site_client, out, ["cpus"], base_url=BASE)
    assert (cpus / "all" / "index.json").is_file()

    monkeypatch.setattr(dump, "BULK_SPLIT_BYTES", 90_000_000)
    generate(site_client, out, ["cpus"], base_url=BASE)
    assert (cpus / "all.json").is_file()
    assert not (cpus / "all").exists()


def test_reserved_slug_is_rejected(
    site_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(dump, "RESERVED_NAMES", frozenset({"ex1"}))
    with pytest.raises(ValueError, match="reserved"):
        generate(site_client, tmp_path / "site", ["sockets"])


def test_search_file(site_client: TestClient, tmp_path: Path) -> None:
    out = tmp_path / "site"
    generate(site_client, out, ["cpus", "chipsets", "standards"], base_url=BASE)
    cpus = _load(out / "v1" / "cpus" / "search.json")
    assert cpus["fields"] == ["slug", "name", "brand", "year", "cores", "threads", "socket_slug"]
    assert cpus["count"] == 2
    assert cpus["rows"] == [
        ["example-c1", "C1", "example", 2022, 8, 16, "ex1"],
        ["other-c2", "C2", "other", None, None, None, None],
    ]
    chipsets = _load(out / "v1" / "chipsets" / "search.json")
    assert chipsets == {"count": 1, "fields": ["slug", "name", "brand", "year"],
                        "rows": [["example-a1", "A1", "example", 2021]]}
    standards = _load(out / "v1" / "standards" / "search.json")
    assert standards["rows"] == [["bus-one", "Bus One", None, None]]


def test_recent_file(site_client: TestClient, tmp_path: Path) -> None:
    out = tmp_path / "site"
    generate(site_client, out, base_url=BASE)
    recent = _load(out / "v1" / "recent.json")
    rows = recent["results"]
    assert recent["count"] == len(rows)
    # Brands carry no updated_at, so they are not listed.
    assert {r["collection"] for r in rows} == {"sockets", "chipsets", "cpus", "standards"}
    assert len(rows) == 6
    keys = [(r["updated_at"], r["collection"], r["slug"]) for r in rows]
    assert keys == sorted(keys, reverse=True)
    for row in rows:
        assert set(row) == {"slug", "name", "collection", "url", "updated_at"}
        page = _load(out / row["url"].removeprefix(BASE + "/"))
        assert (page["slug"], page["updated_at"]) == (row["slug"], row["updated_at"])

    # A partial run keeps the other collections' entries.
    generate(site_client, out, ["sockets"], base_url=BASE)
    again = _load(out / "v1" / "recent.json")["results"]
    assert sorted((r["collection"], r["slug"]) for r in again) == sorted(
        (r["collection"], r["slug"]) for r in rows
    )


def test_recent_file_keeps_the_newest(
    site_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(dump, "RECENT_LIMIT", 2)
    out = tmp_path / "site"
    generate(site_client, out)
    rows = _load(out / "v1" / "recent.json")["results"]
    assert len(rows) == 2
    assert rows[0]["url"].startswith("/v1/") and rows[0]["url"].endswith("/index.json")

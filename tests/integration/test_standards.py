"""Standards: seeding, API responses, and dumps."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine

from app import validate
from app.database import get_session
from app.dump import generate
from app.main import app
from app.seed import seed
from app.static_api import rewrite_urls

SRC = ["https://example.com"]


def _write(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf-8")


def _standard(slug: str, name: str, kind: str, **fields: Any) -> dict[str, Any]:
    return {"slug": slug, "name": name, "kind": kind, "verified": False,
            "source_urls": SRC, **fields}


def _serve(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, data_dir: Path
) -> Iterator[dict[str, int]]:
    """Seed ``data_dir`` into its own database and point the app at it."""
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'standards.db'}", connect_args={"check_same_thread": False}
    )
    SQLModel.metadata.create_all(test_engine)
    try:
        with Session(test_engine) as session:
            counts = seed(session, data_dir)
            assert seed(session, data_dir)["standards"] == 0  # idempotent

        def session_override() -> Iterator[Session]:
            with Session(test_engine) as session:
                yield session

        monkeypatch.setitem(app.dependency_overrides, get_session, session_override)
        yield counts
    finally:
        test_engine.dispose()


@pytest.fixture
def standards_client(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[TestClient, Path]]:
    data_dir = tmp_path / "data"
    _write(data_dir / "standard" / "pcie_generation" / "pcie-3-0.json", _standard(
        "pcie-3-0", "PCI Express 3.0", "pcie_generation", aliases=["PCIe 3.0"],
        specs={"version": "3.0", "year": 2010, "transfer_rate_gt_s": 8,
               "throughput_x1_gb_s": 0.985, "line_code": None}))
    _write(data_dir / "standard" / "psu_efficiency" / "80-plus-gold.json", _standard(
        "80-plus-gold", "80 Plus Gold", "psu_efficiency",
        specs={"efficiency_pct": {"20": 87, "50": 90, "100": 87}}))
    # Kind-specific values written next to `name` are served under `specs` too.
    _write(data_dir / "standard" / "psu_form_factor" / "psu-sfx.json", _standard(
        "psu-sfx", "SFX", "psu_form_factor", width_mm=125, height_mm=63.5, depth_mm=None,
        launch_date="1997"))
    _write(data_dir / "standard" / "psu_form_factor" / "psu-atx.json", _standard(
        "psu-atx", "ATX", "psu_form_factor"))
    monkeypatch.setattr(validate, "DATA_DIR", data_dir)
    assert validate.validate() == []
    for counts in _serve(client, tmp_path, monkeypatch, data_dir):
        assert counts["standards"] == 4
        yield client, tmp_path


def _slugs(client: TestClient, url: str) -> list[str]:
    response = client.get(url)
    assert response.status_code == 200
    return [ref["slug"] for ref in response.json()["results"]]


def test_standard_list(standards_client: tuple[TestClient, Path]) -> None:
    client, _ = standards_client
    by_name = ["80-plus-gold", "psu-atx", "pcie-3-0", "psu-sfx"]
    assert _slugs(client, "/v1/standards") == by_name
    assert _slugs(client, "/v1/standards?sort=-name") == by_name[::-1]
    assert _slugs(client, "/v1/standards?kind=psu_form_factor") == ["psu-atx", "psu-sfx"]
    assert _slugs(client, "/v1/standards?kind=nope") == []
    assert _slugs(client, "/v1/standards?sort=kind") == [
        "pcie-3-0", "80-plus-gold", "psu-atx", "psu-sfx",
    ]
    assert client.get("/v1/standards?sort=nope").status_code == 400

    page = client.get("/v1/standards?kind=psu_form_factor&limit=1").json()
    assert page["count"] == 2
    assert page["results"] == [{"slug": "psu-atx", "name": "ATX", "url": "/v1/standards/psu-atx"}]
    assert page["next"] == "/v1/standards?kind=psu_form_factor&offset=1&limit=1"


def test_standard_detail(standards_client: tuple[TestClient, Path]) -> None:
    client, _ = standards_client
    detail = client.get("/v1/standards/pcie-3-0").json()
    assert (detail["name"], detail["kind"]) == ("PCI Express 3.0", "pcie_generation")
    assert detail["aliases"] == ["PCIe 3.0"]
    # Numbers keep their type, an unknown value stays null.
    assert detail["specs"] == {"version": "3.0", "year": 2010, "transfer_rate_gt_s": 8,
                               "throughput_x1_gb_s": 0.985, "line_code": None}
    assert (detail["verified"], detail["source_urls"]) == (False, SRC)
    assert detail["url"] == "/v1/standards/pcie-3-0"
    assert "score" not in detail

    nested = client.get("/v1/standards/80-plus-gold").json()
    assert nested["specs"] == {"efficiency_pct": {"20": 87, "50": 90, "100": 87}}

    flat = client.get("/v1/standards/psu-sfx").json()
    assert flat["specs"] == {"width_mm": 125, "height_mm": 63.5, "depth_mm": None,
                             "launch_date": "1997"}
    assert "width_mm" not in flat

    bare = client.get("/v1/standards/psu-atx").json()
    assert (bare["aliases"], bare["specs"]) == ([], {})
    assert client.get("/v1/standards/nope").status_code == 404
    assert client.get("/v1/standards/psu-atx/score").status_code == 404


def test_standards_dump(standards_client: tuple[TestClient, Path]) -> None:
    client, tmp_path = standards_client
    output_dir = tmp_path / "dump"
    assert generate(client, output_dir, ["standards"]) == {"standards": 4}
    listing = json.loads((output_dir / "v1" / "standards" / "index.json").read_text("utf-8"))
    assert listing["count"] == 4
    assert [ref["slug"] for ref in listing["results"]] == [
        "80-plus-gold", "psu-atx", "pcie-3-0", "psu-sfx",
    ]
    for slug in ("pcie-3-0", "psu-sfx"):
        dumped = json.loads(
            (output_dir / "v1" / "standards" / slug / "index.json").read_text("utf-8")
        )
        assert dumped == rewrite_urls(client.get(f"/v1/standards/{slug}").json(), "")
        assert not (output_dir / "v1" / "standards" / slug / "score").exists()
    manifest = json.loads((output_dir / "v1" / "index.json").read_text("utf-8"))
    assert manifest["collections"]["standards"] == {
        "count": 4, "url": "/v1/standards/index.json",
        "bulk_url": "/v1/standards/all.json", "search_url": "/v1/standards/search.json",
    }
    schemas = json.loads((output_dir / "openapi.json").read_text("utf-8"))
    assert "StandardRead" in schemas["components"]["schemas"]


@pytest.mark.parametrize("folder", [None, "standard", "standard/psu_form_factor"])
def test_dump_without_standard_records(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, folder: str | None
) -> None:
    """A dataset with no ``standard/`` folder, or an empty one, dumps an empty collection."""
    data_dir = tmp_path / "data"
    _write(data_dir / "brand" / "us" / "example.json", {
        "slug": "example", "name": "Example", "country": "US",
        "categories": ["cpu-designer"], "source_urls": SRC})
    if folder is not None:
        (data_dir / folder).mkdir(parents=True)
    monkeypatch.setattr(validate, "DATA_DIR", data_dir)
    assert validate.validate() == []
    for counts in _serve(client, tmp_path, monkeypatch, data_dir):
        assert (counts["standards"], counts["brands"]) == (0, 1)
        body = client.get("/v1/standards").json()
        assert (body["count"], body["results"], body["next"]) == (0, [], None)
        output_dir = tmp_path / "dump"
        assert generate(client, output_dir)["standards"] == 0
        listing = json.loads(
            (output_dir / "v1" / "standards" / "index.json").read_text("utf-8")
        )
        assert listing == {"count": 0, "next": None, "previous": None, "results": []}
        manifest = json.loads((output_dir / "v1" / "index.json").read_text("utf-8"))
        assert manifest["collections"]["standards"] == {
            "count": 0, "url": "/v1/standards/index.json",
            "bulk_url": "/v1/standards/all.json", "search_url": "/v1/standards/search.json",
        }
        assert manifest["collections"]["brands"]["count"] == 1


def test_dump_drops_a_removed_standard(standards_client: tuple[TestClient, Path]) -> None:
    client, tmp_path = standards_client
    output_dir = tmp_path / "dump"
    stale = output_dir / "v1" / "standards" / "gone" / "index.json"
    _write(stale, {"slug": "gone"})
    generate(client, output_dir, ["standards"])
    assert not stale.parent.exists()
    assert (output_dir / "v1" / "standards" / "psu-atx" / "index.json").exists()

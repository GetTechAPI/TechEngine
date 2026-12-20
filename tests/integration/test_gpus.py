"""Integration tests for discrete GPU endpoints (§7.2, ADR-011)."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.database import engine
from app.models.brand import Brand
from app.models.gpu import DiscreteGPU


def test_list_gpus(client: TestClient) -> None:
    body = client.get("/v1/gpus?limit=100").json()
    assert body["count"] >= 40
    assert body["results"][0]["url"].startswith("/v1/gpus/")


def test_gpu_detail_embeds_manufacturer(client: TestClient) -> None:
    body = client.get("/v1/gpus/geforce-rtx-4090").json()
    assert body["slug"] == "geforce-rtx-4090"
    assert body["manufacturer"]["slug"] == "nvidia"
    assert body["manufacturer"]["url"] == "/v1/brands/nvidia"
    assert body["memory_gb"] >= 1
    assert body["cuda_cores"] is not None


def test_amd_gpu_uses_stream_processors(client: TestClient) -> None:
    body = client.get("/v1/gpus/radeon-rx-7900-xtx").json()
    assert body["manufacturer"]["slug"] == "amd"
    assert body["stream_processors"] is not None


def test_gpu_does_not_expose_proprietary_timespy(client: TestClient) -> None:
    # ADR-006: proprietary benchmark scores are not surfaced.
    body = client.get("/v1/gpus/geforce-rtx-4090").json()
    assert "timespy_score" not in body
    assert "blender_score" in body  # open-licensed score is allowed


def test_unknown_gpu_404(client: TestClient) -> None:
    response = client.get("/v1/gpus/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_gpu_score_endpoint(client: TestClient) -> None:
    body = client.get("/v1/gpus/geforce-rtx-4090/score").json()
    assert body["algorithm_version"] == "2.0.0"
    assert "graphics" in body
    overall = body["overall"]
    assert overall is None or 0.0 <= overall <= 100.0


def test_gpu_detail_embeds_score(client: TestClient) -> None:
    score = client.get("/v1/gpus/geforce-rtx-4090").json()["score"]
    assert score["algorithm_version"] == "2.0.0"
    if score["graphics"]["index"] is not None:
        assert isinstance(score["graphics"]["source"], str)


def test_gpu_segment_is_served(client: TestClient) -> None:
    with Session(engine) as session:
        nvidia = session.exec(select(Brand).where(Brand.slug == "nvidia")).one()
        known = select(DiscreteGPU).where(DiscreteGPU.slug == "seg-test-4080m")
        if session.exec(known).first() is None:
            session.add(DiscreteGPU(slug="seg-test-4080m", name="GeForce RTX 4080 Laptop GPU",
                                    manufacturer_id=nvidia.id, segment="laptop",
                                    source_urls=["https://example.com"]))
            session.commit()
    assert client.get("/v1/gpus/seg-test-4080m").json()["segment"] == "laptop"
    # A record without a segment says so with null; the key is always there.
    body = client.get("/v1/gpus/geforce-rtx-4090").json()
    assert "segment" in body

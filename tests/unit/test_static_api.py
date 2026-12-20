"""Pure helpers that turn live API responses into static-site files."""

from __future__ import annotations

from typing import Any

from app.static_api import (
    brand_of,
    normalize_base,
    rewrite_urls,
    search_fields,
    search_row,
    static_url,
    year_of,
)


def test_normalize_base() -> None:
    assert normalize_base(None) == ""
    assert normalize_base("") == ""
    assert normalize_base(" https://host/site/ ") == "https://host/site"


def test_static_url() -> None:
    assert static_url("", "/v1/cpus/x") == "/v1/cpus/x/index.json"
    assert static_url("https://h/s", "/v1/cpus") == "https://h/s/v1/cpus/index.json"
    assert static_url("https://h/s", "/v1/cpus/all.json") == "https://h/s/v1/cpus/all.json"


def test_rewrite_urls_touches_only_api_links() -> None:
    record = {
        "url": "/v1/smartphones/a",
        "image_url": "/v1/not-an-api-link.png",
        "homepage_url": "https://example.com",
        "source_urls": ["https://example.com/a"],
        "brand": {"slug": "b", "url": "/v1/brands/b"},
        "sockets": [{"url": "/v1/sockets/s"}],
        "note": "/v1/x",
        "url_count": 3,
    }
    out = rewrite_urls(record, "https://h/s")
    assert out == {
        **record,
        "url": "https://h/s/v1/smartphones/a/index.json",
        "brand": {"slug": "b", "url": "https://h/s/v1/brands/b/index.json"},
        "sockets": [{"url": "https://h/s/v1/sockets/s/index.json"}],
    }
    assert record["url"] == "/v1/smartphones/a"  # input not modified
    assert rewrite_urls({"url": "https://other/v1/x"}, "") == {"url": "https://other/v1/x"}


def test_brand_and_year() -> None:
    assert brand_of({"brand": {"slug": "apple"}}) == "apple"
    assert brand_of({"manufacturer": {"slug": "intel"}}) == "intel"
    assert brand_of({"manufacturer": None}) is None
    assert year_of({"release_date": "2020-05"}) == 2020
    assert year_of({"release_date": None, "launch_date": "1998"}) == 1998
    assert year_of({"release_year": 2011}) == 2011
    assert year_of({"founded_year": 1976}) == 1976
    assert year_of({"release_date": "unknown"}) is None


def _row(collection: str, record: dict[str, Any]) -> dict[str, Any]:
    """A search row keyed by column name, the way a client reads it."""
    fields = search_fields(collection)
    row = search_row(collection, record)
    assert len(row) == len(fields)
    return dict(zip(fields, row, strict=True))


def test_smartphone_search_row() -> None:
    fields = search_fields("smartphones")
    assert fields[:5] == ["slug", "name", "brand", "year", "base_model_slug"]
    assert fields[-1] == "msrp_usd"
    assert set(fields) >= {"soc", "ram_gb", "storage_options_gb", "battery_mah",
                           "display.size_inch"}
    assert search_fields("tablets") == fields
    phone = {
        "slug": "p1-8gb-256gb", "name": "P1", "base_model_slug": "p1",
        "brand": {"slug": "acme", "url": "/v1/brands/acme"},
        "soc": {"slug": "chip-9", "name": "Chip 9"}, "release_date": "2024-09-01",
        "ram_gb": 8, "storage_options_gb": [128, 256], "battery_mah": 5000,
        "display": {"size_inch": 6.1, "resolution": "1080x2400"}, "msrp_usd": 799,
    }
    assert _row("smartphones", phone) == {
        "slug": "p1-8gb-256gb", "name": "P1", "brand": "acme", "year": 2024,
        "base_model_slug": "p1", "soc": "chip-9", "ram_gb": 8,
        "storage_options_gb": [128, 256], "battery_mah": 5000,
        "display.size_inch": 6.1, "msrp_usd": 799,
    }
    bare = {"slug": "p2", "name": "P2", "brand": {"slug": "acme"}, "soc": None,
            "base_model_slug": None, "display": {}}
    assert _row("smartphones", bare) == {
        "slug": "p2", "name": "P2", "brand": "acme", "year": None,
        "base_model_slug": "p2", "soc": None, "ram_gb": None,
        "storage_options_gb": None, "battery_mah": None, "display.size_inch": None,
        "msrp_usd": None,
    }


def test_model_key_and_price_columns() -> None:
    for collection in ("smartphones", "tablets", "watches", "laptops"):
        fields = search_fields(collection)
        assert fields[4] == "base_model_slug", collection
        assert fields[-1] == "msrp_usd", collection
        variant = {"slug": "m-1tb", "name": "M", "base_model_slug": "m", "msrp_usd": 1299}
        base = {"slug": "m", "name": "M"}  # field absent: still its own group, no price
        assert _row(collection, variant)["base_model_slug"] == "m"
        assert _row(collection, variant)["msrp_usd"] == 1299
        assert _row(collection, base)["base_model_slug"] == "m"
        assert _row(collection, base)["msrp_usd"] is None
    for collection in ("cpus", "gpus", "software"):
        assert "base_model_slug" not in search_fields(collection)


def test_other_search_rows() -> None:
    assert search_fields("gpus")[4:] == ["memory_gb", "segment"]
    assert search_fields("software") == ["slug", "name", "brand", "year"]
    laptop = {"slug": "l", "name": "L", "brand": {"slug": "b"}, "cpu_name": "C",
              "gpu_name": None, "ram_gb": 16, "release_date": "2023"}
    assert _row("laptops", laptop) == {
        "slug": "l", "name": "L", "brand": "b", "year": 2023, "base_model_slug": "l",
        "cpu_name": "C", "gpu_name": None, "ram_gb": 16, "msrp_usd": None,
    }
    assert search_row("software", {"slug": "s", "name": "S"}) == ["s", "S", None, None]

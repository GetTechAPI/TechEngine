"""Pure helpers that turn live API responses into static-site files."""

from __future__ import annotations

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


def test_smartphone_search_row() -> None:
    fields = search_fields("smartphones")
    assert fields == ["slug", "name", "brand", "year", "soc", "ram_gb",
                      "storage_options_gb", "battery_mah", "display.size_inch"]
    assert search_fields("tablets") == fields
    phone = {
        "slug": "p1", "name": "P1", "brand": {"slug": "acme", "url": "/v1/brands/acme"},
        "soc": {"slug": "chip-9", "name": "Chip 9"}, "release_date": "2024-09-01",
        "ram_gb": 8, "storage_options_gb": [128, 256], "battery_mah": 5000,
        "display": {"size_inch": 6.1, "resolution": "1080x2400"},
    }
    assert search_row("smartphones", phone) == [
        "p1", "P1", "acme", 2024, "chip-9", 8, [128, 256], 5000, 6.1,
    ]
    bare = {"slug": "p2", "name": "P2", "brand": {"slug": "acme"}, "soc": None, "display": {}}
    assert search_row("smartphones", bare) == [
        "p2", "P2", "acme", None, None, None, None, None, None,
    ]


def test_other_search_rows() -> None:
    assert search_fields("gpus")[4:] == ["memory_gb"]
    assert search_fields("laptops")[4:] == ["cpu_name", "gpu_name", "ram_gb"]
    assert search_fields("software") == ["slug", "name", "brand", "year"]
    laptop = {"slug": "l", "name": "L", "brand": {"slug": "b"}, "cpu_name": "C",
              "gpu_name": None, "ram_gb": 16, "release_date": "2023"}
    assert search_row("laptops", laptop) == ["l", "L", "b", 2023, "C", None, 16]
    assert search_row("software", {"slug": "s", "name": "S"}) == ["s", "S", None, None]

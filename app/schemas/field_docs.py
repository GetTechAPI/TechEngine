"""Descriptions of every response field: one glossary, applied to the schemas.

``FIELDS`` describes a field name once for every collection that uses it;
``OVERRIDES`` gives a model its own wording where the same name means something
else. :func:`apply` copies the descriptions onto the Pydantic models, so they
appear in ``openapi.json``, and ``python -m app.fields_doc`` renders
``docs/FIELDS.md`` from the same models. ``tests/unit/test_field_docs.py`` fails
when a field has no description or ``docs/FIELDS.md`` is out of date.

Units are in the field name where there is one (``_gb``, ``_mhz``, ``_w``…).
Unknown values are ``null``, never ``0`` or an empty string.
"""

from __future__ import annotations

from pydantic import BaseModel

_DATE = (
    "Release date (ISO 8601). A date known only to the month or year is stored "
    "as its first day; `release_date_precision` says which."
)

FIELDS: dict[str, str] = {
    # --- identity and provenance -------------------------------------------------
    "id": "Stable numeric id derived from the slug. Use `slug` in URLs.",
    "slug": "Unique, URL-safe identifier within the collection. Never reused for "
            "a different thing.",
    "name": "Display name as the source writes it.",
    "url": "Link to this record in the API. In the static dump it is the absolute "
           "address of the record's `index.json`.",
    "verified": "`true` when the values were checked against the cited sources.",
    "source_urls": "Pages the values were taken from (Wikipedia or Wikidata first).",
    "created_at": "When the record was first added (UTC, from the data's git history).",
    "updated_at": "When the record last changed (UTC, from the data's git history).",
    "aliases": "Other names the same thing is known by.",
    "base_model_slug": "Slug of the base model this record is a variant of "
                       "(memory, region…); `null` for a base model.",
    "variant": "What distinguishes this variant from its base model, e.g. `memory`, "
               "`region`, `network`, `sim`. Keys vary by source.",
    "model_numbers": "Manufacturer model numbers (e.g. `SM-S921B`).",
    "codenames": "Internal or development code names.",
    # --- makers -----------------------------------------------------------------
    "brand": "The brand that sells the product: `id`, `slug`, `name`, `country`, `url`.",
    "manufacturer": "The company that designs the part: `slug`, `name`, `url`.",
    "country": "Country of the brand's headquarters (ISO 3166-1 alpha-2).",
    "founded_year": "Year the company was founded.",
    "logo_url": "Link to the brand's logo image.",
    "website": "The brand's official website.",
    "description_en": "Short description in English.",
    "description_ko": "Short description in Korean.",
    # --- dates ------------------------------------------------------------------
    "release_date": _DATE,
    "release_date_precision": "How exact `release_date` is: `day`, `month`, `year` "
                              "or `year_estimated`; `null` means day.",
    "launch_date": "Date the website went online (ISO 8601).",
    "release_year": "Release year.",
    "release_year_source": "Where `release_year` comes from: `model_code` (decoded "
                           "from the model number) or `record` (stated by the source).",
    # --- prices and physical -------------------------------------------------------
    "msrp_usd": "Launch price in US dollars (manufacturer's suggested retail price).",
    "weight_g": "Weight in grams.",
    "dimensions": "Size in millimeters: `height_mm`, `width_mm`, `depth_mm`.",
    "ip_rating": "Ingress protection rating, e.g. `IP68`.",
    "body": "Body materials and colors, as the source lists them.",
    "model_3d": "A 3D model of the device, if one with a free license exists.",
    # --- images -------------------------------------------------------------------
    "image_url": "Link to a product photo (Wikimedia Commons).",
    "images": "Further product photos.",
    "image_license": "License of `image_url`, e.g. `CC BY-SA 4.0`.",
    "image_attribution": "Credit line required by the image license.",
    # --- devices -----------------------------------------------------------------
    "soc": "The system on a chip inside: `slug`, `name`, `manufacturer`, "
           "`process_nm`, `gpu_name`, `url`.",
    "ram_gb": "Memory in GB.",
    "storage_options_gb": "Storage sizes offered, in GB.",
    "storage_gb": "Storage in GB.",
    "display": "The screen: `size_inch` (diagonal, inches), `resolution` "
               "(`WIDTHxHEIGHT` pixels), `ppi`, `type` or `panel`, `refresh_hz`.",
    "cameras": "One entry per camera: `type` (e.g. `main`, `selfie`, `ultrawide`, `telephoto`), "
               "`mp` (megapixels) and, where known, `aperture`, `ois`, `sensor`.",
    "battery_mah": "Battery capacity in mAh.",
    "charging_wired_w": "Maximum wired charging power in watts.",
    "charging_wireless_w": "Maximum wireless charging power in watts.",
    "os": "Operating system at launch.",
    "os_version": "Operating system version at launch.",
    "connectivity": "Radios and ports as the source lists them, e.g. `bluetooth`, "
                    "`wifi`, `usb`, `nfc`, `gps`, `network`, `sim`.",
    # --- CPUs ---------------------------------------------------------------------
    "segment": "Where the part is used: `desktop`, `laptop`, `hedt` (high-end desktop) "
               "or `server`; `null` when the sources do not say.",
    "architecture": "Microarchitecture, e.g. `Raptor Lake`, `Zen 4`, `Ada Lovelace`.",
    "socket": "Socket name as the source writes it.",
    "socket_slug": "Slug of the matching record in `/v1/sockets`, when there is one.",
    "process_node": "Manufacturing process as the source writes it, e.g. `Intel 7`, "
                    "`TSMC N5`.",
    "cores": "Total CPU cores.",
    "threads": "Total hardware threads.",
    "p_cores": "Performance cores (hybrid designs).",
    "e_cores": "Efficiency cores (hybrid designs).",
    "base_clock_ghz": "Base clock in GHz.",
    "boost_clock_ghz": "Maximum boost clock in GHz.",
    "l3_cache_mb": "L3 cache in MB.",
    "tdp_w": "Thermal design power in watts.",
    "max_tdp_w": "Maximum turbo power in watts.",
    "integrated_graphics": "Name of the integrated GPU; `null` when there is none "
                           "or it is unknown.",
    "memory_support": "Supported memory types and speeds, as the source writes them.",
    # --- GPUs ---------------------------------------------------------------------
    "cuda_cores": "NVIDIA CUDA cores.",
    "stream_processors": "AMD stream processors (shader units).",
    "rt_cores": "Ray-tracing cores.",
    "tensor_cores": "Tensor (matrix) cores.",
    "memory_gb": "Video memory in GB.",
    "memory_type": "Video memory type, e.g. `GDDR6X`.",
    "memory_bus_bit": "Memory bus width in bits.",
    "memory_bandwidth_gbps": "Memory bandwidth in GB/s.",
    "base_clock_mhz": "Base clock in MHz.",
    "boost_clock_mhz": "Boost clock in MHz.",
    "pcie_version": "PCI Express version, e.g. `4.0`.",
    "fp32_tflops": "Single-precision (FP32) compute in TFLOPS.",
    "blender_score": "Blender Benchmark median score (samples per minute).",
    # --- SoCs ---------------------------------------------------------------------
    "process_nm": "Manufacturing process in nanometers (marketing node).",
    "transistors_billion": "Transistor count in billions.",
    "cpu_config": "CPU clusters: `core_count`, `architecture`, `clocks_ghz`, and the "
                  "`performance` / `efficiency` cluster details.",
    "gpu_name": "Name of the integrated GPU.",
    "gpu_cores": "GPU cores or execution units.",
    "gpu_clock_mhz": "GPU clock in MHz.",
    "npu_tops": "Neural processing unit throughput in TOPS (INT8 unless stated).",
    "modem": "Cellular modem, as the source writes it.",
    # --- laptops ------------------------------------------------------------------
    "device_category": "Kind of laptop, as the source groups it (e.g. `ultrabook`, "
                       "`gaming`).",
    "cpu_name": "CPU as the source writes it.",
    "gpu": "Linked GPU record, when the GPU is in `/v1/gpus`.",
    "gpu_type": "`integrated` or `discrete`.",
    # --- monitors -----------------------------------------------------------------
    "size_inch": "Diagonal in inches.",
    "resolution": "`WIDTHxHEIGHT` in pixels.",
    "aspect_ratio": "Aspect ratio, e.g. `16:9`.",
    "refresh_hz": "Maximum refresh rate in Hz.",
    "panel_type": "Panel technology, e.g. `IPS`, `VA`, `OLED`.",
    "curvature": "Curvature radius, e.g. `1800R`; `null` for flat panels.",
    "hdr": "HDR certification or support, e.g. `DisplayHDR 400`.",
    "ppi": "Pixels per inch.",
    "features": "Further specs as the source lists them, e.g. `ports`, "
                "`adaptive_sync`, `response_time_ms`, `speakers`.",
    "rating": "Review rating from the cited source, on that source's scale.",
    # --- software and websites ----------------------------------------------------------
    "developers": "Developers.",
    "publishers": "Publishers.",
    "operating_systems": "Operating systems it runs on.",
    "programming_languages": "Programming languages it is written in.",
    "licenses": "Licenses it is distributed under.",
    "genres": "Genres or kinds of software.",
    "homepage_url": "The website's address.",
    "owners": "Owners or operators.",
    "languages": "Languages the site is available in.",
    # --- device catalog -----------------------------------------------------------------
    "marketing_names": "Names the device was sold under.",
    "form_factor": "`phone`, `tablet`, `watch`, `tv` or `other`.",
    "device_type_guess": "Form factor guessed from the specs when the source gives "
                         "none: `phone`, `tablet`, `watch`, `tv` or `other`.",
    "soc_raw": "SoC as the source writes it, before matching to `/v1/socs`.",
    "gpu_raw": "GPU as the source writes it.",
    "screen_resolution": "`WIDTHxHEIGHT` in pixels.",
    "screen_density_dpi": "Screen density in dots per inch.",
    "android_sdk_min": "Lowest Android SDK (API level) reported for the device.",
    "android_sdk_max": "Highest Android SDK (API level) reported for the device.",
    "promoted_to": "`<category>/<slug>` of the full record this entry became, if any.",
    # --- sockets, chipsets, standards ------------------------------------------------
    "package_type": "Package, e.g. `LGA`, `PGA`, `BGA`.",
    "pin_count": "Number of pins or lands.",
    "series": "Chipset series, e.g. `600 series`.",
    "sockets": "Sockets this chipset supports, as references to `/v1/sockets`.",
    "cpu_overclocking": "`true` when the chipset allows CPU overclocking.",
    "memory_types": "Memory types supported, e.g. `DDR4`, `DDR5`.",
    "max_memory_gb": "Maximum memory in GB.",
    "usb_ports": "USB ports by version, e.g. `{\"USB 3.2 Gen 2x1\": 10}`.",
    "sata_ports": "SATA ports.",
    "kind": "Kind of standard (snake_case), e.g. `psu_form_factor`, `pcie`. Each "
            "kind is a folder in the data.",
    "specs": "Values specific to the kind, e.g. `version`, `year`, "
             "`transfer_rate_gt_s`; `null` where no source states a value.",
    # --- scores (§8) ------------------------------------------------------------------
    "score": "Computed scores; see the score fields below. Every score is `null` "
             "when its benchmark inputs are missing (never 0).",
    "algorithm_version": "Version of the scoring algorithm that produced the scores.",
    "overall": "Overall score, 0–100.",
    "index": "Absolute capability index, 0–100, on a fixed scale shared by "
             "every era: a higher number is faster, whatever the year.",
    "percentile": "Standing among parts of the same era, 0–100 (100 = fastest).",
    "tier": "Letter for `percentile`: `S` ≥ 95, `A` ≥ 80, `B` ≥ 60, `C` ≥ 40, "
            "`D` ≥ 20, `E` ≥ 5, else `F`.",
    "era": "Release-year band used for `percentile`, e.g. `2020-2021`.",
    "source": "Name of the benchmark the index was computed from (the raw "
              "benchmark value is not published).",
    "single": "Single-thread CPU axis.",
    "multi": "Multi-thread CPU axis.",
    "graphics": "Graphics axis.",
    "system": "Whole-chip axis (CPU, GPU and memory) from system benchmarks.",
    "performance": "Performance score, 0–100 (equals `perf.index`).",
    "perf": "Performance axis with its era `percentile` and `tier`.",
    "camera": "Camera score, 0–100: main camera megapixels, OIS and the number "
              "of rear cameras.",
    "battery": "Battery score, 0–100: capacity, charging power and chip efficiency.",
    "value": "Value for money, 0–100: half the overall score, half affordability "
             "of `msrp_usd`; `null` without a price.",
    # --- list envelope ------------------------------------------------------------------
    "count": "Number of records in the collection (after filters).",
    "next": "URL of the next page; `null` on the last page and in the static dump.",
    "previous": "URL of the previous page; `null` on the first page and in the "
                "static dump.",
    "results": "The records on this page.",
}

OVERRIDES: dict[str, dict[str, str]] = {
    "LaptopRead": {
        "cpu": "Linked CPU record, when the CPU is in `/v1/cpus`.",
        "gpu_name": "GPU as the source writes it.",
        "display": "The screen: `size_inch`, `resolution`, `ppi`, `panel`.",
    },
    "SoCScoreRead": {
        "cpu": "CPU axis: single- and multi-thread results combined (40/60).",
        "overall": "Overall score, 0–100: CPU axis 70%, system axis 30%.",
    },
    "CPUScoreRead": {"overall": "Overall score, 0–100: single 45%, multi 55%."},
    "GPUScoreRead": {"overall": "Overall score, 0–100: equals `graphics.index`."},
    "GPURead": {
        "segment": "Where the part is used: `desktop`, `laptop`, `workstation`, "
                   "`datacenter` or `embedded`; `null` when the sources do not say.",
    },
    "ScoreRead": {
        "overall": "Overall score, 0–100: performance 30%, camera 25%, battery 20%, "
                   "display 25%.",
        "display": "Display score, 0–100: refresh rate, brightness and pixel density.",
    },
    "ChipsetRead": {
        "tdp_w": "Chipset power in watts.",
        "release_date": "Release date as written: `YYYY`, `YYYY-MM` or `YYYY-MM-DD`.",
        "segment": "`desktop`, `mobile`, `server`, `workstation` or `embedded`.",
    },
    "SocketRead": {
        "release_date": "Release date as written: `YYYY`, `YYYY-MM` or `YYYY-MM-DD`.",
        "manufacturer": "The company that designed the socket; `null` for a socket "
                        "shared by several makers.",
    },
    "SoCRead": {"manufacturer": "The company that designs the chip: `id`, `slug`, `name`, "
                                "`country`, `url`."},
    "SoCSummary": {"manufacturer": "The company that designs the chip."},
    "BrandRead": {"name": "Brand name.", "url": "Link to this brand in the API."},
    "BrandSummary": {"name": "Brand name.", "url": "Link to this brand in the API."},
    "ManufacturerRef": {"name": "Company name.", "url": "Link to this brand in the API."},
    "SoCManufacturer": {"name": "Company name.", "url": "Link to this brand in the API."},
    "ResourceRef": {"url": "Link to the record in the API."},
    "SoftwareRead": {"release_date": "First release date (ISO 8601)."},
    "DeviceCatalogRead": {
        "ram_gb": "Memory in GB as reported for the device.",
        "brand": "The brand the device is listed under.",
    },
}


def describe(model: type[BaseModel], name: str) -> str | None:
    text = OVERRIDES.get(model.__name__, {}).get(name) or FIELDS.get(name)
    return text or None


def apply(models: list[type[BaseModel]]) -> None:
    """Set the description of every field the glossary knows, then rebuild.

    Models embed each other (a smartphone embeds an SoC summary), and a rebuild
    copies the embedded model's schema as it is at that moment, so every model
    is updated first and rebuilt twice.
    """
    for model in models:
        for name, info in model.model_fields.items():
            text = describe(model, name)
            if text:
                info.description = text
    for _ in range(2):
        for model in models:
            model.model_rebuild(force=True)


__all__ = ["FIELDS", "OVERRIDES", "apply", "describe"]

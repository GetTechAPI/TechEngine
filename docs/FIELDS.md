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

## Collections

### brands

`GET /v1/brands/{slug}` returns `BrandRead`.
The list `GET /v1/brands` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Brand name. |
| `country` | string or null | no | Country of the brand's headquarters (ISO 3166-1 alpha-2). |
| `founded_year` | integer or null | no | Year the company was founded. |
| `logo_url` | string or null | no | Link to the brand's logo image. |
| `website` | string or null | no | The brand's official website. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `description_en` | string or null | no | Short description in English. |
| `description_ko` | string or null | no | Short description in Korean. |
| `url` | string | yes | Link to this brand in the API. |

### socs

`GET /v1/socs/{slug}` returns `SoCRead`.
The list `GET /v1/socs` returns [Page_ResourceRef_](#page_resourceref_).
The score page `GET /v1/socs/{slug}/score` returns [SoCScoreRead](#socscoreread).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Display name as the source writes it. |
| `manufacturer` | [SoCManufacturer](#socmanufacturer) | yes | The company that designs the chip: `id`, `slug`, `name`, `country`, `url`. |
| `release_date` | date or null | no | Release date (ISO 8601). A date known only to the month or year is stored as its first day; `release_date_precision` says which. |
| `release_date_precision` | string or null | no | How exact `release_date` is: `day`, `month`, `year` or `year_estimated`; `null` means day. |
| `process_nm` | number or null | no | Manufacturing process in nanometers (marketing node). |
| `transistors_billion` | number or null | no | Transistor count in billions. |
| `cpu_config` | object | yes | CPU clusters: `core_count`, `architecture`, `clocks_ghz`, and the `performance` / `efficiency` cluster details. |
| `gpu_name` | string or null | no | Name of the integrated GPU. |
| `gpu_cores` | integer or null | no | GPU cores or execution units. |
| `gpu_clock_mhz` | integer or null | no | GPU clock in MHz. |
| `npu_tops` | number or null | no | Neural processing unit throughput in TOPS (INT8 unless stated). |
| `modem` | string or null | no | Cellular modem, as the source writes it. |
| `score` | [SoCScoreRead](#socscoreread) | yes | Computed scores; see the score fields below. Every score is `null` when its benchmark inputs are missing (never 0). |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### smartphones

`GET /v1/smartphones/{slug}` returns `SmartphoneRead`.
The list `GET /v1/smartphones` returns [Page_ResourceRef_](#page_resourceref_).
The score page `GET /v1/smartphones/{slug}/score` returns [ScoreRead](#scoreread).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `base_model_slug` | string or null | no | Slug of the base model this record is a variant of (memory, region…); `null` for a base model. |
| `name` | string | yes | Display name as the source writes it. |
| `brand` | [BrandSummary](#brandsummary) | yes | The brand that sells the product: `id`, `slug`, `name`, `country`, `url`. |
| `soc` | [SoCSummary](#socsummary) or null | no | The system on a chip inside: `slug`, `name`, `manufacturer`, `process_nm`, `gpu_name`, `url`. |
| `release_date` | date or null | no | Release date (ISO 8601). A date known only to the month or year is stored as its first day; `release_date_precision` says which. |
| `release_date_precision` | string or null | no | How exact `release_date` is: `day`, `month`, `year` or `year_estimated`; `null` means day. |
| `msrp_usd` | integer or null | no | Launch price in US dollars (manufacturer's suggested retail price). |
| `model_numbers` | list of string | no | Manufacturer model numbers (e.g. `SM-S921B`). |
| `codenames` | list of string | no | Internal or development code names. |
| `ram_gb` | integer or number or null | no | Memory in GB. |
| `storage_options_gb` | list of integer | yes | Storage sizes offered, in GB. |
| `variant` | object | yes | What distinguishes this variant from its base model, e.g. `memory`, `region`, `network`, `sim`. Keys vary by source. |
| `display` | object | yes | The screen: `size_inch` (diagonal, inches), `resolution` (`WIDTHxHEIGHT` pixels), `ppi`, `type` or `panel`, `refresh_hz`. |
| `cameras` | list of object | yes | One entry per camera: `type` (e.g. `main`, `selfie`, `ultrawide`, `telephoto`), `mp` (megapixels) and, where known, `aperture`, `ois`, `sensor`. |
| `battery_mah` | integer or null | no | Battery capacity in mAh. |
| `charging_wired_w` | number or null | no | Maximum wired charging power in watts. |
| `charging_wireless_w` | number or null | no | Maximum wireless charging power in watts. |
| `weight_g` | number or null | no | Weight in grams. |
| `dimensions` | object | yes | Size in millimeters: `height_mm`, `width_mm`, `depth_mm`. |
| `ip_rating` | string or null | no | Ingress protection rating, e.g. `IP68`. |
| `os` | string or null | no | Operating system at launch. |
| `os_version` | string or null | no | Operating system version at launch. |
| `connectivity` | object | yes | Radios and ports as the source lists them, e.g. `bluetooth`, `wifi`, `usb`, `nfc`, `gps`, `network`, `sim`. |
| `image_url` | string or null | no | Link to a product photo (Wikimedia Commons). |
| `images` | list of string | no | Further product photos. |
| `image_license` | string or null | no | License of `image_url`, e.g. `CC BY-SA 4.0`. |
| `image_attribution` | string or null | no | Credit line required by the image license. |
| `model_3d` | object or null | no | A 3D model of the device, if one with a free license exists. |
| `body` | object or null | no | Body materials and colors, as the source lists them. |
| `score` | [ScoreRead](#scoreread) | yes | Computed scores; see the score fields below. Every score is `null` when its benchmark inputs are missing (never 0). |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |

### tablets

`GET /v1/tablets/{slug}` returns `MobileDeviceRead`.
The list `GET /v1/tablets` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `base_model_slug` | string or null | no | Slug of the base model this record is a variant of (memory, region…); `null` for a base model. |
| `name` | string | yes | Display name as the source writes it. |
| `brand` | [BrandSummary](#brandsummary) | yes | The brand that sells the product: `id`, `slug`, `name`, `country`, `url`. |
| `soc` | [SoCSummary](#socsummary) or null | no | The system on a chip inside: `slug`, `name`, `manufacturer`, `process_nm`, `gpu_name`, `url`. |
| `release_date` | date or null | no | Release date (ISO 8601). A date known only to the month or year is stored as its first day; `release_date_precision` says which. |
| `release_date_precision` | string or null | no | How exact `release_date` is: `day`, `month`, `year` or `year_estimated`; `null` means day. |
| `msrp_usd` | integer or null | no | Launch price in US dollars (manufacturer's suggested retail price). |
| `model_numbers` | list of string | no | Manufacturer model numbers (e.g. `SM-S921B`). |
| `codenames` | list of string | no | Internal or development code names. |
| `ram_gb` | number or null | no | Memory in GB. |
| `storage_options_gb` | list of integer | yes | Storage sizes offered, in GB. |
| `variant` | object | yes | What distinguishes this variant from its base model, e.g. `memory`, `region`, `network`, `sim`. Keys vary by source. |
| `display` | object | yes | The screen: `size_inch` (diagonal, inches), `resolution` (`WIDTHxHEIGHT` pixels), `ppi`, `type` or `panel`, `refresh_hz`. |
| `cameras` | list of object | yes | One entry per camera: `type` (e.g. `main`, `selfie`, `ultrawide`, `telephoto`), `mp` (megapixels) and, where known, `aperture`, `ois`, `sensor`. |
| `battery_mah` | integer or null | no | Battery capacity in mAh. |
| `charging_wired_w` | number or null | no | Maximum wired charging power in watts. |
| `charging_wireless_w` | number or null | no | Maximum wireless charging power in watts. |
| `weight_g` | number or null | no | Weight in grams. |
| `dimensions` | object | yes | Size in millimeters: `height_mm`, `width_mm`, `depth_mm`. |
| `ip_rating` | string or null | no | Ingress protection rating, e.g. `IP68`. |
| `os` | string or null | no | Operating system at launch. |
| `os_version` | string or null | no | Operating system version at launch. |
| `connectivity` | object | yes | Radios and ports as the source lists them, e.g. `bluetooth`, `wifi`, `usb`, `nfc`, `gps`, `network`, `sim`. |
| `image_url` | string or null | no | Link to a product photo (Wikimedia Commons). |
| `images` | list of string | no | Further product photos. |
| `image_license` | string or null | no | License of `image_url`, e.g. `CC BY-SA 4.0`. |
| `image_attribution` | string or null | no | Credit line required by the image license. |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### watches

`GET /v1/watches/{slug}` returns `MobileDeviceRead`.
The list `GET /v1/watches` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `base_model_slug` | string or null | no | Slug of the base model this record is a variant of (memory, region…); `null` for a base model. |
| `name` | string | yes | Display name as the source writes it. |
| `brand` | [BrandSummary](#brandsummary) | yes | The brand that sells the product: `id`, `slug`, `name`, `country`, `url`. |
| `soc` | [SoCSummary](#socsummary) or null | no | The system on a chip inside: `slug`, `name`, `manufacturer`, `process_nm`, `gpu_name`, `url`. |
| `release_date` | date or null | no | Release date (ISO 8601). A date known only to the month or year is stored as its first day; `release_date_precision` says which. |
| `release_date_precision` | string or null | no | How exact `release_date` is: `day`, `month`, `year` or `year_estimated`; `null` means day. |
| `msrp_usd` | integer or null | no | Launch price in US dollars (manufacturer's suggested retail price). |
| `model_numbers` | list of string | no | Manufacturer model numbers (e.g. `SM-S921B`). |
| `codenames` | list of string | no | Internal or development code names. |
| `ram_gb` | number or null | no | Memory in GB. |
| `storage_options_gb` | list of integer | yes | Storage sizes offered, in GB. |
| `variant` | object | yes | What distinguishes this variant from its base model, e.g. `memory`, `region`, `network`, `sim`. Keys vary by source. |
| `display` | object | yes | The screen: `size_inch` (diagonal, inches), `resolution` (`WIDTHxHEIGHT` pixels), `ppi`, `type` or `panel`, `refresh_hz`. |
| `cameras` | list of object | yes | One entry per camera: `type` (e.g. `main`, `selfie`, `ultrawide`, `telephoto`), `mp` (megapixels) and, where known, `aperture`, `ois`, `sensor`. |
| `battery_mah` | integer or null | no | Battery capacity in mAh. |
| `charging_wired_w` | number or null | no | Maximum wired charging power in watts. |
| `charging_wireless_w` | number or null | no | Maximum wireless charging power in watts. |
| `weight_g` | number or null | no | Weight in grams. |
| `dimensions` | object | yes | Size in millimeters: `height_mm`, `width_mm`, `depth_mm`. |
| `ip_rating` | string or null | no | Ingress protection rating, e.g. `IP68`. |
| `os` | string or null | no | Operating system at launch. |
| `os_version` | string or null | no | Operating system version at launch. |
| `connectivity` | object | yes | Radios and ports as the source lists them, e.g. `bluetooth`, `wifi`, `usb`, `nfc`, `gps`, `network`, `sim`. |
| `image_url` | string or null | no | Link to a product photo (Wikimedia Commons). |
| `images` | list of string | no | Further product photos. |
| `image_license` | string or null | no | License of `image_url`, e.g. `CC BY-SA 4.0`. |
| `image_attribution` | string or null | no | Credit line required by the image license. |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### pdas

`GET /v1/pdas/{slug}` returns `MobileDeviceRead`.
The list `GET /v1/pdas` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `base_model_slug` | string or null | no | Slug of the base model this record is a variant of (memory, region…); `null` for a base model. |
| `name` | string | yes | Display name as the source writes it. |
| `brand` | [BrandSummary](#brandsummary) | yes | The brand that sells the product: `id`, `slug`, `name`, `country`, `url`. |
| `soc` | [SoCSummary](#socsummary) or null | no | The system on a chip inside: `slug`, `name`, `manufacturer`, `process_nm`, `gpu_name`, `url`. |
| `release_date` | date or null | no | Release date (ISO 8601). A date known only to the month or year is stored as its first day; `release_date_precision` says which. |
| `release_date_precision` | string or null | no | How exact `release_date` is: `day`, `month`, `year` or `year_estimated`; `null` means day. |
| `msrp_usd` | integer or null | no | Launch price in US dollars (manufacturer's suggested retail price). |
| `model_numbers` | list of string | no | Manufacturer model numbers (e.g. `SM-S921B`). |
| `codenames` | list of string | no | Internal or development code names. |
| `ram_gb` | number or null | no | Memory in GB. |
| `storage_options_gb` | list of integer | yes | Storage sizes offered, in GB. |
| `variant` | object | yes | What distinguishes this variant from its base model, e.g. `memory`, `region`, `network`, `sim`. Keys vary by source. |
| `display` | object | yes | The screen: `size_inch` (diagonal, inches), `resolution` (`WIDTHxHEIGHT` pixels), `ppi`, `type` or `panel`, `refresh_hz`. |
| `cameras` | list of object | yes | One entry per camera: `type` (e.g. `main`, `selfie`, `ultrawide`, `telephoto`), `mp` (megapixels) and, where known, `aperture`, `ois`, `sensor`. |
| `battery_mah` | integer or null | no | Battery capacity in mAh. |
| `charging_wired_w` | number or null | no | Maximum wired charging power in watts. |
| `charging_wireless_w` | number or null | no | Maximum wireless charging power in watts. |
| `weight_g` | number or null | no | Weight in grams. |
| `dimensions` | object | yes | Size in millimeters: `height_mm`, `width_mm`, `depth_mm`. |
| `ip_rating` | string or null | no | Ingress protection rating, e.g. `IP68`. |
| `os` | string or null | no | Operating system at launch. |
| `os_version` | string or null | no | Operating system version at launch. |
| `connectivity` | object | yes | Radios and ports as the source lists them, e.g. `bluetooth`, `wifi`, `usb`, `nfc`, `gps`, `network`, `sim`. |
| `image_url` | string or null | no | Link to a product photo (Wikimedia Commons). |
| `images` | list of string | no | Further product photos. |
| `image_license` | string or null | no | License of `image_url`, e.g. `CC BY-SA 4.0`. |
| `image_attribution` | string or null | no | Credit line required by the image license. |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### gpus

`GET /v1/gpus/{slug}` returns `GPURead`.
The list `GET /v1/gpus` returns [Page_ResourceRef_](#page_resourceref_).
The score page `GET /v1/gpus/{slug}/score` returns [GPUScoreRead](#gpuscoreread).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Display name as the source writes it. |
| `manufacturer` | [ManufacturerRef](#manufacturerref) | yes | The company that designs the part: `slug`, `name`, `url`. |
| `architecture` | string or null | no | Microarchitecture, e.g. `Raptor Lake`, `Zen 4`, `Ada Lovelace`. |
| `segment` | string or null | no | Where the part is used: `desktop`, `laptop`, `workstation`, `datacenter` or `embedded`; `null` when the sources do not say. |
| `release_date` | date or null | no | Release date (ISO 8601). A date known only to the month or year is stored as its first day; `release_date_precision` says which. |
| `release_date_precision` | string or null | no | How exact `release_date` is: `day`, `month`, `year` or `year_estimated`; `null` means day. |
| `msrp_usd` | integer or null | no | Launch price in US dollars (manufacturer's suggested retail price). |
| `cuda_cores` | integer or null | no | NVIDIA CUDA cores. |
| `stream_processors` | integer or null | no | AMD stream processors (shader units). |
| `rt_cores` | integer or null | no | Ray-tracing cores. |
| `tensor_cores` | integer or null | no | Tensor (matrix) cores. |
| `memory_gb` | number or null | no | Video memory in GB. |
| `memory_type` | string or null | no | Video memory type, e.g. `GDDR6X`. |
| `memory_bus_bit` | integer or null | no | Memory bus width in bits. |
| `memory_bandwidth_gbps` | number or null | no | Memory bandwidth in GB/s. |
| `base_clock_mhz` | integer or null | no | Base clock in MHz. |
| `boost_clock_mhz` | integer or null | no | Boost clock in MHz. |
| `tdp_w` | integer or number or null | no | Thermal design power in watts. |
| `pcie_version` | string or null | no | PCI Express version, e.g. `4.0`. |
| `fp32_tflops` | number or null | no | Single-precision (FP32) compute in TFLOPS. |
| `blender_score` | number or null | no | Blender Benchmark median score (samples per minute). |
| `score` | [GPUScoreRead](#gpuscoreread) | yes | Computed scores; see the score fields below. Every score is `null` when its benchmark inputs are missing (never 0). |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### cpus

`GET /v1/cpus/{slug}` returns `CPURead`.
The list `GET /v1/cpus` returns [Page_ResourceRef_](#page_resourceref_).
The score page `GET /v1/cpus/{slug}/score` returns [CPUScoreRead](#cpuscoreread).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Display name as the source writes it. |
| `manufacturer` | [ManufacturerRef](#manufacturerref) | yes | The company that designs the part: `slug`, `name`, `url`. |
| `release_date` | date or null | no | Release date (ISO 8601). A date known only to the month or year is stored as its first day; `release_date_precision` says which. |
| `release_date_precision` | string or null | no | How exact `release_date` is: `day`, `month`, `year` or `year_estimated`; `null` means day. |
| `segment` | string or null | no | Where the part is used: `desktop`, `laptop`, `hedt` (high-end desktop) or `server`; `null` when the sources do not say. |
| `architecture` | string or null | no | Microarchitecture, e.g. `Raptor Lake`, `Zen 4`, `Ada Lovelace`. |
| `socket` | string or null | no | Socket name as the source writes it. |
| `socket_slug` | string or null | no | Slug of the matching record in `/v1/sockets`, when there is one. |
| `process_node` | string or null | no | Manufacturing process as the source writes it, e.g. `Intel 7`, `TSMC N5`. |
| `cores` | integer or null | no | Total CPU cores. |
| `threads` | integer or null | no | Total hardware threads. |
| `p_cores` | integer or null | no | Performance cores (hybrid designs). |
| `e_cores` | integer or null | no | Efficiency cores (hybrid designs). |
| `base_clock_ghz` | number or null | no | Base clock in GHz. |
| `boost_clock_ghz` | number or null | no | Maximum boost clock in GHz. |
| `l3_cache_mb` | number or null | no | L3 cache in MB. |
| `tdp_w` | integer or number or null | no | Thermal design power in watts. |
| `max_tdp_w` | integer or null | no | Maximum turbo power in watts. |
| `integrated_graphics` | string or null | no | Name of the integrated GPU; `null` when there is none or it is unknown. |
| `memory_support` | string or null | no | Supported memory types and speeds, as the source writes them. |
| `msrp_usd` | integer or null | no | Launch price in US dollars (manufacturer's suggested retail price). |
| `score` | [CPUScoreRead](#cpuscoreread) | yes | Computed scores; see the score fields below. Every score is `null` when its benchmark inputs are missing (never 0). |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### laptops

`GET /v1/laptops/{slug}` returns `LaptopRead`.
The list `GET /v1/laptops` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `base_model_slug` | string or null | no | Slug of the base model this record is a variant of (memory, region…); `null` for a base model. |
| `name` | string | yes | Display name as the source writes it. |
| `brand` | [BrandSummary](#brandsummary) | yes | The brand that sells the product: `id`, `slug`, `name`, `country`, `url`. |
| `cpu` | [ResourceRef](#resourceref) or null | no | Linked CPU record, when the CPU is in `/v1/cpus`. |
| `gpu` | [ResourceRef](#resourceref) or null | no | Linked GPU record, when the GPU is in `/v1/gpus`. |
| `release_date` | date or null | no | Release date (ISO 8601). A date known only to the month or year is stored as its first day; `release_date_precision` says which. |
| `release_date_precision` | string or null | no | How exact `release_date` is: `day`, `month`, `year` or `year_estimated`; `null` means day. |
| `msrp_usd` | integer or null | no | Launch price in US dollars (manufacturer's suggested retail price). |
| `device_category` | string or null | no | Kind of laptop, as the source groups it (e.g. `ultrabook`, `gaming`). |
| `cpu_name` | string or null | no | CPU as the source writes it. |
| `gpu_name` | string or null | no | GPU as the source writes it. |
| `gpu_type` | string or null | no | `integrated` or `discrete`. |
| `ram_gb` | integer or number or null | no | Memory in GB. |
| `storage_gb` | integer or null | no | Storage in GB. |
| `display` | object | yes | The screen: `size_inch`, `resolution`, `ppi`, `panel`. |
| `weight_g` | number or null | no | Weight in grams. |
| `os` | string or null | no | Operating system at launch. |
| `os_version` | string or null | no | Operating system version at launch. |
| `variant` | object | yes | What distinguishes this variant from its base model, e.g. `memory`, `region`, `network`, `sim`. Keys vary by source. |
| `image_url` | string or null | no | Link to a product photo (Wikimedia Commons). |
| `image_license` | string or null | no | License of `image_url`, e.g. `CC BY-SA 4.0`. |
| `image_attribution` | string or null | no | Credit line required by the image license. |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### monitors

`GET /v1/monitors/{slug}` returns `MonitorRead`.
The list `GET /v1/monitors` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `base_model_slug` | string or null | no | Slug of the base model this record is a variant of (memory, region…); `null` for a base model. |
| `name` | string | yes | Display name as the source writes it. |
| `brand` | [BrandSummary](#brandsummary) | yes | The brand that sells the product: `id`, `slug`, `name`, `country`, `url`. |
| `release_date` | date or null | no | Release date (ISO 8601). A date known only to the month or year is stored as its first day; `release_date_precision` says which. |
| `release_date_precision` | string or null | no | How exact `release_date` is: `day`, `month`, `year` or `year_estimated`; `null` means day. |
| `msrp_usd` | integer or null | no | Launch price in US dollars (manufacturer's suggested retail price). |
| `size_inch` | number or null | no | Diagonal in inches. |
| `resolution` | string or null | no | `WIDTHxHEIGHT` in pixels. |
| `aspect_ratio` | string or null | no | Aspect ratio, e.g. `16:9`. |
| `refresh_hz` | integer or null | no | Maximum refresh rate in Hz. |
| `panel_type` | string or null | no | Panel technology, e.g. `IPS`, `VA`, `OLED`. |
| `curvature` | string or null | no | Curvature radius, e.g. `1800R`; `null` for flat panels. |
| `hdr` | string or null | no | HDR certification or support, e.g. `DisplayHDR 400`. |
| `ppi` | integer or null | no | Pixels per inch. |
| `features` | object | yes | Further specs as the source lists them, e.g. `ports`, `adaptive_sync`, `response_time_ms`, `speakers`. |
| `rating` | number or null | no | Review rating from the cited source, on that source's scale. |
| `variant` | object | yes | What distinguishes this variant from its base model, e.g. `memory`, `region`, `network`, `sim`. Keys vary by source. |
| `image_url` | string or null | no | Link to a product photo (Wikimedia Commons). |
| `image_license` | string or null | no | License of `image_url`, e.g. `CC BY-SA 4.0`. |
| `image_attribution` | string or null | no | Credit line required by the image license. |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### software

`GET /v1/software/{slug}` returns `SoftwareRead`.
The list `GET /v1/software` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Display name as the source writes it. |
| `release_date` | date or null | no | First release date (ISO 8601). |
| `developers` | list of string | yes | Developers. |
| `publishers` | list of string | yes | Publishers. |
| `operating_systems` | list of string | yes | Operating systems it runs on. |
| `programming_languages` | list of string | yes | Programming languages it is written in. |
| `licenses` | list of string | yes | Licenses it is distributed under. |
| `genres` | list of string | yes | Genres or kinds of software. |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### websites

`GET /v1/websites/{slug}` returns `WebsiteRead`.
The list `GET /v1/websites` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Display name as the source writes it. |
| `homepage_url` | string or null | no | The website's address. |
| `launch_date` | date or null | no | Date the website went online (ISO 8601). |
| `owners` | list of string | yes | Owners or operators. |
| `languages` | list of string | yes | Languages the site is available in. |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### device-catalog

`GET /v1/device-catalog/{slug}` returns `DeviceCatalogRead`.
The list `GET /v1/device-catalog` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `base_model_slug` | string or null | no | Slug of the base model this record is a variant of (memory, region…); `null` for a base model. |
| `name` | string | yes | Display name as the source writes it. |
| `brand` | [BrandSummary](#brandsummary) | yes | The brand the device is listed under. |
| `soc` | [SoCSummary](#socsummary) or null | no | The system on a chip inside: `slug`, `name`, `manufacturer`, `process_nm`, `gpu_name`, `url`. |
| `model_numbers` | list of string | yes | Manufacturer model numbers (e.g. `SM-S921B`). |
| `codenames` | list of string | yes | Internal or development code names. |
| `marketing_names` | list of string | yes | Names the device was sold under. |
| `form_factor` | string or null | no | `phone`, `tablet`, `watch`, `tv` or `other`. |
| `device_type_guess` | string or null | no | Form factor guessed from the specs when the source gives none: `phone`, `tablet`, `watch`, `tv` or `other`. |
| `ram_gb` | number or null | no | Memory in GB as reported for the device. |
| `soc_raw` | string or null | no | SoC as the source writes it, before matching to `/v1/socs`. |
| `gpu_raw` | string or null | no | GPU as the source writes it. |
| `screen_resolution` | string or null | no | `WIDTHxHEIGHT` in pixels. |
| `screen_density_dpi` | integer or null | no | Screen density in dots per inch. |
| `android_sdk_min` | integer or null | no | Lowest Android SDK (API level) reported for the device. |
| `android_sdk_max` | integer or null | no | Highest Android SDK (API level) reported for the device. |
| `release_year` | integer or null | no | Release year. |
| `release_year_source` | string or null | no | Where `release_year` comes from: `model_code` (decoded from the model number) or `record` (stated by the source). |
| `promoted_to` | string or null | no | `<category>/<slug>` of the full record this entry became, if any. |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### sockets

`GET /v1/sockets/{slug}` returns `SocketRead`.
The list `GET /v1/sockets` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Display name as the source writes it. |
| `manufacturer` | [ManufacturerRef](#manufacturerref) or null | no | The company that designed the socket; `null` for a socket shared by several makers. |
| `aliases` | list of string | yes | Other names the same thing is known by. |
| `release_date` | string or null | no | Release date as written: `YYYY`, `YYYY-MM` or `YYYY-MM-DD`. |
| `package_type` | string or null | no | Package, e.g. `LGA`, `PGA`, `BGA`. |
| `pin_count` | integer or null | no | Number of pins or lands. |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### chipsets

`GET /v1/chipsets/{slug}` returns `ChipsetRead`.
The list `GET /v1/chipsets` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Display name as the source writes it. |
| `manufacturer` | [ManufacturerRef](#manufacturerref) | yes | The company that designs the part: `slug`, `name`, `url`. |
| `aliases` | list of string | yes | Other names the same thing is known by. |
| `series` | string or null | no | Chipset series, e.g. `600 series`. |
| `release_date` | string or null | no | Release date as written: `YYYY`, `YYYY-MM` or `YYYY-MM-DD`. |
| `sockets` | list of [ResourceRef](#resourceref) | yes | Sockets this chipset supports, as references to `/v1/sockets`. |
| `segment` | string or null | no | `desktop`, `mobile`, `server`, `workstation` or `embedded`. |
| `cpu_overclocking` | boolean or null | no | `true` when the chipset allows CPU overclocking. |
| `memory_types` | list of string or null | no | Memory types supported, e.g. `DDR4`, `DDR5`. |
| `max_memory_gb` | number or null | no | Maximum memory in GB. |
| `pcie_version` | string or null | no | PCI Express version, e.g. `4.0`. |
| `usb_ports` | object of integer or null | no | USB ports by version, e.g. `{"USB 3.2 Gen 2x1": 10}`. |
| `sata_ports` | integer or null | no | SATA ports. |
| `tdp_w` | number or null | no | Chipset power in watts. |
| `process_nm` | number or null | no | Manufacturing process in nanometers (marketing node). |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### standards

`GET /v1/standards/{slug}` returns `StandardRead`.
The list `GET /v1/standards` returns [Page_ResourceRef_](#page_resourceref_).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Display name as the source writes it. |
| `kind` | string | yes | Kind of standard (snake_case), e.g. `psu_form_factor`, `pcie`. Each kind is a folder in the data. |
| `aliases` | list of string | yes | Other names the same thing is known by. |
| `specs` | object | yes | Values specific to the kind, e.g. `version`, `year`, `transfer_rate_gt_s`; `null` where no source states a value. |
| `verified` | boolean | yes | `true` when the values were checked against the cited sources. |
| `source_urls` | list of string | yes | Pages the values were taken from (Wikipedia or Wikidata first). |
| `created_at` | date-time | yes | When the record was first added (UTC, from the data's git history). |
| `updated_at` | date-time | yes | When the record last changed (UTC, from the data's git history). |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

## Embedded objects

### Page_ResourceRef_

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `count` | integer | yes | Number of records in the collection (after filters). |
| `next` | string or null | no | URL of the next page; `null` on the last page and in the static dump. |
| `previous` | string or null | no | URL of the previous page; `null` on the first page and in the static dump. |
| `results` | list of [ResourceRef](#resourceref) | yes | The records on this page. |

### SoCManufacturer

Manufacturer reference nested inside an embedded SoC (appendix C).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Company name. |
| `url` | string | yes | Link to this brand in the API. |

### SoCScoreRead

Computed SoC scores (§8): a blended CPU axis + a system (AnTuTu) axis.

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `algorithm_version` | string | yes | Version of the scoring algorithm that produced the scores. |
| `overall` | number or null | no | Overall score, 0–100: CPU axis 70%, system axis 30%. |
| `cpu` | [HybridRead](#hybridread) | yes | CPU axis: single- and multi-thread results combined (40/60). |
| `system` | [HybridRead](#hybridread) | yes | Whole-chip axis (CPU, GPU and memory) from system benchmarks. |

### BrandSummary

Brand reference embedded in other resources (appendix C).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Brand name. |
| `country` | string or null | no | Country of the brand's headquarters (ISO 3166-1 alpha-2). |
| `url` | string | yes | Link to this brand in the API. |

### SoCSummary

SoC reference embedded in a smartphone detail (appendix C).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | integer | yes | Stable numeric id derived from the slug. Use `slug` in URLs. |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Display name as the source writes it. |
| `manufacturer` | [SoCManufacturer](#socmanufacturer) | yes | The company that designs the chip. |
| `process_nm` | number or null | no | Manufacturing process in nanometers (marketing node). |
| `gpu_name` | string or null | no | Name of the integrated GPU. |
| `url` | string | yes | Link to this record in the API. In the static dump it is the absolute address of the record's `index.json`. |

### ScoreRead

Computed scores (§8).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `algorithm_version` | string | yes | Version of the scoring algorithm that produced the scores. |
| `overall` | number or null | no | Overall score, 0–100: performance 30%, camera 25%, battery 20%, display 25%. |
| `performance` | number or null | no | Performance score, 0–100 (equals `perf.index`). |
| `camera` | number or null | no | Camera score, 0–100: main camera megapixels, OIS and the number of rear cameras. |
| `battery` | number or null | no | Battery score, 0–100: capacity, charging power and chip efficiency. |
| `display` | number or null | no | Display score, 0–100: refresh rate, brightness and pixel density. |
| `value` | number or null | no | Value for money, 0–100: half the overall score, half affordability of `msrp_usd`; `null` without a price. |
| `perf` | [HybridRead](#hybridread) or null | no | Performance axis with its era `percentile` and `tier`. |

### ManufacturerRef

A manufacturer (brand) reference embedded in a component detail.

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Company name. |
| `url` | string | yes | Link to this brand in the API. |

### GPUScoreRead

Computed GPU scores (§8): a single graphics compute axis.

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `algorithm_version` | string | yes | Version of the scoring algorithm that produced the scores. |
| `overall` | number or null | no | Overall score, 0–100: equals `graphics.index`. |
| `graphics` | [HybridRead](#hybridread) | yes | Graphics axis. |

### CPUScoreRead

Computed CPU scores (§8): single/multi compute axes.

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `algorithm_version` | string | yes | Version of the scoring algorithm that produced the scores. |
| `overall` | number or null | no | Overall score, 0–100: single 45%, multi 55%. |
| `single` | [HybridRead](#hybridread) | yes | Single-thread CPU axis. |
| `multi` | [HybridRead](#hybridread) | yes | Multi-thread CPU axis. |

### ResourceRef

A lightweight reference used in list responses (§7.4).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `slug` | string | yes | Unique, URL-safe identifier within the collection. Never reused for a different thing. |
| `name` | string | yes | Display name as the source writes it. |
| `url` | string | yes | Link to the record in the API. |

### HybridRead

One compute axis (§8): absolute index + within-era standing + provenance. ``source`` is the benchmark NAME the index came from (never the raw value, ADR-006).

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `index` | number or null | no | Absolute capability index, 0–100, on a fixed scale shared by every era: a higher number is faster, whatever the year. |
| `percentile` | number or null | no | Standing among parts of the same era, 0–100 (100 = fastest). |
| `tier` | string or null | no | Letter for `percentile`: `S` ≥ 95, `A` ≥ 80, `B` ≥ 60, `C` ≥ 40, `D` ≥ 20, `E` ≥ 5, else `F`. |
| `era` | string or null | no | Release-year band used for `percentile`, e.g. `2020-2021`. |
| `source` | string or null | no | Name of the benchmark the index was computed from (the raw benchmark value is not published). |

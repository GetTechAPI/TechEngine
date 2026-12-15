# TechEngine

The engine behind [TechAPI](https://github.com/GetTechAPI/TechAPI): it validates the dataset, serves it as a read-only JSON API, and generates the static API on GitHub Pages.

16 collections · [releases](https://github.com/GetTechAPI/TechEngine/releases) · [![test](https://github.com/GetTechAPI/TechEngine/actions/workflows/test.yml/badge.svg)](https://github.com/GetTechAPI/TechEngine/actions/workflows/test.yml)

## Quick start

Use the published API without installing anything:

```bash
curl https://gettechapi.github.io/TechAPI/v1/index.json
curl https://gettechapi.github.io/TechAPI/v1/cpus/ryzen-9-9950x3d/index.json
```

Run the engine locally in about five minutes (Python 3.12, git):

```bash
git clone https://github.com/GetTechAPI/TechAPI.git           # the data
git clone https://github.com/GetTechAPI/TechEngine.git         # this repo, beside it
cd TechEngine
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
python -m app.validate                       # check the dataset
python -m app.seed                           # dataset -> ./techapi.db (SQLite)
uvicorn app.main:app                         # serve
curl localhost:8000/v1/cpus/ryzen-9-9950x3d
```

Seeding the whole dataset takes a few minutes. Interactive docs are at
`localhost:8000/scalar`. To build the static API (this also seeds; the whole
dataset takes about 45 minutes, so `--only cpus` builds one collection; its
links to other collections, such as the brand, open only after a full build):

```bash
python -m app.dump --output dump --base-url http://localhost:8001 --only cpus
python -m http.server 8001 --directory dump  # then open localhost:8001/v1/index.json
```

`TECHAPI_DATA_DIR=/path/to/TechAPI/data` points the engine at a dataset in another place.

## What is in it

- **Validator** (`python -m app.validate`, `integrity_check.py --strict`): required fields, types, ranges, paths, unique slugs, links between records. TechAPI's pull requests and releases are gated by it.
- **API** (FastAPI): `GET /v1/<collection>` (paged list, filters, sorting) and `GET /v1/<collection>/<slug>` for 16 collections: `brands`, `socs`, `smartphones`, `tablets`, `watches`, `pdas`, `gpus`, `cpus`, `laptops`, `monitors`, `software`, `websites`, `device-catalog`, `sockets`, `chipsets`, `standards`. Smartphones, SoCs, CPUs and GPUs also have `/score`.
- **Static dump** (`python -m app.dump`): the same responses as files, plus a manifest, one bulk file and one search file per collection, and the 100 most recently changed records. See [docs/DATA_PIPELINE.md](docs/DATA_PIPELINE.md).
- **Scores**: 0–100 indexes with an era percentile and tier, from benchmarks and specs ([docs/FIELDS.md](docs/FIELDS.md#scores), weights in `config/scoring.yaml`).
- **Collectors and checks**: draft new records, refresh benchmarks, and check records against their cited sources. They run only when a maintainer starts them.

Every field of every collection, with its unit and meaning, is listed in [docs/FIELDS.md](docs/FIELDS.md).

## Stability and versioning

TechEngine uses semantic versioning (`vX.Y.Z`). The public surface is the JSON the API and the dump return, the files the dump writes, the command-line options, and the dataset layout the validator accepts. A change that breaks any of these needs a new major version. Details: [VERSIONING.md](VERSIONING.md). The data has its own policy: [TechAPI's VERSIONING.md](https://github.com/GetTechAPI/TechAPI/blob/main/VERSIONING.md).

## Found a mistake?

- A wrong or missing value in the data: [report it on TechAPI](https://github.com/GetTechAPI/TechAPI/issues/new/choose) with a source.
- A bug in the engine, the API or the dump: [open an issue here](https://github.com/GetTechAPI/TechEngine/issues/new/choose).

## License

Code: [MIT](LICENSE). The dataset lives in [TechAPI](https://github.com/GetTechAPI/TechAPI) under CC BY-SA 4.0.

## Contributing

Start with the [organization's contributing guide](https://github.com/GetTechAPI/.github/blob/main/CONTRIBUTING.md). For this repository:

- `ruff check app tests`, `mypy app` and `pytest` must pass. Tests run against a TechAPI checkout (see [How the engine finds the dataset](#how-the-engine-finds-the-dataset)).
- A new or changed response field needs a description in `app/schemas/field_docs.py`, then run `python -m app.fields_doc` to update `docs/FIELDS.md`. A test fails otherwise.
- Commits, pull requests and docs are in English.

### How to add a collection

The `standards` collection ([#163](https://github.com/GetTechAPI/TechEngine/pull/163)) is the worked example. A new category `widget`, served as `/v1/widgets`, touches:

1. `app/categories.py`: add `widget` to `CATEGORIES` and `widgets` to `COLLECTIONS`. The dump, the integrity scan and the category-wide tests follow this list.
2. `app/validate.py`: the required fields (`STANDARD_REQUIRED`), the integer fields (`INTEGER_FIELDS["standard"]`), and a loop that checks each file. That loop checks the path rule (for standards, `standard/<kind>/<slug>.json`: the folder equals `kind` and the filename equals `slug`) and slug uniqueness. A missing folder must give an empty collection, not an error.
3. `app/models/standard.py`: the SQLModel table. Register it in `app/models/__init__.py`.
4. `app/seed.py`: read the files into rows (`_STANDARD_FIELDS` and the standards block).
5. `app/schemas/standard.py` (`StandardRead`): the response, plus `standard_read` in `app/schemas/serializers.py` and the export in `app/schemas/__init__.py`.
6. `app/routers/standards.py`: list and detail endpoints, with filters (`?kind=`) and sorting. Include the router in `app/main.py`.
7. `app/schemas/field_docs.py`: describe every new field, then run `python -m app.fields_doc`.
8. Tests: `tests/unit/test_validate_standards.py` (validator rules) and `tests/integration/test_standards.py` (seed, endpoints, dump, missing or empty folder). Update the tests that count categories.
9. Docs: this README and `docs/SPEC.md`.

Scored collections also need a scorer in `app/services/scoring/` and a `/score` route; see `SCORED` in `app/dump.py`.

## Repository layout

```text
app/                   # the engine (the one installable Python package)
  main.py              # FastAPI entry point; mounts every router under /v1
  routers/             # /v1 routes, one module per collection
  models/              # SQLModel tables
  schemas/             # Pydantic response models, serializers, field descriptions
  services/scoring/    # 0-100 scores, weights from config/scoring.yaml
  data_root.py         # finds the TechAPI dataset (see below)
  categories.py        # the 16 dataset categories and their collection names
  validate.py          # schema/range/uniqueness checks on the dataset
  soc_names.py         # SoC name rules: placeholder names, one key per chip
  seed.py              # dataset -> SQL database
  dump.py              # API -> static JSON tree (./dump)
  static_api.py        # links, OpenAPI and search rows for the static dump
  fields_doc.py        # schemas -> docs/FIELDS.md
  coverage/            # upstream-vs-curated gap report
  ingest/              # collectors: draft new records, refresh benchmarks
  verify/              # trust tiers 0-3, verified promotion, backfill tools
config/scoring.yaml    # scoring weights and reference scales
integrity_check.py     # whole-dataset anomaly scan (the --strict gate), incl. duplicate chips
tests/                 # unit/, integration/, verify/
site/                  # Astro landing page, deployed to GitHub Pages
docs/                  # SPEC, FIELDS, DATA_PIPELINE, DEVELOPMENT
.github/workflows/     # CI; every workflow is listed below
Dockerfile, docker-compose.yml   # API + Postgres, dataset mounted (see Docker)
```

Routes under `/v1`: `health`, `version`, `brands`, `socs`, `smartphones`,
`tablets`, `watches`, `pdas`, `gpus`, `cpus`, `laptops`, `monitors`,
`software`, `websites`, `device-catalog`, `sockets`, `chipsets`, `standards`.
Dataset folders are singular
(`cpu/`), routes are plural (`/v1/cpus`); `app/categories.py` holds the mapping.

### How the engine finds the dataset

This repo holds no data. Every entry
point asks `app/data_root.py`, which returns the first of: the
`TECHAPI_DATA_DIR` environment variable; `../data` (this repo checked out as
TechAPI's `TechEngine` submodule); `../TechAPI/data` (the two repos cloned side
by side). CI checks TechAPI out into `./TechAPI`, which is git-ignored, and
sets `TECHAPI_DATA_DIR` to its `data/` folder.

Workflows:

```text
test.yml             # lint + type-check + tests
validate-data.yml    # read-only data validation (workflow_call or manual)
deploy-pages.yml     # on push to main: build site/ + static dump -> Pages
coverage-report.yml  # manual: gap report to the job summary + artifact
ingest.yml           # workflow_call: draft new SKUs -> collect.patch
refresh.yml          # workflow_call: re-scrape benchmarks -> collect.patch
verify-promote.yml   # workflow_call: Tier 1-3 checks + verified promotion patch
final-check.yml      # label-triggered checks + one TechEngineBot comment
```

### How the two repos connect

Both repos live in the **GetTechAPI** org. TechAPI pins this repo as its
`TechEngine` git **submodule** (a clickable `@ <sha>` pin); this repo does not
pin TechAPI back, so there is no submodule loop. Nothing syncs them
automatically: the pin moves only when a TechAPI commit moves it.

No workflow here runs on a schedule or uses a personal access token (ADR-017),
and no workflow opens or approves a PR. TechEngineBot opens PRs by hand from a
maintainer's machine, with its gh login kept apart from the maintainer's own;
the maintainer's account still commits, pushes and merges. The one comment any
workflow posts is TechEngineBot's final check, and only when a maintainer adds
the `final-check` label to a PR (`final-check.yml`).
Collection runs only when a maintainer dispatches TechAPI's `collect.yml`, which
calls `ingest.yml`, `refresh.yml` or `verify-promote.yml` with a read-only
token. Each run commits locally, gates the result with `app.validate` and
`integrity_check.py --strict`, and uploads the commit as `collect.patch`. A
maintainer then runs TechAPI's `.github/scripts/open-collect-pr.sh` by hand:
their account pushes the run's `collect/*` branch and TechEngineBot opens the
PR. No workflow pushes or opens a PR. The
engine that runs is the TechEngine commit TechAPI pins as its submodule.
Crawlers identify themselves with a `TechEngine-*` User-Agent.

### Dataset rules the validator enforces

A device record (smartphone, tablet, watch, PDA, laptop, monitor) needs only
its identity and a source: `slug`, `name`, `brand`, `source_urls`, `verified`.
Specs are optional: seed records may omit `release_date`, `ram_gb`, `os`,
`battery_mah`, `weight_g` (and a monitor's `size_inch`, `resolution`) or use
`null` when no source value is known, and API detail responses and static dumps
preserve unknown values as `null`. A record without a `release_date` lives in
an `unknown` folder in place of the year (`smartphone/<brand>/unknown/<slug>.json`).

Chips follow the same rule. A CPU, GPU or SoC needs `slug`, `name`,
`manufacturer` and `source_urls`. Every other spec (`release_date`; a CPU's
`segment`, `architecture`, `cores`, `threads`; a GPU's `architecture`, memory,
clocks, `tdp_w`, `pcie_version`; a SoC's `process_nm`, `gpu_name`) may be
`null`. A chip without a `release_date` lives in an `unknown` folder in place
of the year: `soc/<manufacturer>/unknown/<slug>.json`,
`cpu/<manufacturer>/unknown/<segment folder>/<slug>.json` and
`gpu/<manufacturer>/unknown/<segment folder>/<slug>.json`. A CPU without a
`segment` lives at `cpu/<manufacturer>/<year>/unknown/<slug>.json`.

A chip's `release_date` is always a full `YYYY-MM-DD`. When the source states
only the month or the year, the missing parts are stored as `01` and the
optional `release_date_precision` (`day`, `month` or `year`; absent or `null`
means `day`) says so: `month` needs a date ending in `-01`, `year` one ending
in `-01-01`. The field is served on CPU, GPU and SoC detail responses.

A CPU's optional `socket_slug` links it to a socket record: when set it must be
the slug of an existing socket, while the free-text `socket` stays as the source
wrote it. It is served on CPU detail responses, and `/v1/cpus?socket_slug=am5`
lists the CPUs for one socket.

A CPU's or GPU's `tdp_w` may be fractional (4.5, 0.65). A laptop's `ram_gb`
may be as well, down to 0.0001 (old portables: 0.000256 = 256 KB), as may a
tablet's, watch's or PDA's; a laptop's `weight_g` may reach 10000.

Sockets and chipsets have no year folder: `socket/<slug>.json` (flat, because a
socket's `manufacturer` may be `null`) and `chipset/<manufacturer>/<slug>.json`.
Their `release_date` may be `YYYY`, `YYYY-MM` or `YYYY-MM-DD` and is served as
written. A chipset lists the sockets it supports by slug in `sockets`. Both
collections are empty until the dataset has a `socket/` or `chipset/` folder.

Standards (motherboard and PSU form factors, DDR speed grades, 80 Plus levels,
M.2 keys, PCIe generations) live at `standard/<kind>/<slug>.json`, where the
folder is the record's `kind` (snake_case) and the slug is unique across kinds.
Every record has `slug`, `name`, `kind`, `verified` and `source_urls`; the
values that only one kind has go in `specs` (or next to `name`) and are served
as one `specs` object, with `null` for a value no source states.
`/v1/standards` takes `?kind=` and `?sort=name|kind`. The collection is empty
while the dataset has no `standard/` folder.

A CPU's or GPU's `msrp_usd` may be as low as 1: embedded parts launched well
under $20.

### Docker

The image holds the engine only and expects the dataset at `/data`
(`TECHAPI_DATA_DIR`). `docker-compose.yml` starts Postgres and the API, and
mounts `../TechAPI/data` read-only at that path, so clone the two repos side by
side:

```text
<parent>/TechEngine   # this repo; run `docker compose up --build` here
<parent>/TechAPI      # the dataset
```

The API seeds the database from the mount before it serves, which takes a
while on the full dataset. The image has no git, so record timestamps are the
seed time. No workflow builds or uses these files.

### Roadmap

- [x] Split out from TechAPI; sibling-checkout data pipeline
- [x] **Coverage gap detector** - diff curated dataset vs upstream catalogs
  and list missing SKUs in an on-demand report (`coverage-report.yml`)
  ([#1](https://github.com/GetTechAPI/TechEngine/issues/1))
- [x] **Ingestion crawler** - scrape canonical sources and draft new SKUs for
  a TechAPI PR ([#2](https://github.com/GetTechAPI/TechEngine/issues/2));
  manual dispatch since ADR-017 (`ingest.yml`)
- [x] **Refresh pipeline** - live benchmark enrichment -> full-dataset
  integrity gate -> TechAPI PR; manual dispatch since ADR-017 (`refresh.yml`)
- [x] **Static API** - links that open on Pages, bulk, search and recent files
  ([#164](https://github.com/GetTechAPI/TechEngine/pull/164))
- [ ] More sources (Intel ARK, AMD product pages, TechPowerUp DB)

# Data Pipeline: Static Dump, Automation, And Collection

This document explains how TechAPI moves from a database to a **static JSON
dataset**, how that dataset is **refreshed automatically**, how data is
**collected** from open sources, and the **public-vs-private** options for the
data itself. It complements SPEC Section 4.2 (data flow), Section 9 (collection), Section 16
(CI/CD), and ADR-003/005.

## 1. Why Static?

Device specs change on a **release cadence**, not in real time; a weekly (or
daily) refresh is plenty. That makes a pre-generated static dataset ideal:

- **Cheap & reliable**: served as plain files from a CDN / GitHub Pages / raw
  URLs; no always-on server or database to operate or pay for.
- **Versioned**: every refresh is a Git commit, so the history *is* a free
  time-series of spec changes ("git scraping").
- **Fast**: edge-cached files, no cold starts.

### How Others Do It

- **Git scraping** (Simon Willison): a scheduled GitHub Actions job fetches
  data, pretty-prints it, and commits it back when it changes; no server
  needed. See [simonwillison.net](https://simonwillison.net/2020/Oct/9/git-scraping/).

TechAPI already anticipated this: SPEC Section 4.2 (DB -> static dump), Section 5.2
(`api-data` repo), Section 16.1 (`dump-data.yml`).

## 2. The Dump Generator (`app/dump.py`)

`python -m app.dump` seeds a database, then **replays the real API
endpoints through an in-process client** and writes each response to disk. The
static files therefore carry the live API's data (no serialization drift). The
only difference is the links: every `url` in a response becomes the address of
the static file, `<base>/v1/<collection>/<slug>/index.json`, so it opens as
written. `<base>` is the public address of the site:

```bash
python -m app.dump --output dump \
  --base-url https://gettechapi.github.io/TechAPI \
  --data-version data-2026.12.11
```

`--base-url` and `--data-version` default to `$TECHAPI_BASE_URL` and
`$TECHAPI_DATA_VERSION`. Without a base the links are root-relative
(`/v1/.../index.json`); without a version the manifest's `data_version` is `null`.

Output layout (under `dump/`):

```text
dump/openapi.json                               # describes the static site (servers = base)
dump/v1/index.json                              # manifest
dump/v1/recent.json                             # 100 most recently changed records
dump/v1/smartphones/index.json                  # { count, next, previous, results: [all refs] }
dump/v1/smartphones/all.json                    # { count, results: [every full record] }
dump/v1/smartphones/search.json                 # { count, fields, rows }: one row per record
dump/v1/smartphones/galaxy-s25/index.json       # full detail (GET /v1/smartphones/galaxy-s25)
dump/v1/smartphones/galaxy-s25/score/index.json # score sidecar
dump/v1/socs/... /v1/gpus/... /v1/cpus/... /v1/brands/...
```

- **Manifest** (`v1/index.json`): `version` (`v1`), `data_version` (the data
  release), `generated_at` (UTC), `recent_url`, and per collection `count`,
  `url` (list file), `bulk_url`, `search_url` and, for scored collections,
  `scored`.
- **Bulk** (`all.json`): every full record, compact JSON. When it would be over
  90 MB (GitHub Pages refuses files over 100 MB) the collection gets
  `all/<brand>.json` instead, one per brand or manufacturer (records without one
  go by the first character of their slug), and `all/index.json` lists the parts
  with their counts, sizes and URLs. The manifest's `bulk_url` names whichever
  exists.
- **Search** (`search.json`): `fields` names the columns, `rows` holds one array
  per record in list order. Read a column by its name in `fields`, never by
  position: columns may be added in any minor release. Every collection has
  `slug`, `name`, `brand` (brand or manufacturer slug) and `year`. Smartphones,
  tablets, watches and laptops then add `base_model_slug`, the model a variant
  (memory, region…) belongs to and the record's own slug for a base model, so
  every row has a key to group results by; they end with `msrp_usd` (launch
  price, may be null). In between, smartphones and tablets add `soc`, `ram_gb`,
  `storage_options_gb`, `battery_mah`, `display.size_inch`, and laptops add
  `cpu_name`, `gpu_name`, `ram_gb`. CPUs add `cores`, `threads`, `socket_slug`;
  GPUs add `memory_gb`, `segment`. A linked record (`soc`) is given by its slug.
- **Recent** (`recent.json`): `slug`, `name`, `collection`, `url`, `updated_at`
  of the 100 most recently changed records, newest first. Brands and GPUs carry
  no `updated_at` and are not listed.
- **OpenAPI** (`openapi.json`): the live schema reduced to the list, detail and
  score files, every path ending in `/index.json`, no query parameters, plus
  the manifest, recent, bulk and search files; `servers` is the base. The live
  app's `/openapi.json` is unchanged.

A static consumer just fetches, e.g.
`https://<host>/v1/smartphones/galaxy-s25/index.json`.

## 3. Refresh (manual change generator)

Nothing refreshes on a schedule (ADR-017). A maintainer dispatches TechAPI's
`collect.yml`, which calls `refresh.yml` here (or `ingest.yml`,
`verify-promote.yml`) with a read-only token:

```text
live-scrape benchmark sources -> commit data/ on collect/refresh
  -> full-dataset gate (app.validate + integrity_check.py --strict)
  -> Tier 0 report for the changed records
  -> upload the commit as collect.patch (artifact collect-refresh)
  -> a maintainer runs TechAPI's .github/scripts/open-collect-pr.sh <run-id>
     by hand: their account pushes the collect/* branch and TechEngineBot
     opens the PR on develop
```

The integrity gate re-checks the **whole** dataset every run (not just new
rows), so a bad scrape cannot slip a contaminated value past it. No dump is
committed; TechAPI builds the static API at deploy time. No comments are
posted; the gate result and Tier 0 report live in the PR body. Every crawler
sends a `TechEngine-*` User-Agent; a host that refuses it is skipped, never
worked around. The hosting target depends on the public/private decision
(Section 5).

## 4. Where The Data Comes From

This repo serves **curated, validated** records, but collection now happens
**in-repo**: `app/ingest` drafts new SKUs from upstream catalogs and
`app/ingest/enrich` backfills benchmark columns from multiple sources
(variant-safe, fill-only-nulls, never overwrites). Ingest skips rather than
guesses: a candidate already curated in its category under any manufacturer
folder or name variant, one the source dates after the run, and one with an
uncertain value (an architecture taken from a market heading, hybrid core counts
that disagree, two rows of one name with different values) is listed in the
summary with its reason and never written; an existing file is never written
over. A field is filled only when its cell states one value: a range, an
estimate, a cell listing variants, or a year or half-year alone leaves it empty
(neither end of a range stands in), and a row that then misses a required
field is skipped. Laptop parts are their own records (`-mobile`), integrated
GPUs are out of scope, GPU names leave the brand to `manufacturer`, and a
record without a release date has no `<year>` folder, so it is not written
even as a draft. Both run on manual dispatch
and their output goes to TechAPI as a PR for human review before anything
lands (SPEC Section 9.3). The curated
dataset is a **subset, not exhaustive.**

**Dataset layout (this repo).** Curated data uses singular folder names and is
organised by brand: `data/brand/<country>/<slug>.json`,
`data/soc/<manufacturer>/<year>/<slug>.json`,
`data/smartphone/<brand>/<year>/<slug>.json`,
`data/gpu/<manufacturer>/<year>/<segment>/<slug>.json`, and
`data/cpu/<manufacturer>/<year>/<segment>/<slug>.json`. API routes stay plural,
e.g. `/v1/socs`.

## 5. Public Vs Private Data

The current SPEC positions data as **open** (CC-BY-SA 4.0, ADR-005); that is
core to the "open data platform" identity (Section 1.6). Keeping data private is a
real option but is a **strategy change**, so here are the paths:

| Option | What it means | Trade-offs |
|---|---|---|
| **A. Public (current SPEC)** | `data/` + static dump public, CC-BY-SA | Simplest; matches open-data mission; community can contribute and self-host. Anyone can copy the data. |
| **B. Private factory -> public product** | Scrapers + raw/messy data in a **private** repo; only a curated, licensed **public dump** is published | Best of both: keep collection methods/raw data private, still ship an open API. Two repos to run. |
| **C. Fully private** | Data + dump + API all private (private repo, auth-gated API) | Maximum control / proprietary value, but abandons the open-data positioning, CC-BY-SA, and community contributions. The API stays code-MIT but data is closed. |

**Recommendation:** **B** if the concern is protecting *collection effort /
raw scrape data* while still offering a public API; **C** only if the dataset
itself is meant to be a proprietary asset (then revisit ADR-005, Section 1.6, Section 10 and
the token model in Section 7.6). Either way the **code stays MIT**; what changes is
where `data/` lives and whether the dump is published publicly.

Mechanically, private collection is easy: put `data/` and the collector in a
**private** GitHub repo and run the same Actions there. For option B, that
private repo publishes the curated dump to a separate public repo or Pages on
each refresh.

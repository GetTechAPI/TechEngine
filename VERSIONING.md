# Versioning and stability

TechEngine is the code that validates the TechAPI dataset, serves it and builds
the static API. This page says what a release promises. The data has its own
policy: [TechAPI's VERSIONING.md](https://github.com/GetTechAPI/TechAPI/blob/main/VERSIONING.md).

## Releases

- Releases are tagged `vX.Y.Z` on a commit of `main` and have notes under
  [Releases](https://github.com/GetTechAPI/TechEngine/releases). The maintainer
  makes the tag and the release by hand.
- The notes have these sections, leaving out empty ones: `### Additions`,
  `### Removals`, `### Corrections`, `### Statistics`. One line per change with
  its pull request number.
- TechAPI pins the engine as its `TechEngine` submodule. The public API is
  always built with the pinned commit, which may be newer than the latest tag.

## Semantic versioning

Given `vX.Y.Z`:

- **X (major)**: a change that breaks the public surface below.
- **Y (minor)**: something new that does not break it: a collection, a field, an
  endpoint, a file in the dump, a command-line option, a validator rule that the
  current dataset already passes.
- **Z (patch)**: fixes that keep the public surface: a corrected value
  computation, a bug in a filter, documentation.

## The public surface

1. **Response JSON** of the API and the static dump, as listed in
   [docs/FIELDS.md](docs/FIELDS.md): field names, types, units and meaning.
   Fields can be added in any minor release. Removing or renaming a field, or
   changing its type, unit or meaning, needs a new API version (`/v2`, next to
   `/v1`) and a new major release. This follows TechAPI's rule that a field
   keeps its name, type and unit within `v1`.
2. **URL shapes**: `/v1/<collection>`, `/v1/<collection>/<slug>`, `/score`, and
   in the dump `v1/index.json`, `v1/<collection>/index.json`,
   `v1/<collection>/<slug>/index.json`, `all.json` (or `all/index.json`),
   `search.json`, `v1/recent.json` and `openapi.json`.
3. **Command-line options** of `python -m app.validate`, `python -m app.seed`,
   `python -m app.dump` and `integrity_check.py`, and the environment
   variables they read (`TECHAPI_DATA_DIR`, `TECHAPI_BASE_URL`,
   `TECHAPI_DATA_VERSION`).
4. **The dataset layout the validator accepts**: folder paths, required fields
   and value ranges. Making a rule stricter in a way the current TechAPI data
   would fail is a major change. Loosening a rule (as when `msrp_usd` started
   to accept values from 1) is a minor one.

## What is not covered

- **Scores.** The numbers change whenever the formula or its scales change.
  `algorithm_version` in every score says which formula produced it; compare
  scores only within one version. A new `algorithm_version` is a minor release
  as long as the score fields keep their names and their 0–100 range.
- Python modules and functions inside `app/` (they are not a library API), the
  SQL schema, the collectors and verification tools, the CI workflows and the
  landing site.
- The order of records in a list when no `sort` is given, and the order of keys
  inside free-form objects such as `variant`, `features` or `specs`.

# TechAPI Project Specification

> **Open data platform for consumer electronics specs**

| Item | Value |
|---|---|
| **Document version** | v1.0 (ready to start Phase 0) |
| **Last updated** | 2026-05-26 |
| **Status** | ✅ **Ready for implementation handoff** — all core decisions made |
| **Purpose** | Handoff specification for an autonomous implementer (person or tool) (see §0.5) |
| **Document license** | CC-BY 4.0 |

---

## Table of Contents

0. Meta information & how to use this document
0.5. **For the Implementer** ⭐
1. Overview and vision
2. Goals / non-goals
3. Scope
4. Technical architecture
5. Repository structure (current + target)
6. Data model
7. API design
8. Scoring system
9. Data collection strategy
10. License policy
11. Roadmap (Phase 0 ~ Beyond)
12. Running GitHub Projects
13. Migration plan (personal → organization)
14. Conventions (code, naming, Git)
15. Testing strategy
16. CI/CD
17. Operations and observability
18. Security
19. Performance targets
20. Operational risk matrix
21. Community and contributions
22. Future strategy
23. Decision log (ADR)
24. Glossary
25. References

Appendix A: Day 1 To-Do  
Appendix B: Environment variable catalog  
Appendix C: Full API response examples  
Appendix D: Organization migration checklist

---

## 0. Meta information & how to use this document

### 0.1 Purpose of this document

This specification is the **North Star** of the TechAPI project:

- The place to come back to when in doubt
- A record of why decisions were made
- Onboarding material for outside contributors
- Notes for your future self

### 0.2 Living Document principles

- This document is **an evolving specification, not a fixed blueprint**
- Every major change is recorded in `§23 Decision log`
- A full review once per quarter is recommended
- Where the document and the implementation disagree, fix it with a PR

### 0.3 Notation conventions

- `code`: file names, commands, identifiers
- **Bold**: decisions and emphasis
- `[ ]` / `[x]`: not done / done
- §N.M: reference to another section
- 🎯 future goal / ✅ agreed decision / ❌ will not do / 🚧 in progress

---

## 0.5 For the Implementer

This specification is designed **so that an autonomous implementer (person or tool) can build TechAPI**. Read and implement in the order below.

### 0.5.1 Reading order

| Step | Section | Purpose |
|---|---|---|
| 1 | §0.5 (this section) | Implementation guide (you are reading it now) |
| 2 | §1~3 | Context (skim) |
| 3 | §4 | Final tech stack (use the exact versions) |
| 4 | §6 | Data model (source of truth) |
| 5 | §7 | API design (implement the exact endpoints) |
| 6 | §11 Phase 0 | Current implementation scope |
| 7 | §14 | Conventions (follow all of them) |
| 8 | §23 | Decision rationale (only when stuck) |
| 9 | Appendix A, C | Day 1 To-Do, response examples |

### 0.5.2 Implementation priority (Phase 0)

**Always in this order:**

1. Project scaffolding (§5.3 directory structure)
2. PostgreSQL migrations (based on the §6 model)
3. Write SQLModel models (§6 data model)
4. FastAPI routers — `brands`, `smartphones`, `socs` (§7.2)
5. Enter seed data (`data/` folder, 20 JSON records)
6. `scripts/seed.py` — JSON → DB
7. Auto-generated OpenAPI (Scalar UI)
8. Write tests (§15)
9. Docker + Railway deployment (§16)
10. Verify the Phase 0 Acceptance Criteria (§11)

### 0.5.3 Never do this (Don'ts)

- ❌ **Do not add fields that are not in §6** — if you need a new field, update the SPEC first (PR)
- ❌ **Do not create endpoints that are not in §7.2** — same rule
- ❌ **Do not commit secrets or API keys** — `.env.example` is OK, `.env` is not
- ❌ **Do not add TechPicks-specific logic** — the API is equal for all users (§ADR-008)
- ❌ **Do not break the §14 conventions** — slugs in kebab-case, fields in snake_case
- ❌ **Do not add libraries on your own** — the §4.1 stack comes first; adding one needs a new ADR

### 0.5.4 Always do this (Do's)

- ✅ **100% type hints** — every function in Python code has explicit types
- ✅ **Pydantic input validation** — every API input is validated automatically
- ✅ **Write tests alongside code** — one router, one test
- ✅ **Errors use the §7.5 format** — `{"error": {"code", "message", "request_id"}}`
- ✅ **Collection responses use the §7.4 format** — `{count, next, previous, results}`
- ✅ **Migrations use Alembic** — DB changes always go through a migration file
- ✅ **When stuck, open a GitHub Issue** — ask clearly in an issue when a decision is needed
- ✅ **Update the SPEC with changes** — when you add or change a feature, PR this document too

### 0.5.5 Phase 0 completion criteria (Acceptance Criteria)

Phase 0 is done only when **all** of these pass:

- [ ] `GET /v1/health` → `200 {"status": "ok", "version": "0.1.0"}`
- [ ] `GET /v1/smartphones` → paginated response (§7.4 format)
- [ ] `GET /v1/smartphones/{slug}` → detail response (Appendix C format)
- [ ] `GET /v1/socs`, `/v1/socs/{slug}` same
- [ ] `GET /v1/brands`, `/v1/brands/{slug}` same
- [ ] At least 20 records in the DB (smartphones 10+, socs 5+, brands 5+)
- [ ] OpenAPI docs reachable at `/docs` or `/scalar`
- [ ] Test coverage > 60% (`pytest --cov`)
- [ ] CI green (on push to main)
- [ ] Deployed to Railway or Fly.io + HTTPS
- [ ] A working "Try it" example in the README (one curl line)
- [ ] Local run with a single `docker-compose up`
- [ ] Complete `.env.example` (see Appendix B)

### 0.5.6 Decision tree when stuck

```
Question: "How should I implement this?"
├── Is it specified in §6 or §7? → implement it as written
├── Does a §23 ADR give the rationale? → follow it
├── Do the conventions (§14) answer it? → follow them
└── All of the above NO →
    ├── What does FastAPI officially recommend? → follow it
    └── Still unsure → request a SPEC PR via a GitHub Issue
```

### 0.5.7 Output format

- **PR title**: Conventional Commits (§14.5) — `feat(api): add /smartphones endpoint`
- **PR body**: what, why, how + screenshot of test results
- **Commits**: small units, meaningful messages
- **Documentation updates**: keep SPEC and README in sync when code changes

### 0.5.8 Recommended scope for the first PR

Do not make it too big. Recommended first PR:

```
feat: project scaffolding + health endpoint

- Initial FastAPI setup
- /v1/health endpoint
- Docker compose local environment
- One basic test
- README draft
```

After this is merged → models → routers → data seed → deployment, in that order.

---

## 1. Overview and vision

### 1.1 One-line definition

> TechAPI is a free, public RESTful API that lets many apps, web platforms and AI agents share consumer electronics specs. The TechPicks app is its first user (reference consumer).

### 1.2 Vision

> A world where a developer can finish a task like "get the chip info for the iPhone 17 Pro" in one line.
>
> A world where spec comparison apps, review sites, price trackers, AI agents and academic researchers all use the same data source.

### 1.3 Mission

- **Standardize**: put scattered electronics specs into one consistent structure
- **Open**: free, start without an API key, open source algorithms
- **Trust**: cited sources, verifiable, versioned data
- **Extensible**: categories, languages and contributors can all grow

### 1.4 Core patterns

1. **Open source identity** — code, data, docs and infrastructure are all public. Anyone can self-host
2. **Simple RESTful structure** — slug-based URLs
3. **Rich relationship modeling** — explicit brand↔SoC↔smartphone↔GPU relationships
4. **Multi-repo split** — data (TechAPI) / engine and tools (TechEngine)
5. **Static JSON dumps** — usable without depending on a server
6. **Official multi-language SDKs** — JS/Python/Go and others in the future

**Access model**: adopt TMDB-style **free registration + token issuance** (see §7.6). The reasons are usage tracking, abuse prevention and gradual tiering.

### 1.5 Operator

| Item | Current | Target |
|---|---|---|
| **GitHub repo** | `[maintainer]/TechAPI` (personal account) | `GetTechAPI/techapi` |
| **GitHub organization** | `GetTechAPI` reserved only (empty) | 5+ repos |
| **Official domain** | (none) | `techapi.dev` |
| **First user (Reference Consumer)** | TechPicks app (separate project) | Many users: TechPicks + price comparison sites + AI agents + researchers |
| **Contact** | GitHub Issues | `team@techapi.dev` |

### 1.6 Core values

- **Open source first** — code (MIT), data (CC-BY-SA), docs and infrastructure code are all public. Self-hostable.
- **Platform thinking** — TechAPI is not the backend of one app but shared public infrastructure for many users. TechPicks is only the first user, not the last.
- **Developer first** — consumer UI is the job of separate projects like TechPicks. TechAPI focuses on API stability and documentation quality.
- **Data accuracy** — no data comes in without a cited source
- **Long-term maintenance** — sustainable operation over a fast launch
- **Transparency** — algorithms, data sources and decision rationale are all public. Token system usage statistics are public too

---

## 2. Goals / non-goals

### 2.1 v1 Goals (reached by Phase 0~3)

- ✅ A public REST API that anyone can use for free
- ✅ **Multi-user platform** — besides TechPicks, other apps, websites and AI agents use it the same way
- ✅ Accurate, structured specs for smartphones, SoCs and GPUs
- ✅ An in-house scoring system (open source algorithm)
- ✅ Relationships between categories (smartphone ↔ SoC, SoC ↔ GPU)
- ✅ Both a live API and static JSON dumps
- ✅ English first, with additional Korean fields
- ✅ Auto-generated OpenAPI docs
- ✅ Stable versioning (protects outside users' dependencies)

### 2.2 Long-term Goals (Phase 4+)

- 🎯 GraphQL support
- 🎯 Multilingual fields (en, ko, ja, zh)
- 🎯 Time series data (track price changes and firmware updates)
- 🎯 In-house benchmarks (only for categories where possible)
- 🎯 A community of 100+ outside contributors
- 🎯 Official SDKs in several languages (JS/TS, Python, Swift, Kotlin)
- 🎯 5+ outside use cases besides TechPicks

### 2.3 Non-goals (explicitly out)

- ❌ **TechPicks-only features** → the API is equal for all users. TechPicks-specific logic lives inside TechPicks
- ❌ Price comparison and e-commerce → the app's job
- ❌ User reviews and ratings → TechAPI holds objective data only
- ❌ Personalization and recommendations → the app's job
- ❌ **Redistributing** closed benchmark scores → Geekbench, AnTuTu and similar are used only as algorithm inputs
- ❌ Self-hosted images → no rehosting of manufacturer assets without permission
- ❌ Real-time price API → an area that needs a separate e-commerce API
- ❌ User authentication (other than Phase 4 API keys)

---

## 3. Scope

### 3.1 Actual categories and size (as of 2026-09-24, ADR-014)

> The table below was the "target" in the original 2026-05 plan. In practice the dataset grew far beyond the plan (a past peak of 1.11 million records, about 191,000 after games were split out into `game-catalog` on 2026-09-17), and it covers every era from 1989 to 2026 rather than "only major models after 2020". The latest numbers live in `site/public/v1/index.json`, which is canonical; the table below is a snapshot.

| Category | Actual record count | Notes |
|---|---:|---|
| **Smartphones** | 93,396 | The majority of the total |
| **Websites** | 40,084 | |
| **Software** | 42,493 | |
| **Tablets** | 3,455 | |
| **CPUs** | 3,993 | |
| **SoCs** | 2,104 | |
| **GPUs** | 2,030 | |
| **Laptops** | 1,951 | |
| **Monitors** | 882 | |
| **Watches** | 433 | |
| **PDAs** | 140 | |
| **Brands** | 207 | |

Games (962,384 records) were split out with history preserved into `GetTechAPI/game-catalog` on 2026-09-17 (a separate repo, not scored or verified; the split criterion is that it has a separate identity, see §3.3). Splitting software/websites was considered once, but they share the "tech data" identity, so they stay in TechAPI (decided 2026-09-18).

### 3.2 Expansion history (chronological, completed)

Most items originally deferred to "v2+" are already implemented: tablets, watches and PDAs (mobile device family), laptops (including CPUs), desktop CPUs, discrete GPUs, software and websites. Not yet present: standalone display module entities, camera sensors, wireless earbuds/headphones, gaming consoles, SBCs. When demand is confirmed they are added with the same procedure as §22 (merge the engine first → bump the submodule → data PR).

### 3.3 Areas we will never cover

- Cars (the domain is too different)
- Home appliances (refrigerators, washing machines)
- Industrial equipment
- Medical devices

---

## 4. Technical architecture

### 4.1 Stack decisions

| Area | Choice | Alternatives | Reason |
|---|---|---|---|
| Backend | **FastAPI** (Python 3.12) | NestJS, Spring Boot | Fast development, automatic OpenAPI, async, gentle learning curve |
| DB | **PostgreSQL 16** (Supabase) | MySQL, MongoDB | Relational + JSONB, low operational burden |
| ORM | **SQLModel** | SQLAlchemy raw, Prisma | FastAPI-friendly, Pydantic integration |
| Cache | Redis (Phase 2+) | Memcached, in-memory | Standard, versatile |
| Deployment | **Railway** or Fly.io | AWS ECS, Render | Solo-friendly, free tier |
| Docs | **Scalar** | Swagger UI, Redoc | Modern UI, OpenAPI compatible |
| Static data | GitHub raw URLs | S3, R2 | Free, versioned, CDN |
| Images | GitHub + jsDelivr | S3, R2, Cloudinary | Free, automatic CDN |

### 4.2 Data flow

```
┌─────────────────────────┐
│   Data input            │
│   (manual/scraping/PR)  │
└──────────┬──────────────┘
           ▼
    ┌──────────────┐
    │ PostgreSQL   │ (hosted on Supabase)
    │ + JSONB      │
    └──────┬───────┘
           │
   ┌───────┴────────┐
   ▼                ▼
┌────────┐    ┌──────────────┐
│  API   │    │ Static JSON  │
│ server │    │ dump         │
│(FastAPI)│   │(api-data repo)│
└───┬────┘    └──────┬───────┘
    │                │
    └────────┬───────┘
             ▼
    ┌────────────────────┐
    │ Users              │
    │ - TechPicks app    │
    │ - Outside devs     │
    │ - Static sites     │
    └────────────────────┘
```

### 4.3 System components

| Component | Responsibility |
|---|---|
| **FastAPI server** | Handles HTTP requests, routing, serialization |
| **SQLModel layer** | DB access, transactions |
| **Scoring Service** | Score calculation (§8) |
| **Search Service** | Unified search (Postgres FTS or Meilisearch) |
| **Validation Service** | Schema validation of input data |
| **Static Dump Generator** | DB → JSON dump (GitHub Actions) |

### 4.4 Infrastructure dependencies

| Service | Purpose | Cost |
|---|---|---|
| Supabase | PostgreSQL hosting | Free → Pro $25/month |
| Railway/Fly.io | API server | Free → ~$5/month |
| GitHub | Code, data, images | Free (public repos) |
| jsDelivr | Image CDN | Free (automatic for public repos) |
| Cloudflare | Domain · DNS (optional) | Free (DNS) + domain $12/year |

**Phase 0 total cost**: $0/month (only the domain, $12/year)  
**Phase 3 estimated cost**: $30~50/month

---

## 5. Repository structure

### 5.1 Current state (Phase 0~1)

```
github.com/[maintainer]/TechAPI    ← personal account, single repo
└── (all code, data and docs live here)
```

**Reason**: the Codespaces setup and local development environment are already built in the personal repo, so this avoids migration cost.

### 5.2 Target state (Phase 2+)

```
github.com/GetTechAPI/
├── .github          # organization profile README, shared workflows
├── techapi          # main API server (Phase 0~1 migration)
├── api-data         # static JSON dumps (split in Phase 1~2)
├── images           # product images (split in Phase 2)
├── techapi.dev      # documentation site (Phase 3)
├── techapi-js       # JS/TS SDK (Phase 4)
└── techapi-py       # Python SDK (Phase 4)
```

See §13 for migration triggers and procedure.

### 5.3 Main repo internal structure

```
techapi/
├── README.md
├── LICENSE                    # MIT
├── pyproject.toml
├── .env.example
├── .gitignore
├── .devcontainer/             # Codespaces settings
│   └── devcontainer.json
├── .github/
│   ├── workflows/             # GitHub Actions
│   ├── ISSUE_TEMPLATE/        # issue templates (§12.6)
│   ├── pull_request_template.md
│   └── CODEOWNERS
├── app/
│   ├── main.py                # FastAPI entry point
│   ├── config.py              # settings (loads env)
│   ├── database.py            # DB connection
│   ├── dependencies.py        # FastAPI dependencies
│   ├── models/                # SQLModel
│   │   ├── brand.py
│   │   ├── smartphone.py
│   │   ├── soc.py
│   │   └── gpu.py
│   ├── routers/               # API routes
│   │   ├── smartphones.py
│   │   ├── socs.py
│   │   ├── gpus.py
│   │   ├── brands.py
│   │   ├── compare.py
│   │   └── search.py
│   ├── services/              # business logic
│   │   ├── scoring.py
│   │   ├── search.py
│   │   └── validator.py
│   └── schemas/               # Pydantic response schemas
├── data/                      # curated seed JSON (singular folder names + brand subfolders)
│   ├── brand/                 # brand/<slug>.json (brands at the top level, no subfolders)
│   ├── smartphone/<brand>/    # smartphone/samsung/galaxy-s25.json
│   ├── soc/<manufacturer>/    # soc/qualcomm/snapdragon-8-elite.json
│   ├── gpu/<manufacturer>/    # gpu/nvidia/geforce-rtx-5090.json
│   └── cpu/<manufacturer>/<year>/  # cpu/intel/2023/core-i9-14900k.json (CPUs are also split by year)
│   # data/ is the curated (verified) subset. Automatic collection runs in an internal pipeline outside this repo
├── scripts/
│   ├── seed.py                # inject DB seed (loads data/ recursively)
│   ├── validate.py            # schema validation
│   └── dump.py                # DB → static JSON dump
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── docs/
│   ├── SPEC.md                # this specification
│   ├── API.md
│   ├── SCHEMA.md
│   ├── CONTRIBUTING.md
│   ├── CODE_OF_CONDUCT.md
│   └── decisions/             # ADR files (§23)
├── docker-compose.yml
└── Dockerfile
```

---

## 6. Data model

### 6.1 Entity relationship diagram (ERD)

```
┌──────────┐    ┌──────────┐
│  Brand   │◄───┤   SoC    │
└─────┬────┘    └─────┬────┘
      │ 1:N           │ 1:N
      │               │
      ▼               ▼
┌────────────────────────┐
│      Smartphone        │
└────────────────────────┘

┌──────────┐    ┌──────────────┐
│  Brand   │◄───┤ DiscreteGPU  │
└──────────┘    └──────────────┘
```

### 6.2 Brand
```python
class Brand:
    id: int
    slug: str                   # "samsung"
    name: str                   # "Samsung"
    country: str                # ISO 3166: "KR"
    founded_year: int | None
    logo_url: str | None       # Wikimedia Commons file only, else null (ADR-018)
    website: str | None
    source_urls: list[str]
    description_en: str | None
    description_ko: str | None
```

### 6.3 SoC
```python
class SoC:
    id: int
    slug: str                   # "snapdragon-8-elite"
    name: str                   # "Snapdragon 8 Elite"
    manufacturer_id: int        # FK → Brand
    release_date: date | None   # None = release date unknown (year folder is `unknown`)
    release_date_precision: str | None  # "day" | "month" | "year" (None = day)
    process_nm: float | None    # 3.0 (None = unknown)
    transistors_billion: float | None

    # CPU
    cpu_config: dict            # JSONB: {"performance": 2, "efficiency": 6, "clocks": [...]}

    # GPU (integrated)
    gpu_name: str | None        # "Adreno 830" (None = unknown)
    gpu_cores: int | None
    gpu_clock_mhz: int | None

    # AI
    npu_tops: float | None

    # Modem
    modem: str | None

    # Benchmarks (raw, alg input only)
    geekbench_single: int | None
    geekbench_multi: int | None
    antutu_score: int | None

    # Meta
    verified: bool = False
    source_urls: list[str]
    created_at: datetime
    updated_at: datetime
```

> For the three chip types (soc, gpu, cpu), the required fields are also only identity and source information: `slug`, `name`, `manufacturer`, `source_urls`. Specs that the source does not give stay null: `release_date` for all three, `process_nm` and `gpu_name` for SoCs, `architecture`, `memory_gb`, `memory_type`, `memory_bus_bit`, `base_clock_mhz`, `boost_clock_mhz`, `tdp_w`, `pcie_version` for GPUs, and `segment`, `architecture`, `cores`, `threads` for CPUs. When a value is present it is validated by the existing rules. A chip whose `release_date` is null uses `unknown` in place of the year folder: `soc/<manufacturer>/unknown/<slug>.json`, `cpu/<manufacturer>/unknown/<segment folder>/<slug>.json`, `gpu/<manufacturer>/unknown/<segment folder>/<slug>.json`. For CPUs and GPUs the year folder must match the year of `release_date`. A CPU whose `segment` is null goes in `cpu/<manufacturer>/<year>/unknown/<slug>.json`. CPU and GPU `tdp_w` accepts fractional watts (4.5, 0.65). A chip without a value is scored without that input (no release date means no generation band and no percentile). A chip's `release_date` is always `YYYY-MM-DD`. When the source gives only the year and month or only the year, fill the unknown part with `01` and mark it with the optional field `release_date_precision` (`day` | `month` | `year`; missing or null means `day`): `month` must end in `-01`, `year` must end in `-01-01`, and the field cannot be used when `release_date` is null. It is exported as is in the detail response and has no effect on sorting, year folders or scores.

### 6.4 Smartphone
```python
class Smartphone:
    id: int
    slug: str                   # "galaxy-s25"
    name: str                   # "Galaxy S25"
    brand_id: int               # FK → Brand
    soc_id: int | None          # FK → SoC (None = chipset unknown)

    release_date: date | None   # None = release date unknown (year folder is `unknown`)
    msrp_usd: int | None

    # Memory
    ram_gb: float | None        # None = unknown
    storage_options_gb: list[int]

    # Display (JSONB)
    display: dict
    # {size_inch, resolution, refresh_hz, type, brightness_nits, ppi}

    # Cameras (JSONB array)
    cameras: list[dict]
    # [{type: "main"|"ultrawide"|"telephoto"|"selfie", mp, aperture, ois, sensor}]

    # Battery
    battery_mah: int
    charging_wired_w: int | None
    charging_wireless_w: int | None

    # Physical
    weight_g: float
    dimensions: dict            # {height_mm, width_mm, depth_mm}
    ip_rating: str | None       # "IP68"

    # Software
    os: str | None              # "Android" | "iOS" (None = unknown)
    os_version: str | None

    # Connectivity
    connectivity: dict          # {wifi, bluetooth, nfc, usb}

    # Assets
    image_url: str | None       # upload.wikimedia.org/wikipedia/commons file only, else null (ADR-018);
                                 # the record also stores image_license + image_attribution
    images: list[str] = []      # upload.wikimedia.org/wikipedia/commons files only (ADR-018)

    # 3D (optional, sparse — added 2026-09-24 for TechPicks' 3D viewer, ADR-015)
    model_3d: dict | None       # {url, version, bytes, sha256, license, attribution, parts[], colors[]}
    body: dict | None           # {corner_radius_mm, back_color_hex, camera_layout} — 2.5D fallback shape

    # Meta
    verified: bool = False
    source_urls: list[str]
    created_at: datetime
    updated_at: datetime
```

> For the six device types (smartphone, tablet, watch, pda, laptop, monitor), the required fields are only identity and source information (`slug`, `name`, `brand`, `source_urls`, `verified`). Specs that the source does not give are not invented; they stay null: `release_date`, `ram_gb`, `os`, and for monitors `size_inch` and `resolution`. When a value is present it is validated by the existing rules. The year folder must match the year of `release_date`, and must be `unknown` when `release_date` is null (`smartphone/<brand>/unknown/<slug>.json`). When a list is sorted by date, records without a value always come last. Laptop `ram_gb` accepts decimals in the range 0.0001~256 (256 KB in old portable computers = 0.000256), and `weight_g` has the range 300~10000. Tablet, watch and PDA `ram_gb` has the range 0.0001~64.

### 6.5 Discrete GPU
```python
class DiscreteGPU:
    id: int
    slug: str                   # "rtx-5090"
    name: str                   # "GeForce RTX 5090"
    manufacturer_id: int        # FK → Brand
    architecture: str | None    # "Blackwell" (None = unknown; same for the memory, clock and power fields below)
    release_date: date | None   # None = release date unknown (year folder is `unknown`)
    msrp_usd: int | None

    # Cores
    cuda_cores: int | None      # NVIDIA
    stream_processors: int | None  # AMD
    rt_cores: int | None
    tensor_cores: int | None

    # Memory
    memory_gb: float | None
    memory_type: str | None     # "GDDR7"
    memory_bus_bit: int | None
    memory_bandwidth_gbps: float | None

    # Clock
    base_clock_mhz: int | None
    boost_clock_mhz: int | None

    # Power
    tdp_w: float | None         # fractional watts allowed
    pcie_version: str | None

    # Benchmarks (open licenses only)
    blender_score: float | None
    timespy_score: int | None   # only when measured in-house

    # Meta
    verified: bool = False
    source_urls: list[str]
```

### 6.6 Auxiliary tables

| Table | Purpose |
|---|---|
| `categories` | Category metadata (smartphone, soc, gpu...) |
| `benchmarks` | Benchmark definitions (name, max_score, license, source) |
| `benchmark_results` | Benchmark results (entity_id, benchmark_id, score, source_url) |
| `score_versions` | Score algorithm version tracking |
| `audit_log` | Data change history |

### 6.7 CPU (desktop/laptop processors)

> Added by decision: see ADR-011. Not in the original v1 plan; added at the maintainer's request. A separate entity, distinct from mobile `SoC`. Intel Core, AMD Ryzen and so on.

```python
class CPU:
    id: int
    slug: str                   # "core-i9-14900k"
    name: str                   # "Core i9-14900K"
    manufacturer_id: int        # FK → Brand (intel, amd)
    release_date: date | None   # None = release date unknown (year folder is `unknown`)
    segment: str | None         # "desktop" | "laptop" | "hedt" | "server" (None = unknown, folder is `unknown`)
    architecture: str | None    # "Raptor Lake", "Zen 4"
    socket: str | None          # "LGA1700", "AM5"
    socket_slug: str | None     # socket slug (None = not linked); the `socket` string keeps the source's wording
    process_node: str | None    # "Intel 7", "TSMC N4" (CPU process names are hard to reduce to a single nm float)

    cores: int | None
    threads: int | None
    p_cores: int | None
    e_cores: int | None

    base_clock_ghz: float | None
    boost_clock_ghz: float | None
    l3_cache_mb: float | None
    tdp_w: float | None         # base power (PBP/TDP), fractional watts allowed (4.5, 0.65)
    max_tdp_w: int | None       # turbo power (MTP/PPT)

    integrated_graphics: str | None
    memory_support: str | None  # "DDR5-5600"

    # Benchmarks (raw, alg input only — ADR-006)
    cinebench_r23_single: int | None
    cinebench_r23_multi: int | None
    geekbench_single: int | None
    geekbench_multi: int | None

    msrp_usd: int | None
    verified: bool = False
    source_urls: list[str]
    created_at: datetime
    updated_at: datetime
```

### 6.8 Socket / Chipset

> CPU sockets and motherboard chipsets. No score. Paths are `socket/<slug>.json` (flat, no manufacturer folder) and `chipset/<manufacturer>/<slug>.json` (folder = `manufacturer`). The API is `/v1/sockets` and `/v1/chipsets` (list `?manufacturer=`, `?sort=name|release_date`, detail `/{slug}`).

```python
class Socket:
    id: int
    slug: str                   # "lga1700"
    name: str                   # "LGA 1700"
    manufacturer_id: int | None # FK → Brand (None = socket not owned by a specific manufacturer)
    aliases: list[str]          # ["Socket V"]
    release_date: str | None    # "YYYY" | "YYYY-MM" | "YYYY-MM-DD", as written
    package_type: str | None    # "LGA", "PGA"
    pin_count: int | None       # 1..10000

    verified: bool = False
    source_urls: list[str]
    created_at: datetime
    updated_at: datetime

class Chipset:
    id: int
    slug: str                   # "intel-z790"
    name: str                   # "Z790"
    manufacturer_id: int        # FK → Brand
    aliases: list[str]
    series: str | None          # "700 Series"
    release_date: str | None    # "YYYY" | "YYYY-MM" | "YYYY-MM-DD", as written
    sockets: list[str]          # list of socket slugs (empty list = unknown); expanded into socket references in responses
    segment: str | None         # "desktop" | "mobile" | "server" | "workstation" | "embedded"
    cpu_overclocking: bool | None
    memory_types: list[str] | None  # ["DDR4", "DDR5"]
    max_memory_gb: float | None
    pcie_version: str | None    # "5.0"
    usb_ports: dict[str, int] | None  # {"USB 3.2 Gen 2x1": 4}
    sata_ports: int | None
    tdp_w: float | None
    process_nm: float | None

    verified: bool = False
    source_urls: list[str]
    created_at: datetime
    updated_at: datetime
```

> Required fields: for sockets `slug`, `name`, `verified`, `source_urls`; chipsets add `manufacturer`. When `manufacturer` is present it must exist in brand, and every entry in a chipset's `sockets` must exist in socket. The CPU's optional field `socket_slug` must also exist in socket when it has a value. Only these two categories allow `release_date` with just the year or year-month (other categories use `YYYY-MM-DD`). `integrity_check.py` flags as hard anomalies, among sockets and among chipsets of the same manufacturer: duplicate slugs, duplicate normalized names, and aliases equal to another record's name or slug. Both collections work as empty lists even before their data folders exist.

### 6.9 Standard

> One entry of a published hardware standard: a motherboard form factor, a DDR speed grade, an 80 Plus level, an M.2 key, a PSU form factor, a PCIe generation. Unscored. Path: `standard/<kind>/<slug>.json` (folder = `kind`). API: `/v1/standards` (list `?kind=`, `?sort=name|kind`, detail `/{slug}`).

```python
class Standard:
    id: int
    slug: str                   # "ddr4-3200", unique across kinds
    name: str                   # "DDR4-3200"
    kind: str                   # "memory_speed_grade" (snake_case)
    aliases: list[str]          # ["PC4-25600"]
    specs: dict[str, Any]       # kind-specific values; None = no source states it

    verified: bool = False
    source_urls: list[str]
    created_at: datetime
    updated_at: datetime
```

> Required fields: `slug`, `name`, `kind`, `verified`, `source_urls`. `kind` is not a closed list: a new kind is a new folder. Kind-specific values are written under `specs` or next to `name` (a key may not appear in both) and are always served as one `specs` object. The collection is an empty list while the dataset has no `standard/` folder.

---

## 7. API design

### 7.1 Base URL

| Environment | URL |
|---|---|
| Production | `https://api.techapi.dev/v1/` (target) |
| Staging | `https://staging.api.techapi.dev/v1/` |
| Local | `http://localhost:8000/v1/` |
| Static dump | `https://raw.githubusercontent.com/GetTechAPI/api-data/main/` |

### 7.2 All endpoints

#### Resources
| Method | Path | Description |
|---|---|---|
| GET | `/smartphones` | List (paginated) |
| GET | `/smartphones/{slug}` | Detail |
| GET | `/smartphones/{slug}/score` | Score only |
| GET | `/socs` | List |
| GET | `/socs/{slug}` | Detail |
| GET | `/socs/{slug}/smartphones` | Phones that use this SoC |
| GET | `/gpus` | List |
| GET | `/gpus/{slug}` | Detail |
| GET | `/cpus` | List (`?segment=desktop\|laptop`, `?socket_slug=am5`) |
| GET | `/cpus/{slug}` | Detail |
| GET | `/brands` | List |
| GET | `/brands/{slug}` | Detail |
| GET | `/brands/{slug}/smartphones` | Phones from this brand |

#### Operations
| Method | Path | Description |
|---|---|---|
| GET | `/compare?items=a,b,c` | Comparison |
| GET | `/search?q=...` | Unified search |
| GET | `/categories` | Category list |
| GET | `/health` | Health check |
| GET | `/version` | API version, score algorithm version |

### 7.3 Query parameter conventions

```
?limit=20              # page size (default 20, max 100)
?offset=40             # offset
?cursor=...            # cursor pagination (large collections)
?sort=-release_date    # sort ('-' prefix = descending)
?brand=samsung         # filter
?soc=snapdragon-8-elite # filter
?include=soc,brand     # embed related resources
?fields=id,name,slug   # choose response fields (sparse fieldset)
?lang=ko               # multilingual fields (en by default)
```

### 7.4 Response format (success)

**List:**
```json
{
  "count": 487,
  "next": "/v1/smartphones?offset=20",
  "previous": null,
  "results": [
    { "slug": "galaxy-s25", "name": "Galaxy S25", "url": "/v1/smartphones/galaxy-s25" }
  ]
}
```

**Detail**: see Appendix C.

### 7.5 Error response
```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Smartphone with slug 'foo' not found",
    "request_id": "req_abc123",
    "documentation_url": "https://techapi.dev/docs/errors#not-found"
  }
}
```

| HTTP | code | Meaning |
|---|---|---|
| 400 | `INVALID_REQUEST` | Invalid query |
| 401 | `UNAUTHORIZED` | Missing API key (Phase 4+) |
| 403 | `FORBIDDEN` | API key lacks permission |
| 404 | `NOT_FOUND` | Resource not found |
| 422 | `VALIDATION_ERROR` | Parameter validation failed |
| 429 | `RATE_LIMIT_EXCEEDED` | Rate limit exceeded |
| 500 | `INTERNAL_ERROR` | Server error |
| 503 | `SERVICE_UNAVAILABLE` | Temporary outage |

### 7.6 Authentication & rate limits (TMDB model)

TechAPI adopts an **open source + free registration required** model (the TMDB approach). Fully anonymous access is not adopted.

**Why the TMDB approach:**
- Usage tracking (know who uses what → decide data priorities)
- Abuse prevention (on abuse, block only the token)
- Gradual tiering is possible (Free → Hobby → Commercial)
- Builds a direct relationship with users
- **The code is 100% open source → if this is a burden, you can self-host**

#### Token issuance procedure

```
1. techapi.dev/signup
   ↓ (email or GitHub OAuth)
2. Issue a token from the dashboard
   ↓
3. Auth header on every request
   Authorization: Bearer tk_live_abc123...
   or
   ?api_key=tk_live_abc123...
```

#### Tier structure

| Tier | Price | Per minute | Daily | Use |
|---|---|---|---|---|
| **Free** | Free | 60 req/min | 10,000 req/day | Personal, learning, hobby |
| **Hobby** | Free* | 120 req/min | 50,000 req/day | Side projects, small apps |
| **Open Source** | Free** | 600 req/min | Unlimited | Verified OSS projects |
| **Commercial** | $19/month (Phase 5+) | 1,000 req/min | Unlimited | Commercial apps and services |
| **Self-host** | Free | Your own infrastructure | Your own limits | Self-hosting |

\* **Hobby**: automatic upgrade after 1 merged PR or 5 data contributions  
\** **Open Source**: manual upgrade after confirming a public repo + active maintenance

#### Rollout schedule by phase

| Phase | Authentication policy |
|---|---|
| 0 (MVP) | No authentication (maintainer-only testing) |
| **1** | **Introduce the token issuance system** ⭐ Free tier only |
| 2 | Add the Hobby tier, automatic upgrade logic |
| 3 | Dashboard + statistics |
| 4 | Open Source tier |
| 5+ | Commercial tier (once funding for sustainable operation is secured) |

#### Response headers

```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 47
X-RateLimit-Reset: 1716800000
X-Daily-Quota-Limit: 10000
X-Daily-Quota-Remaining: 9523
X-Tier: free
```

#### Token security

- **Shown in full only once** at issuance, then only the prefix (`tk_live_abc...`)
- Rotation supported (24-hour grace period for the old token)
- Per-token usage and log dashboard (Phase 3+)
- IP allowlist option (Commercial and above, Phase 5+)
- Automatic suspension when suspicious activity is detected

#### Token format

```
tk_live_{32 random chars}    # production
tk_test_{32 random chars}    # test (Phase 4+, lower limits)
```

#### Self-hosting path (open source guarantee)

For users who find the token system itself a burden:
- All code is MIT-licensed → you can deploy your own instance
- Static JSON dumps are provided → you can get just the data without a token
- Docker image + deployment guide (`docs/SELF_HOSTING.md`)
- On your own instance you can turn authentication off or run your own token system

**A balance between the open source spirit and TMDB-style operational responsibility.**

### 7.7 Versioning policy

- **URL versioning**: `/v1/`, `/v2/`
- When moving from v1 to v2, v1 **runs in parallel for at least 12 months**
- Definition of a breaking change:
  - Removing, renaming or retyping a field
  - Removing an endpoint
  - Restructuring the response
- Non-breaking (minor updates):
  - Adding a new field (nullable)
  - New endpoints
  - New query parameters
- Announcing changes: `/version` endpoint + GitHub release notes + documentation update

---

## 8. Scoring system

### 8.1 Categories

| Score | Input data |
|---|---|
| **Performance** | CPU, GPU, RAM benchmarks |
| **Camera** | Main, ultrawide and telephoto specs + DXO and similar |
| **Battery** | Capacity + charging speed + efficiency (SoC nm) |
| **Display** | Resolution + refresh rate + brightness + panel type |
| **Value** | Overall score / MSRP |

### 8.2 Calculation principles

- Every score is on a **0~100 scale**
- The algorithm is **open source** (`app/services/scoring.py`)
- Weights are externalized (`config/scoring.yaml`)
- Scores carry an `algorithm_version` → changes can be tracked
- Missing input data returns **null** (not 0)

### 8.3 Algorithm example (Performance)
```python
performance = (
    geekbench_single_normalized * 0.25 +
    geekbench_multi_normalized  * 0.30 +
    gpu_score_normalized        * 0.30 +
    ram_factor                  * 0.15
)
```

### 8.4 Normalization

- **Min-Max**: 0~100 using the highest/lowest within each category
- Renormalize every year (new model releases move the ceiling)
- Scores of old data are recalculated too, to stay consistent

### 8.5 Handling closed data

| Source | License | Handling |
|---|---|---|
| Geekbench Browser | Closed | Keep the numbers only, use as algorithm input, do not redistribute |
| AnTuTu | Closed | Same |
| 3DMark | Closed | Same |
| Blender Open Data | CC-BY-SA | Free to use and redistribute |
| Phoronix Test Suite | Open source | Free to use |
| In-house measurements | Owned by TechAPI | Marked `verified_by_techapi: true` |

### 8.6 Algorithm versioning

```
algorithm_version: "1.2.0"
- 1.0.0: initial release (Phase 1)
- 1.1.0: add Display score (Phase 2)
- 1.2.0: rebalance weights (Phase 3)
```

Old scores can be kept in an archive.

---

## 9. Data collection strategy

### 9.1 Approach by phase

| Phase | Method | Target count |
|---|---|---|
| 0 | Manual JSON entry | 20~50 |
| 1 | Manual + Directus/NocoDB admin UI | 50~500 |
| 2 | Scraping pipeline + human review | 500~2000 |
| 3 | Automation + contributor PRs | 2000+ |

### 9.2 Data source catalog

| Source | License | Reliability | Usable |
|---|---|---|---|
| **Manufacturer official spec sheets** | Factual data | ⭐⭐⭐⭐⭐ | ✅ |
| **Wikipedia** | CC-BY-SA | ⭐⭐⭐⭐ | ✅ (with attribution) |
| **Wikidata** | CC0 | ⭐⭐⭐⭐ | ✅ |
| **GSMArena** | ToS restricted | ⭐⭐⭐⭐⭐ | ⚠️ Citation corrections only (ADR-013) — no bulk spec extraction |
| **PhoneDB.net** | No explicit ToS, permissive robots.txt | ⭐⭐⭐⭐ | ⚠️ Citation corrections only (ADR-013) — no bulk spec extraction |
| **NanoReview** | Closed | ⭐⭐⭐⭐ | ⚠️ Comparison only, no data extraction |
| **DeviceSpecifications** | ToS restricted | ⭐⭐⭐⭐ | ⚠️ Reference only, on hold (outside ADR-013 scope) |
| **TechPowerUp (GPU)** | Closed | ⭐⭐⭐⭐⭐ | ⚠️ Reference only |
| **Blender Open Data** | CC-BY-SA | ⭐⭐⭐⭐ | ✅ |
| **Google Play `supported_devices.csv`** | Public file, no license stated | ⭐⭐⭐⭐ (identity info) | ✅ Identity info only (ADR-016) — brand, marketing name, codename and model number only, no spec fields |
| **Google Play Console device catalog export** | Developer account export; the distribution agreement has no confidentiality or redistribution restriction clause | ⭐⭐⭐⭐ | ✅ Limited to `device_catalog` (ADR-016) — only RAM, SoC, GPU, resolution, density and SDK range; not used as a release date |
| **Wikimedia Commons (photos, logos)** | Per-file free license (CC BY/BY-SA, CC0, PD) | — | ✅ Limited to `image_url` and `logo_url` (ADR-018) — store per-file license and author; other image hosts are not allowed |
| **User-submitted PRs** | Contributor license | Varies | ✅ (must be verified) |

### 9.3 Verification procedure

```
1. Data entry/submission
   ↓
2. Automatic check with scripts/validate.py
   - Schema match
   - Required fields
   - Unit and range checks (RAM 0~64GB, weight 0~500g, etc.)
   ↓
3. Human review (PR or admin)
   - At least 1 source URL
   - Cross-check (compare with other sources)
   ↓
4. Merge → verified: true
   ↓
5. Automatic dump generation → api-data repo
```

### 9.4 Accepting contributor data (Phase 1+)

- Take requests through the `data_addition` issue template
- JSON can be submitted directly as a PR
- Automated validation → human review
- Recorded in `CONTRIBUTORS.md` on merge

---

## 10. License policy

| Asset | License | Reason |
|---|---|---|
| Code (techapi, SDK) | **MIT** | Most permissive, allows commercial use |
| Data (api-data) | **CC-BY-SA 4.0** | OpenStreetMap/MusicBrainz model, protects the data ecosystem |
| Images (`image_url`, `images`, `logo_url`) | Per-file Commons license | Wikimedia Commons files only, with author and license attribution (ADR-018) |
| Docs (docs) | **CC-BY 4.0** | Free as long as the source is credited |
| Score algorithm | MIT (part of the code) | Public so it can be verified |

### 10.1 What the data license (CC-BY-SA) means

Users may:
- ✅ Use, copy, distribute and modify freely
- ✅ Use commercially
- ⚠️ **Attribution** is required ("Data from TechAPI")
- ⚠️ **ShareAlike** (derivatives are also CC-BY-SA)

This is the model that protects the data ecosystem. OpenStreetMap uses the same one.

---

## 11. Roadmap

### Phase 0 — MVP (1~2 weeks) 🚧

- [x] Create the GetTechAPI organization (currently empty, reserved namespace)
- [x] Create the TechAPI repo in the personal account
- [x] Codespaces setup
- [ ] GitHub Project board setup (repo level, `TechAPI Roadmap`)
- [ ] Commit the specification (this document)
- [ ] Initial FastAPI setup
- [ ] Connect Supabase Postgres
- [ ] Migrate 4 tables (brands, smartphones, socs, gpus)
- [ ] 20 manual seed records
- [ ] `/v1/smartphones`, `/v1/socs` endpoints
- [ ] Scalar auto-generated docs
- [ ] Deploy to Railway or Fly.io
- [ ] **Milestone: v0.1.0 - MVP**

### Phase 1 — Data expansion + token system (2~3 weeks)

- [ ] Pass 100 records
- [ ] Scoring system v1
- [ ] `/v1/compare`, `/v1/search` endpoints
- [ ] **Token issuance system** ⭐ — sign-up, login, token creation
- [ ] **Rate limit middleware** — Free tier (60/min, 10K/day)
- [ ] CONTRIBUTING.md, CODE_OF_CONDUCT.md
- [ ] Self-hosting guide (`docs/SELF_HOSTING.md`)
- [ ] Recruit the first outside contributors
- [ ] **Milestone: v0.2.0 - Data Expansion + Auth**

**Phase 1 Acceptance Criteria:**
- [ ] DB data ≥ 100 records (smartphones 50+, socs 30+, gpus 20+)
- [ ] `/v1/compare?items=a,b,c` works + shows score differences
- [ ] `/v1/search?q=...` search accuracy 80%+ (manual evaluation of 10 queries)
- [ ] Sign-up → token issuance → API call works end to end
- [ ] Exceeding the rate limit returns `429` + correct headers
- [ ] Score algorithm documented (`app/services/scoring.py` comments + `docs/SCORING.md`)
- [ ] Someone else can run it locally within 30 minutes using the self-host guide
- [ ] Test coverage > 75%

### Phase 2 — Automation + split (1~2 months)

- [ ] **Organization migration trigger**: when a second repo is needed
- [ ] Split the `api-data` repo → move to the organization
- [ ] Split the `images` repo → move to the organization
- [ ] Move the main repo `techapi` to the organization (§13 migration)
- [ ] Build the scraping pipeline
- [ ] Automatic static dump builds with GitHub Actions
- [ ] Pass 500 records
- [ ] **Milestone: v0.3.0 - Automation**

### Phase 3 — Documentation and branding (1 month)

- [ ] Secure the `techapi.dev` domain
- [ ] Documentation site (`techapi.dev` repo)
- [ ] Organization verified badge
- [ ] API key system (optional)
- [ ] Apply rate limits
- [ ] **Milestone: v0.4.0 - Docs & Branding**

### Phase 4 — SDKs and ecosystem (3 months~)

- [ ] `techapi-js` SDK
- [ ] `techapi-py` SDK
- [ ] Migrate the TechPicks app from its own API → TechAPI
- [ ] GitHub stars 100+
- [ ] **Milestone: v1.0.0 - Public Launch**

### Phase 5+ — Long term (after 1 year)

- [ ] GraphQL endpoint
- [ ] Multilingual fields (ko, ja, zh)
- [ ] Time series data (prices, firmware)
- [ ] In-house benchmarks
- [ ] Official SDKs in more languages (Swift, Kotlin)
- [ ] 5+ outside use cases
- [ ] Category expansion (tablets, laptops, CPUs)
- [ ] **Milestone: v2.0.0**

---

## 12. Running GitHub Projects

### 12.1 Project settings

**Current (Phase 0~1):**
- **Location**: `github.com/[maintainer]/TechAPI/projects` (repo level)
- **Name**: `TechAPI Roadmap`
- **Reason**: with only one repo, an organization-level project is pointless

**Target (Phase 2+):**
- **Location**: `github.com/orgs/GetTechAPI/projects`
- **Scope**: the whole organization
- **When to move**: when `api-data` is split out (see the §13 triggers)

### 12.2 Status columns

| Status | Meaning |
|---|---|
| 📋 Backlog | Idea stage, priority not set |
| 🎯 Ready | Ready to start next (clear spec, dependencies resolved) |
| 🚧 In Progress | In progress |
| 👀 In Review | PR open, under review/testing |
| ✅ Done | Done |

### 12.3 Custom fields

| Field | Options |
|---|---|
| **Phase** | Phase 0 · 1 · 2 · 3 · 4 · 5+ (linked to spec §11) |
| **Priority** | P0 (urgent) · P1 (high) · P2 (medium) · P3 (low) |
| **Category** | Backend · Data · Docs · Infra · Design · Community |
| **Size** | XS (1h) · S (half a day) · M (a day) · L (several days) · XL (a week+) |
| **Repo** | Detected by GitHub automatically (becomes meaningful after the move to the organization) |

### 12.4 Views

| View name | Type | Purpose |
|---|---|---|
| **Current Sprint** | Board | Ready/In Progress/In Review only |
| **Roadmap** | Roadmap | Timeline by phase |
| **Backlog** | Table | Ideas and priorities |
| **By Phase** | Board (group by Phase) | Progress by phase |
| **Data Tasks** | Table (filter: Category=Data) | Data work |
| **Bug Triage** | Table (filter: type=bug) | Bugs only |

### 12.5 Issue labels

```
type:bug           type:feature        type:docs
type:data          type:infra          type:refactor

priority:critical  priority:high       priority:medium

status:blocked     status:needs-info   status:good-first-issue

data:missing       data:incorrect      data:outdated
```

Colors: type=blue / priority=red / status=yellow / data=purple

### 12.6 Issue templates

Four YAML files in `techapi/.github/ISSUE_TEMPLATE/`:

1. `bug_report.yml` — bug report
2. `feature_request.yml` — feature proposal
3. `data_addition.yml` — request to add a new device/chip/GPU
4. `data_correction.yml` — correction of existing data

### 12.7 Milestones

- `v0.1.0 - MVP` (Phase 0)
- `v0.2.0 - Data Expansion` (Phase 1)
- `v0.3.0 - Automation` (Phase 2)
- `v0.4.0 - Docs & Branding` (Phase 3)
- `v1.0.0 - Public Launch` (Phase 4)
- `v2.0.0` (Phase 5+)

### 12.8 Automation

**Built into GitHub Projects**:
- Issue created → added to Backlog automatically
- PR linked → moves to In Review
- PR merged → Done
- Issue closed → Done

**Added with GitHub Actions**:
- PR with the `data_addition` label → run `validate.py`
- Every Monday → `stale` label on Backlog items older than 30 days
- Merge → generate static JSON in `api-data` automatically

### 12.9 Operating rules

- One issue = one task
- Split Size XL into sub-issues
- Respond to P0 within 24 hours
- `good-first-issue` from Phase 1 on
- Review data addition PRs within 1 week

### 12.10 Day 1 setup

1. `github.com/[maintainer]/TechAPI/projects/new`
2. Template "Roadmap" or "Team planning"
3. 5 Status columns
4. 4 custom fields
5. 6 views
6. 4 templates in `.github/ISSUE_TEMPLATE/`
7. Create labels in bulk (`gh label create`)
8. 5~6 milestones
9. Turn on automation

---

## 13. Migration plan (personal → organization)

### 13.1 Why move later

| Reason | Effect |
|---|---|
| A second repo is needed (`api-data` etc.) | Needs a single namespace |
| Brand consistency (`GetTechAPI/techapi`) | More outside trust |
| Onboarding outside contributors | Use an organization-level project board |
| Domain verified badge | Prevents impersonation, builds trust |
| Adding collaborators | Easier permission management |

### 13.2 Migration triggers (when any one of these happens)

- 🎯 A second repo becomes necessary (`api-data` split)
- 🎯 The first PR from an outside contributor arrives
- 🎯 GitHub stars pass 50+
- 🎯 The `techapi.dev` domain is secured + DNS connected
- 🎯 Two or more collaborators need to be added
- 🎯 Entering Phase 2

### 13.3 Migration impact analysis

| Item | Effect | Handling |
|---|---|---|
| **Git history** | 100% preserved | Automatic |
| **Issues, PRs, stars, forks** | 100% preserved | Automatic |
| **Old URLs** | Redirect automatically (permanent) | Automatic |
| **Codespaces** | Existing instances keep working; new ones use the new location | Create new ones after migration |
| **`.devcontainer`** | Moves with the repo | Automatic |
| **GitHub Actions** | Moves automatically; secrets must be set again | Secrets must be re-entered |
| **Local `git remote`** | Manual update recommended | `git remote set-url origin` |
| **External links (README, Twitter)** | Redirected, but updating is recommended | Manual |
| **External CI/CD integrations** | Webhooks move automatically, some tokens must be reissued | Recheck |
| **Domain verification** | Set up again | If a domain is owned |

### 13.4 Migration procedure (5 steps)

See **Appendix D** for the detailed checklist.

```
1. Preparation
   - Commit & push local work
   - List external dependencies (secrets, webhooks)
   - Announce the migration (to users, if any)

2. Run the transfer
   - Settings → Danger Zone → Transfer ownership
   - New owner: GetTechAPI
   - Re-enter the repo name to confirm

3. Clean up the name (optional)
   - Rename TechAPI → techapi (lowercase)
   - Match the URL convention

4. Follow-up
   - Update the local git remote
   - Re-enter Actions secrets
   - Create new Codespaces
   - Update external links
   - Write the organization profile README

5. Verification
   - Check the old URL → new URL redirect
   - CI/CD works
   - Deployment pipeline works
   - DB connection works
```

### 13.5 Rollback plan

If problems appear after the migration:

1. **Undo the transfer**: transfer back to the personal account with the same procedure
2. **Undo the rename**: rename again
3. **Restore secrets**: from the backed-up .env or a password manager

Back up before the migration:
- [ ] All environment variables (.env)
- [ ] List of GitHub Actions secrets
- [ ] External integration tokens
- [ ] Domain DNS settings (if any)

### 13.6 First-week check after migration

- [ ] Old URL → new URL redirect (check directly in a browser)
- [ ] `git clone` with the new URL works
- [ ] All CI/CD pipelines green
- [ ] Create a new Codespace → boots normally
- [ ] API production deployment works
- [ ] Domain DNS works (if applicable)
- [ ] Update external links in the README, Twitter, résumé, etc.
- [ ] Do not create a placeholder repo at the old location to stop others from taking the `TechAPI` name (keep the redirect)

---

## 14. Conventions

### 14.1 Slugs

- **Lowercase kebab-case**
- Only English letters + digits + hyphens
- Follow the model name: `galaxy-s25-ultra`, `snapdragon-8-elite`

### 14.2 Dates and times

- ISO 8601 (`2025-01-22`)
- UTC
- With a time: `2025-01-22T10:30:00Z`

### 14.3 Units

| Item | Unit |
|---|---|
| Memory and storage | GB |
| Display | inch |
| Weight | gram |
| Power | Watt |
| Clock | MHz |
| Price | USD |
| Length (device size) | mm |
| Pixel density | PPI |

### 14.4 Naming

| Area | Convention | Example |
|---|---|---|
| Python code | `snake_case` | `get_smartphone()` |
| API fields | `snake_case` | `release_date` |
| URL paths | `kebab-case` | `/smartphones/galaxy-s25` |
| Files and folders | `kebab-case` | `data-models.md` |
| Environment variables | `SCREAMING_SNAKE` | `DATABASE_URL` |
| Brands | `TitleCase` | `TechAPI`, `GetTechAPI` |
| Repo names | `lowercase` | `techapi`, `api-data` |

### 14.5 Git conventions

**Branches:**
- `main` — always deployable
- `feat/xxx` — features
- `fix/xxx` — bugs
- `data/xxx` — data additions/changes
- `docs/xxx` — docs
- `refactor/xxx` — refactoring

**Commit messages** (Conventional Commits):
```
feat(api): add /compare endpoint
fix(scoring): correct gpu weight in performance score
data(soc): add Apple A19 Pro
docs(spec): update migration plan
refactor(db): extract benchmark to separate table
chore: bump fastapi to 0.115
```

**PR title**: same as the commit convention

### 14.6 Code style

- Python: **Black** (line length 100), **Ruff** lint, **mypy** strict
- 100% type hints
- Validate both input and output with Pydantic models

---

## 15. Testing strategy

### 15.1 Pyramid

```
        ┌─────────────┐
        │   E2E       │  ← few (~10)
        │  (real API  │
        │   calls)    │
        ├─────────────┤
        │ Integration │  ← medium (~50)
        │  (DB+API)   │
        ├─────────────┤
        │   Unit      │  ← many (~200)
        │ (functions) │
        └─────────────┘
```

### 15.2 Tools

- **pytest** — test runner
- **httpx + TestClient** — API integration tests
- **factory-boy** — test data generation
- **pytest-asyncio** — async tests
- **coverage.py** — coverage (target 80%+)

### 15.3 Data validation tests

`scripts/validate.py` validates the schema of all JSON data:
- Required fields present
- Unit ranges (RAM 0~64GB, etc.)
- FK integrity (does soc_id reference a real SoC)
- Slug convention (kebab-case, alphanumerics only)

### 15.4 Regression tests

- API response snapshots (deepdiff)
- Score calculation regression (when algorithm_version changes)
- Data integrity after migrations

### 15.5 CI integration

On every PR:
- Run unit + integration tests
- Warn when coverage drops
- Run data validation
- mypy + ruff must pass

---

## 16. CI/CD

> ADR-014 (2026-09-24): below are the workflows **actually running** as of 2026-09. The previous version (the Railway/Fly.io/Sentry procedures in §16.2~16.4) was an original plan that never ran, so it was removed. If a server deployment is ever actually needed, it will be restored with ADR-010 as the basis.

### 16.1 GitHub Actions workflows (actual)

> ADR-017 (2026-10-29, revised 2026-11-01): TechEngine workflows do not run on a schedule, do not post comments, and do not use personal or bot account tokens. Collection and verification run only as change generators called manually by TechAPI `collect.yml`; they upload commits as patches and never push or open PRs. TechAPI workflows are managed by the TechAPI repo.

**TechEngine**

| Workflow | Trigger | Job |
|---|---|---|
| `test.yml` | PR, push | Tests + lint |
| `validate-data.yml` | `workflow_call` + manual | TechAPI data schema validation (read-only) |
| `deploy-pages.yml` | push to `main` | Deploy the engine site to GitHub Pages |
| `coverage-report.yml` | Manual | Coverage gap report as a Job Summary and artifact (no issue created) |
| `ingest.yml` | `workflow_call` (TechAPI `collect.yml`, manual) | Collect new SKUs → `collect-ingest-<category>` patch artifact |
| `refresh.yml` | `workflow_call` (TechAPI `collect.yml`, manual) | Re-collect benchmarks → `collect-refresh` patch artifact (no dump) |
| `final-check.yml` | `final-check` label on a PR (targeting `main`) | The same checks as `test.yml` (ruff, mypy, seed validation, pytest), then one TechEngineBot comment |
| `verify-promote.yml` | `workflow_call` (TechAPI `collect.yml`, manual, `apply` input) | Tier 1-3 verification + `verified` promotion → `collect-promote` patch artifact |

Every action is a GitHub-owned action only, pinned to a full commit SHA.

**TechMachine** (repo management only, not service code) — checks workflow status across the whole org daily and mentions the maintainer only when the problem list changes. It also provides the template for creating satellite repos.

### 16.2 Environments

There is only one environment: the **GitHub Pages static site** (`https://gettechapi.github.io/TechAPI/`), with the `main` branch as its source. `develop` is for integrating PRs and is not deployed (there is no preview of develop yet, see §22). The local DB (SQLite) is a temporary output that exists only while a dump is generated.

### 16.3 Deployment procedure (actual)

```
1. A data/ PR is rebase-merged into develop
   ↓
2. develop → main release PR (merge commit)
   ↓
3. deploy-pages.yml builds site/ and deploys it to GitHub Pages
   ↓
4. (The TechEngine submodule pointer is bumped by hand when needed)
```

### 16.4 Rollback

Open a revert PR on `main` that goes back to the previous commit, and let `deploy-pages.yml` run again. There is no separate deployment platform (Railway/Fly.io), so there is no platform rollback command.

---

## 17. Operations and observability

> ADR-014 (2026-09-24): Sentry/Better Stack/UptimeRobot/Supabase were never adopted. Actual operations and observability are handled at the org level by **TechMachine** (`GetTechAPI/TechMachine`). Below is how it actually runs.

### 17.1 Health checks

- **TechMachine `health.py`**: every day, queries the latest run of every workflow in every active repo of the org, per workflow (cancellations and timeouts count as problems). Looking only at the last N runs missed failures of low-frequency workflows (a cancelled weekly workflow went unnoticed for 4 days), so it switched to per-workflow queries.
- Results are kept updated in a single issue, **[TechMachine #1](https://github.com/GetTechAPI/TechMachine/issues/1)**.

### 17.2 Alerts

- An `@maintainer` mention comment **only when the problem list changes** (repeats of the same failure and "all healthy" are not reported, to avoid alert fatigue).
- There is no separate alert channel such as email, Discord/Slack webhooks or Sentry. GitHub Issue comments are the only channel.

### 17.3 Logging

- There is no server, so per-request structured logging does not apply.
- Each GitHub Actions workflow run log is the de facto log store (default retention applies).

### 17.4 Backups

| Asset | Frequency | Retention | Notes |
|---|---|---|---|
| Data (`data/`) | Every commit | Permanent (Git history) | No DB backup needed — the files are the source |
| GitHub repo | Git is the backup | Permanent | |
| Static dump (`site/public/v1`) | Every commit | Permanent | Can be regenerated from the data; an output more than a backup |
| Environment variables/secrets | GitHub Secrets | Permanent | No password manager is used |

### 17.5 Incident Response

1. **Detect**: TechMachine #1 comment (or a user finds it directly)
2. **Classify**: data problem (validate failure) / CI workflow failure / site build failure — "service down" does not apply (it is a static site, so it depends on GitHub Pages availability)
3. **Respond**: if the cause is code, a fix PR; if data, a revert or a follow-up correction PR
4. **Postmortem**: for serious cases, record the cause and the fix in the body of the follow-up PR

---

## 18. Security

### 18.1 Secret management

- ❌ Never commit to code or Git
- ✅ `.env` (local, .gitignore), GitHub Actions Secrets, Railway/Fly secrets
- ✅ Password manager backup (1Password, Bitwarden)
- ✅ Prevent secret leaks with a pre-commit hook (`gitleaks`)

### 18.2 Environment variable catalog

See Appendix B.

### 18.3 DB security

- Turn on Supabase RLS (Row Level Security)
- The `anon` key is SELECT-only; the `service_role` key is for the maintainer only
- IP allowlist (Phase 3+)
- Regular password rotation (quarterly)

### 18.4 API security

- Enforce HTTPS (HTTP → HTTPS redirect)
- CORS: explicit allowed domains (`techpicks.app`, `localhost:3000`)
- Input validation: automatic with Pydantic
- SQL injection prevention: ORM only; prepared statements for raw SQL
- Rate limits (**Phase 1+**, see §7.6)
- Token verification: store bcrypt hashes; plaintext tokens are never stored in the DB
- Tokens are shown in full only once at issuance, then only the prefix (`tk_live_abc...`)
- Token leak response: 24-hour grace period + automatic rotation support
- Suspicious pattern detection: a token suddenly making 100x its usual calls → automatic suspension + email to the user
- Logs record only the token prefix (the full token never appears in logs)
- Token issuance limit (at most 10 active tokens per account)

### 18.5 Dependency security

- Turn on Dependabot (automatic PRs)
- Run `pip-audit` or `safety` weekly
- Review major updates manually

### 18.6 Responsible Disclosure

- State how to report in `SECURITY.md`
- Email: `security@techapi.dev` (after the domain is secured)
- 90-day disclosure policy

---

## 19. Performance targets

### 19.1 SLO (Service Level Objectives)

| Metric | Target (Phase 1) | Target (Phase 4+) |
|---|---|---|
| **Response time (P50)** | < 200ms | < 100ms |
| **Response time (P95)** | < 500ms | < 300ms |
| **Response time (P99)** | < 1000ms | < 500ms |
| **Availability (monthly)** | 99.0% | 99.5% |
| **Error rate** | < 1% | < 0.1% |

### 19.2 Throughput targets

| Stage | Concurrent requests | Daily requests |
|---|---|---|
| Phase 1 | 10 | 10K |
| Phase 3 | 100 | 100K |
| Phase 4+ | 500 | 1M |

### 19.3 Optimization strategy

1. **DB indexes**: slugs, FK columns, frequently filtered fields
2. **Response caching**: Redis (Phase 2+), CDN edge cache (Phase 3+)
3. **Avoid N+1**: SQLAlchemy `selectinload`/`joinedload`
4. **Static dumps**: reduce dependence on the live API
5. **Response compression**: gzip/brotli

---

## 20. Operational risk matrix

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Not enough people to update data (one person) | High | High | Automation, contributor recruitment, priority queue |
| Scraping ToS violation | Medium | High | Official spec sheets first, respect robots.txt, Wikipedia first |
| Disputes over score algorithm objectivity | Medium | Medium | Open source algorithm, explicit versions, feedback channel |
| Benchmark copyright disputes | Low | High | Redistribute only open-licensed data; for closed sources keep numbers only |
| Exceeding the Supabase free quota | Medium | Medium | Spread traffic with static dumps, be ready to switch to Pro |
| Domain expiry | Low | High | Auto-renewal, card expiry alerts |
| Maintainer burnout | Medium | Very high | Clear non-goals, automation, take breaks |
| Data accuracy errors | High | Medium | Cited sources, PR review, accept corrections via issues |
| Dependency outage (Supabase etc.) | Low | High | Static dumps as a fallback, multi-hosting (Phase 5+) |
| Security incident (API key leak etc.) | Low | High | Secret scanning, regular rotation, monitoring |

---

## 21. Community and contributions

### 21.1 Contributor policy

- Every kind of contribution is welcome (code, data, docs, issues, bug reports)
- No CLA (Contributor License Agreement) → contributor-friendly
- Data contributions are recorded automatically in `CONTRIBUTORS.md`

### 21.2 Communication channels

| Channel | Purpose | When |
|---|---|---|
| GitHub Issues | Bugs, feature proposals, data requests | From the start |
| GitHub Discussions | General Q&A, ideas | Phase 2+ |
| Discord (optional) | Real-time chat | Phase 3+ |
| Twitter/Bluesky | Update announcements | Phase 3+ |

### 21.3 Code of Conduct

- Adopt Contributor Covenant 2.1
- Stated in `CODE_OF_CONDUCT.md`
- Report violations to: `conduct@techapi.dev`

### 21.4 Maintainer policy

| Role | Permissions |
|---|---|
| Maintainer | merge, release, settings |
| Trusted Contributor | Cannot merge, but gets priority review |
| Contributor | Can open PRs and issues |

### 21.5 Release policy

- Semantic Versioning (SemVer)
- Every release → GitHub Release + CHANGELOG.md
- Breaking changes get a major version and a 12-month deprecation period

---

## 22. Future strategy

### 22.1 Business model

**Principle**: open source + free registration + gradual tiers. Core data stays free forever.

#### Model (based on TMDB)

```
Free (Free, Hobby, OSS)  ← 95% of users; delivering value is the core
        ↓
Commercial paid ($19/month) ← helps cover operating costs (Phase 5+, optional)
        ↓
Self-hosting possible    ← users who refuse tokens host it themselves
```

#### Possible revenue (optional, considered only in Phase 5+)

- **GitHub Sponsors** — individual sponsorship (possible from the start)
- **Open Collective** — transparent donations
- **Commercial tier** — $19/month for commercial users (helps cover operating costs)
- **Data licensing** — negotiate when a large company asks for a CC-BY-SA exemption

#### Never

- ❌ Ads
- ❌ Selling the data itself
- ❌ Closing the free tier
- ❌ Charging for core data
- ❌ Making the token system closed source

#### Sustainability scenarios

| Scenario | Source of operating funds |
|---|---|
| **Baseline** | Maintainer's own money (~$30/month) |
| **Ideal** | Sponsors + Commercial tier cover hosting + domain |
| **Worst** | Keep only the static dumps, pause the live API (code and data are preserved permanently) |

Open source is the insurance. **Even if TechAPI is not operated, users survive by self-hosting.**

### 22.2 Relationship with TechPicks and other users

TechAPI is a **public data platform**, and TechPicks is **one of many apps built on top of it** (the first user).

```
       ┌─────────────────────────────────┐
       │           TechAPI               │
       │ (consumer electronics specs)    │
       └────────────┬────────────────────┘
                    │
        ┌───────────┼───────────┬──────────┬───────────┐
        ▼           ▼           ▼          ▼           ▼
  ┌──────────┐ ┌────────┐ ┌──────────┐ ┌────────┐ ┌──────────┐
  │TechPicks │ │ Price  │ │ Review   │ │  AI    │ │ Academic │
  │  (app)   │ │tracking│ │ media    │ │ agents │ │ research │
  └──────────┘ └────────┘ └──────────┘ └────────┘ └──────────┘
```

**Potential user targets:**
- 📱 Consumer mobile and web apps (TechPicks, price comparison, recommendation bots)
- 📊 Data analysts, bloggers, media
- 🤖 AI agents and chatbots (can extend to an MCP server, Phase 5+)
- 🎓 Student projects and academic research
- 🏢 Internal tools (companies managing device assets)
- 🛠️ Developer tools (spec comparison IDE plugins, etc.)

**TechPicks' special role: Reference Consumer**

TechPicks is not just the first user but the **reference consumer**:
- Verifies that the TechAPI design meets real app needs
- Finds gaps first and raises them as issues
- First testbed for new features
- A living example other users can refer to

But **TechPicks' needs do not drive the TechAPI design one-sidedly.** Not every feature TechPicks needs goes into TechAPI:
- Features that generalize → TechAPI
- TechPicks-specific logic → inside TechPicks

**TechPicks migration stages:**

```
Phase 0~3: TechPicks runs its own backend; TechAPI runs separately for outside users
Phase 4:   TechPicks migrates to TechAPI gradually
Phase 5+:  TechPicks depends on TechAPI across the full stack
```

These stages proceed only after TechAPI is served reliably to outside users too. If TechPicks depends on it too early, outside users risk seeing it as a "TechPicks-only backend".

### 22.3 Attracting outside users (Multi-Consumer strategy)

One of TechAPI's **core goals**: to be used by many apps, platforms and tools besides TechPicks.

**Strategy by category:**

| User category | Value proposition | Channel |
|---|---|---|
| Mobile/web app developers | Free, no auth, rich data | Show HN, ProductHunt, dev.to |
| Price comparison sites | A stable source of spec data | Direct contact, partnerships |
| Review blogs and media | Embeddable spec tables and scores | iframe widget (Phase 4+) |
| AI agents and chatbots | Instant integration via an MCP server | MCP Directory listing (Phase 5+) |
| Students and researchers | Free + static JSON downloads | Sponsoring conferences and hackathons |
| Internal tool developers | Supports asset management and purchase decisions | LinkedIn, company contacts |
| IDE/terminal tools | Integration into developer workflows | CLI tools, VSCode extension |

**Outside user targets by milestone:**
- Phase 3: 1+ outside users (besides TechPicks)
- Phase 4: 5+ outside users
- Phase 5: 20+ outside users, a collection of use cases (`USERS.md`)

**Assets provided:**
- Rich OpenAPI docs (`techapi.dev`)
- Embeddable comparison widget (Phase 4+)
- SDKs in several languages (Phase 4+)
- MCP server (Phase 5+) — instant integration for AI agents
- "Built with TechAPI" badge

**Areas we will not court:**
- Competitors who want to resell the data itself (CC-BY-SA violation)
- Wrapper sites that only bolt on ads
- Users who do not attribute the data source

### 22.4 Data partnerships

- Official manufacturer data feeds (Phase 5+, a big dream)
- Collaboration with benchmark organizations (Blender Foundation, etc.)
- Provide data dumps to academic researchers

### 22.5 Growth options

- **Vertical growth**: add categories (tablets, laptops…)
- **Horizontal growth**: add languages (ko, ja, zh)
- **Growth over time**: time series (price changes, firmware updates)
- **Growth in depth**: in-house benchmarks, user measurements

---

## 23. Decision log (ADR)

Major decisions and their rationale. Append new decisions to this section.

### ADR-001: FastAPI (Python) for the backend
- **Date**: 2026-05-26
- **Status**: Accepted
- **Decision**: use FastAPI
- **Alternatives**: NestJS, Spring Boot, Gin
- **Rationale**: fast development, automatic OpenAPI, async, gentle learning curve, friendly to a solo developer

### ADR-002: Supabase Postgres for the DB
- **Date**: 2026-05-26
- **Status**: Superseded by ADR-014 (2026-09-24) — never carried out; in practice it is a local SQLite DB used to generate the static dump
- **Decision**: Postgres hosted on Supabase
- **Alternatives**: self-hosted Postgres, MySQL, MongoDB
- **Rationale**: the free tier is enough, low operational burden, RLS available, compatible with admin UIs

### ADR-003: Single repo → split gradually
- **Date**: 2026-05-26
- **Status**: Accepted
- **Decision**: a single repo for Phase 0~1, split from Phase 2 on
- **Alternatives**: split into multiple repos from the start
- **Rationale**: repo management burden for a solo developer, YAGNI, split when needed

### ADR-004: Keep the repo in the personal account → migrate later
- **Date**: 2026-05-26
- **Status**: Accepted
- **Decision**: keep `TechAPI` in the personal account during Phase 0~1, move to `GetTechAPI/techapi` when entering Phase 2
- **Alternatives**: move to the organization right now
- **Rationale**: avoid the cost of migrating the Codespaces setup; GitHub's automatic redirect makes the future cost zero

### ADR-005: Data license CC-BY-SA 4.0
- **Date**: 2026-05-26
- **Status**: Accepted
- **Decision**: data under CC-BY-SA, code under MIT
- **Alternatives**: CC0, ODbL, a custom license
- **Rationale**: the proven OpenStreetMap/MusicBrainz model, protects the data ecosystem, allows commercial use

### ADR-006: Closed benchmark numbers are algorithm input only
- **Date**: 2026-05-26
- **Status**: Accepted
- **Decision**: store Geekbench and AnTuTu scores but do not expose them directly through the API
- **Alternatives**: do not use them at all / redistribute them as is
- **Rationale**: gets both legal safety and usefulness for score calculation

### ADR-007: Repo-level GitHub Project during the solo stage
- **Date**: 2026-05-26
- **Status**: Accepted
- **Decision**: `[maintainer]/TechAPI/projects` for Phase 0~1, move to the organization level from Phase 2
- **Rationale**: with one repo, an organization-level project is over-engineering

### ADR-008: TechAPI is a platform, not a TechPicks-only backend
- **Date**: 2026-05-26
- **Status**: Accepted
- **Decision**: TechAPI is a public data platform for many users (apps, websites, AI agents, researchers). TechPicks is only the first user and the reference consumer.
- **Alternatives**: build it only as the TechPicks backend and publish it as a side effect
- **Rationale**:
  - Assuming many users from the start makes the API design more general and robust
  - The data license (CC-BY-SA) presumes many users
  - A data platform is a public infrastructure idea, not one app's backend
  - Outside users are the ones who verify data accuracy and feature richness
  - Even if TechPicks fails in the market, TechAPI keeps its value independently
- **Consequences**:
  - TechPicks-specific feature requests are declined
  - API stability and documentation quality come before internal velocity
  - Attracting outside users is a core Phase 3 goal
  - TechPicks migration comes after outside use has stabilized

### ADR-009: TMDB-style token-based access + open source self-host option
- **Date**: 2026-05-26
- **Status**: Accepted
- **Decision**: instead of fully anonymous access, adopt the TMDB-style **free registration + token issuance + tier limits** model. The code stays 100% open source so self-hosting remains an option.
- **Alternative 1**: fully anonymous access (IP-based limits only)
- **Alternative 2**: everything paid (Stripe API style)
- **Rationale**:
  - **Usage tracking**: we need to know who uses what to set data priorities
  - **Abuse prevention**: blocking a token is more precise than blocking an IP
  - **Gradual tiering**: Free → Hobby → OSS → Commercial is possible
  - **User relationship**: e.g. notifying breaking changes by email
  - **Financial sustainability**: the Commercial tier helps cover operating costs (Phase 5+ option)
  - **Keeps the open source spirit**: public code + self-hosting
- **Consequences**:
  - A token system must be built in Phase 1 (sign-up, issuance, middleware)
  - Build a dashboard site (Phase 3)
  - A self-hosting guide (`docs/SELF_HOSTING.md`) is mandatory
  - Static JSON dumps never require authentication
- **Reference models**: TMDB API, OpenWeather, Stripe (tiering only)

### ADR-010: Dedicated server (FastAPI on Railway/Fly.io) — instead of serverless/Next.js
- **Date**: 2026-05-26
- **Status**: Superseded by ADR-014 (2026-09-24) — never deployed; in practice it is static dumps + GitHub Pages. The rationale below remains valid for a §22 review
- **Decision**: a **dedicated server model** that deploys FastAPI on Railway or Fly.io. Alternatives such as Next.js full stack / static only / Cloudflare Workers / Vercel Serverless were all reviewed and not adopted.
- **Alternatives reviewed**:
  - **Static only**: no authentication or complex queries → fails core requirements
  - **Next.js + Vercel serverless**: cold starts, DB pool exhaustion, no background jobs, vendor lock-in, unpredictable cost → not what the industry recommends for a backend
  - **Cloudflare Workers + Hono**: Workers limits (hard to connect to Postgres directly, some Node APIs unavailable) + extra learning burden
  - **Own VPS (DigitalOcean Droplet)**: operational burden (set up SSL, monitoring and restarts yourself) — too much for one person
- **Rationale**:
  - **Speed + dynamic = dedicated server** is the backend industry's proven answer
  - **No cold starts**: consistent response times (P95 under 50ms)
  - **DB connection reuse**: no pool exhaustion, no need to add PgBouncer
  - **Free to run background jobs**: worker queues, scraping and score recalculation are all possible
  - **In-memory cache works**: state can be shared between requests
  - **Predictable cost**: a fixed $5/month (Railway) — independent of traffic swings
  - **Most backend learning value**: FastAPI is a market standard
  - **No vendor lock-in**: the Docker image can move anywhere
  - **Proven pattern**: a single node + a modern PaaS is the standard starting point for a solo operator
  - **Railway/Fly.io as modern PaaS**: git push → automatic deployment; SSL, health checks and monitoring are automatic
- **The reality of the operational burden**:
  - Actual work: an occasional dashboard check + a monthly dependency update
  - A modern PaaS handles SSL, restarts and logs automatically
  - "Running a server is hard" is a memory from the old VPS days
- **Consequences**:
  - The whole specification, including §0.5, §4, §5 and §16, was written around this decision
  - The TechPicks app, as a separate project, is free to adopt Next.js+Vercel
  - A different stack from markdown-rbmk (Vercel) — each project uses tools that fit it
  - Keeps the option of a static migration if traffic spikes in Phase 4+ (some endpoints can move to the api-data repo)
- **Review trigger**: in Phase 4+, review a static+server hybrid when monthly cost reaches $50+ or daily traffic reaches 1 million

### ADR-011: Introduce computer CPU and GPU categories early

- **Date**: 2026-05-27
- **Status**: Accepted
- **Decision**: add desktop/laptop **CPUs** (Intel Core, AMD Ryzen, etc.) as a separate entity (`CPU`, §6.7) and provide the `/cpus` and `/cpus/{slug}` endpoints. Also turn on data and endpoints (`/gpus`) for **Discrete GPUs** (§6.5, v1 scope P1).
- **Alternatives**: defer to v2+ (the original §3.2 roadmap), or squeeze them into SoC
- **Rationale**:
  - The maintainer asked to cover "every phone and chipset in the world, plus computer chipsets"
  - GPUs already have a model in §6.5 → only the endpoints need to be exposed
  - CPUs have different spec axes from mobile SoCs (socket, core layout, TDP, cache), so a separate entity fits
  - Keeps the data accuracy principle (§1.6): only real released models + source_urls; never fabricate an imaginary "every model in the world"
- **Consequences**:
  - Add the `CPU` model, schema, router, seed/validation and tests
  - Raw benchmarks (Cinebench/Geekbench) are not exposed by the API, per ADR-006, and are kept only as algorithm inputs
  - The score algorithm for CPUs/GPUs is deferred to Phase 1 (only spec data for now) → **implemented in ADR-012**
  - Data keeps growing in batches as far as sources allow

### ADR-012: Hybrid score v2.0.0 (absolute log index + relative within generation)

- **Date**: 2026-06-24
- **Status**: Accepted (`scoring_algorithm_version` 1.0.0 → 2.0.0)
- **Decision**: drop Phase 0's hand-picked fixed reference values (2025 flagships) and introduce a **benchmark-based hybrid** score for **smartphones + CPUs + GPUs + SoCs**. The code is the `app/services/scoring/` package (common/config/stats/phones/cpu/gpu/soc/calibrate); weights and reference scales are in `config/scoring.yaml`.
  - **Absolute index** (0–100): each raw benchmark value is normalized against a **version-pinned log reference scale** (dataset p01–p99, produced by `calibrate.py`) → 1996 parts score low, 2026 flagships score high, comparable across all eras.
  - **Relative within generation**: **percentile + letter tier** (S~F) among peers in the same release-year band. It needs the cohort of the whole category, so it is computed with `DatasetStats` (process cache); the live API's absolute index is self-contained, and the dump replays the same `/score` path so it includes the relative fields.
  - **Benchmark priority chain**: each dimension takes the first benchmark that exists (e.g. CPU multi: cinebench_r23 → geekbench → passmark → … → legacy), each normalized on its own scale.
- **Benchmark gate**: performance/compute dimensions use **measured benchmarks only**. Without one the value is `null` (no estimating performance from specs). For CPUs/GPUs/SoCs with no benchmarks at all, overall is `null`. Phone camera/battery/display are inherently spec-based, so they are the exception.
- **Source disclosure**: each index exposes the **benchmark name** as `source` (e.g. "cinebench_r23_multi"). **Raw values stay private, per ADR-006**.
- **Consequences**: new `/v1/{cpus,gpus,socs}/{slug}/score` + `score` embedded in detail, a `scored` count in the manifest, ring+bar+tier badge+source on site cards. Recalibration requires an `algorithm_version` bump (guarantees the reference scale does not change under a version).

### ADR-013: GSMArena/PhoneDB — allowed for citation correction only (bulk crawling still banned)

- **Date**: 2026-09-22
- **Status**: Accepted
- **Background**: 76.7% of smartphone records (81,137, of which 73,465 have `variant.source_category: "gsmarena-kaggle"`) actually come from GSMArena/PhoneDB but cite only a Kaggle dump URL (Tier 3). So the data itself is already trustworthy, yet the citation keeps it permanently in the yellow band. With Wikipedia/Wikidata alone, it was confirmed that the verification rate target (30%) is mathematically unreachable, because smartphones make up 88% of the whole dataset (even converting 100% of non-smartphone categories gives a theoretical ceiling of ~28.2%).
- **Decision**: allow limited access to GSMArena and PhoneDB **for citation correction only**.
  - Allowed: (1) reading the GSMArena sitemap index (a structural URL list, not content), (2) one live page request per candidate to confirm an exact title match (`_heading_matches`) + cross-check at least one spec, (3) once confirmed, add only the canonical URL to `source_urls`. Re-scraping a whole record from GSMArena or filling new spec fields is outside this ADR.
  - Still banned: bulk spec crawling, parsing whole pages to fill new fields, ignoring `robots`/`Retry-After`, raising concurrency (keep at least 1 second between requests).
  - Tools: `app/verify/gsmarena_backfill.py` (PR #70, dry-run verified), and a PhoneDB counterpart that follows the same gate.
  - Approved scope: GSMArena, PhoneDB.net. DeviceSpecifications.com and Namuwiki (incompatible license) are not included in this ADR — they need a separate review.
- **Alternatives**: (a) keep using only Wikipedia/Wikidata — the verification rate ceiling of ~24-25% misses the target. (b) allow full GSMArena crawling — too much ToS risk. (c) sign an official partnership/license — keep pursuing it as a separate track; not exclusive with this ADR.
- **Rationale**: citation correction extracts no new data. It only **corrects the attribution to match the facts** for data the team already holds legitimately (relicensed through Kaggle). Requests are capped at 2 per record (the sitemap is cached once, one page check) with at least 1 second between requests.

### ADR-014: Static dump + GitHub Pages only architecture (no live server deployed; replaces ADR-002 and ADR-010)

- **Date**: 2026-09-24
- **Status**: Accepted (it had actually run this way for months; this ADR aligns the document with the real implementation)
- **Background**: §4, §16 and §17 still described the plan from ADR-001/002/010 (a FastAPI server always deployed on Railway/Fly.io, Supabase Postgres, Sentry/Better Stack/UptimeRobot monitoring, the `api.techapi.dev` domain), but that server was never deployed. There are no Railway/Fly.io config files in the repo, and `deploy-prod.yml`, `release.yml` and `weekly-stale.yml` do not exist either. For the workflows actually running, see the new table in §16.1.
- **Decision**: align the document with reality. TechAPI is served only as **static JSON dumps (`site/public/v1`) + GitHub Pages**.
  - The data source is per-file JSON under `data/` (not Postgres/Supabase). The default `database_url` in `app/config.py` is also a local SQLite (`sqlite:///./techapi.db`), a temporary DB used to rebuild records in memory while generating the dump, not a standing service DB.
  - Deployment is a single `deploy-pages.yml` (TechAPI). If authentication, dynamic queries or per-request billing become necessary, the server model is reviewed again then (ADR-010's "review trigger" conditions stay valid).
  - Operations and observability are handled not by Sentry/Better Stack/UptimeRobot/Supabase dashboards but by **TechMachine** (`GetTechAPI/TechMachine`, which checks workflow status across the whole org daily and mentions the maintainer only when the failure list changes). See the revised §17 for details.
- **Consequences**:
  - ADR-002 (Supabase Postgres) and ADR-010 (dedicated server/Railway, Fly.io) are **not abandoned but superseded as never carried out** — they remain as plans that can be revived if authentication/dynamic queries are actually needed in Phase 4+.
  - §16.1 and §17 are updated to match this ADR (below).
  - The "target data counts" in §3.1 were numbers from the original 2026-05 plan and differ greatly from the actual size as of 2026-09 — updated to actual numbers.
- **Review trigger**: same as ADR-010 — when authentication becomes necessary (token issuance, rate limiting), or when dynamic queries that static files cannot express (full-text search, compound filters) are actually requested.

### ADR-015: Fix the `image_url` example + add `model_3d`/`body` schema fields (fields only, no content)

- **Date**: 2026-09-24
- **Status**: Accepted — the `image_url` description is replaced by ADR-018
- **Background 1 (root cause of a bug)**: the smartphone response examples in §6.4 and Appendix C described `image_url` in the form `https://cdn.jsdelivr.net/gh/GetTechAPI/images/smartphones/galaxy-s25.webp`, but the `GetTechAPI/images` repo never existed. The `image_url` in the actual data is a hotlink pointing straight at the original host (gsmarena.com, aitoolbuzz.com, etc.). An outside consumer (TechPicks) that trusted this document's example requested images from the nonexistent CDN path and got 404 on every one — **a case where a documentation defect, not a TechAPI data defect, caused a real bug**.
- **Decision**: correct the Appendix C and §6.4 examples to the actual hotlink form. From now on, response examples are sampled from actual `app/dump.py` output, or at least use only domains that exist.
- **Background 2 (TechPicks 3D viewer request)**: TechPicks requested per-device `.glb` 3D models + part nodes + camera placement metadata (2026-09-24). Actual 3D model files (scanning/modeling hundreds of devices) are outside TechAPI's sourcing policy (§9, only Wikipedia/manufacturers/CC datasets), so they are **excluded** from this decision — to be reviewed later as a separate track (research whether free/legal 3D sources exist).
- **Decision**: add only the schema fields first — `Smartphone.model_3d: dict | None` (url/version/bytes/sha256/license/attribution/parts[]/colors[]), `Smartphone.body: dict | None` (corner_radius_mm/back_color_hex/camera_layout, for 2.5D fallback rendering when there is no 3D). Both are `null` on every record — content stays empty until file sourcing is decided. `base_model_slug` already exists in the schema and is not filled (needs a separate fill job, outside this ADR).
- **Consequences**: `app/models/smartphone.py`, `app/schemas/smartphone.py`, `app/schemas/serializers.py`, SPEC §6.4 and Appendix C.
- **Follow-up (2026-09-25)**: `base_model_slug` was filled for 31,372 records (TechAPI #247), and 47 real images were backfilled from Wikipedia Commons (with `image_license`/`image_attribution`, TechAPI #246). `body` stays `null` on every record — the existing fields (`dimensions` has only height, width and depth; `cameras` has only specs) give no basis for deriving corner radius, back color or camera layout, and putting in estimates would violate the §1.6 accuracy principle, so it is not filled. It will be filled once a source (such as manufacturer drawings) exists.


### ADR-016: Google Play device list + Play Console catalog — identity enrichment and `device_catalog`

- **Date**: 2026-10-06
- **Status**: Accepted
- **Background**: every public phone dataset has been used up (no new bulk devices). We obtained Google Play's public `supported_devices.csv` (54,073 rows: brand, marketing name, codename, model number) and a Play Console device catalog export from the maintainer's developer account (25,111 devices: RAM, form factor, SoC, GPU, resolution, density, SDK list). They have no specs (battery, weight, release date).
- **Decision**:
  1. Existing records get **identity information only** (`model_numbers`, `codenames`). Existing spec values are not overwritten.
  2. New devices are not made into smartphone/tablet records; they go into `device_catalog` (no year folder). The console's minimum SDK is **not evidence for estimating** the release year (low-end devices ship with Android one or two versions old, and conversely Play sometimes drops old builds from the list) — the release year is filled only from model code rules (`release_year_source: model_code`).
  3. Values the source does not have, such as country, are not invented (brand `country` may be null, `brand/unknown/`).
  4. Matching goes through staged verification (model number → codename → normalized name → token set, family grouping, console joins with a confirmed brand, SoC equivalence classes, duplicate sweeps) and sample audits (3 rounds), and only sets with high audit precision are applied: confirmed enrichment 97%, small brands + new devices with a console row 98%. New devices from large brands, conflicts and suspected duplicates wait for review.
- **Rationale (terms)**: the Play developer distribution agreement has no confidentiality or redistribution restriction clause for console-provided information, and a repository (hossain-khan/android-device-catalog-parser) has published the same export under Apache-2.0. There is no explicit permission either, so only factual information (spec numbers) is included and the original files are not added to the repository.
- **Consequences**: TechEngine #121 (schema), TechAPI data PRs (enrichment, catalog, brands).

### ADR-017: Remove personal tokens and bot accounts from GitHub Actions; TechAPI calls TechEngine reusable workflows

- **Date**: 2026-10-29
- **Status**: Accepted
- **Background**: TechAPI workflows relayed events to TechEngine and edited the project board with `ENGINE_TOKEN` and `PROJECT_TOKEN` (the maintainer's personal PATs), and TechEngine workflows created pushes, PRs, comments and issues in TechAPI with `TECHAPI_TOKEN` (personal PAT) and `TECHENGINEBOT_TOKEN` (a separate bot account). On top of that, automatic submodule bumps in both directions turned one change into many account activities. Automation ran under human account names, so the risk of account sanctions was high.
- **Decision**:
  1. Workflows do not use PATs or bot account tokens. Each repo uses only its default `GITHUB_TOKEN`.
  2. Work that touches TechAPI runs in TechAPI and calls TechEngine workflows through `workflow_call` (TechEngine is a public repo, so it is checked out without a token). The called workflow receives the caller's `GITHUB_TOKEN`, so the results are recorded under `github-actions[bot]`.
  3. Remove cross-repo `repository_dispatch` relays and automatic submodule bumps (`notify-*`, `bump-*`).
  4. Merge `verify-status` into TechAPI `dump-develop`, and replace `dump-refresh` with a manual full regeneration in `dump-develop`. The coverage report runs once a week and updates only an issue in the TechEngine repo.
  5. Turn on cron for the scraping workflow (`weekly-data.yml`) only after verifying it with manual runs.
  6. **Exception — TechEngineBot**: the TechEngineBot account is used for two things only. (1) TechEngineBot opens PRs. A person opens them directly on the maintainer's machine with TechEngineBot's gh login (a config directory separate from the maintainer's login); commits, pushes and merges use the maintainer's account. No workflow opens or approves PRs. (2) Final check of important PRs: only when the maintainer adds the `final-check` label to a PR does `final-check.yml` run in each GetTechAPI repo (TechAPI, TechEngine, TechMachine, game-catalog, cpu-engineering-samples), leaving only one comment per PR (edited in place on reruns). The check job runs with a read-only token and no secrets, and `TECHENGINEBOT_TOKEN` (TechEngineBot's fine-grained token, Pull requests: read and write) is used only for that comment job. No workflow makes TechEngineBot act on schedule, push or PR events.
- **Revision (2026-11-01)**: TechAPI now runs PR validation directly with its own validator, so items 2, 4 and 5 are replaced by the following.
  - Delete the PR comment workflows (`techapi-pr-validation-comment`, `techapi-verify-comment`) and `refresh-data`. Make `coverage-report` manual and read-only.
  - Replace collection and verification (`weekly-ingest`, `weekly-refresh`, `verify-network`) with `ingest.yml`, `refresh.yml` and `verify-promote.yml`. They are change generators called only through `workflow_dispatch` by TechAPI `collect.yml`. The token is read-only, and local commits are uploaded as a `collect.patch` (+ `pr-body.md`, `pr.json`) artifact. When the maintainer runs TechAPI `.github/scripts/open-collect-pr.sh <run-id>` directly, it pushes a `collect/*` branch with the maintainer's own account, and TechEngineBot opens the PR. Workflows do not push, create PRs or comment; gate results (`app.validate`, `integrity_check.py --strict`) and the Tier 0 report are recorded in the PR body. Dumps are not committed. The engine that runs is the TechEngine commit that TechAPI pins as a submodule.
  - Crawlers identify themselves with a `TechEngine-*` User-Agent that does not imitate a browser. Anti-bot challenges are treated as "unknown" and are not used as grounds for `verified` promotion. Search engine result scraping (DuckDuckGo/Bing for finding GSMArena candidates) is removed.
  - Every action is a GitHub-owned action pinned to a SHA. The TechEngineBot final check (item 6) is managed on the TechAPI side.
- **Trade-offs**: collection PRs do not open automatically; TechEngineBot opens them only after the maintainer runs the helper directly. In return, checks run on that PR like any other PR, and the gate finishes in the same job before the patch is uploaded. For fork PRs the token is read-only, so results go to the Job Summary instead of a comment. Automatic Projects board field entry (`pr-metadata`) is removed in favor of the built-in GitHub Projects Auto-add.
- **Required settings**: none. Workflows do not create PRs, so "Allow GitHub Actions to create and approve pull requests" under Settings → Actions → General stays off in every repo.

### ADR-018: Photos and logos come only from Wikimedia Commons files — remove third-party hotlinks

- **Date**: 2026-10-07
- **Status**: Accepted (replaces the `image_url` description in ADR-015)
- **Background**: a copyright check on 2026-10-07 found 17,397 `image_url` values hotlinking third-party product photos without permission. That is 17,384 records, including nested copies in `raw_merged_records`.
  - By host: aitoolbuzz.com 11,871, mobiledokan.com 2,985, cdn2.gsmarena.com 2,541.
  - The site drew these photos as `<img>` on device cards, and they were also included in the CC BY-SA 4.0 static API.
  - Three brand `logo_url` values also pointed at company or shopping site CDNs.
  - Separately, the backfill tool's Wikipedia article HTML cache (`data/_verify/cache/wikipedia_html/`, 325 files, 61 MB) had been committed by mistake.
- **Decision**:
  1. `image_url` and the `images` list hold only `https://upload.wikimedia.org/wikipedia/commons/…` files. When `image_url` has a value, `image_license` and `image_attribution` are set with it.
  2. `logo_url` holds only Commons files. Both the `upload.wikimedia.org/wikipedia/commons/…` and `commons.wikimedia.org/wiki/Special:FilePath/…` forms are allowed.
  3. Values that do not fit 1 and 2 are set to `null`. `app/validate.py` enforces this rule and also checks nested `raw_merged_records`.
  4. Photos are filled only by `app/verify/wikipedia_image_backfill.py`. This tool accepts only Commons files with a free license and author attribution.
  5. Commons files with doubtful license claims are not used. For example, recent uploads of company logos as "own work" fall into this group.
  6. The site shows only Commons photos. Attribution is given as a link to the file page that states the author and license. CC licenses allow attribution in any reasonable manner for the medium, and a link is one of them (CC BY-SA 4.0 §3(a)(2)).
  7. The backfill tool's page cache (`data/_verify/cache/`) stays local only and is added to `.gitignore`.
- **Rationale**:
  - Product photos are copyrighted works, and permission was never obtained from the source sites. aitoolbuzz reposts photos from other sites.
  - Two things are riskier than the links themselves. One is that we embedded and displayed them on our site. The other is that, mixed into CC BY-SA data, they looked as if that license applied to the photos too.
  - The goal is to stop distribution. Git history is not rewritten.
- **Consequences**:
  - TechAPI #365: clear the values of 17,384 records and 3 logos, remove the cache, and add a photo clause to `data/LICENSE.md`.
  - TechAPI #366: the site.
  - This document: §6 schema comments, §9.2 source catalog, Appendix C examples.
  - Thumbnails for those records stay empty until the Commons backfill.

---

## 24. Glossary

| Term | Definition |
|---|---|
| **SoC** | System-on-Chip. A system that integrates the CPU, GPU, modem and more on one chip. The brain of a smartphone. (Snapdragon, Exynos, A18 Pro, etc.) |
| **NPU** | Neural Processing Unit. An accelerator dedicated to AI computation |
| **TOPS** | Tera Operations Per Second. An NPU performance metric |
| **Discrete GPU** | A standalone graphics card (RTX 5090, etc.). As opposed to an integrated GPU |
| **MSRP** | Manufacturer's Suggested Retail Price |
| **Slug** | A URL-friendly identifier. kebab-case such as `galaxy-s25` |
| **JSONB** | Postgres's binary JSON type. Indexable and queryable |
| **RLS** | Row Level Security. Postgres row-level permissions |
| **ORM** | Object-Relational Mapping |
| **SLO** | Service Level Objective. An operational target |
| **ADR** | Architecture Decision Record. A record of a decision |
| **MVP** | Minimum Viable Product |
| **CC-BY-SA** | Creative Commons Attribution-ShareAlike |
| **YAGNI** | You Aren't Gonna Need It. The principle of not building things in advance |
| **PR** | Pull Request |
| **CI/CD** | Continuous Integration / Continuous Deployment |

---

## 25. References

### 25.1 Inspiration

- [OpenStreetMap](https://www.openstreetmap.org) — data license
- [MusicBrainz](https://musicbrainz.org) — data model and contribution system
- [The Movie Database (TMDB)](https://www.themoviedb.org) — API design
- [Wikidata](https://www.wikidata.org) — structured data

### 25.2 Tools

- [FastAPI](https://fastapi.tiangolo.com) — backend
- [SQLModel](https://sqlmodel.tiangolo.com) — ORM
- [Supabase](https://supabase.com) — DB hosting
- [Scalar](https://scalar.com) — API docs
- [Railway](https://railway.app) / [Fly.io](https://fly.io) — deployment

### 25.3 Guides

- [REST API Design Best Practices](https://restfulapi.net)
- [Twelve-Factor App](https://12factor.net)
- [Semantic Versioning](https://semver.org)
- [Conventional Commits](https://www.conventionalcommits.org)
- [Keep a Changelog](https://keepachangelog.com)
- [Choose a License](https://choosealicense.com)

### 25.4 Recommended reading

- "Designing Data-Intensive Applications" — Martin Kleppmann
- "API Design Patterns" — JJ Geewax
- "Domain-Driven Design Distilled" — Vaughn Vernon

---

# Appendix A: Day 1 To-Do

1. [x] Create the `GetTechAPI` organization (reserved)
2. [x] Create the `[maintainer]/TechAPI` personal repo
3. [x] Codespaces setup
4. [ ] Commit this specification to the repo as `docs/SPEC.md`
5. [ ] `[maintainer]/TechAPI/projects` → New project (`TechAPI Roadmap`) + set up labels, fields and views
6. [ ] Write `.github/profile/README.md` (organization page) — placeholder until Phase 2
7. [ ] Draw the ERD on dbdiagram.io (Brand, SoC, Smartphone, GPU)
8. [ ] Create a Supabase project → run migrations once
9. [ ] Initial FastAPI setup → confirm `GET /v1/health` works
10. [ ] Write one record, `data/smartphones/galaxy-s25.json`
11. [ ] Load into the DB with `scripts/seed.py` → check `GET /v1/smartphones/galaxy-s25`
12. [ ] Set up README, LICENSE (MIT), .gitignore, .env.example

Once these 12 are done, **TechAPI is a living project**.

---

# Appendix B: Environment variable catalog

`.env.example`:

```bash
# === Database ===
DATABASE_URL=postgresql://user:pass@host:5432/dbname
DATABASE_POOL_SIZE=10

# === Supabase ===
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_KEY=eyJ...   # secret, never expose to clients

# === API ===
API_HOST=0.0.0.0
API_PORT=8000
API_ENV=development           # development | staging | production
API_BASE_URL=http://localhost:8000

# === Security ===
SECRET_KEY=...                # JWT/session (Phase 4+)
CORS_ORIGINS=http://localhost:3000,https://techpicks.app

# === Logging ===
LOG_LEVEL=INFO
SENTRY_DSN=https://...        # optional

# === External Services ===
REDIS_URL=redis://localhost:6379    # optional (Phase 2+)

# === Scoring ===
SCORING_CONFIG_PATH=./config/scoring.yaml
```

⚠️ Never commit `.env` to git. Make sure it is in `.gitignore`.

---

# Appendix C: Full API response examples

### GET `/v1/smartphones/galaxy-s25?include=soc,brand`

```json
{
  "id": 12,
  "slug": "galaxy-s25",
  "name": "Galaxy S25",
  "brand": {
    "id": 1,
    "slug": "samsung",
    "name": "Samsung",
    "country": "KR",
    "url": "/v1/brands/samsung"
  },
  "soc": {
    "id": 27,
    "slug": "snapdragon-8-elite",
    "name": "Snapdragon 8 Elite",
    "manufacturer": {
      "slug": "qualcomm",
      "name": "Qualcomm",
      "url": "/v1/brands/qualcomm"
    },
    "process_nm": 3.0,
    "gpu_name": "Adreno 830",
    "url": "/v1/socs/snapdragon-8-elite"
  },
  "release_date": "2025-01-22",
  "msrp_usd": 999,
  "ram_gb": 12,
  "storage_options_gb": [128, 256, 512],
  "display": {
    "size_inch": 6.2,
    "resolution": "3120x1440",
    "refresh_hz": 120,
    "type": "Dynamic AMOLED 2X",
    "brightness_nits": 2600,
    "ppi": 505
  },
  "cameras": [
    {
      "type": "main",
      "mp": 50,
      "aperture": 1.8,
      "ois": true,
      "sensor": "Samsung GN3"
    },
    {
      "type": "ultrawide",
      "mp": 12,
      "aperture": 2.2,
      "ois": false
    },
    {
      "type": "telephoto",
      "mp": 10,
      "aperture": 2.4,
      "ois": true,
      "optical_zoom": 3
    },
    {
      "type": "selfie",
      "mp": 12,
      "aperture": 2.2
    }
  ],
  "battery_mah": 4000,
  "charging_wired_w": 25,
  "charging_wireless_w": 15,
  "weight_g": 162.0,
  "dimensions": {
    "height_mm": 146.9,
    "width_mm": 70.5,
    "depth_mm": 7.2
  },
  "ip_rating": "IP68",
  "os": "Android",
  "os_version": "15",
  "connectivity": {
    "wifi": "Wi-Fi 7",
    "bluetooth": "5.4",
    "nfc": true,
    "usb": "USB-C 3.2"
  },
  "image_url": null,
  "model_3d": null,
  "body": null,
  "score": {
    "algorithm_version": "1.0.0",
    "overall": 87.4,
    "performance": 92.1,
    "camera": 88.5,
    "battery": 81.2,
    "display": 90.0,
    "value": 85.3
  },
  "verified": true,
  "source_urls": [
    "https://samsung.com/galaxy-s25/specs",
    "https://en.wikipedia.org/wiki/Samsung_Galaxy_S25"
  ],
  "created_at": "2025-01-25T12:00:00Z",
  "updated_at": "2025-03-10T08:30:00Z"
}
```

---

# Appendix D: Organization migration checklist

Procedure for moving `[maintainer]/TechAPI` → `GetTechAPI/techapi` when entering Phase 2.

### D.1 Before (1 day ahead)
- [ ] Commit + push all local changes
- [ ] Back up environment variables (password manager)
- [ ] List the GitHub Actions Secrets
- [ ] List external integrations (webhooks)
- [ ] Back up domain and DNS settings (if any)
- [ ] Announce the migration (to users/contributors, if any)

### D.2 Run the transfer (10 minutes)
- [ ] Open `github.com/[maintainer]/TechAPI/settings`
- [ ] (Optional) Repository name: rename `TechAPI` → `techapi`
- [ ] Danger Zone at the bottom of the page → Transfer ownership
- [ ] New owner: enter `GetTechAPI`
- [ ] Re-enter the repo name to confirm
- [ ] Click Transfer → done

### D.3 Follow-up (1 hour)
- [ ] Local: `git remote set-url origin https://github.com/GetTechAPI/techapi.git`
- [ ] Check with `git remote -v`
- [ ] Re-enter GitHub Actions Secrets (copy all of them)
- [ ] Reconfigure external integration webhooks (Discord, Slack, etc.)
- [ ] Create a new Codespace → confirm the devcontainer works
- [ ] Refresh the GitHub connection for Railway/Fly deployment secrets
- [ ] Reconfigure domain DNS / verified domain (organization settings)

### D.4 Verification (same day)
- [ ] Open the old URL → confirm it redirects to the new URL automatically
- [ ] `git clone https://github.com/GetTechAPI/techapi.git` works
- [ ] Open a new PR → CI works
- [ ] Production deployment works (`/v1/health` 200)
- [ ] DB connection works
- [ ] Sentry/monitoring reports normally

### D.5 External updates (within 1 week)
- [ ] Update every old URL in the README
- [ ] Update references in other repos
- [ ] Twitter/Bluesky profile
- [ ] Personal résumé and portfolio
- [ ] Update links in outside articles and blogs
- [ ] Package manifests (PyPI etc., Phase 4+)

### D.6 Wrap-up
- [ ] Write the full organization profile README (`.github/profile/README.md`)
- [ ] Start splitting out a second repo such as `api-data`
- [ ] Update ADR-004 to "Completed" status
- [ ] Mark spec §5.1 as "past" instead of "current"

---

**End of document**

| | |
|---|---|
| **Version** | v1.0 — Ready for implementation |
| **Next review** | When entering Phase 1 |
| **License** | CC-BY 4.0 |

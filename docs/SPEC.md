# TechAPI 프로젝트 명세서

> **Open data platform for consumer electronics specs**

| 항목 | 값 |
|---|---|
| **문서 버전** | v1.0 (Phase 0 착수 준비 완료) |
| **최종 수정** | 2026-05-26 |
| **상태** | ✅ **구현 핸드오프 준비 완료** — 모든 핵심 결정 완료 |
| **용도** | 자율 구현자(사람/도구)에게 전달되는 핸드오프 명세서 (§0.5 참조) |
| **문서 라이선스** | CC-BY 4.0 |

---

## 목차

0. 메타 정보 & 문서 사용법
0.5. **For the Implementer** ⭐
1. 개요와 비전
2. 목표 / 비목표
3. 스코프
4. 기술 아키텍처
5. 리포지토리 구조 (현재 + 목표)
6. 데이터 모델
7. API 설계
8. 점수 시스템
9. 데이터 수집 전략
10. 라이선스 정책
11. 로드맵 (Phase 0 ~ Beyond)
12. GitHub Projects 운영
13. 마이그레이션 계획 (개인 → 조직)
14. 컨벤션 (코드·네이밍·Git)
15. 테스트 전략
16. CI/CD
17. 운영·관측
18. 보안
19. 성능 목표
20. 운영 리스크 매트릭스
21. 커뮤니티·기여
22. 향후 전략
23. 의사결정 로그 (ADR)
24. 용어집
25. 참고자료

부록 A: Day 1 To-Do  
부록 B: 환경 변수 카탈로그  
부록 C: API 응답 전체 예시  
부록 D: 조직 마이그레이션 체크리스트

---

## 0. 메타 정보 & 문서 사용법

### 0.1 이 문서의 목적

이 명세서는 TechAPI 프로젝트의 **북극성(North Star)** 입니다:

- 헷갈릴 때 돌아올 곳
- 결정의 근거 보존
- 외부 기여자 온보딩 자료
- 미래의 본인을 위한 메모

### 0.2 Living Document 원칙

- 이 문서는 **고정 청사진이 아닌 진화하는 명세**
- 모든 주요 변경은 `§23 의사결정 로그`에 기록
- 분기에 한 번 전체 검토 권장
- 실제 구현과 어긋난 부분은 PR로 정정

### 0.3 표기 컨벤션

- `code`: 파일명, 명령어, 식별자
- **굵게**: 결정사항·강조
- `[ ]` / `[x]`: 미완료 / 완료
- §N.M: 다른 섹션 참조
- 🎯 향후 목표 / ✅ 합의된 결정 / ❌ 안 할 것 / 🚧 작업 중

---

## 0.5 For the Implementer

이 명세서는 **자율 구현자(사람 또는 도구)가 TechAPI를 구현할 수 있도록** 설계되었습니다. 다음 순서로 읽고 구현하세요.

### 0.5.1 읽기 순서

| 단계 | 섹션 | 목적 |
|---|---|---|
| 1 | §0.5 (이 섹션) | 구현 가이드 (지금 읽는 중) |
| 2 | §1~3 | 맥락 파악 (skim) |
| 3 | §4 | 기술 스택 확정 (정확한 버전 사용) |
| 4 | §6 | 데이터 모델 (source of truth) |
| 5 | §7 | API 설계 (정확한 엔드포인트 구현) |
| 6 | §11 Phase 0 | 현재 구현 범위 |
| 7 | §14 | 컨벤션 (모두 준수) |
| 8 | §23 | 결정 근거 (막힐 때만) |
| 9 | 부록 A, C | Day 1 To-Do, 응답 예시 |

### 0.5.2 구현 우선순위 (Phase 0)

**반드시 이 순서로:**

1. 프로젝트 스캐폴딩 (§5.3 디렉토리 구조)
2. PostgreSQL 마이그레이션 (§6 모델 기반)
3. SQLModel 모델 작성 (§6 데이터 모델)
4. FastAPI 라우터 — `brands`, `smartphones`, `socs` (§7.2)
5. 시드 데이터 입력 (`data/` 폴더, JSON 20건)
6. `scripts/seed.py` — JSON → DB
7. OpenAPI 자동 생성 (Scalar UI)
8. 테스트 작성 (§15)
9. Docker + Railway 배포 (§16)
10. Phase 0 Acceptance Criteria 검증 (§11)

### 0.5.3 절대 하지 말 것 (Don'ts)

- ❌ **§6에 없는 필드 추가하지 마세요** — 새 필드 필요하면 SPEC을 먼저 업데이트 (PR)
- ❌ **§7.2에 없는 엔드포인트 만들지 마세요** — 동일
- ❌ **시크릿·API 키 commit하지 마세요** — `.env.example`은 OK, `.env`는 X
- ❌ **TechPicks-specific 로직 넣지 마세요** — 모든 사용자에게 공평한 API (§ADR-008)
- ❌ **§14 컨벤션 어기지 마세요** — 슬러그 kebab-case, 필드 snake_case
- ❌ **임의로 라이브러리 추가하지 마세요** — §4.1 스택 우선, 추가시 ADR 신규 작성

### 0.5.4 반드시 할 것 (Do's)

- ✅ **타입 힌트 100%** — Python 코드 모든 함수에 타입 명시
- ✅ **Pydantic 입력 검증** — 모든 API 입력 자동 검증
- ✅ **테스트와 함께 작성** — 라우터 1개 만들면 테스트 1개
- ✅ **에러는 §7.5 포맷으로** — `{"error": {"code", "message", "request_id"}}`
- ✅ **컬렉션 응답은 §7.4 포맷으로** — `{count, next, previous, results}`
- ✅ **마이그레이션은 Alembic** — DB 변경은 항상 마이그레이션 파일로
- ✅ **막히면 GitHub Issue** — 결정 필요한 부분은 이슈로 명확히 질문
- ✅ **변경시 SPEC 업데이트** — 기능 추가/변경하면 이 문서도 PR

### 0.5.5 Phase 0 완료 기준 (Acceptance Criteria)

다음 **모두** 통과해야 Phase 0 완료:

- [ ] `GET /v1/health` → `200 {"status": "ok", "version": "0.1.0"}`
- [ ] `GET /v1/smartphones` → 페이지네이션 응답 (§7.4 포맷)
- [ ] `GET /v1/smartphones/{slug}` → 상세 응답 (부록 C 포맷)
- [ ] `GET /v1/socs`, `/v1/socs/{slug}` 동일
- [ ] `GET /v1/brands`, `/v1/brands/{slug}` 동일
- [ ] DB에 데이터 20건 이상 (smartphones 10+, socs 5+, brands 5+)
- [ ] OpenAPI 문서 `/docs` 또는 `/scalar` 접근 가능
- [ ] 테스트 커버리지 > 60% (`pytest --cov`)
- [ ] CI 그린 (push to main 시)
- [ ] Railway 또는 Fly.io에 배포 + HTTPS
- [ ] README에 작동하는 "Try it" 예시 (curl 한 줄)
- [ ] `docker-compose up` 한 번에 로컬 실행 가능
- [ ] `.env.example` 완비 (부록 B 참조)

### 0.5.6 막힐 때 결정 트리

```
질문: "이걸 어떻게 구현해야 하지?"
├── §6, §7에 명시되어 있나? → 그대로 구현
├── §23 ADR에 결정 근거 있나? → 따라가기
├── 컨벤션(§14)에 답 있나? → 따라가기
└── 위 모두 NO →
    ├── FastAPI 공식 권장은? → 따라가기
    └── 그래도 모르면 → GitHub Issue로 SPEC PR 요청
```

### 0.5.7 출력 형식

- **PR 제목**: Conventional Commits (§14.5) — `feat(api): add /smartphones endpoint`
- **PR 본문**: 무엇을·왜·어떻게 + 테스트 결과 스크린샷
- **커밋**: 작은 단위, 의미 있는 메시지
- **문서 업데이트**: 코드 변경 시 SPEC, README 동기화

### 0.5.8 첫 PR 권장 범위

너무 크게 잡지 말 것. 권장 첫 PR:

```
feat: project scaffolding + health endpoint

- FastAPI 초기 셋업
- /v1/health 엔드포인트
- Docker compose 로컬 환경
- 기본 테스트 1개
- README 초안
```

이게 머지된 후 → 모델 → 라우터 → 데이터 시드 → 배포 순.

---

## 1. 개요와 비전

### 1.1 한 줄 정의

> TechAPI는 다양한 앱·웹 플랫폼·AI 에이전트가 소비자 전자기기 스펙을 공통으로 활용할 수 있도록 만든 무료·공개 RESTful API. TechPicks 앱이 첫 사용자(reference consumer).

### 1.2 비전

> 개발자가 "iPhone 17 Pro의 칩 정보 가져오기" 같은 작업을 한 줄로 끝낼 수 있는 세상.
>
> 스펙 비교 앱·리뷰 사이트·가격 추적 도구·AI 에이전트·학술 연구자가 모두 같은 데이터 소스를 쓰는 세상.

### 1.3 미션

- **표준화**: 흩어진 전자기기 스펙을 일관된 구조로
- **개방**: 무료, API 키 없이 시작, 오픈소스 알고리즘
- **신뢰**: 출처 명시, 검증 가능, 버전 관리되는 데이터
- **확장 가능**: 카테고리·언어·기여자 모두 확장 가능

### 1.4 핵심 패턴

1. **오픈소스 정체성** — 코드·데이터·문서·인프라 전부 공개. 누구나 self-host 가능
2. **단순한 RESTful 구조** — 슬러그 기반 URL
3. **풍부한 관계 모델링** — 브랜드↔SoC↔스마트폰↔GPU 관계 명시
4. **다중 리포 분리** — 데이터(TechAPI) / 엔진·도구(TechEngine)
5. **정적 JSON 덤프** — 서버 의존 없이 사용 가능
6. **공식 SDK 다언어 지원** — 향후 JS/Python/Go 등

**접근 모델**: TMDB식 **무료 등록 + 토큰 발급** 채택 (§7.6 참조). 이유는 사용 추적·악용 방지·점진적 티어링.

### 1.5 운영 주체

| 항목 | 현재 | 목표 |
|---|---|---|
| **GitHub 리포** | `[메인테이너]/TechAPI` (개인 계정) | `GetTechAPI/techapi` |
| **GitHub 조직** | `GetTechAPI` 예약만 (비어있음) | 5+ 리포 보유 |
| **공식 도메인** | (없음) | `techapi.dev` |
| **첫 사용자 (Reference Consumer)** | TechPicks 앱 (별도 프로젝트) | TechPicks + 가격비교 사이트 + AI 에이전트 + 연구자 등 다중 사용자 |
| **연락처** | GitHub Issues | `team@techapi.dev` |

### 1.6 핵심 가치

- **오픈소스 우선** — 코드(MIT)·데이터(CC-BY-SA)·문서·인프라 코드 전부 공개. Self-host 가능.
- **플랫폼 사고** — TechAPI는 특정 앱의 백엔드가 아닌 다수 사용자가 공유하는 공공 인프라. TechPicks는 첫 사용자일 뿐, 마지막 사용자가 아님.
- **개발자 우선** — 소비자 UI는 TechPicks 같은 별도 프로젝트 책임. TechAPI는 API 안정성·문서 품질에 집중.
- **데이터 정확성** — 출처 명시 없는 데이터는 들이지 않음
- **장기 유지** — 빠른 출시보다 지속 가능한 운영
- **투명성** — 알고리즘·데이터 소스·결정 근거 모두 공개. 토큰 시스템 운영 통계도 공개

---

## 2. 목표 / 비목표

### 2.1 v1 Goals (Phase 0~3까지 달성)

- ✅ 누구나 무료로 사용 가능한 공개 REST API
- ✅ **다중 사용자 플랫폼** — TechPicks 외에도 다른 앱·웹·AI 에이전트가 동일하게 사용
- ✅ 스마트폰·SoC·GPU의 정확하고 구조화된 스펙
- ✅ 자체 점수 시스템 (오픈소스 알고리즘)
- ✅ 카테고리 간 관계 (스마트폰 ↔ SoC, SoC ↔ GPU)
- ✅ 라이브 API + 정적 JSON 덤프 둘 다 제공
- ✅ 영문 우선, 한국어 필드 부가 제공
- ✅ OpenAPI 자동 문서
- ✅ 안정적 버저닝 (외부 사용자의 의존성 보호)

### 2.2 장기 Goals (Phase 4+)

- 🎯 GraphQL 지원
- 🎯 다국어 필드 (en, ko, ja, zh)
- 🎯 데이터 시계열 (가격 변동, 펌웨어 업데이트 추적)
- 🎯 자체 측정 벤치마크 (가능한 카테고리만)
- 🎯 100+ 외부 기여자 커뮤니티
- 🎯 다언어 공식 SDK (JS/TS, Python, Swift, Kotlin)
- 🎯 TechPicks 외 외부 사용 사례 5+

### 2.3 Non-goals (명시적으로 안 함)

- ❌ **TechPicks 전용 기능** → API는 모든 사용자에게 공평. TechPicks-specific 로직은 TechPicks 내부에서 처리
- ❌ 가격 비교·전자상거래 → 앱 단의 책임
- ❌ 사용자 리뷰·평점 → TechAPI는 객관 데이터만
- ❌ 개인화·추천 → 앱 단
- ❌ 폐쇄형 벤치마크 점수 **재배포** → Geekbench·AnTuTu 등은 알고리즘 입력으로만 사용
- ❌ 자체 호스팅 이미지 → 제조사 자산 무단 재호스팅 안 함
- ❌ 실시간 가격 API → 별도 이커머스 API 필요한 영역
- ❌ 사용자 인증 (Phase 4 API 키 외)

---

## 3. 스코프

### 3.1 실제 카테고리와 규모 (2026-09-24 기준, ADR-014)

> 아래 표는 2026-05 최초 계획 당시 "목표"였다. 실제로는 계획보다 훨씬 큰 규모(과거 최대 111만 레코드, 2026-09-17 게임을 `game-catalog`로 분리한 뒤 약 19.1만)로 확장됐고, "2020년 이후 주요 모델만"이 아니라 1989~2026년 전 시대를 다룬다. 최신 수치는 `site/public/v1/index.json`이 정본이며 아래는 스냅샷이다.

| 카테고리 | 실제 레코드 수 | 비고 |
|---|---:|---|
| **Smartphones** | 93,396 | 전체의 대다수 |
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

게임(962,384건)은 2026-09-17 `GetTechAPI/game-catalog`로 이력 보존 분리(별도 레포, 점수·검증 대상 아님 — 별개 정체성이라는 게 분리 기준, §3.3 참고). software/websites는 한 번 분리를 검토했으나 "테크 데이터"라는 정체성이 같아 TechAPI에 유지하기로 결정(2026-09-18).

### 3.2 확장 이력 (시간순, 완료된 것)

애초 "v2+"로 미뤘던 항목 대부분이 이미 구현됐다: 태블릿·워치·PDA(모바일 기기 계열), 노트북(CPU 포함), 데스크탑 CPU, 디스크리트 GPU, 소프트웨어, 웹사이트. 아직 없는 것: 디스플레이 모듈 단독 엔티티, 카메라 센서, 무선 이어폰/헤드폰, 게이밍 콘솔, SBC — 수요가 확인되면 §22와 동일한 절차(엔진 먼저 병합 → 서브모듈 bump → 데이터 PR)로 추가.

### 3.3 절대 안 다룰 영역

- 자동차 (도메인이 너무 다름)
- 백색가전 (냉장고·세탁기)
- 산업용 장비
- 의료 기기

---

## 4. 기술 아키텍처

### 4.1 스택 결정

| 영역 | 선택 | 대안 | 선택 이유 |
|---|---|---|---|
| 백엔드 | **FastAPI** (Python 3.12) | NestJS, Spring Boot | 빠른 개발, 자동 OpenAPI, async, 학습 곡선 낮음 |
| DB | **PostgreSQL 16** (Supabase) | MySQL, MongoDB | 관계형 + JSONB, 운영 부담 적음 |
| ORM | **SQLModel** | SQLAlchemy raw, Prisma | FastAPI 친화적, Pydantic 통합 |
| 캐시 | Redis (Phase 2+) | Memcached, in-memory | 표준, 다용도 |
| 배포 | **Railway** 또는 Fly.io | AWS ECS, Render | 솔로 친화, 무료 티어 |
| 문서 | **Scalar** | Swagger UI, Redoc | 모던 UI, OpenAPI 호환 |
| 정적 데이터 | GitHub raw URLs | S3, R2 | 무료, 버전 관리, CDN |
| 이미지 | GitHub + jsDelivr | S3, R2, Cloudinary | 무료, CDN 자동 |

### 4.2 데이터 흐름

```
┌─────────────────────────┐
│   데이터 입력           │
│   (수동/스크래핑/PR)     │
└──────────┬──────────────┘
           ▼
    ┌──────────────┐
    │ PostgreSQL   │ (Supabase 호스팅)
    │ + JSONB      │
    └──────┬───────┘
           │
   ┌───────┴────────┐
   ▼                ▼
┌────────┐    ┌──────────────┐
│  API   │    │ 정적 JSON    │
│ 서버   │    │ 덤프         │
│(FastAPI)│   │(api-data 리포)│
└───┬────┘    └──────┬───────┘
    │                │
    └────────┬───────┘
             ▼
    ┌────────────────────┐
    │ 사용자             │
    │ - TechPicks 앱     │
    │ - 외부 개발자       │
    │ - 정적 사이트       │
    └────────────────────┘
```

### 4.3 시스템 컴포넌트

| 컴포넌트 | 책임 |
|---|---|
| **FastAPI 서버** | HTTP 요청 처리, 라우팅, 직렬화 |
| **SQLModel 레이어** | DB 접근, 트랜잭션 |
| **Scoring Service** | 점수 계산 (§8) |
| **Search Service** | 통합 검색 (Postgres FTS 또는 Meilisearch) |
| **Validation Service** | 입력 데이터 스키마 검증 |
| **Static Dump Generator** | DB → JSON 덤프 (GitHub Actions) |

### 4.4 인프라 의존성

| 서비스 | 목적 | 비용 |
|---|---|---|
| Supabase | PostgreSQL 호스팅 | 무료 → Pro $25/월 |
| Railway/Fly.io | API 서버 | 무료 → ~$5/월 |
| GitHub | 코드·데이터·이미지 | 무료 (공개 리포) |
| jsDelivr | 이미지 CDN | 무료 (공개 리포 자동) |
| Cloudflare | 도메인 · DNS (선택) | 무료 (DNS) + 도메인 $12/년 |

**Phase 0 총 비용**: $0/월 (도메인만 연 $12)  
**Phase 3 예상 비용**: $30~50/월

---

## 5. 리포지토리 구조

### 5.1 현재 상태 (Phase 0~1)

```
github.com/[메인테이너]/TechAPI    ← 개인 계정, 단일 리포
└── (모든 코드·데이터·문서가 여기)
```

**이유**: Codespaces 셋업·로컬 개발 환경이 이미 개인 리포에 구축되어 있어 마이그레이션 비용 회피.

### 5.2 목표 상태 (Phase 2+)

```
github.com/GetTechAPI/
├── .github          # 조직 프로필 README, 공통 워크플로
├── techapi          # 메인 API 서버 (Phase 0~1 마이그레이션)
├── api-data         # 정적 JSON 덤프 (Phase 1~2 분리)
├── images           # 제품 이미지 (Phase 2 분리)
├── techapi.dev      # 도큐먼트 사이트 (Phase 3)
├── techapi-js       # JS/TS SDK (Phase 4)
└── techapi-py       # Python SDK (Phase 4)
```

마이그레이션 트리거와 절차는 §13 참조.

### 5.3 메인 리포 내부 구조

```
techapi/
├── README.md
├── LICENSE                    # MIT
├── pyproject.toml
├── .env.example
├── .gitignore
├── .devcontainer/             # Codespaces 설정
│   └── devcontainer.json
├── .github/
│   ├── workflows/             # GitHub Actions
│   ├── ISSUE_TEMPLATE/        # 이슈 템플릿 (§12.6)
│   ├── pull_request_template.md
│   └── CODEOWNERS
├── app/
│   ├── main.py                # FastAPI 엔트리
│   ├── config.py              # 설정 (env 로드)
│   ├── database.py            # DB 연결
│   ├── dependencies.py        # FastAPI 의존성
│   ├── models/                # SQLModel
│   │   ├── brand.py
│   │   ├── smartphone.py
│   │   ├── soc.py
│   │   └── gpu.py
│   ├── routers/               # API 라우트
│   │   ├── smartphones.py
│   │   ├── socs.py
│   │   ├── gpus.py
│   │   ├── brands.py
│   │   ├── compare.py
│   │   └── search.py
│   ├── services/              # 비즈니스 로직
│   │   ├── scoring.py
│   │   ├── search.py
│   │   └── validator.py
│   └── schemas/               # Pydantic 응답 스키마
├── data/                      # 큐레이션 시드 JSON (단수 폴더명 + 브랜드 하위폴더)
│   ├── brand/                 # brand/<slug>.json (브랜드는 최상위, 하위폴더 없음)
│   ├── smartphone/<brand>/    # smartphone/samsung/galaxy-s25.json
│   ├── soc/<manufacturer>/    # soc/qualcomm/snapdragon-8-elite.json
│   ├── gpu/<manufacturer>/    # gpu/nvidia/geforce-rtx-5090.json
│   └── cpu/<manufacturer>/<year>/  # cpu/intel/2023/core-i9-14900k.json (CPU는 연도까지 분할)
│   # data/는 큐레이션(검증)된 부분집합. 자동 수집은 이 레포 밖 내부 파이프라인에서 처리
├── scripts/
│   ├── seed.py                # DB 시드 주입 (data/ 재귀 로드)
│   ├── validate.py            # 스키마 검증
│   └── dump.py                # DB → 정적 JSON 덤프
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── docs/
│   ├── SPEC.md                # 이 명세서
│   ├── API.md
│   ├── SCHEMA.md
│   ├── CONTRIBUTING.md
│   ├── CODE_OF_CONDUCT.md
│   └── decisions/             # ADR 파일들 (§23)
├── docker-compose.yml
└── Dockerfile
```

---

## 6. 데이터 모델

### 6.1 엔티티 관계도 (ERD)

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
    release_date: date | None   # None = 출시일 미상 (연도 폴더는 `unknown`)
    release_date_precision: str | None  # "day" | "month" | "year" (None = day)
    process_nm: float | None    # 3.0 (None = 미상)
    transistors_billion: float | None

    # CPU
    cpu_config: dict            # JSONB: {"performance": 2, "efficiency": 6, "clocks": [...]}

    # GPU (integrated)
    gpu_name: str | None        # "Adreno 830" (None = 미상)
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

> 칩 3종(soc, gpu, cpu)의 필수 필드도 식별·출처 정보뿐이다: `slug`, `name`, `manufacturer`, `source_urls`. 출처에 없는 스펙은 null로 둔다: 세 종 모두 `release_date`, SoC는 `process_nm`, `gpu_name`, GPU는 `architecture`, `memory_gb`, `memory_type`, `memory_bus_bit`, `base_clock_mhz`, `boost_clock_mhz`, `tdp_w`, `pcie_version`, CPU는 `segment`, `architecture`, `cores`, `threads`. 값이 있으면 기존 규칙대로 검증한다. `release_date`가 null인 칩은 연도 폴더 자리에 `unknown`을 쓴다: `soc/<manufacturer>/unknown/<slug>.json`, `cpu/<manufacturer>/unknown/<세그먼트 폴더>/<slug>.json`, `gpu/<manufacturer>/unknown/<세그먼트 폴더>/<slug>.json`. CPU·GPU의 연도 폴더는 `release_date`의 연도와 같아야 한다. `segment`가 null인 CPU는 `cpu/<manufacturer>/<year>/unknown/<slug>.json`에 둔다. CPU·GPU의 `tdp_w`는 소수 와트(4.5, 0.65)를 허용한다. 값이 없는 칩은 해당 입력 없이 점수를 계산한다(출시일이 없으면 세대 구간·백분위 없음). 칩의 `release_date`는 항상 `YYYY-MM-DD`이고, 출처가 연월이나 연도까지만 밝히면 모르는 부분을 `01`로 채운 뒤 선택 필드 `release_date_precision`(`day` | `month` | `year`, 없거나 null이면 `day`)으로 표시한다: `month`는 `-01`, `year`는 `-01-01`로 끝나야 하고 `release_date`가 null이면 쓸 수 없다. 상세 응답에 그대로 내보내며 정렬·연도 폴더·점수에는 영향이 없다.

### 6.4 Smartphone
```python
class Smartphone:
    id: int
    slug: str                   # "galaxy-s25"
    name: str                   # "Galaxy S25"
    brand_id: int               # FK → Brand
    soc_id: int | None          # FK → SoC (None = 칩셋 미상)

    release_date: date | None   # None = 출시일 미상 (연도 폴더는 `unknown`)
    msrp_usd: int | None

    # Memory
    ram_gb: float | None        # None = 미상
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
    os: str | None              # "Android" | "iOS" (None = 미상)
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

> 기기 6종(smartphone, tablet, watch, pda, laptop, monitor)의 필수 필드는 식별·출처 정보뿐이다(`slug`, `name`, `brand`, `source_urls`, `verified`). 출처에 없는 스펙은 지어내지 않고 null로 둔다: `release_date`, `ram_gb`, `os`, 모니터는 `size_inch`, `resolution`. 값이 있으면 기존 규칙대로 검증한다. 연도 폴더는 `release_date`의 연도와 같아야 하고, `release_date`가 null이면 `unknown`이어야 한다(`smartphone/<brand>/unknown/<slug>.json`). 목록을 날짜로 정렬하면 값이 없는 레코드는 항상 마지막에 온다. 노트북의 `ram_gb`는 소수를 허용하고 범위는 0.0001~256(구형 휴대용 컴퓨터의 256 KB = 0.000256), `weight_g` 범위는 300~10000이다. 태블릿·워치·PDA의 `ram_gb` 범위는 0.0001~64이다.

### 6.5 Discrete GPU
```python
class DiscreteGPU:
    id: int
    slug: str                   # "rtx-5090"
    name: str                   # "GeForce RTX 5090"
    manufacturer_id: int        # FK → Brand
    architecture: str | None    # "Blackwell" (None = 미상, 아래 메모리·클럭·전력도 동일)
    release_date: date | None   # None = 출시일 미상 (연도 폴더는 `unknown`)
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
    tdp_w: float | None         # 소수 와트 허용
    pcie_version: str | None

    # Benchmarks (open licenses only)
    blender_score: float | None
    timespy_score: int | None   # 자체 측정시만

    # Meta
    verified: bool = False
    source_urls: list[str]
```

### 6.6 부가 테이블

| 테이블 | 용도 |
|---|---|
| `categories` | 카테고리 메타 (smartphone, soc, gpu...) |
| `benchmarks` | 벤치마크 정의 (이름, max_score, 라이선스, source) |
| `benchmark_results` | 벤치마크 결과 (entity_id, benchmark_id, score, source_url) |
| `score_versions` | 점수 알고리즘 버전 트래킹 |
| `audit_log` | 데이터 변경 이력 |

### 6.7 CPU (데스크탑/랩탑 프로세서)

> 추가 결정: ADR-011 참조. v1 원안에는 없었으나 메인테이너 요청으로 추가. 모바일 `SoC`와 구분되는 별도 엔티티. 인텔 Core / AMD Ryzen 등.

```python
class CPU:
    id: int
    slug: str                   # "core-i9-14900k"
    name: str                   # "Core i9-14900K"
    manufacturer_id: int        # FK → Brand (intel, amd)
    release_date: date | None   # None = 출시일 미상 (연도 폴더는 `unknown`)
    segment: str | None         # "desktop" | "laptop" | "hedt" | "server" (None = 미상, 폴더는 `unknown`)
    architecture: str | None    # "Raptor Lake", "Zen 4"
    socket: str | None          # "LGA1700", "AM5"
    socket_slug: str | None     # 소켓 slug (None = 연결 없음), `socket` 문자열은 출처 표기 그대로 둔다
    process_node: str | None    # "Intel 7", "TSMC N4" (CPU 공정명은 단일 nm float로 환원 어려움)

    cores: int | None
    threads: int | None
    p_cores: int | None
    e_cores: int | None

    base_clock_ghz: float | None
    boost_clock_ghz: float | None
    l3_cache_mb: float | None
    tdp_w: float | None         # base power (PBP/TDP), 소수 와트 허용 (4.5, 0.65)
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

> CPU 소켓과 메인보드 칩셋. 점수 없음. 경로는 `socket/<slug>.json`(평면, 제조사 폴더 없음)과 `chipset/<manufacturer>/<slug>.json`(폴더 = `manufacturer`). API는 `/v1/sockets`, `/v1/chipsets`(목록 `?manufacturer=`, `?sort=name|release_date`, 상세 `/{slug}`).

```python
class Socket:
    id: int
    slug: str                   # "lga1700"
    name: str                   # "LGA 1700"
    manufacturer_id: int | None # FK → Brand (None = 특정 제조사 소유가 아닌 소켓)
    aliases: list[str]          # ["Socket V"]
    release_date: str | None    # "YYYY" | "YYYY-MM" | "YYYY-MM-DD", 적힌 그대로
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
    release_date: str | None    # "YYYY" | "YYYY-MM" | "YYYY-MM-DD", 적힌 그대로
    sockets: list[str]          # 소켓 slug 목록 (빈 목록 = 미상), 응답에서는 소켓 참조로 펼친다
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

> 필수 필드: 소켓은 `slug`, `name`, `verified`, `source_urls`, 칩셋은 여기에 `manufacturer`를 더한다. `manufacturer`가 있으면 brand에 존재해야 하고, 칩셋의 `sockets` 항목은 모두 socket에 존재해야 한다. CPU의 선택 필드 `socket_slug`도 값이 있으면 socket에 존재해야 한다. `release_date`는 이 두 카테고리에서만 연도·연월까지 허용한다(다른 카테고리는 `YYYY-MM-DD`). `integrity_check.py`는 소켓끼리, 같은 제조사의 칩셋끼리 slug 중복·정규화한 이름 중복·다른 레코드의 이름이나 slug와 같은 alias를 hard anomaly로 잡는다. 데이터 폴더가 아직 없어도 두 컬렉션은 빈 목록으로 동작한다.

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

## 7. API 설계

### 7.1 베이스 URL

| 환경 | URL |
|---|---|
| 프로덕션 | `https://api.techapi.dev/v1/` (목표) |
| 스테이징 | `https://staging.api.techapi.dev/v1/` |
| 로컬 | `http://localhost:8000/v1/` |
| 정적 덤프 | `https://raw.githubusercontent.com/GetTechAPI/api-data/main/` |

### 7.2 엔드포인트 전체

#### 리소스
| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | `/smartphones` | 리스트 (페이지네이션) |
| GET | `/smartphones/{slug}` | 상세 |
| GET | `/smartphones/{slug}/score` | 점수만 |
| GET | `/socs` | 리스트 |
| GET | `/socs/{slug}` | 상세 |
| GET | `/socs/{slug}/smartphones` | 이 SoC를 쓰는 폰 |
| GET | `/gpus` | 리스트 |
| GET | `/gpus/{slug}` | 상세 |
| GET | `/cpus` | 리스트 (`?segment=desktop\|laptop`, `?socket_slug=am5`) |
| GET | `/cpus/{slug}` | 상세 |
| GET | `/brands` | 리스트 |
| GET | `/brands/{slug}` | 상세 |
| GET | `/brands/{slug}/smartphones` | 이 브랜드의 폰 |

#### 운영
| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | `/compare?items=a,b,c` | 비교 |
| GET | `/search?q=...` | 통합 검색 |
| GET | `/categories` | 카테고리 목록 |
| GET | `/health` | 헬스체크 |
| GET | `/version` | API 버전, 점수 알고리즘 버전 |

### 7.3 쿼리 파라미터 컨벤션

```
?limit=20              # 페이지 크기 (기본 20, 최대 100)
?offset=40             # 오프셋
?cursor=...            # 커서 페이지네이션 (큰 컬렉션)
?sort=-release_date    # 정렬 ('-' 접두사 = 내림차순)
?brand=samsung         # 필터
?soc=snapdragon-8-elite # 필터
?include=soc,brand     # 관련 리소스 임베드
?fields=id,name,slug   # 응답 필드 선택 (sparse fieldset)
?lang=ko               # 다국어 필드 (en 기본)
```

### 7.4 응답 포맷 (성공)

**리스트:**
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

**상세**: 부록 C 참조.

### 7.5 에러 응답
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

| HTTP | code | 의미 |
|---|---|---|
| 400 | `INVALID_REQUEST` | 잘못된 쿼리 |
| 401 | `UNAUTHORIZED` | API 키 누락 (Phase 4+) |
| 403 | `FORBIDDEN` | API 키 권한 부족 |
| 404 | `NOT_FOUND` | 리소스 없음 |
| 422 | `VALIDATION_ERROR` | 파라미터 검증 실패 |
| 429 | `RATE_LIMIT_EXCEEDED` | 레이트 리밋 초과 |
| 500 | `INTERNAL_ERROR` | 서버 오류 |
| 503 | `SERVICE_UNAVAILABLE` | 일시적 장애 |

### 7.6 인증 & 레이트 리밋 (TMDB 모델)

TechAPI는 **오픈소스 + 무료 등록 필수** 모델 채택 (TMDB 방식). 완전 익명 접근은 비채택.

**왜 TMDB식인가:**
- 사용 추적 (누가 뭘 쓰는지 파악 → 데이터 우선순위 결정)
- 악용 방지 (남용 시 토큰만 차단)
- 점진적 티어링 가능 (Free → Hobby → Commercial)
- 사용자와 직접 관계 구축
- **코드는 100% 오픈소스 → 부담스러우면 self-host 가능**

#### 토큰 발급 절차

```
1. techapi.dev/signup
   ↓ (이메일 또는 GitHub OAuth)
2. 대시보드에서 토큰 발급
   ↓
3. 모든 요청에 인증 헤더
   Authorization: Bearer tk_live_abc123...
   또는
   ?api_key=tk_live_abc123...
```

#### 티어 구조

| 티어 | 요금 | 분당 | 일일 | 용도 |
|---|---|---|---|---|
| **Free** | 무료 | 60 req/min | 10,000 req/day | 개인·학습·취미 |
| **Hobby** | 무료* | 120 req/min | 50,000 req/day | 사이드 프로젝트·작은 앱 |
| **Open Source** | 무료** | 600 req/min | 무제한 | 검증된 OSS 프로젝트 |
| **Commercial** | $19/월 (Phase 5+) | 1,000 req/min | 무제한 | 상업 앱·서비스 |
| **Self-host** | 무료 | 본인 인프라 | 본인 한도 | 자체 호스팅 |

\* **Hobby**: PR 1개 머지 또는 데이터 5건 기여 시 자동 승급  
\** **Open Source**: 공개 리포 + 적극적 유지보수 확인 후 수동 승급

#### Phase별 도입 일정

| Phase | 인증 정책 |
|---|---|
| 0 (MVP) | 인증 없음 (본인만 테스트) |
| **1** | **토큰 발급 시스템 도입** ⭐ Free 티어만 |
| 2 | Hobby 티어 추가, 자동 승급 로직 |
| 3 | 대시보드 + 통계 |
| 4 | Open Source 티어 |
| 5+ | Commercial 티어 (지속 가능 운영 자금 확보 시) |

#### 응답 헤더

```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 47
X-RateLimit-Reset: 1716800000
X-Daily-Quota-Limit: 10000
X-Daily-Quota-Remaining: 9523
X-Tier: free
```

#### 토큰 보안

- 발급 시 **1회만 전체 표시**, 이후 prefix만 (`tk_live_abc...`)
- 회전 지원 (옛 토큰 24시간 grace period)
- 토큰별 사용량·로그 대시보드 (Phase 3+)
- IP allowlist 옵션 (Commercial 이상, Phase 5+)
- 의심 활동 감지 시 자동 일시 정지

#### 토큰 형식

```
tk_live_{32자 랜덤}    # 프로덕션
tk_test_{32자 랜덤}    # 테스트 (Phase 4+, 더 낮은 한도)
```

#### Self-hosting 경로 (오픈소스 보장)

토큰 시스템 자체가 부담스러운 사용자를 위해:
- 코드 전체 MIT 라이선스 → 자체 인스턴스 배포 가능
- 정적 JSON 덤프 제공 → 토큰 없이 데이터만 받기 가능
- Docker 이미지 + 배포 가이드 (`docs/SELF_HOSTING.md`)
- 자체 인스턴스에서는 인증 끄거나 자체 토큰 시스템 운영 가능

**오픈소스 정신과 TMDB식 운영 책임의 균형점.**

### 7.7 버저닝 정책

- **URL 버저닝**: `/v1/`, `/v2/`
- v1 → v2 전환 시 v1은 **최소 12개월 병행 운영**
- Breaking change 정의:
  - 필드 제거·이름 변경·타입 변경
  - 엔드포인트 제거
  - 응답 구조 재편
- Non-breaking (마이너 업데이트):
  - 새 필드 추가 (nullable)
  - 새 엔드포인트
  - 새 쿼리 파라미터
- 변경 발표: `/version` 엔드포인트 + GitHub release notes + 문서 업데이트

---

## 8. 점수 시스템

### 8.1 카테고리

| 점수 | 입력 데이터 |
|---|---|
| **Performance** | CPU·GPU·RAM 벤치마크 |
| **Camera** | 메인·울트라와이드·텔레포토 스펙 + DXO 등 |
| **Battery** | 용량 + 충전 속도 + 효율 (SoC nm) |
| **Display** | 해상도 + 주사율 + 밝기 + 패널 타입 |
| **Value** | 종합 점수 / MSRP |

### 8.2 계산 원칙

- 모든 점수는 **0~100 스케일**
- 알고리즘은 **오픈소스** (`app/services/scoring.py`)
- 가중치는 외부화 (`config/scoring.yaml`)
- 점수에 `algorithm_version` 부착 → 변경 추적 가능
- 입력 데이터 누락 시 **null** 반환 (0이 아님)

### 8.3 알고리즘 예시 (Performance)
```python
performance = (
    geekbench_single_normalized * 0.25 +
    geekbench_multi_normalized  * 0.30 +
    gpu_score_normalized        * 0.30 +
    ram_factor                  * 0.15
)
```

### 8.4 정규화 방식

- **Min-Max**: 각 카테고리 내 최고/최저로 0~100
- 매년 재정규화 (새 모델 출시로 천장 변동)
- 옛 데이터의 점수도 재계산되어 일관성 유지

### 8.5 비공개 데이터 처리

| 소스 | 라이선스 | 처리 |
|---|---|---|
| Geekbench Browser | 비공개 | 수치만 보존, 알고리즘 입력으로 사용, 재배포 안 함 |
| AnTuTu | 비공개 | 동일 |
| 3DMark | 비공개 | 동일 |
| Blender Open Data | CC-BY-SA | 자유 사용·재배포 가능 |
| Phoronix Test Suite | 오픈소스 | 자유 사용 |
| 자체 측정 | TechAPI 소유 | `verified_by_techapi: true` 표시 |

### 8.6 알고리즘 버저닝

```
algorithm_version: "1.2.0"
- 1.0.0: 초기 출시 (Phase 1)
- 1.1.0: Display 점수 추가 (Phase 2)
- 1.2.0: 가중치 재조정 (Phase 3)
```

옛 점수는 archive로 보관 가능.

---

## 9. 데이터 수집 전략

### 9.1 Phase별 접근

| Phase | 방식 | 목표 수 |
|---|---|---|
| 0 | 수동 JSON 입력 | 20~50 |
| 1 | 수동 + Directus/NocoDB 어드민 UI | 50~500 |
| 2 | 스크래핑 파이프라인 + 사람 검토 | 500~2000 |
| 3 | 자동화 + 기여자 PR | 2000+ |

### 9.2 데이터 소스 카탈로그

| 소스 | 라이선스 | 신뢰도 | 사용 가능 여부 |
|---|---|---|---|
| **제조사 공식 스펙시트** | 사실 데이터 | ⭐⭐⭐⭐⭐ | ✅ |
| **Wikipedia** | CC-BY-SA | ⭐⭐⭐⭐ | ✅ (출처 표기) |
| **Wikidata** | CC0 | ⭐⭐⭐⭐ | ✅ |
| **GSMArena** | ToS 제한 | ⭐⭐⭐⭐⭐ | ⚠️ 인용 정정 전용(ADR-013) — 대량 스펙 추출 금지 |
| **PhoneDB.net** | ToS 명시 없음, robots.txt 허용적 | ⭐⭐⭐⭐ | ⚠️ 인용 정정 전용(ADR-013) — 대량 스펙 추출 금지 |
| **NanoReview** | 비공개 | ⭐⭐⭐⭐ | ⚠️ 비교만, 데이터 추출 금지 |
| **DeviceSpecifications** | ToS 제한 | ⭐⭐⭐⭐ | ⚠️ 참조용, 보류(ADR-013 범위 아님) |
| **TechPowerUp (GPU)** | 비공개 | ⭐⭐⭐⭐⭐ | ⚠️ 참조용 |
| **Blender Open Data** | CC-BY-SA | ⭐⭐⭐⭐ | ✅ |
| **Google Play `supported_devices.csv`** | 공개 파일, 라이선스 표기 없음 | ⭐⭐⭐⭐ (식별 정보) | ✅ 식별 정보 전용(ADR-016) — 브랜드·판매명·코드명·모델 번호만, 스펙 필드 없음 |
| **Google Play Console 기기 카탈로그 내보내기** | 개발자 계정 내보내기, 배포 계약상 기밀·재배포 제한 조항 없음 | ⭐⭐⭐⭐ | ✅ `device_catalog` 한정(ADR-016) — RAM·SoC·GPU·해상도·밀도·SDK 범위만, 출시일로 쓰지 않음 |
| **Wikimedia Commons (사진·로고)** | 파일별 자유 라이선스(CC BY/BY-SA, CC0, PD) | — | ✅ `image_url`·`logo_url` 한정(ADR-018) — 파일별 라이선스·저작자 저장, 다른 이미지 호스트 금지 |
| **사용자 제출 PR** | 기여자 라이선스 | 가변 | ✅ (검증 필수) |

### 9.3 검증 절차

```
1. 데이터 입력/제출
   ↓
2. scripts/validate.py 자동 검증
   - 스키마 일치
   - 필수 필드
   - 단위·범위 체크 (RAM 0~64GB, 무게 0~500g 등)
   ↓
3. 사람 리뷰 (PR 또는 어드민)
   - 출처 URL 최소 1개
   - 크로스 체크 (다른 소스와 비교)
   ↓
4. 머지 → verified: true
   ↓
5. 자동 덤프 생성 → api-data 리포
```

### 9.4 기여자 데이터 받기 (Phase 1+)

- `data_addition` 이슈 템플릿으로 요청 받기
- PR로 JSON 직접 제출 가능
- 검증 자동화 → 사람 리뷰
- 머지 시 `CONTRIBUTORS.md`에 기록

---

## 10. 라이선스 정책

| 자산 | 라이선스 | 이유 |
|---|---|---|
| 코드 (techapi, SDK) | **MIT** | 가장 관대, 상업 사용 허용 |
| 데이터 (api-data) | **CC-BY-SA 4.0** | OpenStreetMap·MusicBrainz 모델, 데이터 생태계 보호 |
| 이미지 (`image_url`, `images`, `logo_url`) | 파일별 Commons 라이선스 | Wikimedia Commons 파일만, 저작자·라이선스 표기 (ADR-018) |
| 문서 (docs) | **CC-BY 4.0** | 출처만 표기하면 자유 |
| 점수 알고리즘 | MIT (코드의 일부) | 검증 가능성을 위한 공개 |

### 10.1 데이터 라이선스 (CC-BY-SA) 의미

사용자는:
- ✅ 자유 사용·복제·배포·수정
- ✅ 상업 이용
- ⚠️ **저작자 표기** 필요 ("Data from TechAPI")
- ⚠️ **동일 조건 변경 허락** (파생물도 CC-BY-SA)

이게 데이터 생태계 보호 모델. OpenStreetMap이 동일.

---

## 11. 로드맵

### Phase 0 — MVP (1~2주) 🚧

- [x] GetTechAPI 조직 생성 (현재 비어있음, 예약 namespace)
- [x] 개인 계정에 TechAPI 리포 생성
- [x] Codespaces 셋업
- [ ] GitHub Project 보드 셋업 (리포 단위, `TechAPI Roadmap`)
- [ ] 명세서 (이 문서) 커밋
- [ ] FastAPI 초기 셋업
- [ ] Supabase Postgres 연결
- [ ] 4개 테이블 마이그레이션 (brands, smartphones, socs, gpus)
- [ ] 수동 시드 데이터 20건
- [ ] `/v1/smartphones`, `/v1/socs` 엔드포인트
- [ ] Scalar 자동 문서
- [ ] Railway 또는 Fly.io 배포
- [ ] **마일스톤: v0.1.0 - MVP**

### Phase 1 — 데이터 확장 + 토큰 시스템 (2~3주)

- [ ] 데이터 100건 돌파
- [ ] 점수 시스템 v1
- [ ] `/v1/compare`, `/v1/search` 엔드포인트
- [ ] **토큰 발급 시스템** ⭐ — 가입·로그인·토큰 생성
- [ ] **레이트 리밋 미들웨어** — Free 티어 (60/min, 10K/day)
- [ ] CONTRIBUTING.md, CODE_OF_CONDUCT.md
- [ ] Self-hosting 가이드 (`docs/SELF_HOSTING.md`)
- [ ] 첫 외부 기여자 모집
- [ ] **마일스톤: v0.2.0 - Data Expansion + Auth**

**Phase 1 Acceptance Criteria:**
- [ ] DB 데이터 ≥ 100건 (smartphones 50+, socs 30+, gpus 20+)
- [ ] `/v1/compare?items=a,b,c` 정상 동작 + 점수 차이 표시
- [ ] `/v1/search?q=...` 검색 정확도 80%+ (수동 평가 10건)
- [ ] 가입 → 토큰 발급 → API 호출 end-to-end 동작
- [ ] 레이트 리밋 초과 시 `429` + 정확한 헤더 반환
- [ ] 점수 알고리즘 문서화 (`app/services/scoring.py` 주석 + `docs/SCORING.md`)
- [ ] Self-host 가이드로 다른 사람이 30분 안에 로컬 실행 가능
- [ ] 테스트 커버리지 > 75%

### Phase 2 — 자동화 + 분리 (1~2개월)

- [ ] **조직 마이그레이션 트리거**: 두 번째 리포 필요 시점
- [ ] `api-data` 리포 분리 → 조직으로 이동
- [ ] `images` 리포 분리 → 조직으로 이동
- [ ] 메인 리포 `techapi` 조직으로 이전 (§13 마이그레이션)
- [ ] 스크래핑 파이프라인 구축
- [ ] GitHub Actions로 정적 덤프 자동 빌드
- [ ] 데이터 500건 돌파
- [ ] **마일스톤: v0.3.0 - Automation**

### Phase 3 — 문서화·브랜딩 (1개월)

- [ ] `techapi.dev` 도메인 확보
- [ ] 도큐먼트 사이트 (`techapi.dev` 리포)
- [ ] 조직 verified 배지
- [ ] API 키 시스템 (선택)
- [ ] 레이트 리밋 적용
- [ ] **마일스톤: v0.4.0 - Docs & Branding**

### Phase 4 — SDK·생태계 (3개월~)

- [ ] `techapi-js` SDK
- [ ] `techapi-py` SDK
- [ ] TechPicks 앱에서 자체 API → TechAPI로 마이그레이션
- [ ] GitHub stars 100+
- [ ] **마일스톤: v1.0.0 - Public Launch**

### Phase 5+ — 장기 (1년 이후)

- [ ] GraphQL 엔드포인트
- [ ] 다국어 필드 (ko, ja, zh)
- [ ] 시계열 데이터 (가격, 펌웨어)
- [ ] 자체 측정 벤치마크
- [ ] 다언어 공식 SDK (Swift, Kotlin)
- [ ] 외부 사용 사례 5+
- [ ] 카테고리 확장 (태블릿, 노트북, CPU)
- [ ] **마일스톤: v2.0.0**

---

## 12. GitHub Projects 운영

### 12.1 프로젝트 설정

**현재 (Phase 0~1):**
- **위치**: `github.com/[메인테이너]/TechAPI/projects` (리포 단위)
- **이름**: `TechAPI Roadmap`
- **이유**: 리포가 1개라 조직 단위 무의미

**목표 (Phase 2+):**
- **위치**: `github.com/orgs/GetTechAPI/projects`
- **범위**: 조직 전체
- **이전 시점**: `api-data` 분리할 때 (§13 트리거 참조)

### 12.2 상태 (Status) 컬럼

| 상태 | 의미 |
|---|---|
| 📋 Backlog | 아이디어 단계, 우선순위 미정 |
| 🎯 Ready | 다음 작업 준비 완료 (스펙 명확, 의존성 해결) |
| 🚧 In Progress | 진행 중 |
| 👀 In Review | PR 올라가 리뷰/테스트 중 |
| ✅ Done | 완료 |

### 12.3 커스텀 필드

| 필드 | 옵션 |
|---|---|
| **Phase** | Phase 0 · 1 · 2 · 3 · 4 · 5+ (명세서 §11과 연동) |
| **Priority** | P0 (긴급) · P1 (높음) · P2 (보통) · P3 (낮음) |
| **Category** | Backend · Data · Docs · Infra · Design · Community |
| **Size** | XS (1h) · S (반나절) · M (하루) · L (며칠) · XL (한 주+) |
| **Repo** | GitHub 자동 인식 (조직 이전 후 의미 있어짐) |

### 12.4 뷰 구성

| 뷰 이름 | 타입 | 용도 |
|---|---|---|
| **Current Sprint** | Board | Ready/In Progress/In Review만 |
| **Roadmap** | Roadmap | Phase별 타임라인 |
| **Backlog** | Table | 아이디어·우선순위 |
| **By Phase** | Board (group by Phase) | Phase별 진행도 |
| **Data Tasks** | Table (filter: Category=Data) | 데이터 작업 |
| **Bug Triage** | Table (filter: type=bug) | 버그만 |

### 12.5 이슈 라벨

```
type:bug           type:feature        type:docs
type:data          type:infra          type:refactor

priority:critical  priority:high       priority:medium

status:blocked     status:needs-info   status:good-first-issue

data:missing       data:incorrect      data:outdated
```

색상: type=파랑 / priority=빨강 / status=노랑 / data=보라

### 12.6 이슈 템플릿

`techapi/.github/ISSUE_TEMPLATE/` 안에 4종 YAML:

1. `bug_report.yml` — 버그 신고
2. `feature_request.yml` — 기능 제안
3. `data_addition.yml` — 새 기기/칩/GPU 추가 요청
4. `data_correction.yml` — 기존 데이터 정정

### 12.7 마일스톤

- `v0.1.0 - MVP` (Phase 0)
- `v0.2.0 - Data Expansion` (Phase 1)
- `v0.3.0 - Automation` (Phase 2)
- `v0.4.0 - Docs & Branding` (Phase 3)
- `v1.0.0 - Public Launch` (Phase 4)
- `v2.0.0` (Phase 5+)

### 12.8 자동화

**GitHub Project 내장**:
- 이슈 생성 → Backlog 자동 추가
- PR 링크 → In Review 이동
- PR 머지 → Done
- 이슈 close → Done

**GitHub Actions 추가**:
- `data_addition` 라벨 PR → `validate.py` 실행
- 매주 월요일 → 30일 넘은 Backlog에 `stale` 라벨
- 머지 → `api-data` 정적 JSON 자동 생성

### 12.9 운영 규칙

- 하나의 이슈 = 하나의 작업
- Size XL은 sub-issues로 쪼개기
- P0는 24시간 안에 응답
- `good-first-issue`는 Phase 1부터
- 데이터 추가 PR은 1주 안에 리뷰

### 12.10 Day 1 셋업

1. `github.com/[메인테이너]/TechAPI/projects/new`
2. 템플릿 "Roadmap" 또는 "Team planning"
3. Status 5개 컬럼
4. 커스텀 필드 4개
5. 뷰 6개
6. `.github/ISSUE_TEMPLATE/` 템플릿 4종
7. 라벨 일괄 생성 (`gh label create`)
8. 마일스톤 5~6개
9. 자동화 활성화

---

## 13. 마이그레이션 계획 (개인 → 조직)

### 13.1 왜 미래에 옮기는가

| 이유 | 영향 |
|---|---|
| 두 번째 리포 필요 (`api-data` 등) | 단일 namespace 필요 |
| 브랜드 일관성 (`GetTechAPI/techapi`) | 외부 신뢰도 ↑ |
| 외부 기여자 onboarding | 조직 단위 프로젝트 보드 활용 |
| 도메인 verified 배지 | 사기 방지, 신뢰도 |
| 협업자 추가 | 권한 관리 편리 |

### 13.2 마이그레이션 트리거 (이 중 하나 발생 시)

- 🎯 두 번째 리포를 만들 필요가 생김 (`api-data` 분리)
- 🎯 외부 기여자 첫 PR 도착
- 🎯 GitHub stars 50+ 돌파
- 🎯 도메인 `techapi.dev` 확보 + DNS 연결
- 🎯 협업자 2명 이상 추가 필요
- 🎯 Phase 2 진입

### 13.3 마이그레이션 영향 분석

| 항목 | 영향 | 처리 |
|---|---|---|
| **Git 히스토리** | 100% 보존 | 자동 |
| **이슈·PR·별·포크** | 100% 보존 | 자동 |
| **옛 URL** | 자동 리다이렉트 (영구) | 자동 |
| **Codespaces** | 기존 인스턴스 계속 동작, 신규는 새 위치 | 마이그레이션 후 새로 생성 |
| **`.devcontainer`** | 리포 따라 이동 | 자동 |
| **GitHub Actions** | 자동 이동, 시크릿은 재설정 | 시크릿 재입력 필요 |
| **로컬 `git remote`** | 수동 업데이트 권장 | `git remote set-url origin` |
| **외부 링크 (README, 트위터)** | 리다이렉트되지만 업데이트 권장 | 수동 |
| **CI/CD 외부 통합** | Webhooks 자동 이동, 일부 토큰 재발급 | 재확인 |
| **도메인 verification** | 새로 설정 | 도메인 보유시 |

### 13.4 마이그레이션 절차 (5단계)

상세 체크리스트는 **부록 D** 참조.

```
1. 사전 준비
   - 로컬 작업 commit & push
   - 외부 의존 (시크릿, webhooks) 목록화
   - 마이그레이션 알림 (있다면 사용자에게)

2. Transfer 실행
   - Settings → Danger Zone → Transfer ownership
   - New owner: GetTechAPI
   - 확인용 리포명 재입력

3. 이름 정리 (선택)
   - TechAPI → techapi (소문자) rename
   - URL 컨벤션 일치

4. 사후 정리
   - 로컬 git remote 업데이트
   - Actions 시크릿 재입력
   - Codespaces 신규 생성
   - 외부 링크 업데이트
   - 조직 프로필 README 작성

5. 검증
   - 옛 URL → 새 URL 리다이렉트 확인
   - CI/CD 정상 동작
   - 배포 파이프라인 정상
   - DB 연결 정상
```

### 13.5 롤백 계획

마이그레이션 후 문제 발생 시:

1. **Transfer 되돌리기**: 같은 절차로 다시 본인 계정으로 transfer 가능
2. **이름 되돌리기**: rename 다시
3. **시크릿 복구**: 백업해둔 .env 또는 password manager에서

마이그레이션 전 백업할 것:
- [ ] 모든 환경 변수 (.env)
- [ ] GitHub Actions secrets 목록
- [ ] 외부 통합 토큰
- [ ] 도메인 DNS 설정 (있다면)

### 13.6 마이그레이션 후 첫 주 체크

- [ ] 옛 URL → 새 URL 리다이렉트 (브라우저 직접 확인)
- [ ] `git clone` 새 URL로 정상 동작
- [ ] CI/CD 모든 파이프라인 그린
- [ ] Codespace 신규 생성 → 정상 부팅
- [ ] API 프로덕션 배포 정상
- [ ] 도메인 DNS 정상 (해당 시)
- [ ] README, 트위터, 이력서 등 외부 링크 업데이트
- [ ] 옛 위치 다른 사람이 `TechAPI` 이름 못 만들도록 placeholder 리포 만들지 않음 (리다이렉트 유지)

---

## 14. 컨벤션

### 14.1 슬러그

- **kebab-case 소문자**
- 영문 + 숫자 + 하이픈만
- 모델명 그대로: `galaxy-s25-ultra`, `snapdragon-8-elite`

### 14.2 날짜·시간

- ISO 8601 (`2025-01-22`)
- UTC 기준
- 시각 포함시 `2025-01-22T10:30:00Z`

### 14.3 단위

| 항목 | 단위 |
|---|---|
| 메모리·스토리지 | GB |
| 디스플레이 | inch |
| 무게 | gram |
| 전력 | Watt |
| 클럭 | MHz |
| 가격 | USD |
| 길이 (기기 크기) | mm |
| 화소 밀도 | PPI |

### 14.4 네이밍

| 영역 | 컨벤션 | 예 |
|---|---|---|
| Python 코드 | `snake_case` | `get_smartphone()` |
| API 필드 | `snake_case` | `release_date` |
| URL 경로 | `kebab-case` | `/smartphones/galaxy-s25` |
| 파일·폴더 | `kebab-case` | `data-models.md` |
| 환경 변수 | `SCREAMING_SNAKE` | `DATABASE_URL` |
| 브랜드 | `TitleCase` | `TechAPI`, `GetTechAPI` |
| 리포명 | `lowercase` | `techapi`, `api-data` |

### 14.5 Git 컨벤션

**브랜치:**
- `main` — 항상 배포 가능
- `feat/xxx` — 기능
- `fix/xxx` — 버그
- `data/xxx` — 데이터 추가/수정
- `docs/xxx` — 문서
- `refactor/xxx` — 리팩토링

**커밋 메시지** (Conventional Commits):
```
feat(api): add /compare endpoint
fix(scoring): correct gpu weight in performance score
data(soc): add Apple A19 Pro
docs(spec): update migration plan
refactor(db): extract benchmark to separate table
chore: bump fastapi to 0.115
```

**PR 제목**: 커밋 컨벤션과 동일

### 14.6 코드 스타일

- Python: **Black** (line length 100), **Ruff** lint, **mypy** strict
- 타입 힌트 100%
- Pydantic 모델로 입출력 모두 검증

---

## 15. 테스트 전략

### 15.1 피라미드

```
        ┌─────────────┐
        │   E2E       │  ← 적게 (~10)
        │  (실제 API  │
        │   호출)     │
        ├─────────────┤
        │ Integration │  ← 중간 (~50)
        │  (DB+API)   │
        ├─────────────┤
        │   Unit      │  ← 많이 (~200)
        │  (함수 단위)│
        └─────────────┘
```

### 15.2 도구

- **pytest** — 테스트 러너
- **httpx + TestClient** — API 통합 테스트
- **factory-boy** — 테스트 데이터 생성
- **pytest-asyncio** — async 테스트
- **coverage.py** — 커버리지 (목표 80%+)

### 15.3 데이터 검증 테스트

`scripts/validate.py`로 모든 JSON 데이터 스키마 검증:
- 필수 필드 존재
- 단위 범위 (RAM 0~64GB 등)
- FK 정합성 (soc_id가 실제 SoC를 참조하는지)
- 슬러그 컨벤션 (kebab-case, 영숫자만)

### 15.4 회귀 테스트

- API 응답 스냅샷 (deepdiff)
- 점수 계산 회귀 (algorithm_version 변경 시)
- 마이그레이션 후 데이터 정합성

### 15.5 CI 통합

모든 PR에서:
- 단위 + 통합 테스트 실행
- 커버리지 ↓되면 경고
- 데이터 검증 실행
- mypy + ruff 통과 필수

---

## 16. CI/CD

> ADR-014 (2026-09-24): 아래는 2026-09 기준 **실제 운영 중인** 워크플로다. 이전 판(§16.2~16.4의 Railway/Fly.io/Sentry 절차)은 한 번도 실행된 적 없는 원안이라 삭제했다 — 서버 배포가 실제로 필요해지면 ADR-010을 다시 근거로 복원한다.

### 16.1 GitHub Actions 워크플로 (실제)

> ADR-017 (2026-10-29, 2026-11-01 개정): TechEngine 워크플로는 일정으로 돌지 않고, 댓글을 달지 않으며, 개인·봇 계정 토큰을 쓰지 않는다. 수집·검증은 TechAPI `collect.yml`이 수동으로 호출하는 변경 생성기로만 돌고, 커밋을 패치로 올릴 뿐 push하거나 PR을 열지 않는다. TechAPI 워크플로는 TechAPI 레포가 관리한다.

**TechEngine**

| 워크플로 | 트리거 | 작업 |
|---|---|---|
| `test.yml` | PR, push | 테스트 + 린트 |
| `validate-data.yml` | `workflow_call` + 수동 | TechAPI 데이터 스키마 검증 (읽기 전용) |
| `deploy-pages.yml` | `main` push | 엔진 사이트 GitHub Pages 배포 |
| `coverage-report.yml` | 수동 | 커버리지 갭 리포트를 Job Summary와 아티팩트로 (이슈 작성 없음) |
| `ingest.yml` | `workflow_call` (TechAPI `collect.yml`, 수동) | 신규 SKU 수집 → `collect-ingest-<category>` 패치 아티팩트 |
| `refresh.yml` | `workflow_call` (TechAPI `collect.yml`, 수동) | 벤치마크 재수집 → `collect-refresh` 패치 아티팩트 (덤프 없음) |
| `final-check.yml` | PR에 `final-check` 라벨 (`main` 대상) | `test.yml`과 같은 검사(ruff, mypy, 시드 검증, pytest) 후 TechEngineBot 댓글 1개 |
| `verify-promote.yml` | `workflow_call` (TechAPI `collect.yml`, 수동, `apply` 입력) | Tier 1-3 검증 + `verified` 승급 → `collect-promote` 패치 아티팩트 |

모든 action은 GitHub 소유 action만, 전체 커밋 SHA로 고정한다.

**TechMachine** (레포 관리 전용, 서비스 코드 아님) — 매일 org 전체 워크플로 상태 점검, 문제 목록이 바뀔 때만 메인테이너 멘션 알림. 위성 레포 생성 틀도 여기서 제공.

### 16.2 환경

단일 환경만 존재한다: **GitHub Pages 정적 사이트** (`https://gettechapi.github.io/TechAPI/`), `main` 브랜치가 소스. `develop`은 PR 통합용이며 배포되지 않는다(develop 화면 미리보기는 아직 없음, §22 참고). 로컬 DB(SQLite)는 덤프 생성 시점에만 존재하는 임시 산출물이다.

### 16.3 배포 절차 (실제)

```
1. data/ PR이 develop에 rebase-merge
   ↓
2. develop → main 릴리스 PR (merge commit)
   ↓
3. deploy-pages.yml이 site/를 빌드해 GitHub Pages에 배포
   ↓
4. (TechEngine 서브모듈 포인터는 필요할 때 손으로 올린다)
```

### 16.4 롤백

`main`에서 이전 커밋으로 되돌리는 revert PR을 만들고 다시 `deploy-pages.yml`이 돌게 한다. 별도 배포 플랫폼(Railway/Fly.io)이 없으므로 플랫폼 롤백 명령은 존재하지 않는다.

---

## 17. 운영·관측

> ADR-014 (2026-09-24): Sentry/Better Stack/UptimeRobot/Supabase는 도입된 적 없다. 실제 운영·관측은 **TechMachine**(`GetTechAPI/TechMachine`)이 org 레벨에서 담당한다. 아래는 실제 운영 방식.

### 17.1 상태 점검

- **TechMachine `health.py`**: 매일 org의 모든 활성 레포·워크플로 최신 실행을 워크플로 단위로 조회 (취소/시간초과도 문제로 간주). 최근 N개 실행만 보는 방식은 저빈도 워크플로의 실패를 놓쳐서(주간 워크플로가 취소돼도 4일간 미발견) 워크플로별 조회로 바꿨다.
- 결과는 **[TechMachine #1](https://github.com/GetTechAPI/TechMachine/issues/1)** 이슈 하나에 계속 갱신.

### 17.2 알림

- 문제 목록이 **바뀔 때만** `@메인테이너` 멘션 댓글 (동일 실패 반복이나 "모두 정상"은 알리지 않음 — 알림 피로 방지).
- 이메일·Discord/Slack webhook·Sentry 등 별도 알림 채널은 없음. GitHub Issue 코멘트가 유일한 채널.

### 17.3 로깅

- 서버가 없으므로 요청 단위 구조화 로깅은 해당 없음.
- 각 GitHub Actions 워크플로 실행 로그가 사실상의 로그 저장소 (기본 보관 기간 적용).

### 17.4 백업

| 자산 | 빈도 | 보관 | 비고 |
|---|---|---|---|
| 데이터 (`data/`) | 커밋마다 | 영구 (Git 이력) | DB 백업 불필요 — 파일이 곧 원본 |
| GitHub 리포 | Git이 곧 백업 | 영구 | |
| 정적 덤프 (`site/public/v1`) | 커밋마다 | 영구 | 데이터에서 재생성 가능, 백업이라기보다 산출물 |
| 환경 변수/시크릿 | GitHub Secrets | 영구 | password manager는 미사용 |

### 17.5 사고 대응 (Incident Response)

1. **감지**: TechMachine #1 코멘트 (또는 사용자 직접 발견)
2. **분류**: 데이터 문제(validate 실패) / CI 워크플로 실패 / 사이트 빌드 실패 — "서비스 다운"은 해당 없음(정적 사이트라 GitHub Pages 가용성에 종속)
3. **대응**: 원인이 코드면 fix PR, 데이터면 revert 또는 후속 보정 PR
4. **사후 분석**: 심각한 경우 원인과 조치를 후속 PR 본문에 기록

---

## 18. 보안

### 18.1 시크릿 관리

- ❌ 절대 코드·Git에 commit 안 함
- ✅ `.env` (로컬, .gitignore), GitHub Actions Secrets, Railway/Fly secrets
- ✅ password manager 백업 (1Password, Bitwarden)
- ✅ Pre-commit hook으로 시크릿 누출 방지 (`gitleaks`)

### 18.2 환경 변수 카탈로그

부록 B 참조.

### 18.3 DB 보안

- Supabase RLS (Row Level Security) 활성화
- `anon` 키는 SELECT만, `service_role` 키는 메인테이너만
- IP allowlist (Phase 3+)
- 정기 비밀번호 회전 (분기)

### 18.4 API 보안

- HTTPS 강제 (HTTP → HTTPS 리다이렉트)
- CORS: 허용 도메인 명시 (`techpicks.app`, `localhost:3000`)
- 입력 검증: Pydantic 자동
- SQL Injection 방지: ORM만 사용, raw SQL 시 prepared statement
- 레이트 리밋 (**Phase 1+**, §7.6 참조)
- 토큰 검증: bcrypt 해시 저장, 평문 토큰은 DB에 저장 안 함
- 토큰은 발급 시 1회만 전체 표시, 이후 prefix만 (`tk_live_abc...`)
- 토큰 유출 대응: 24시간 grace period + 자동 회전 지원
- 의심 패턴 감지: 한 토큰이 갑자기 평소의 100배 호출 → 자동 일시정지 + 사용자 이메일 알림
- 로그에는 토큰 prefix만 기록 (전체 토큰 절대 로그 노출 X)
- 토큰 발급 횟수 제한 (계정당 active 토큰 최대 10개)

### 18.5 의존성 보안

- Dependabot 활성화 (자동 PR)
- `pip-audit` 또는 `safety` 주간 실행
- 메이저 업데이트는 수동 검토

### 18.6 책임공시 (Responsible Disclosure)

- `SECURITY.md`에 신고 방법 명시
- 이메일: `security@techapi.dev` (도메인 확보 후)
- 90일 디스클로저 정책

---

## 19. 성능 목표

### 19.1 SLO (Service Level Objectives)

| 지표 | 목표 (Phase 1) | 목표 (Phase 4+) |
|---|---|---|
| **응답 시간 (P50)** | < 200ms | < 100ms |
| **응답 시간 (P95)** | < 500ms | < 300ms |
| **응답 시간 (P99)** | < 1000ms | < 500ms |
| **가용성 (월간)** | 99.0% | 99.5% |
| **에러율** | < 1% | < 0.1% |

### 19.2 처리량 목표

| 단계 | 동시 요청 | 일 요청 |
|---|---|---|
| Phase 1 | 10 | 10K |
| Phase 3 | 100 | 100K |
| Phase 4+ | 500 | 1M |

### 19.3 최적화 전략

1. **DB 인덱스**: 슬러그, FK 컬럼, 자주 필터되는 필드
2. **응답 캐싱**: Redis (Phase 2+), CDN edge cache (Phase 3+)
3. **N+1 방지**: SQLAlchemy `selectinload`/`joinedload`
4. **정적 덤프**: 라이브 API 의존 줄임
5. **응답 압축**: gzip/brotli

---

## 20. 운영 리스크 매트릭스

| 리스크 | 가능성 | 영향 | 완화책 |
|---|---|---|---|
| 데이터 갱신 인력 부족 (1인) | 높음 | 높음 | 자동화, 기여자 모집, 우선순위 큐 |
| 스크래핑 ToS 위반 | 중간 | 높음 | 공식 스펙시트 우선, robots.txt 준수, Wikipedia 우선 |
| 점수 알고리즘 객관성 논쟁 | 중간 | 중간 | 알고리즘 오픈소스, 버전 명시, 피드백 채널 |
| 벤치마크 저작권 분쟁 | 낮음 | 높음 | Open 라이선스만 재배포, 비공개는 수치만 |
| Supabase 무료 한도 초과 | 중간 | 중간 | 정적 덤프로 트래픽 분산, Pro 전환 준비 |
| 도메인 만료 | 낮음 | 높음 | 자동 갱신, 카드 만료 알림 |
| 메인테이너 burnout | 중간 | 매우 높음 | 명확한 비목표, 자동화, 휴식 권장 |
| 데이터 정확성 오류 | 높음 | 중간 | 출처 명시, PR 리뷰, 이슈로 정정 받기 |
| 의존 서비스 장애 (Supabase 등) | 낮음 | 높음 | 정적 덤프가 폴백, 다중 호스팅 (Phase 5+) |
| 보안 사고 (API 키 유출 등) | 낮음 | 높음 | 시크릿 스캔, 정기 회전, 모니터링 |

---

## 21. 커뮤니티·기여

### 21.1 기여자 정책

- 어떤 기여든 환영 (코드·데이터·문서·이슈·버그 리포)
- CLA(Contributor License Agreement) 없음 → 기여자 친화
- 데이터 기여는 `CONTRIBUTORS.md`에 자동 기록

### 21.2 커뮤니케이션 채널

| 채널 | 용도 | 시점 |
|---|---|---|
| GitHub Issues | 버그·기능 제안·데이터 요청 | 처음부터 |
| GitHub Discussions | 일반 Q&A, 아이디어 | Phase 2+ |
| Discord (선택) | 실시간 채팅 | Phase 3+ |
| 트위터/블루스카이 | 업데이트 공지 | Phase 3+ |

### 21.3 Code of Conduct

- Contributor Covenant 2.1 채택
- `CODE_OF_CONDUCT.md`에 명시
- 위반 신고: `conduct@techapi.dev`

### 21.4 메인테이너 정책

| 역할 | 권한 |
|---|---|
| Maintainer | merge, release, settings |
| Trusted Contributor | 머지는 못하지만 우선 리뷰 |
| Contributor | PR, 이슈 가능 |

### 21.5 릴리스 정책

- Semantic Versioning (SemVer)
- 모든 릴리스 → GitHub Release + CHANGELOG.md
- Breaking change는 메이저 버전, 12개월 deprecation 기간

---

## 22. 향후 전략

### 22.1 비즈니스 모델

**원칙**: 오픈소스 + 무료 등록 + 점진적 티어. 핵심 데이터는 영구 무료.

#### 모델 (TMDB 참고)

```
무료 (Free, Hobby, OSS)  ← 95% 사용자, 가치 제공이 핵심
        ↓
Commercial 유료 ($19/월) ← 운영 비용 보조 (Phase 5+, 선택)
        ↓
Self-hosting 가능        ← 토큰 거부하면 직접 호스팅
```

#### 수익화 가능성 (선택 사항, Phase 5+에서만 검토)

- **GitHub Sponsors** — 개인 후원 (처음부터 가능)
- **Open Collective** — 투명한 후원금
- **Commercial 티어** — 상업 사용자 $19/월 (운영비 보조)
- **데이터 라이선싱** — 대기업이 CC-BY-SA 면제 요청 시 협상

#### 절대 안 함

- ❌ 광고
- ❌ 데이터 자체 판매
- ❌ 무료 티어 폐쇄
- ❌ 핵심 데이터 유료화
- ❌ 토큰 시스템 폐쇄 소스화

#### 지속 가능성 시나리오

| 시나리오 | 운영 자금원 |
|---|---|
| **베이스라인** | 메인테이너 자비 (~$30/월) |
| **이상적** | Sponsors + Commercial 티어로 호스팅비 + 도메인 충당 |
| **최악** | 정적 덤프만 유지, 라이브 API 일시 중단 (코드·데이터는 영구 보존) |

오픈소스가 보험. **TechAPI가 운영 안 돼도 사용자는 self-host로 살아남음.**

### 22.2 TechPicks 및 다른 사용자와의 관계

TechAPI는 **공공 데이터 플랫폼**이고, TechPicks는 **그 위에 올라가는 여러 앱 중 하나** (첫 사용자).

```
       ┌─────────────────────────────────┐
       │           TechAPI               │
       │  (소비자 전자기기 스펙 플랫폼)   │
       └────────────┬────────────────────┘
                    │
        ┌───────────┼───────────┬──────────┬───────────┐
        ▼           ▼           ▼          ▼           ▼
  ┌──────────┐ ┌────────┐ ┌──────────┐ ┌────────┐ ┌──────────┐
  │TechPicks │ │ 가격   │ │ 리뷰     │ │  AI    │ │ 학술     │
  │  (앱)    │ │ 추적   │ │ 미디어   │ │ 에이전트│ │ 연구     │
  └──────────┘ └────────┘ └──────────┘ └────────┘ └──────────┘
```

**잠재 사용자 타깃:**
- 📱 소비자 모바일·웹 앱 (TechPicks, 가격비교, 추천 봇)
- 📊 데이터 분석가·블로거·미디어
- 🤖 AI 에이전트·챗봇 (MCP 서버로 확장 가능, Phase 5+)
- 🎓 학생 프로젝트·학술 연구
- 🏢 사내 도구 (회사가 디바이스 자산 관리)
- 🛠️ 개발자 도구 (스펙 비교 IDE 플러그인 등)

**TechPicks의 특별한 역할: Reference Consumer**

TechPicks는 단순한 첫 사용자가 아니라 **reference consumer**:
- TechAPI 설계가 실제 앱 요구를 충족하는지 검증
- 빈틈을 가장 먼저 발견하고 이슈로 제기
- 새 기능의 첫 테스트베드
- 다른 사용자가 참고할 수 있는 살아있는 예시

하지만 **TechPicks의 요구가 TechAPI 설계를 일방적으로 좌우하지 않음.** TechPicks가 필요로 하는 모든 기능이 TechAPI에 들어가는 게 아니라:
- 일반화 가능한 기능 → TechAPI
- TechPicks-specific 로직 → TechPicks 내부

**TechPicks 마이그레이션 단계:**

```
Phase 0~3: TechPicks 자체 백엔드 + TechAPI 외부 사용자용 별도 운영
Phase 4:   TechPicks가 TechAPI로 점진 마이그레이션
Phase 5+:  TechPicks 풀스택 TechAPI 의존
```

이 단계는 TechAPI가 외부 사용자에게도 안정적으로 제공된 다음에 진행. TechPicks가 너무 빨리 의존하면 외부 사용자가 보기엔 "TechPicks 전용 백엔드"처럼 보일 위험.

### 22.3 외부 사용자 유치 (Multi-Consumer 전략)

TechAPI의 **핵심 목표 중 하나**. TechPicks 외에 다양한 앱·플랫폼·도구가 사용하도록.

**카테고리별 유치 전략:**

| 사용자 카테고리 | 가치 제안 | 유치 채널 |
|---|---|---|
| 모바일/웹 앱 개발자 | 무료, 무인증, 풍부한 데이터 | Show HN, ProductHunt, dev.to |
| 가격비교 사이트 | 스펙 데이터 안정적 소스 | 직접 컨택, 파트너십 |
| 리뷰 블로그·미디어 | 스펙 표·점수 임베드용 | iframe 위젯 (Phase 4+) |
| AI 에이전트·챗봇 | MCP 서버로 즉시 통합 | MCP Directory 등록 (Phase 5+) |
| 학생·연구자 | 무료 + 정적 JSON 다운로드 | 학회·해커톤 후원 |
| 사내 도구 개발자 | 자산 관리·구매 결정 지원 | LinkedIn, 기업 컨택 |
| IDE/터미널 도구 | 개발자 워크플로 통합 | CLI 도구·VSCode 익스텐션 |

**마일스톤별 외부 사용자 목표:**
- Phase 3: 외부 사용자 1+ (TechPicks 외)
- Phase 4: 외부 사용자 5+
- Phase 5: 외부 사용자 20+, 사용 사례 모음 (`USERS.md`)

**제공 자산:**
- 풍부한 OpenAPI 문서 (`techapi.dev`)
- 임베드 가능한 비교 위젯 (Phase 4+)
- 다언어 SDK (Phase 4+)
- MCP 서버 (Phase 5+) — AI 에이전트 즉시 통합
- "Built with TechAPI" 배지

**유치 안 할 영역:**
- 데이터 자체를 재판매하려는 경쟁자 (CC-BY-SA 위반)
- 광고만 끼워파는 래퍼 사이트
- 데이터 출처 표기 안 하는 사용자

### 22.4 데이터 파트너십

- 제조사 공식 데이터 피드 (Phase 5+, 큰 꿈)
- 벤치마크 단체와의 협업 (Blender Foundation 등)
- 학술 연구자에게 데이터 덤프 제공

### 22.5 확장 가능성

- **수직 확장**: 카테고리 추가 (태블릿, 노트북…)
- **수평 확장**: 언어 추가 (ko, ja, zh)
- **시간 확장**: 시계열 (가격 변동, 펌웨어 업데이트)
- **깊이 확장**: 자체 벤치마크, 사용자 측정

---

## 23. 의사결정 로그 (ADR)

주요 결정사항과 근거. 새 결정은 이 섹션에 append.

### ADR-001: 백엔드는 FastAPI (Python)
- **날짜**: 2026-05-26
- **상태**: Accepted
- **결정**: FastAPI 사용
- **대안**: NestJS, Spring Boot, Gin
- **근거**: 빠른 개발 속도, 자동 OpenAPI, async, 학습 곡선 낮음, 솔로 개발자 친화

### ADR-002: DB는 Supabase Postgres
- **날짜**: 2026-05-26
- **상태**: Superseded by ADR-014 (2026-09-24) — 실행된 적 없음, 실제는 정적 덤프 생성용 로컬 SQLite
- **결정**: Supabase 호스팅 Postgres
- **대안**: 자체 호스팅 Postgres, MySQL, MongoDB
- **근거**: 무료 티어 충분, 운영 부담 적음, RLS 활용 가능, 어드민 UI 호환

### ADR-003: 단일 리포 → 점진 분리
- **날짜**: 2026-05-26
- **상태**: Accepted
- **결정**: Phase 0~1은 단일 리포, Phase 2부터 분리
- **대안**: 처음부터 다중 리포 분리
- **근거**: 솔로 개발자의 리포 관리 부담, YAGNI 원칙, 필요해질 때 분리

### ADR-004: 개인 계정 리포 유지 → 미래 마이그레이션
- **날짜**: 2026-05-26
- **상태**: Accepted
- **결정**: Phase 0~1 동안 개인 계정 `TechAPI` 유지, Phase 2 진입 시 `GetTechAPI/techapi`로 이전
- **대안**: 지금 즉시 조직으로 이전
- **근거**: Codespaces 셋업 마이그레이션 비용 회피, GitHub 자동 리다이렉트로 미래 비용 0

### ADR-005: 데이터 라이선스 CC-BY-SA 4.0
- **날짜**: 2026-05-26
- **상태**: Accepted
- **결정**: 데이터는 CC-BY-SA, 코드는 MIT
- **대안**: CC0, ODbL, 자체 라이선스
- **근거**: OpenStreetMap·MusicBrainz 검증 모델, 데이터 생태계 보호, 상업 이용 허용

### ADR-006: 비공개 벤치마크 수치는 알고리즘 입력만
- **날짜**: 2026-05-26
- **상태**: Accepted
- **결정**: Geekbench·AnTuTu 점수는 저장하되 API로 직접 노출 안 함
- **대안**: 전혀 사용 안 함 / 그대로 재배포
- **근거**: 법적 안전 + 점수 계산 유용성 둘 다 확보

### ADR-007: 솔로 단계 GitHub Project는 리포 단위
- **날짜**: 2026-05-26
- **상태**: Accepted
- **결정**: Phase 0~1은 `[메인테이너]/TechAPI/projects`, Phase 2부터 조직 단위로 이전
- **근거**: 리포 1개 상황에서 조직 단위는 오버엔지니어링

### ADR-008: TechAPI는 플랫폼, TechPicks 전용 백엔드 아님
- **날짜**: 2026-05-26
- **상태**: Accepted
- **결정**: TechAPI는 다중 사용자(앱·웹·AI 에이전트·연구자)를 위한 공공 데이터 플랫폼. TechPicks는 첫 사용자이자 reference consumer일 뿐.
- **대안**: TechPicks 백엔드로만 만들고 부가적으로 공개
- **근거**:
  - 처음부터 다중 사용자를 가정하면 API 설계가 더 일반화·견고해짐
  - 데이터 라이선스(CC-BY-SA)가 다중 사용을 전제
  - 데이터 플랫폼은 공공 인프라 발상이지 특정 앱의 백엔드가 아님
  - 외부 사용자가 곧 데이터 정확성·기능 풍부함의 검증자
  - TechPicks 시장 실패 시에도 TechAPI는 독립적으로 가치 보유
- **영향**:
  - TechPicks-specific 기능 요청 거부됨
  - API 안정성·문서 품질이 internal velocity보다 우선
  - 외부 사용자 유치가 Phase 3 핵심 목표
  - TechPicks 마이그레이션은 외부 사용자 안정화 이후

### ADR-009: TMDB식 토큰 기반 접근 + 오픈소스 self-host 옵션
- **날짜**: 2026-05-26
- **상태**: Accepted
- **결정**: 완전 익명 접근 대신, TMDB식 **무료 등록 + 토큰 발급 + 티어 한도** 모델 채택. 단, 코드 100% 오픈소스 유지하여 self-host 옵션 제공.
- **대안 1**: 완전 익명 접근 (IP 기반 제한만)
- **대안 2**: 전부 유료 (Stripe API식)
- **근거**:
  - **사용 추적**: 누가 뭘 쓰는지 알아야 데이터 우선순위 결정 가능
  - **악용 방지**: 남용 시 IP 차단보다 토큰 차단이 정밀
  - **점진적 티어링**: Free → Hobby → OSS → Commercial 가능
  - **사용자 관계**: 이메일로 breaking change 통보 등
  - **재정 지속성**: Commercial 티어로 운영비 보조 (Phase 5+ 옵션)
  - **오픈소스 정신 보존**: 코드 공개 + self-host 가능
- **영향**:
  - Phase 1에 토큰 시스템 구축 필요 (가입·발급·미들웨어)
  - 대시보드 사이트 구축 (Phase 3)
  - Self-hosting 가이드 (`docs/SELF_HOSTING.md`) 작성 필수
  - 정적 JSON 덤프는 항상 무인증
- **참고 모델**: TMDB API, OpenWeather, Stripe (티어링 부분만)

### ADR-010: 전용 서버 (FastAPI on Railway/Fly.io) — 서버리스/Next.js 대신
- **날짜**: 2026-05-26
- **상태**: Superseded by ADR-014 (2026-09-24) — 배포된 적 없음, 실제는 정적 덤프 + GitHub Pages. 아래 근거는 §22 재검토 시 유효
- **결정**: FastAPI를 Railway 또는 Fly.io에 배포하는 **전용 서버 모델**. Next.js 풀스택 / 정적 / Cloudflare Workers / Vercel Serverless 등 대안은 모두 검토 후 비채택.
- **검토한 대안**:
  - **정적 전용**: 인증·복잡 쿼리 불가 → 핵심 요구 불충족
  - **Next.js + Vercel 서버리스**: cold start, DB 풀 폭주, 백그라운드 작업 불가, vendor lock-in, 비용 변동성 → 백엔드 용도로 업계가 권장하지 않음
  - **Cloudflare Workers + Hono**: Workers 한계 (Postgres 직결 어려움, 일부 Node API 불가) + 별도 학습 부담
  - **자체 VPS (DigitalOcean Droplet)**: 운영 부담 (SSL·모니터링·재시작 직접 설정) — 솔로 부담
- **근거**:
  - **속도 + 동적 = 전용 서버**가 백엔드 업계의 검증된 답
  - **Cold start 없음**: 응답 시간 일관 (P95 50ms 이하)
  - **DB 연결 재사용**: 풀 폭주 없음, PgBouncer 추가 불필요
  - **백그라운드 작업 자유**: 워커 큐·스크래핑·점수 재계산 모두 가능
  - **메모리 캐시 유효**: 요청 간 상태 공유 가능
  - **비용 예측**: $5/월 고정 (Railway) — 트래픽 변동에 무관
  - **백엔드 학습 가치 최대**: FastAPI는 시장 표준
  - **Vendor lock-in 없음**: Docker 이미지로 어디든 이전 가능
  - **검증된 패턴**: 단일 노드 + 모던 PaaS는 솔로 운영자의 표준 출발점
  - **Railway/Fly.io의 모던 PaaS**: git push → 자동 배포, SSL·health check·모니터링 자동
- **운영 부담의 현실**:
  - 실제 작업: 가끔 대시보드 확인 + 월 1회 dependency 업데이트
  - 모던 PaaS는 SSL/재시작/로그 자동
  - "서버 운영 어렵다"는 옛 VPS 시절 기억
- **영향**:
  - §0.5, §4, §5, §16 등 명세서 전체가 이 결정 기준으로 작성됨
  - TechPicks 앱은 별도 프로젝트로 Next.js+Vercel 자유 채택 가능
  - markdown-rbmk(Vercel)와 다른 스택 — 각 프로젝트 특성에 맞는 도구
  - Phase 4+ 트래픽 폭증 시 정적 마이그레이션 옵션 보존 (api-data 리포로 일부 엔드포인트 전환 가능)
- **재검토 트리거**: Phase 4+에서 월 비용 $50+ 또는 일 트래픽 100만 도달 시 정적+서버 하이브리드 검토

### ADR-011: 컴퓨터 CPU·GPU 카테고리 조기 도입

- **날짜**: 2026-05-27
- **상태**: Accepted
- **결정**: 데스크탑/랩탑 **CPU**(Intel Core, AMD Ryzen 등)를 별도 엔티티(`CPU`, §6.7)로 추가하고 `/cpus`·`/cpus/{slug}` 엔드포인트를 제공. **Discrete GPU**(§6.5, v1 스코프 P1)도 데이터·엔드포인트(`/gpus`)를 함께 활성화.
- **대안**: v2+까지 미루기 (원래 §3.2 로드맵), 또는 SoC에 욱여넣기
- **근거**:
  - 메인테이너가 "전 세계 폰·칩셋 + 컴퓨터 칩셋까지 전부" 데이터화를 요청
  - GPU는 이미 §6.5에 모델이 존재 → 엔드포인트만 노출하면 됨
  - CPU는 모바일 SoC와 스펙 축(소켓·코어 구성·TDP·캐시)이 달라 별도 엔티티가 적절
  - 데이터 정확성 원칙(§1.6) 유지: 실제 출시 모델 + source_urls만 수록, 가상의 "전 세계 모든 모델" 날조 금지
- **영향**:
  - `CPU` 모델·스키마·라우터·시드/검증·테스트 추가
  - 원시 벤치마크(Cinebench/Geekbench)는 ADR-006대로 API 미노출, 알고리즘 입력으로만 보존
  - CPU/GPU용 점수 알고리즘은 Phase 1로 연기 (현재는 스펙 데이터만 제공) → **ADR-012에서 구현**
  - 데이터는 출처 가능 범위에서 배치로 지속 확장

### ADR-012: 하이브리드 점수 v2.0.0 (절대 로그지수 + 세대내 상대)

- **날짜**: 2026-06-24
- **상태**: Accepted (`scoring_algorithm_version` 1.0.0 → 2.0.0)
- **결정**: Phase-0의 손으로 정한 고정 기준값(2025 플래그십)을 폐기하고, **벤치마크 기반 하이브리드** 점수를 **스마트폰 + CPU + GPU + SoC**에 도입. 코드는 `app/services/scoring/` 패키지(common/config/stats/phones/cpu/gpu/soc/calibrate), 가중치·기준척도는 `config/scoring.yaml`.
  - **절대 지수**(0–100): 각 벤치 원값을 **버전 고정된 로그 기준척도**(데이터셋 p01–p99, `calibrate.py`로 산출)로 정규화 → 1996년 부품 낮음, 2026 플래그십 높음, 전 시대 비교가능.
  - **세대내 상대**: 출시연도 밴드 동료 중 **퍼센타일 + 레터 티어**(S~F). 전 카테고리 코호트가 필요하므로 `DatasetStats`(프로세스 캐시)로 계산; 라이브 API는 절대지수 self-contained, 덤프는 동일 `/score` 경로 재생으로 상대필드 포함.
  - **벤치 우선순위 체인**: 차원별 첫 존재 벤치 채택(예 CPU multi: cinebench_r23 → geekbench → passmark → … → 레거시), 각자 자기 척도로 정규화.
- **벤치 게이트**: 성능/연산 차원은 **실측 벤치만**. 없으면 `null`(스펙으로 성능 추정 금지). CPU/GPU/SoC는 벤치 전무 시 overall `null`. 폰 camera/battery/display는 본질적 스펙 기반이라 예외.
- **출처 공개**: 각 지수의 **벤치 이름**을 `source`로 노출(예 "cinebench_r23_multi"). **원값은 여전히 ADR-006대로 비공개**.
- **영향**: `/v1/{cpus,gpus,socs}/{slug}/score` 신규 + 상세에 `score` 임베드, 매니페스트 `scored` 카운트, 사이트 카드에 ring+bar+티어배지+출처. 재보정 시 `algorithm_version` bump 필수(기준척도 불변 보장).

### ADR-013: GSMArena/PhoneDB — 인용 정정 전용 사용 허용 (대량 크롤 금지 유지)

- **날짜**: 2026-09-22
- **상태**: Accepted
- **배경**: 스마트폰 레코드의 76.7%(81,137건, 그중 73,465건은 `variant.source_category: "gsmarena-kaggle"`)가 실제로는 GSMArena/PhoneDB에서 온 데이터를 Kaggle 덤프 URL(Tier 3)로만 인용하고 있어, 데이터 자체는 이미 신뢰 가능함에도 인용 출처 때문에 영구적으로 yellow 밴드에 갇힘. Wikipedia/Wikidata 단독으로는 스마트폰이 전체 데이터셋의 88%를 차지해 검증률 목표(30%)에 수학적으로 도달 불가능함을 확인(비-스마트폰 카테고리 100% 전환해도 이론상 상한 ~28.2%).
- **결정**: **인용 정정(citation correction) 전용**으로 GSMArena·PhoneDB 접근을 제한적으로 허용한다.
  - 허용: (1) GSMArena 사이트맵 인덱스 조회(구조적 URL 목록, 콘텐츠 아님), (2) 후보 1건당 라이브 페이지 1회 요청으로 제목 정확 일치(`_heading_matches`) + 스펙 1개 이상 교차확인, (3) 확인되면 `source_urls`에 정식 URL만 추가. 레코드 전체를 GSMArena에서 재스크레이핑하거나 새 스펙 필드를 채우는 행위는 이 ADR의 범위 밖.
  - 금지 유지: 대량 스펙 크롤링, 페이지 전체 파싱 후 신규 필드 채우기, `robots`/`Retry-After` 무시, 동시성 확대(요청 간 최소 1초 유지).
  - 도구: `app/verify/gsmarena_backfill.py`(PR #70, dry-run 검증 완료), 동일 게이트를 따르는 PhoneDB 대응 도구.
  - 승인 범위: GSMArena, PhoneDB.net. DeviceSpecifications.com·Namuwiki(라이선스 비호환)는 이 ADR에 포함되지 않음 — 별도 검토 필요.
- **대안**: (a) Wikipedia/Wikidata만 계속 사용 — 검증률 상한 ~24-25%로 목표 미달. (b) GSMArena 전면 크롤링 허용 — ToS 위반 리스크 과도. (c) 공식 파트너십/라이선스 체결 — 별도 트랙으로 계속 타진, 이 ADR과 배타적이지 않음.
- **근거**: 인용 정정은 새로운 데이터를 추출하지 않고, 이미 팀이 정당하게 보유한(Kaggle을 통해 리라이선스된) 데이터의 **출처 표기만 사실대로 교정**하는 행위. 요청량은 레코드당 최대 2회(사이트맵은 1회 캐시, 페이지 확인 1회)로 제한되고 요청 간 최소 1초 간격을 지킨다.

### ADR-014: 정적 덤프 + GitHub Pages 전용 아키텍처 (라이브 서버 미배포, ADR-002·ADR-010 대체)

- **날짜**: 2026-09-24
- **상태**: Accepted (실제로는 수개월 전부터 이 방식으로 운영 중이었고, 이 ADR은 문서를 실제 구현에 맞춘 것)
- **배경**: §4·§16·§17이 여전히 ADR-001/002/010 당시 계획(FastAPI 서버를 Railway/Fly.io에 상시 배포, Supabase Postgres, Sentry/Better Stack/UptimeRobot 모니터링, `api.techapi.dev` 도메인)을 서술하지만, 실제로는 그 서버가 한 번도 배포된 적이 없다. Railway/Fly.io 설정 파일이 리포에 존재하지 않고, `deploy-prod.yml`·`release.yml`·`weekly-stale.yml`도 존재하지 않는다. 실제 운영 중인 워크플로는 §16.1의 새 표를 참고.
- **결정**: 문서를 실제와 일치시킨다. TechAPI는 **정적 JSON 덤프(`site/public/v1`) + GitHub Pages**로만 서비스한다.
  - 데이터 원천은 `data/` 아래 파일 단위 JSON (Postgres/Supabase 아님). `app/config.py`의 `database_url` 기본값도 로컬 SQLite(`sqlite:///./techapi.db`)이며, 이는 덤프 생성 시 레코드를 메모리 안에서 재현하기 위한 임시 DB이지 상시 서비스 DB가 아니다.
  - 배포는 `deploy-pages.yml`(TechAPI) 하나. 인증·동적 쿼리·요청 단위 과금이 필요해지면 그때 서버 모델을 재검토한다(ADR-010의 "재검토 트리거" 조건은 유효하게 유지).
  - 운영·관측은 Sentry/Better Stack/UptimeRobot/Supabase 대시보드가 아니라 **TechMachine**(`GetTechAPI/TechMachine`, 매일 org 전체 워크플로 상태 점검 후 실패 목록이 바뀔 때만 메인테이너 멘션)이 담당한다. 상세는 §17 개정판 참고.
- **영향**:
  - ADR-002(Supabase Postgres)와 ADR-010(전용 서버/Railway·Fly.io)은 **폐기가 아니라 미실행 상태로 대체(superseded)** — Phase 4+에서 인증/동적 쿼리가 실제로 필요해지면 재소환 가능한 계획으로 남겨둔다.
  - §16.1, §17을 이 ADR에 맞춰 갱신(아래).
  - §3.1의 "목표 데이터 수"는 2026-05 최초 계획 당시 수치라 2026-09 기준 실제 규모와 크게 다름 — 실제 수치로 갱신.
- **재검토 트리거**: ADR-010과 동일 — 인증이 필요해지거나(토큰 발급·요청 제한), 정적 파일로 표현 불가능한 동적 쿼리(전문 검색, 복합 필터)가 실제로 요청될 때.

### ADR-015: `image_url` 예시 오류 정정 + `model_3d`/`body` 스키마 필드 추가 (필드만, 콘텐츠 없음)

- **날짜**: 2026-09-24
- **상태**: Accepted — `image_url` 서술은 ADR-018로 대체
- **배경 1 (버그 근본 원인)**: §6.4·부록 C의 스마트폰 응답 예시가 `image_url`을 `https://cdn.jsdelivr.net/gh/GetTechAPI/images/smartphones/galaxy-s25.webp` 형태로 서술했으나, `GetTechAPI/images` 리포는 존재한 적이 없다. 실제 데이터의 `image_url`은 원본 호스트(gsmarena.com, aitoolbuzz.com 등)를 그대로 가리키는 hotlink다. 이 문서 예시를 그대로 믿고 만든 외부 소비자(TechPicks)가 존재하지 않는 CDN 경로로 이미지를 요청해 전부 404를 겪었다 — **TechAPI 데이터 결함이 아니라 문서 결함이 실제 버그를 유발한 사례**.
- **결정**: 부록 C·§6.4 예시를 실제 hotlink 형태로 정정. 앞으로 응답 예시는 실제 `app/dump.py` 산출물에서 표본을 뜨거나, 최소한 존재하는 도메인만 쓴다.
- **배경 2 (TechPicks 3D 뷰어 요청)**: TechPicks가 기기별 `.glb` 3D 모델 + 부품 노드 + 카메라 배치 메타데이터를 요청(2026-09-24). 실제 3D 모델 파일(수백 종 스캔/모델링)은 TechAPI의 소싱 정책(§9, Wikipedia/제조사/CC 데이터셋만) 범위 밖이라 이번 결정에서 **제외** — 별도 트랙(무료/합법 3D 소스 존재 여부 조사)으로 추후 검토.
- **결정**: 스키마 필드만 우선 추가한다 — `Smartphone.model_3d: dict | None`(url/version/bytes/sha256/license/attribution/parts[]/colors[]), `Smartphone.body: dict | None`(corner_radius_mm/back_color_hex/camera_layout, 3D 없을 때 2.5D 대체 렌더링용). 둘 다 전 레코드 `null` — 파일 소싱이 결정되기 전까지 콘텐츠는 비워둔다. `base_model_slug`는 이미 스키마에 존재하며 미채움 상태(별도 채우기 작업 필요, 이 ADR 범위 밖).
- **영향**: `app/models/smartphone.py`, `app/schemas/smartphone.py`, `app/schemas/serializers.py`, SPEC §6.4·부록 C.
- **후속 (2026-09-25)**: `base_model_slug`는 31,372건 채움(TechAPI #247), 실제 이미지는 Wikipedia Commons에서 47건 백필(`image_license`/`image_attribution` 포함, TechAPI #246). `body`는 계속 전 레코드 `null` — 기존 필드(`dimensions`는 높이·폭·두께만, `cameras`는 스펙만)로 모서리 반경·뒷판 색·카메라 배치를 유도할 근거가 없고, 추정값을 넣으면 §1.6 정확성 원칙 위반이라 채우지 않는다. 출처(제조사 도면 등)가 생기면 그때 채운다.


### ADR-016: Google Play 기기 목록 + Play Console 카탈로그 — 식별 정보 보강 및 `device_catalog`

- **날짜**: 2026-10-06
- **상태**: Accepted
- **배경**: 공개 휴대폰 데이터셋은 모두 소진됐다(신규 대량 기기 없음). Google Play의 공개 `supported_devices.csv`(54,073행: 브랜드·판매명·코드명·모델 번호)와 메인테이너 개발자 계정의 Play Console 기기 카탈로그 내보내기(25,111대: RAM·폼팩터·SoC·GPU·해상도·밀도·SDK 목록)를 확보했다. 스펙(배터리·무게·출시일)은 없다.
- **결정**:
  1. 기존 레코드는 **식별 정보만** 보강한다(`model_numbers`, `codenames`). 기존 스펙 값은 덮어쓰지 않는다.
  2. 신규 기기는 스마트폰/태블릿 레코드로 만들지 않고 `device_catalog`(연도 폴더 없음)에 넣는다. 콘솔의 최저 SDK는 출시 연도의 **추정 근거가 아니다**(저가 기기는 1~2년 지난 안드로이드로 출시, 반대로 Play가 오래된 빌드를 목록에서 빼기도 함) — 출시 연도는 모델 코드 규칙(`release_year_source: model_code`)으로만 채운다.
  3. 국가 등 원천에 없는 값은 지어내지 않는다(브랜드 `country` null 허용, `brand/unknown/`).
  4. 매칭은 단계별 검증(모델 번호 → 코드명 → 정규화 이름 → 토큰 집합, 계열 묶기, 브랜드 확인된 콘솔 조인, SoC 동치류, 중복 스윕)과 표본 감사(3회)를 거쳐, 감사 정밀도가 높은 세트만 반영한다: 보강 확정 97%, 소형 브랜드 + 콘솔 행 있는 신규 98%. 대형 브랜드 신규·충돌·중복 의심은 검토 대기.
- **근거(약관)**: Play 개발자 배포 계약에 콘솔 제공 정보의 기밀·재배포 제한 조항이 없고, 같은 내보내기를 Apache-2.0으로 공개한 저장소(hossain-khan/android-device-catalog-parser)가 있다. 명시적 허락도 없으므로 사실 정보(사양 수치)만 담고 원본 파일은 저장소에 넣지 않는다.
- **영향**: TechEngine #121(스키마), TechAPI 데이터 PR(보강·카탈로그·브랜드).

### ADR-017: GitHub Actions에서 개인 토큰·봇 계정 제거, TechAPI가 TechEngine 재사용 워크플로를 호출

- **날짜**: 2026-10-29
- **상태**: Accepted
- **배경**: TechAPI 워크플로는 `ENGINE_TOKEN`·`PROJECT_TOKEN`(메인테이너 개인 PAT)으로 TechEngine에 이벤트를 중계하고 프로젝트 보드를 수정했고, TechEngine 워크플로는 `TECHAPI_TOKEN`(개인 PAT)·`TECHENGINEBOT_TOKEN`(별도 봇 계정)으로 TechAPI에 push·PR·댓글·이슈를 만들었다. 양방향 서브모듈 자동 bump까지 겹쳐 변경 하나가 계정 활동 여러 건으로 불어났다. 자동화가 사람 계정 이름으로 실행되는 구조라 계정 제재 위험이 컸다.
- **결정**:
  1. 워크플로에서 PAT·봇 계정 토큰을 쓰지 않는다. 각 레포 기본 `GITHUB_TOKEN`만 쓴다.
  2. TechAPI를 건드리는 작업은 TechAPI에서 실행하고, TechEngine 워크플로를 `workflow_call`로 호출한다(TechEngine은 공개 레포라 토큰 없이 체크아웃된다). 호출된 워크플로는 호출한 쪽의 `GITHUB_TOKEN`을 받으므로 결과물은 `github-actions[bot]` 이름으로 남는다.
  3. 레포 간 `repository_dispatch` 중계와 서브모듈 자동 bump(`notify-*`, `bump-*`)는 없앤다.
  4. `verify-status`는 TechAPI `dump-develop`에 합치고, `dump-refresh`는 `dump-develop`의 수동 전체 재생성으로 대체한다. 커버리지 리포트는 주 1회, TechEngine 레포 이슈만 갱신한다.
  5. 스크레이핑 워크플로(`weekly-data.yml`)는 수동 실행으로 검증한 뒤에 cron을 켠다.
  6. **예외 — TechEngineBot**: TechEngineBot 계정은 두 가지에만 쓴다. (1) PR은 TechEngineBot이 연다. 메인테이너 머신에서 사람이 직접 TechEngineBot의 gh 로그인(메인테이너 로그인과 분리된 설정 디렉터리)으로 열며, 커밋·push·머지는 메인테이너 계정으로 한다. 어떤 워크플로도 PR을 열거나 승인하지 않는다. (2) 중요한 PR의 최종 확인: 메인테이너가 PR에 `final-check` 라벨을 붙일 때만 각 GetTechAPI 레포(TechAPI, TechEngine, TechMachine, game-catalog, cpu-engineering-samples)의 `final-check.yml`이 돌고, PR 하나에 댓글 하나(재실행 시 같은 댓글 수정)만 남긴다. 검사 작업은 시크릿 없이 읽기 전용 토큰으로 돌고, `TECHENGINEBOT_TOKEN`(TechEngineBot의 fine-grained 토큰, Pull requests: read and write)은 그 댓글 작업에만 쓴다. 스케줄·push·PR 이벤트로 TechEngineBot이 움직이는 워크플로는 만들지 않는다.
- **개정 (2026-11-01)**: TechAPI는 PR 검증을 자체 검증기로 직접 돌리므로, 2·4·5번을 다음으로 대체한다.
  - PR 댓글 워크플로(`techapi-pr-validation-comment`, `techapi-verify-comment`)와 `refresh-data`를 삭제한다. `coverage-report`는 수동 실행·읽기 전용으로 바꾼다.
  - 수집·검증(`weekly-ingest`, `weekly-refresh`, `verify-network`)은 `ingest.yml`, `refresh.yml`, `verify-promote.yml`로 바꾼다. TechAPI `collect.yml`이 `workflow_dispatch`로만 호출하는 변경 생성기다. 토큰은 읽기 전용이고, 로컬 커밋을 `collect.patch`(+ `pr-body.md`, `pr.json`) 아티팩트로 올린다. 메인테이너가 TechAPI `.github/scripts/open-collect-pr.sh <run-id>`를 직접 돌리면 자기 계정으로 `collect/*` 브랜치를 push하고, PR은 TechEngineBot이 연다. 워크플로는 push·PR 생성·댓글을 하지 않으며, 게이트(`app.validate`, `integrity_check.py --strict`) 결과와 Tier 0 보고서는 PR 본문에 남긴다. 덤프는 커밋하지 않는다. 실행되는 엔진은 TechAPI가 서브모듈로 고정한 TechEngine 커밋이다.
  - 크롤러는 브라우저를 흉내 내지 않는 `TechEngine-*` User-Agent로 자신을 밝힌다. 안티봇 챌린지는 "알 수 없음"으로 두고 `verified` 승급 근거로 쓰지 않는다. 검색엔진 결과 스크레이핑(GSMArena 후보 탐색용 DuckDuckGo/Bing)은 없앤다.
  - 모든 action은 GitHub 소유 action을 SHA로 고정해 쓴다. TechEngineBot 최종 확인(6번)은 TechAPI 쪽에서 관리한다.
- **트레이드오프**: 수집 PR은 자동으로 열리지 않고, 메인테이너가 헬퍼를 직접 돌려야 TechEngineBot이 연다. 대신 그 PR에서는 다른 PR처럼 검사가 돌고, 게이트는 패치를 올리기 전에 같은 작업 안에서 끝낸다. 포크 PR에는 토큰이 읽기 전용이라 댓글 대신 Job Summary로 결과를 남긴다. Projects 보드 필드 자동 입력(`pr-metadata`)은 없애고 GitHub Projects 내장 Auto-add를 쓴다.
- **필요 설정**: 없음. 워크플로가 PR을 만들지 않으므로 Settings → Actions → General의 "Allow GitHub Actions to create and approve pull requests"는 모든 레포에서 끈 채로 둔다.

### ADR-018: 사진·로고는 Wikimedia Commons 파일만 — 제3자 hotlink 제거

- **날짜**: 2026-10-07
- **상태**: Accepted (ADR-015의 `image_url` 서술을 대체)
- **배경**: 2026-10-07 저작권 점검에서 `image_url` 값 17,397개가 이용 허락 없는 제3자 제품 사진을 hotlink하고 있었다. 레코드로는 17,384건이고, `raw_merged_records` 중첩 사본도 포함된다.
  - 호스트별로 aitoolbuzz.com 11,871개, mobiledokan.com 2,985개, cdn2.gsmarena.com 2,541개였다.
  - 사이트가 이 사진들을 기기 카드에 `<img>`로 그렸고, CC BY-SA 4.0 정적 API에도 실렸다.
  - 브랜드 `logo_url` 3개도 회사·쇼핑몰 CDN을 가리켰다.
  - 별도로 백필 도구의 Wikipedia 문서 HTML 캐시(`data/_verify/cache/wikipedia_html/`, 325개, 61 MB)가 실수로 커밋돼 있었다.
- **결정**:
  1. `image_url`과 `images` 목록에는 `https://upload.wikimedia.org/wikipedia/commons/…` 파일만 넣는다. `image_url`에 값을 넣으면 `image_license`와 `image_attribution`도 함께 둔다.
  2. `logo_url`에는 Commons 파일만 넣는다. `upload.wikimedia.org/wikipedia/commons/…`와 `commons.wikimedia.org/wiki/Special:FilePath/…` 형식을 모두 허용한다.
  3. 1·2에 맞지 않는 값은 `null`로 둔다. `app/validate.py`가 이 규칙을 강제하며, 중첩된 `raw_merged_records`도 검사한다.
  4. 사진은 `app/verify/wikipedia_image_backfill.py`로만 채운다. 이 도구는 무료 라이선스이고 저작자 표기가 있는 Commons 파일만 받는다.
  5. 라이선스 주장이 의심스러운 Commons 파일은 쓰지 않는다. 예를 들어 회사 로고를 "own work"로 올린 최근 업로드가 여기에 해당한다.
  6. 사이트는 Commons 사진만 표시한다. 출처는 저작자와 라이선스가 적힌 파일 페이지로 가는 링크로 밝힌다. CC 라이선스는 매체에 맞는 합리적 방식의 표시를 허용하며, 링크도 그중 하나다(CC BY-SA 4.0 §3(a)(2)).
  7. 백필 도구의 페이지 캐시(`data/_verify/cache/`)는 로컬 전용으로 두고 `.gitignore`에 넣는다.
- **근거**:
  - 제품 사진은 저작물인데, 출처 사이트에서 이용 허락을 받은 적이 없다. aitoolbuzz는 다른 사이트의 사진을 재게시하는 곳이다.
  - 링크 자체보다 두 가지가 위험하다. 하나는 우리 사이트에 임베드해 노출한 것이다. 다른 하나는 CC BY-SA 데이터에 섞여서 그 라이선스가 사진에도 적용되는 것처럼 보인 것이다.
  - 목적은 배포 중단이다. git 이력은 재작성하지 않는다.
- **영향**:
  - TechAPI #365: 데이터 17,384건과 로고 3개의 값을 지우고, 캐시를 제거하고, `data/LICENSE.md`에 사진 조항을 추가한다.
  - TechAPI #366: 사이트.
  - 이 문서: §6 스키마 주석, §9.2 소스 카탈로그, 부록 C 예시.
  - 해당 레코드의 썸네일은 Commons 백필 전까지 비어 있다.

---

## 24. 용어집

| 용어 | 정의 |
|---|---|
| **SoC** | System-on-Chip. CPU·GPU·모뎀 등이 하나의 칩에 통합된 시스템. 스마트폰의 두뇌. (Snapdragon, Exynos, A18 Pro 등) |
| **NPU** | Neural Processing Unit. AI 연산 전용 가속기 |
| **TOPS** | Tera Operations Per Second. NPU 성능 지표 |
| **Discrete GPU** | 독립 그래픽 카드 (RTX 5090 등). 통합 GPU와 대비 |
| **MSRP** | Manufacturer's Suggested Retail Price. 제조사 권장 소비자가 |
| **Slug** | URL 친화 식별자. `galaxy-s25` 같은 kebab-case |
| **JSONB** | Postgres의 바이너리 JSON 타입. 인덱싱·쿼리 가능 |
| **RLS** | Row Level Security. Postgres 행 단위 권한 |
| **ORM** | Object-Relational Mapping |
| **SLO** | Service Level Objective. 운영 목표 |
| **ADR** | Architecture Decision Record. 의사결정 기록 |
| **MVP** | Minimum Viable Product |
| **CC-BY-SA** | Creative Commons 저작자표시-동일조건변경허락 |
| **YAGNI** | You Aren't Gonna Need It. 미리 만들지 말라는 원칙 |
| **PR** | Pull Request |
| **CI/CD** | Continuous Integration / Continuous Deployment |

---

## 25. 참고자료

### 25.1 영감

- [OpenStreetMap](https://www.openstreetmap.org) — 데이터 라이선스
- [MusicBrainz](https://musicbrainz.org) — 데이터 모델·기여 시스템
- [The Movie Database (TMDB)](https://www.themoviedb.org) — API 설계
- [Wikidata](https://www.wikidata.org) — 구조화 데이터

### 25.2 도구

- [FastAPI](https://fastapi.tiangolo.com) — 백엔드
- [SQLModel](https://sqlmodel.tiangolo.com) — ORM
- [Supabase](https://supabase.com) — DB 호스팅
- [Scalar](https://scalar.com) — API 문서
- [Railway](https://railway.app) / [Fly.io](https://fly.io) — 배포

### 25.3 가이드

- [REST API Design Best Practices](https://restfulapi.net)
- [Twelve-Factor App](https://12factor.net)
- [Semantic Versioning](https://semver.org)
- [Conventional Commits](https://www.conventionalcommits.org)
- [Keep a Changelog](https://keepachangelog.com)
- [Choose a License](https://choosealicense.com)

### 25.4 추천 읽을거리

- "Designing Data-Intensive Applications" — Martin Kleppmann
- "API Design Patterns" — JJ Geewax
- "Domain-Driven Design Distilled" — Vaughn Vernon

---

# 부록 A: Day 1 To-Do

1. [x] `GetTechAPI` 조직 생성 (예약)
2. [x] `[메인테이너]/TechAPI` 개인 리포 생성
3. [x] Codespaces 셋업
4. [ ] 이 명세서를 리포 `docs/SPEC.md`로 커밋
5. [ ] `[메인테이너]/TechAPI/projects` → New project (`TechAPI Roadmap`) + 라벨·필드·뷰 셋업
6. [ ] `.github/profile/README.md` (조직 페이지) 작성 — Phase 2까지 placeholder
7. [ ] dbdiagram.io에 ERD 그리기 (Brand, SoC, Smartphone, GPU)
8. [ ] Supabase 프로젝트 생성 → 마이그레이션 1회
9. [ ] FastAPI 초기 셋업 → `GET /v1/health` 동작 확인
10. [ ] `data/smartphones/galaxy-s25.json` 한 건 작성
11. [ ] `scripts/seed.py`로 DB 주입 → `GET /v1/smartphones/galaxy-s25` 확인
12. [ ] README, LICENSE (MIT), .gitignore, .env.example 셋업

이 12개가 끝나면 **TechAPI는 살아있는 프로젝트**입니다.

---

# 부록 B: 환경 변수 카탈로그

`.env.example`:

```bash
# === Database ===
DATABASE_URL=postgresql://user:pass@host:5432/dbname
DATABASE_POOL_SIZE=10

# === Supabase ===
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_KEY=eyJ...   # 시크릿, 절대 클라이언트 노출 X

# === API ===
API_HOST=0.0.0.0
API_PORT=8000
API_ENV=development           # development | staging | production
API_BASE_URL=http://localhost:8000

# === Security ===
SECRET_KEY=...                # JWT/세션 (Phase 4+)
CORS_ORIGINS=http://localhost:3000,https://techpicks.app

# === Logging ===
LOG_LEVEL=INFO
SENTRY_DSN=https://...        # 선택

# === External Services ===
REDIS_URL=redis://localhost:6379    # 선택 (Phase 2+)

# === Scoring ===
SCORING_CONFIG_PATH=./config/scoring.yaml
```

⚠️ `.env`는 절대 git에 commit하지 마세요. `.gitignore`에 포함 확인.

---

# 부록 C: API 응답 전체 예시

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

# 부록 D: 조직 마이그레이션 체크리스트

Phase 2 진입 시 `[메인테이너]/TechAPI` → `GetTechAPI/techapi` 이전 절차.

### D.1 사전 (1일 전)
- [ ] 모든 로컬 변경 commit + push
- [ ] 환경 변수 백업 (password manager)
- [ ] GitHub Actions Secrets 목록 작성
- [ ] 외부 통합 (webhooks) 목록 작성
- [ ] 도메인·DNS 백업 (있다면)
- [ ] 마이그레이션 알림 (있다면 사용자/기여자에게)

### D.2 Transfer 실행 (10분)
- [ ] `github.com/[메인테이너]/TechAPI/settings` 접속
- [ ] (선택) Repository name: `TechAPI` → `techapi` rename
- [ ] 페이지 하단 Danger Zone → Transfer ownership
- [ ] New owner: `GetTechAPI` 입력
- [ ] 확인용 리포명 재입력
- [ ] Transfer 클릭 → 완료

### D.3 사후 정리 (1시간)
- [ ] 로컬: `git remote set-url origin https://github.com/GetTechAPI/techapi.git`
- [ ] `git remote -v`로 확인
- [ ] GitHub Actions Secrets 재입력 (전부 복사)
- [ ] 외부 통합 webhooks 재설정 (Discord, Slack 등)
- [ ] Codespaces 신규 생성 → devcontainer 정상 동작 확인
- [ ] Railway/Fly 배포 시크릿 GitHub 연결 갱신
- [ ] 도메인 DNS / verified 도메인 재설정 (조직 settings)

### D.4 검증 (당일)
- [ ] 옛 URL 접속 → 새 URL로 자동 리다이렉트 확인
- [ ] `git clone https://github.com/GetTechAPI/techapi.git` 정상
- [ ] PR 새로 만들기 → CI 정상 동작
- [ ] 프로덕션 배포 정상 (`/v1/health` 200)
- [ ] DB 연결 정상
- [ ] Sentry/모니터링 정상 보고

### D.5 외부 업데이트 (1주일 안에)
- [ ] README의 모든 옛 URL 업데이트
- [ ] 다른 리포에서 참조 업데이트
- [ ] 트위터/블루스카이 프로필
- [ ] 개인 이력서·포트폴리오
- [ ] 외부 글·블로그에서 링크 업데이트
- [ ] 패키지 매니페스트 (PyPI 등, Phase 4+)

### D.6 마무리
- [ ] 조직 프로필 README 본격 작성 (`.github/profile/README.md`)
- [ ] `api-data` 등 두 번째 리포 분리 작업 시작
- [ ] ADR-004 → "Completed" 상태로 업데이트
- [ ] 명세서 §5.1을 "현재"가 아닌 "과거"로 마킹

---

**문서 끝**

| | |
|---|---|
| **버전** | v1.0 — Ready for implementation |
| **다음 검토** | Phase 1 진입 시 |
| **라이선스** | CC-BY 4.0 |

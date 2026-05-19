# AI Web Automation Testing Platform — Design Document

**Date:** 2026-05-19  
**Status:** Approved  
**Scope:** Full product (product-ready, not prototype)  
**Language:** Vietnamese (spec), Code: English  

---

## 1. Overview

Nền tảng kiểm thử web tự động hóa bằng AI, trong đó LLM đóng vai trò "bộ não" phía sau: hiểu yêu cầu test bằng ngôn ngữ tự nhiên, sinh test plan/test step, điều khiển trình duyệt qua Playwright, tự self-heal khi selector thay đổi, phân tích kết quả và sinh báo cáo. Toàn bộ nền tảng expose ra ngoài qua MCP server giao thức HTTP (Streamable HTTP) để các client như Claude Desktop, Claude Code, Cursor hoặc bất kỳ MCP client nào cũng có thể gọi vào để chạy test.

### 1.1 Goals

- Cho phép người dùng tạo test case từ ngôn ngữ tự nhiên, LLM tự dịch thành executable steps.
- Chạy test trên Playwright headless với video, trace, screenshot recording.
- Self-heal selector khi UI thay đổi: heuristic trước, LLM sau.
- Phân tích lỗi bằng LLM (failure analysis) và đề xuất fix.
- Expose toàn bộ chức năng qua MCP Streamable HTTP server.
- Có web UI để quản lý test suite, xem report, live log streaming.
- Production-ready: auth, queue, persistence, observability, Docker Compose, CI/CD.

### 1.2 Non-Goals

- Multi-tenant (mục tiêu single-tenant + user accounts, dễ mở rộng sau).
- Cloud-native managed service (self-hosted là primary target).
- Visual regression testing pixel-perfect (chỉ có screenshot on failure, không có diff engine phức tạp).
- Mobile app native testing (chỉ hỗ trợ web browser qua Playwright).

---

## 2. Architecture Overview

### 2.1 System Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                          Nginx / Caddy                              │
│                     (Reverse Proxy + Static Files)                  │
└──────────────┬──────────────────────────────┬───────────────────────┘
               │                              │
      ┌────────▼────────┐            ┌───────▼────────┐
      │   Next.js Web   │            │   FastAPI API  │
      │   (Port 3000)   │            │   (Port 8000)  │
      └─────────────────┘            └───────┬────────┘
                                             │
                              ┌──────────────┼──────────────┐
                              │              │              │
                        ┌─────▼─────┐ ┌──────▼──────┐ ┌────▼────┐
                        │ REST API  │ │  MCP HTTP   │ │Prometheus│
                        │  /api/*   │ │   /mcp      │ │/metrics  │
                        └───────────┘ └─────────────┘ └─────────┘
                                             │
                              ┌──────────────▼──────────────┐
                              │      Celery Worker          │
                              │  (Playwright + LLM calls)   │
                              │       (Port N/A)            │
                              └──────────────┬──────────────┘
                                             │
                              ┌──────────────┼──────────────┐
                        ┌─────▼─────┐ ┌──────▼──────┐ ┌────▼────┐
                        │  Postgres │ │    Redis    │ │ Artifact│
                        │   (5432)  │ │   (6379)    │ │ Storage │
                        └───────────┘ └─────────────┘ └─────────┘
```

### 2.2 Services

| Service | Tech | Port | Mô tả |
|---------|------|------|-------|
| `api` | FastAPI (Python 3.11) | 8000 | REST API + MCP Streamable HTTP server cùng process. Auth, business logic, DB access. |
| `worker` | Celery + Playwright (Python) | — | Nhận job từ Redis, chạy Playwright headless, gọi LLM để self-heal và analyze. |
| `web` | Next.js 14 (TypeScript) | 3000 | Dashboard, Test Editor, Report Viewer, Settings. SSR qua App Router. |
| `postgres` | Postgres 16 | 5432 | Persistence: users, suites, tests, runs, steps, artifacts, api_keys. Alembic migrations. |
| `redis` | Redis 7 | 6379 | Celery broker + result backend + rate-limit cache. |
| `nginx` | Nginx / Caddy | 80/443 | Reverse proxy. Route `/` → web, `/api/*` & `/mcp` → api. Static file serving. |

### 2.3 Monorepo Structure

```
ai-test-platform/
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── docker-compose.prod.yml
├── Makefile
├── .github/workflows/ci.yml
│
├── api/                    # FastAPI backend + MCP server
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/0001_init.py
│   └── app/
│       ├── main.py
│       ├── config.py
│       ├── database.py
│       ├── deps.py
│       ├── security.py
│       ├── logging_conf.py
│       ├── metrics.py
│       ├── models/
│       ├── schemas/
│       ├── routers/
│       ├── services/
│       ├── llm/
│       │   ├── base.py
│       │   ├── anthropic_provider.py
│       │   ├── openai_provider.py
│       │   ├── local_provider.py
│       │   └── prompts/
│       │       ├── spec_to_steps.j2
│       │       ├── failure_analysis.j2
│       │       ├── selector_heal.j2
│       │       └── visual_assertion.j2
│       ├── mcp_server/
│       │   ├── server.py
│       │   └── tools.py
│       └── tasks/
│           ├── celery_app.py
│           └── run_test.py
│
├── worker/                 # Celery worker (share api/app qua Docker volume)
│   ├── Dockerfile
│   └── runner/
│       ├── __init__.py
│       ├── executor.py
│       ├── actions.py
│       ├── self_heal.py
│       └── artifacts.py
│
├── web/                    # Next.js 14 frontend
│   ├── Dockerfile
│   ├── package.json
│   ├── next.config.mjs
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx
│   │   ├── login/page.tsx
│   │   ├── suites/page.tsx
│   │   ├── suites/[id]/page.tsx
│   │   ├── tests/[id]/page.tsx
│   │   ├── runs/[id]/page.tsx
│   │   └── settings/page.tsx
│   ├── components/
│   └── lib/
│
├── infra/                  # Infrastructure configs
│   ├── nginx.conf
│   └── k8s/                # Kubernetes manifests cơ bản
│
├── tests/                  # Integration & E2E tests
│   ├── api/
│   ├── runner/
│   └── e2e/
│
└── docs/                   # Documentation
    ├── architecture.md
    ├── mcp-integration.md
    ├── api.md
    └── deployment.md
```

---

## 3. Component Design

### 3.1 API Server (FastAPI)

#### Core Modules

| Module | Responsibility |
|--------|----------------|
| `main.py` | FastAPI app factory, mount MCP server tại `/mcp`, include tất cả routers, middleware (CORS, rate limit, logging) |
| `config.py` | Pydantic Settings: `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET`, `ANTHROPIC_API_KEY`, `LLM_PROVIDER`, `S3_*`, `ARTIFACT_STORAGE` |
| `database.py` | SQLAlchemy 2.0 async engine (`create_async_engine`), `AsyncSessionLocal`, declarative base |
| `deps.py` | FastAPI dependencies: `get_db` (AsyncSession), `get_current_user` (JWT/API key), `require_role(role)` |
| `security.py` | JWT encode/decode (`jose`), argon2 password hash (`passlib`), API key generate (`secrets.token_urlsafe`) và verify (hash lookup) |
| `logging_conf.py` | `structlog` config: JSON renderer, add request_id, timestamp, level |
| `metrics.py` | `prometheus-client` counters/histograms cho test runs, LLM calls, healing attempts |

#### Domain Models (SQLAlchemy)

**`User`**
- `id`: UUID PK
- `email`: str, unique, indexed
- `hashed_password`: str (argon2)
- `role`: enum(`admin`, `editor`, `viewer`), default `editor`
- `created_at`, `updated_at`: datetime

**`ApiKey`**
- `id`: UUID PK
- `user_id`: FK → User
- `key_hash`: str (argon2 hash của key gốc `atp_<random32>`)
- `name`: str (label cho user)
- `last_used_at`: datetime, nullable
- `revoked`: bool, default False
- `created_at`: datetime

**`TestSuite`**
- `id`: UUID PK
- `name`: str
- `description`: str, nullable
- `base_url`: str (URL gốc cho tất cả test trong suite)
- `owner_id`: FK → User
- `created_at`, `updated_at`: datetime

**`TestCase`**
- `id`: UUID PK
- `suite_id`: FK → TestSuite
- `name`: str
- `natural_language_spec`: text (input từ user)
- `steps_json`: JSONB (mảng step objects)
- `selectors_version`: int, default 1 (tăng khi self-heal update)
- `created_at`, `updated_at`: datetime

**`TestRun`**
- `id`: UUID PK
- `test_id`: FK → TestCase
- `status`: enum(`pending`, `running`, `passed`, `failed`, `needs_healing`, `cancelled`)
- `browser`: enum(`chromium`, `firefox`, `webkit`), default `chromium`
- `headless`: bool, default True
- `env_vars`: JSONB, nullable
- `started_at`, `finished_at`: datetime, nullable
- `triggered_by`: FK → User
- `idempotency_key`: str, unique, nullable (24h TTL trong Redis)

**`RunStep`**
- `id`: UUID PK
- `run_id`: FK → TestRun
- `step_id`: str (reference tới step trong steps_json)
- `status`: enum(`pending`, `running`, `passed`, `failed`, `skipped`)
- `started_at`, `finished_at`: datetime, nullable
- `error_msg`: text, nullable
- `screenshot_path`: str, nullable
- `healed`: bool, default False
- `original_selector`: str, nullable
- `healed_selector`: str, nullable

**`Artifact`**
- `id`: UUID PK
- `run_id`: FK → TestRun
- `type`: enum(`screenshot`, `video`, `trace`, `log`, `har`)
- `path`: str (local path hoặc S3 key)
- `url`: str, nullable (presigned URL nếu S3)
- `size_bytes`: int
- `created_at`: datetime

#### Routers

| Router | Endpoints | Auth |
|--------|-----------|------|
| `auth` | POST `/auth/login`, POST `/auth/refresh`, POST `/auth/logout` | Public (login), JWT (refresh/logout) |
| `suites` | CRUD `/suites`, `/suites/{id}` | JWT or API key |
| `tests` | CRUD `/tests`, `/tests/{id}`, POST `/tests/{id}/generate-steps` | JWT or API key |
| `runs` | POST `/runs`, GET `/runs/{id}`, GET `/runs/{id}/status`, GET `/runs/{id}/report`, POST `/runs/{id}/retry`, POST `/runs/{id}/cancel` | JWT or API key |
| `reports` | GET `/reports/{run_id}`, GET `/reports/{run_id}/artifacts/{artifact_id}` | JWT or API key |
| `api_keys` | CRUD `/api-keys` | JWT only |
| `health` | GET `/healthz`, GET `/readyz` | Public |
| `metrics` | GET `/metrics` | Public (hoặc IP whitelist) |

#### Services

- `TestService`: tạo test, generate steps qua LLM, validate steps JSON schema
- `RunService`: enqueue test run, cancel run, retry run
- `ReportService`: tổng hợp report từ RunStep + Artifact
- `LLMOrchestrator`: chọn provider, gọi LLM với prompt template, parse structured output

### 3.2 LLM Layer

#### Provider Adapter Pattern

```python
class LLMProvider(ABC):
    @abstractmethod
    async def generate_steps(self, spec: str, base_url: str) -> list[Step]: ...
    
    @abstractmethod
    async def analyze_failure(self, run_context: dict) -> FailureAnalysis: ...
    
    @abstractmethod
    async def heal_selector(self, dom_snippet: str, intent: str, failed_selector: str) -> str: ...
```

**Implementations:**
- `AnthropicProvider` (default): dùng `anthropic` SDK, model `claude-sonnet-4-6` cho generate, `claude-opus-4-7` cho complex analysis
- `OpenAIProvider`: dùng `openai` SDK, model `gpt-4o`
- `LocalProvider`: dùng `ollama` hoặc `vllm` qua OpenAI-compatible API

**Prompt Templates (Jinja2):**
- `spec_to_steps.j2`: Dịch natural language spec thành mảng step JSON. Yêu cầu output JSON schema strict.
- `failure_analysis.j2`: Phân tích screenshot + log + DOM để tìm root cause và đề xuất fix.
- `selector_heal.j2`: Nhận DOM snippet (pruned), intent của step, selector cũ → trả selector mới + confidence.
- `visual_assertion.j2`: So sánh expected vs actual visual state (ít dùng hơn, để mở rộng).

**Structured Output:** Dùng `response_format={"type": "json_object"}` (OpenAI) hoặc `tool_use` với JSON schema (Anthropic). Không parse free-text.

### 3.3 MCP Server

#### Transport
- Streamable HTTP (spec mới nhất, thay thế SSE transport cũ).
- Mount tại `/mcp` trong FastAPI app.
- Dùng `mcp` Python SDK chính thức, version `>= 1.2`.

#### Auth
- MCP requests đi qua cùng auth middleware với REST API.
- Validate `X-API-Key` header hoặc `Authorization: Bearer <jwt>`.

#### Tools

| Tool | Input | Output | Mô tả |
|------|-------|--------|-------|
| `create_test_suite` | `name`, `description`, `base_url` | `suite_id` | Tạo suite mới |
| `create_test_case` | `suite_id`, `name`, `natural_language_spec` | `test_id`, `steps_json` | LLM dịch spec → steps |
| `run_test` | `test_id`, `browser?`, `headless?`, `env_vars?` | `run_id` | Enqueue job, trả run_id ngay |
| `get_run_status` | `run_id` | `status`, `progress_pct`, `current_step`, timestamps | Poll status |
| `get_run_report` | `run_id` | `summary`, `steps[]`, `artifacts[]`, `ai_analysis?` | Full report |
| `list_tests` | `suite_id?` | `tests[]` (paginated) | List test cases |
| `list_runs` | `test_id?`, `status?` | `runs[]` (paginated) | List test runs |
| `analyze_failure` | `run_id` | `analysis`, `suggested_fix`, `confidence` | LLM phân tích |
| `self_heal_test` | `test_id`, `run_id` | `healed_steps`, `changes[]` | Heuristic + LLM update selectors |

### 3.4 Worker (Celery + Playwright)

#### Architecture

- Celery worker chạy trong container `worker`.
- Mỗi test run = 1 Celery task (`tasks.run_test.execute_test_run`).
- Worker khởi động Playwright browser context mới cho mỗi run (isolation).

#### Executor (`runner/executor.py`)

```python
async def execute_test_run(run_id: UUID):
    test_run = await fetch_test_run(run_id)
    steps = test_run.test_case.steps_json
    
    async with async_playwright() as p:
        browser = await p[test_run.browser].launch(headless=test_run.headless)
        context = await browser.new_context(
            record_video_dir=f"/artifacts/{run_id}/videos/",
            viewport={"width": 1280, "height": 720}
        )
        page = await context.new_page()
        
        for step in steps:
            await execute_step(page, step, run_id)
        
        await context.close()
        await browser.close()
        await save_artifacts(run_id)
```

#### Action Handlers (`runner/actions.py`)

| Action | Params | Playwright API |
|--------|--------|----------------|
| `navigate` | `url` | `page.goto(url)` |
| `click` | `target` | `page.locator(target).click()` |
| `type` | `target`, `value` | `page.locator(target).fill(value)` |
| `select` | `target`, `value` | `page.locator(target).select_option(value)` |
| `wait_for` | `target`, `condition?` | `page.wait_for_selector(target)` hoặc `wait_for_function` |
| `assert_visible` | `target` | `expect(page.locator(target)).to_be_visible()` |
| `assert_text` | `target`, `value` | `expect(page.locator(target)).to_have_text(value)` |
| `assert_url` | `value` | `expect(page).to_have_url(value)` |
| `screenshot` | `name?` | `page.screenshot(path=...)` |
| `extract` | `target`, `attribute?` | `page.locator(target).get_attribute(...)` hoặc `inner_text()` |
| `custom_js` | `script` | `page.evaluate(script)` |

#### Self-Heal Pipeline (`runner/self_heal.py`)

**Strategy: Heuristic trước, LLM sau.**

1. **Original selector fail** → capture DOM snapshot (pruned, max 100 nodes relevant).
2. **Heuristic phase** (không tốn LLM token):
   - Fuzzy match by text content: `text=...`
   - Match by ARIA label: `[aria-label="..."]`
   - Match by placeholder: `[placeholder="..."]`
   - XPath fuzzy: normalize-space() contains text
   - CSS partial: class prefix/suffix match
3. **Nếu heuristic thất bại** → gọi LLM (`heal_selector`):
   - Input: DOM snippet + step intent (từ natural_language_spec) + failed selector
   - Output: new selector + confidence score (0.0–1.0)
   - Nếu confidence >= 0.7: retry với selector mới
4. **Retry loop**: Tối đa `MAX_HEAL_RETRIES = 2` lần. Nếu vẫn fail → mark step failed.

#### Artifacts (`runner/artifacts.py`)

- **Storage backend**: Local filesystem (default, mount volume `./data/artifacts`) hoặc S3-compatible (MinIO trong compose, hoặc AWS S3).
- **Loại artifacts**:
  - Screenshot on failure (PNG)
  - Video recording (WebM)
  - Playwright trace (ZIP)
  - HAR file (network log)
- **Presigned URL**: Nếu dùng S3, API sinh presigned URL 15 phút cho client download.

### 3.5 Web UI (Next.js 14)

#### Pages

| Route | Mô tả | Key Features |
|-------|-------|--------------|
| `/login` | Authentication | Email/password form, JWT login, redirect sau auth |
| `/` | Dashboard | Tổng quan: số suites, pass/fail rate 7 ngày, runs gần đây |
| `/suites` | Suite List | Table suites, search, pagination, button "Create Suite" |
| `/suites/[id]` | Suite Detail | List test cases trong suite, run all tests button |
| `/tests/[id]` | Test Editor | Monaco Editor cho JSON steps, textarea natural language, button "Generate Steps" (gọi API), save, run test |
| `/runs/[id]` | Run Viewer | Live progress (SSE streaming), step-by-step status, screenshot gallery, video player, AI failure analysis panel |
| `/settings` | Settings | Quản lý API keys (tạo/xóa), chọn LLM provider, dark mode toggle |

#### Stack & Patterns

- **Framework**: Next.js 14 App Router
- **Styling**: Tailwind CSS + shadcn/ui component library
- **State Management**: TanStack Query (server state), Zustand (client state: auth, theme)
- **API Client**: `axios` hoặc native `fetch` với interceptors cho JWT refresh
- **Real-time**: Server-Sent Events (SSE) cho run log/progress streaming
- **Theme**: Dark mode default, toggle light/dark

---

## 4. Data Flow

### 4.1 Happy Path: Create → Run → Report

```
User (Web UI hoặc MCP Client)
    │
    ▼
[1] Tạo Suite + Test Case
    ├── Web: Form POST /api/suites + /api/tests
    ├── MCP: Tool create_test_suite + create_test_case
    │
    ▼
API Server ──► LLM Orchestrator ──► Anthropic/OpenAI/Local
    │              │
    │              └── Natural language spec ──► Steps JSON
    │
    ▼
[2] Chạy Test
    ├── Web: Button "Run Test" POST /api/runs
    ├── MCP: Tool run_test(test_id)
    │
    ▼
API Server ──► Celery task enqueue (Redis)
    │
    ▼
Worker poll job ──► Launch Playwright browser
    │
    ▼
[3] Execute Steps
    │
    ├── Step Success ──► Update RunStep.status = "passed"
    │
    └── Selector Fail ──► Self-Heal Pipeline
            │
            ├── Heuristic Success ──► Retry, mark healed=true
            ├── LLM Heal Success ──► Retry, mark healed=true
            └── Heal Fail ──► Mark step "failed", capture screenshot
    │
    ▼
[4] Cleanup
    ├── Browser close
    ├── Save video/trace/screenshot → Artifact Storage
    ├── Update TestRun.status = passed/failed/needs_healing
    └── Push SSE event (nếu có listeners)
    │
    ▼
[5] User xem kết quả
    ├── Web: /runs/[id] auto-update qua SSE
    ├── MCP: Poll get_run_status(run_id) ──► get_run_report(run_id)
    │
    ▼
[6] (Optional) AI Analysis
    └── MCP: analyze_failure(run_id) ──► LLM phân tích screenshot + log
```

### 4.2 State Machine

```
                    ┌─────────────┐
                    │   pending   │
                    └──────┬──────┘
                           │ enqueue
                           ▼
                    ┌─────────────┐
                    │   running   │◄──────┐
                    └──────┬──────┘       │ cancel
                           │              │
           ┌───────────────┼──────────────┤
           ▼               ▼              ▼
     ┌─────────┐    ┌──────────┐   ┌───────────┐
     │ passed  │    │  failed  │   │ cancelled │
     └─────────┘    └──────────┘   └───────────┘
                           │
                           ▼ (nếu có step cần heal)
                    ┌─────────────┐
                    │needs_healing│
                    └─────────────┘
```

- Chỉ cho phép transition: `pending → running`, `running → {passed, failed, needs_healing}`, `pending → cancelled`.
- Không cho phép reverse transition (vd: `passed → failed`).

### 4.3 Idempotency

- `run_test` API hỗ trợ idempotency key (UUID) qua header `Idempotency-Key`.
- API lưu key trong Redis với TTL 24h.
- Nếu key trùng và run đã tồn tại → trả `run_id` cũ (409 Conflict hoặc 200 with existing run).

---

## 5. Error Handling

| Tầng | Lỗi | Cách xử lý | Response |
|------|-----|------------|----------|
| **Validation** | Pydantic validation fail | Trả 422 với chi tiết field lỗi | `{"detail": [...]}` |
| **Auth** | Token hết hạn / API key sai | 401 Unauthorized / 403 Forbidden | Log attempt, rate limit by IP |
| **LLM** | Rate limit, timeout, invalid JSON | Retry exponential backoff (max 3 lần, delay 1s→2s→4s). Fallback: trả 503 nếu hoàn toàn fail | `{"error": "LLM_UNAVAILABLE"}` |
| **Celery** | Worker crash, Redis disconnect | Celery retry: max 3, countdown 60s. Dead letter queue sau hết retry. API có `/runs/{id}/retry` | 500 internal, log chi tiết |
| **Playwright** | Browser crash, navigation timeout | Capture screenshot + trace, mark step failed. Continue nếu `on_failure: "continue"`. Abort nếu `"abort"` | Step status = failed |
| **Self-Heal** | Heuristic + LLM đều fail | Mark run `needs_healing`. Không tự động retry lại toàn bộ run | Run status = needs_healing |
| **Storage** | Disk full, S3 500 | Local fallback nếu S3 fail. Queue retry với backoff. Alert qua log metric | 503, retry sau |

---

## 6. Security

### 6.1 Authentication

| Method | Use Case | Implementation |
|--------|----------|----------------|
| JWT Access Token | Web UI session | HS256, 15 phút TTL, trả qua HttpOnly cookie |
| JWT Refresh Token | Renew access token | HS256, 7 ngày TTL, lưu trong DB để revoke |
| API Key | Programmatic access (MCP, scripts) | `atp_<random32>`, hash argon2 trong DB, header `X-API-Key` |

### 6.2 Authorization (RBAC)

| Role | Permissions |
|------|-------------|
| `admin` | Full access: CRUD all, manage users, system settings |
| `editor` | CRUD own suites/tests, run tests, view reports, manage own API keys |
| `viewer` | View suites/tests/runs/reports, không thể tạo/sửa/chạy |

### 6.3 Rate Limiting

- Per API key: 100 req/phút (REST), 30 req/phút (MCP tools).
- Per IP: 10 login attempts/phút.
- Implementation: Redis-backed sliding window (`slowapi` hoặc custom Starlette middleware).

### 6.4 Secrets Management

- Tất cả secrets qua environment variables.
- `.env.example` đầy đủ với placeholder, không chứa giá trị thật.
- `ANTHROPIC_API_KEY`, `JWT_SECRET`, `DB_PASSWORD` sinh ngẫu nhiên nếu user không set.
- Không hardcode bất kỳ secret nào trong source code.

### 6.5 Input Security

- Pydantic v2 validation toàn bộ input.
- SQL injection: Không có raw SQL, dùng SQLAlchemy ORM parameterized queries.
- XSS: Web UI dùng React (auto-escape), API trả JSON.
- CSRF: Không cần cho API-first (JWT + API key), web UI dùng SameSite cookie.

---

## 7. Observability

### 7.1 Logging

- **Framework**: `structlog` với JSON renderer.
- **Mỗi request**: request_id (UUID), timestamp, method, path, status_code, duration_ms, user_id.
- **Worker**: task_id, run_id, step_id, action, status, error_msg.
- **Log level**: INFO cho production, DEBUG cho development (qua env `LOG_LEVEL`).

### 7.2 Metrics (Prometheus)

| Metric | Type | Labels |
|--------|------|--------|
| `test_runs_total` | Counter | `status`, `browser` |
| `test_run_duration_seconds` | Histogram | `browser` |
| `llm_requests_total` | Counter | `provider`, `status` |
| `llm_request_duration_seconds` | Histogram | `provider`, `operation` |
| `healing_attempts_total` | Counter | `strategy` (heuristic/llm), `success` (true/false) |
| `celery_tasks_total` | Counter | `task_name`, `status` |
| `api_requests_total` | Counter | `method`, `path`, `status_code` |

### 7.3 Tracing

- **OpenTelemetry** (optional, enable qua env `OTEL_ENABLED=true`).
- Trace propagation qua API → Celery → Worker.
- OTLP exporter đến Jaeger/Tempo nếu có.

### 7.4 Error Tracking

- **Sentry** SDK (optional, `SENTRY_DSN`).
- Hook vào FastAPI exception handler và Celery task failure handler.

### 7.5 Health Checks

| Endpoint | Purpose | Check |
|----------|---------|-------|
| `/healthz` | Liveness | Process running |
| `/readyz` | Readiness | DB connection + Redis connection OK |

---

## 8. Testing Strategy

### 8.1 API Tests

- **Framework**: pytest, pytest-asyncio, httpx.
- **DB**: Testcontainers (Postgres) hoặc SQLite in-memory cho unit test nhanh.
- **Coverage target**: 80%+.
- **Key test suites**:
  - Auth: login, refresh, API key verify
  - Suite/Test CRUD: create, read, update, delete
  - Run lifecycle: enqueue, status transition, retry
  - MCP integration: gọi tools qua HTTP, verify response schema

### 8.2 Worker Tests

- **Framework**: pytest.
- **Mock**: Playwright page (dùng `unittest.mock.AsyncMock`), LLM provider (return fixed response).
- **Key test suites**:
  - Action handlers: navigate, click, assert
  - Self-heal: heuristic matching, LLM fallback
  - Artifact storage: local save, S3 upload

### 8.3 Web Tests

- **Unit**: vitest + React Testing Library.
- **E2E**: Playwright (meta-test — test chính nền tảng bằng chính nền tảng).
- **Key paths**:
  - Login → Dashboard
  - Create suite → Create test → Generate steps → Run test → View report

### 8.4 Pre-commit Hooks

```yaml
# .pre-commit-config.yaml (hoặc custom script)
- ruff check . && ruff format .
- mypy api/ worker/
- eslint web/ && prettier --check web/
- pytest tests/api/ -q --tb=short
```

### 8.5 CI/CD (GitHub Actions)

```yaml
# .github/workflows/ci.yml
on: [push, pull_request]

jobs:
  lint-python:
    steps: ruff, black --check, mypy
  
  lint-web:
    steps: eslint, prettier --check, tsc --noEmit
  
  test-api:
    services: postgres
    steps: pytest tests/api/ --cov --cov-report=xml
  
  test-worker:
    steps: pytest tests/runner/ --cov
  
  test-web:
    steps: vitest run --coverage
  
  build-images:
    needs: [lint-python, lint-web, test-api, test-worker]
    steps: docker build api/, docker build worker/, docker build web/
  
  push-images:
    if: github.ref == 'refs/heads/main'
    needs: build-images
    steps: push to GHCR
```

---

## 9. Deployment

### 9.1 Local Development (Docker Compose)

```bash
# Clone repo
cp .env.example .env
# Edit .env: set ANTHROPIC_API_KEY, JWT_SECRET

docker-compose up --build

# Truy cập:
# Web UI: http://localhost
# API Docs: http://localhost/api/docs
# MCP: http://localhost/mcp
```

### 9.2 Production (Docker Compose)

```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

**`docker-compose.prod.yml` overrides:**
- Restart policy: `unless-stopped`
- Resource limits: API 1GB RAM, Worker 2GB RAM
- Logging driver: `json-file` với max-size, max-file
- Environment: `LOG_LEVEL=INFO`, `ARTIFACT_STORAGE=s3`

### 9.3 Kubernetes (Basic Manifests)

`infra/k8s/` bao gồm:
- `namespace.yaml`
- `postgres-deployment.yaml` + `postgres-pvc.yaml` + `postgres-service.yaml`
- `redis-deployment.yaml` + `redis-service.yaml`
- `api-deployment.yaml` + `api-service.yaml` + `api-hpa.yaml`
- `worker-deployment.yaml` (không cần Service, chỉ consumer)
- `web-deployment.yaml` + `web-service.yaml`
- `ingress.yaml` (NGINX Ingress Controller)

---

## 10. Documentation

| Document | Audience | Content |
|----------|----------|---------|
| `README.md` | Developer/User | Quickstart 5 phút, prerequisites, docker-compose up |
| `docs/architecture.md` | Developer | Kiến trúc chi tiết, data flow, component interaction |
| `docs/mcp-integration.md` | MCP Client User | Cách kết nối Claude Desktop/Code/Cursor, tool reference, ví dụ |
| `docs/api.md` | API User | OpenAPI schema, auth, rate limits, error codes |
| `docs/deployment.md` | DevOps/SRE | Docker, Docker Compose prod, K8s, monitoring, backup |

---

## 11. Decisions Log

| Decision | Option Chosen | Alternatives | Rationale |
|----------|---------------|--------------|-----------|
| Backend language | Python | Node.js, Go | Playwright Python SDK mature, MCP SDK Python chính thức, AI/ML ecosystem |
| Frontend framework | Next.js 14 | Vue, Svelte | App Router, SSR, ecosystem shadcn/ui, team familiarity |
| Queue | Celery + Redis | RQ, Bull, custom | Celery ecosystem成熟, retry, dead letter, monitoring built-in |
| MCP Transport | Streamable HTTP | SSE (legacy) | Spec mới nhất, stateless, dễ scale |
| Self-heal strategy | Heuristic → LLM | LLM only, manual only | Tiết kiệm 70-80% LLM call, vẫn automation |
| Build scope | Full product | MVP first | User yêu cầu product-ready một lần |
| LLM Provider default | Anthropic Claude | OpenAI, Local | Claude strong với reasoning, structured output tốt |
| Auth | JWT + API Key | OAuth2, SSO | Đơn giản, self-hosted, đủ cho single-tenant |
| DB | Postgres 16 | MySQL, SQLite | JSONB cho steps, async driver mature |

---

## 12. Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| LLM API key không được set | Critical | Startup check, fail fast với clear error message, `.env.example` documented |
| Playwright Docker image lớn (~2GB) | Medium | Dùng base image `mcr.microsoft.com/playwright/python`, multi-stage build, layer caching |
| LLM rate limit khi chạy nhiều test | Medium | Queue job, limit concurrent worker, exponential backoff, optional local LLM fallback |
| Selector self-heal không đủ tin cậy | Medium | Heuristic đa dạng, confidence threshold, manual review cho `needs_healing` |
| MCP spec breaking changes | Low | Pin `mcp` SDK version, abstraction layer cho transport |

---

*Document approved. Ready for implementation planning.*

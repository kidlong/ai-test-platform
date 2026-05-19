# AI Web Automation Testing Platform — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a production-ready AI-powered web automation testing platform with FastAPI backend, Next.js frontend, Celery/Playwright worker, and MCP Streamable HTTP server exposure.

**Architecture:** Unified FastAPI process serves both REST API and MCP Streamable HTTP. Celery workers consume jobs from Redis to execute Playwright tests. LLM providers (Anthropic default) translate natural language to test steps and heal broken selectors. Next.js web UI provides dashboard, test editor, and report viewer.

**Tech Stack:** Python 3.11, FastAPI, SQLAlchemy 2.0 (async), Celery, Playwright, Anthropic/OpenAI SDK, Next.js 14, Tailwind CSS, shadcn/ui, Postgres 16, Redis 7, Nginx

---

## File Structure Map

```
ai-test-platform/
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
│       ├── __init__.py
│       ├── main.py
│       ├── config.py
│       ├── database.py
│       ├── deps.py
│       ├── security.py
│       ├── logging_conf.py
│       ├── metrics.py
│       ├── models/
│       │   ├── __init__.py
│       │   ├── user.py
│       │   ├── api_key.py
│       │   ├── suite.py
│       │   ├── test_case.py
│       │   ├── test_run.py
│       │   ├── run_step.py
│       │   └── artifact.py
│       ├── schemas/
│       │   ├── __init__.py
│       │   ├── auth.py
│       │   ├── suite.py
│       │   ├── test_case.py
│       │   ├── test_run.py
│       │   └── common.py
│       ├── routers/
│       │   ├── __init__.py
│       │   ├── auth.py
│       │   ├── suites.py
│       │   ├── tests.py
│       │   ├── runs.py
│       │   ├── reports.py
│       │   ├── api_keys.py
│       │   └── health.py
│       ├── services/
│       │   ├── __init__.py
│       │   ├── test_service.py
│       │   ├── run_service.py
│       │   ├── report_service.py
│       │   └── llm_orchestrator.py
│       ├── llm/
│       │   ├── __init__.py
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
│       │   ├── __init__.py
│       │   ├── server.py
│       │   └── tools.py
│       └── tasks/
│           ├── __init__.py
│           ├── celery_app.py
│           └── run_test.py
│
├── worker/                 # Celery worker (shares api/app via volume)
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
│   ├── components.json
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx
│   │   ├── globals.css
│   │   ├── login/page.tsx
│   │   ├── suites/page.tsx
│   │   ├── suites/[id]/page.tsx
│   │   ├── tests/[id]/page.tsx
│   │   ├── runs/[id]/page.tsx
│   │   └── settings/page.tsx
│   ├── components/
│   │   ├── ui/
│   │   ├── navbar.tsx
│   │   ├── suite-list.tsx
│   │   ├── test-editor.tsx
│   │   ├── run-viewer.tsx
│   │   └── dashboard-stats.tsx
│   └── lib/
│       ├── api.ts
│       ├── auth.tsx
│       ├── store.ts
│       └── utils.ts
│
├── infra/
│   ├── nginx.conf
│   └── k8s/
│       ├── namespace.yaml
│       ├── postgres.yaml
│       ├── redis.yaml
│       ├── api.yaml
│       ├── worker.yaml
│       ├── web.yaml
│       └── ingress.yaml
│
├── tests/
│   ├── conftest.py
│   ├── api/
│   │   ├── test_health.py
│   │   ├── test_auth.py
│   │   ├── test_suites.py
│   │   └── test_mcp.py
│   └── runner/
│       ├── test_executor.py
│       └── test_self_heal.py
│
└── docs/
    ├── architecture.md
    ├── mcp-integration.md
    ├── api.md
    └── deployment.md
```

---

## Phase 1: Project Bootstrap & Docker Infrastructure

### Task 1: Root Project Files

**Files:**
- Create: `.env.example`
- Create: `.gitignore`
- Create: `Makefile`
- Create: `docker-compose.yml`
- Create: `docker-compose.prod.yml`
- Create: `infra/nginx.conf`

**Key content:**
- `.env.example`: Full env template with DATABASE_URL, REDIS_URL, JWT_SECRET, ANTHROPIC_API_KEY, LLM_PROVIDER, S3 config, ARTIFACT_STORAGE, SENTRY_DSN, OTEL_ENABLED
- `docker-compose.yml`: 6 services (postgres, redis, api, worker, web, nginx) with healthchecks and dependencies
- `docker-compose.prod.yml`: Override with restart policies, resource limits (API 1GB, Worker 2GB), json-file logging
- `infra/nginx.conf`: Reverse proxy routing `/` -> web:3000, `/api/` -> api:8000, `/mcp` -> api:8000/mcp
- `Makefile`: up, down, build, logs, test, lint, migrate, shell targets

**Steps:**
- [ ] Step 1: Write `.env.example` with all documented env vars
- [ ] Step 2: Write `.gitignore` for Python/Node/Docker/data artifacts
- [ ] Step 3: Write `docker-compose.yml` with healthchecks and service dependencies
- [ ] Step 4: Write `docker-compose.prod.yml` with production overrides
- [ ] Step 5: Write `infra/nginx.conf` with upstreams for api and web
- [ ] Step 6: Write `Makefile`
- [ ] Step 7: Commit

---

## Phase 2: API Core

### Task 2: API Dependencies & Dockerfile

**Files:**
- Create: `api/pyproject.toml`
- Create: `api/Dockerfile`
- Create: `api/alembic.ini`
- Create: `api/alembic/env.py`
- Create: `api/app/__init__.py`

**Key content:**
- `pyproject.toml`: fastapi, uvicorn, sqlalchemy[asyncio], asyncpg, alembic, pydantic-settings, python-jose[ cryptography], passlib[argon2], celery[redis], redis, httpx, structlog, prometheus-client, anthropic, openai, jinja2, python-multipart, mcp>=1.2.0. Dev: pytest, pytest-asyncio, pytest-cov, ruff, mypy, black, testcontainers
- `Dockerfile`: python:3.11-slim with curl, build-essential, libpq-dev. Install deps then copy code
- `alembic.ini`: asyncpg URL, JSON log format
- `alembic/env.py`: async engine from config, uses app.database.Base metadata

**Steps:**
- [ ] Step 1: Write `api/pyproject.toml`
- [ ] Step 2: Write `api/Dockerfile`
- [ ] Step 3: Write `api/alembic.ini`
- [ ] Step 4: Write `api/alembic/env.py`
- [ ] Step 5: Commit

---

### Task 3: Config, Database, Logging, Metrics, Security, Deps

**Files:**
- Create: `api/app/config.py`
- Create: `api/app/database.py`
- Create: `api/app/logging_conf.py`
- Create: `api/app/metrics.py`
- Create: `api/app/security.py`
- Create: `api/app/deps.py`

**Key content:**
- `config.py`: Pydantic Settings with all env vars (database_url, redis_url, jwt_secret, llm configs, artifact configs, sentry, otel)
- `database.py`: create_async_engine, AsyncSessionLocal sessionmaker, declarative_base, get_db() dependency
- `logging_conf.py`: structlog with JSON renderer, request_id, timestamp, log level
- `metrics.py`: Prometheus counters/histograms for test_runs_total, test_run_duration_seconds, llm_requests_total, llm_request_duration_seconds, healing_attempts_total, celery_tasks_total, api_requests_total
- `security.py`: argon2 pwd_context, verify_password, get_password_hash, create_access_token (15min), create_refresh_token (7d), decode_token, generate_api_key (atp_<random32>)
- `deps.py`: get_current_user() supporting both X-API-Key header (argon2 verify against ApiKey table) and JWT Bearer token. require_role() dependency.

**Steps:**
- [ ] Step 1: Write `api/app/config.py`
- [ ] Step 2: Write `api/app/database.py`
- [ ] Step 3: Write `api/app/logging_conf.py`
- [ ] Step 4: Write `api/app/metrics.py`
- [ ] Step 5: Write `api/app/security.py`
- [ ] Step 6: Write `api/app/deps.py`
- [ ] Step 7: Commit

---

### Task 4: SQLAlchemy Models

**Files:**
- Create: `api/app/models/user.py`
- Create: `api/app/models/api_key.py`
- Create: `api/app/models/suite.py`
- Create: `api/app/models/test_case.py`
- Create: `api/app/models/test_run.py`
- Create: `api/app/models/run_step.py`
- Create: `api/app/models/artifact.py`
- Create: `api/app/models/__init__.py`
- Create: `api/alembic/versions/0001_init.py`

**Key content:**
- `User`: id(UUID PK), email(unique indexed), hashed_password, role(enum admin/editor/viewer), created_at, updated_at
- `ApiKey`: id(UUID PK), user_id(FK), key_hash(argon2), name, last_used_at, revoked, created_at
- `TestSuite`: id(UUID PK), name, description, base_url, owner_id(FK), created_at, updated_at
- `TestCase`: id(UUID PK), suite_id(FK), name, natural_language_spec(text), steps_json(JSONB), selectors_version(int), created_at, updated_at
- `TestRun`: id(UUID PK), test_id(FK), status(string), browser, headless, env_vars(JSONB), started_at, finished_at, triggered_by(FK), idempotency_key(unique indexed), created_at
- `RunStep`: id(UUID PK), run_id(FK), step_id, status, started_at, finished_at, error_msg, screenshot_path, healed(bool), original_selector, healed_selector
- `Artifact`: id(UUID PK), run_id(FK), type(enum screenshot/video/trace/log/har), path, url, size_bytes, created_at
- Migration 0001_init: Creates all 7 tables with proper types, indexes, foreign keys

**Steps:**
- [ ] Step 1: Write all 7 model files
- [ ] Step 2: Write `models/__init__.py`
- [ ] Step 3: Write migration `0001_init.py`
- [ ] Step 4: Commit

---

### Task 5: Pydantic Schemas

**Files:**
- Create: `api/app/schemas/common.py`
- Create: `api/app/schemas/auth.py`
- Create: `api/app/schemas/suite.py`
- Create: `api/app/schemas/test_case.py`
- Create: `api/app/schemas/test_run.py`
- Create: `api/app/schemas/__init__.py`

**Key content:**
- `common.py`: PaginatedResponse[T] generic
- `auth.py`: LoginRequest, TokenResponse, UserCreate, UserOut, ApiKeyCreate, ApiKeyOut
- `suite.py`: SuiteCreate, SuiteUpdate, SuiteOut
- `test_case.py`: TestCaseCreate, TestCaseUpdate, TestCaseOut, GenerateStepsRequest
- `test_run.py`: RunCreate, RunOut, RunStatusOut

**Steps:**
- [ ] Step 1: Write all schema files
- [ ] Step 2: Commit

---

## Phase 3: LLM Layer

### Task 6: LLM Provider Adapters

**Files:**
- Create: `api/app/llm/base.py`
- Create: `api/app/llm/anthropic_provider.py`
- Create: `api/app/llm/openai_provider.py`
- Create: `api/app/llm/local_provider.py`
- Create: `api/app/llm/__init__.py`
- Create: `api/app/llm/prompts/spec_to_steps.j2`
- Create: `api/app/llm/prompts/failure_analysis.j2`
- Create: `api/app/llm/prompts/selector_heal.j2`

**Key content:**
- `base.py`: ABC with generate_steps(spec, base_url) -> list[dict], analyze_failure(run_context) -> dict, heal_selector(dom_snippet, intent, failed_selector) -> dict. get_provider() factory.
- `anthropic_provider.py`: AsyncAnthropic client, model from config. generate_steps uses spec_to_steps.j2 template. analyze_failure uses failure_analysis.j2. heal_selector uses selector_heal.j2. All methods record Prometheus metrics.
- `openai_provider.py`: AsyncOpenAI client, response_format={"type": "json_object"} for structured output.
- `local_provider.py`: AsyncOpenAI with base_url pointing to local endpoint (Ollama/vLLM compatible).
- `spec_to_steps.j2`: Prompt to translate natural language to JSON step array with id, action, target, params, timeout, optional, on_failure fields
- `failure_analysis.j2`: Prompt to analyze test failure context and return analysis, suggested_fix, confidence, root_cause_category
- `selector_heal.j2`: Prompt to suggest new selector given DOM snippet, intent, and failed selector. Returns selector, selector_type, confidence, reasoning

**Steps:**
- [ ] Step 1: Write `base.py`
- [ ] Step 2: Write `anthropic_provider.py`
- [ ] Step 3: Write `openai_provider.py`
- [ ] Step 4: Write `local_provider.py`
- [ ] Step 5: Write all 3 prompt templates
- [ ] Step 6: Commit

---

## Phase 4: Services & Routers

### Task 7: Business Logic Services

**Files:**
- Create: `api/app/services/test_service.py`
- Create: `api/app/services/run_service.py`
- Create: `api/app/services/report_service.py`
- Create: `api/app/services/llm_orchestrator.py`
- Create: `api/app/services/__init__.py`

**Key content:**
- `test_service.py`: create_test_case() validates suite exists, calls LLM generate_steps(), creates TestCase. update_test_steps() updates steps_json and increments selectors_version.
- `run_service.py`: enqueue_run() validates test exists, creates TestRun with pending status, sends Celery task app.tasks.run_test.execute_test_run. get_run_status() computes progress_pct from RunStep counts.
- `report_service.py`: get_run_report() aggregates TestRun + RunSteps + Artifacts into summary with total/passed/failed/healed counts.
- `llm_orchestrator.py`: analyze_failure() fetches run context (steps, screenshots) and calls LLM analyze_failure. self_heal_test() finds healed RunSteps, applies healed_selector back to TestCase.steps_json, increments selectors_version.

**Steps:**
- [ ] Step 1: Write all 4 service files
- [ ] Step 2: Commit

---

### Task 8: API Routers

**Files:**
- Create: `api/app/routers/auth.py`
- Create: `api/app/routers/health.py`
- Create: `api/app/routers/suites.py`
- Create: `api/app/routers/tests.py`
- Create: `api/app/routers/runs.py`
- Create: `api/app/routers/reports.py`
- Create: `api/app/routers/api_keys.py`
- Create: `api/app/routers/__init__.py`

**Key content:**
- `auth.py`: POST /auth/login (returns tokens), POST /auth/refresh, POST /auth/register, GET /auth/me, POST /auth/api-keys (create + return raw key once), GET /auth/api-keys
- `health.py`: GET /healthz (liveness), GET /readyz (DB connectivity check)
- `suites.py`: CRUD /suites with JWT/API key auth
- `tests.py`: CRUD /tests, POST /tests/{id}/generate-steps
- `runs.py`: POST /runs (accepts Idempotency-Key header), GET /runs/{id}, GET /runs/{id}/status
- `reports.py`: GET /reports/{run_id}, POST /reports/{run_id}/analyze
- `api_keys.py`: CRUD /api-keys (JWT only)

**Steps:**
- [ ] Step 1: Write `auth.py`
- [ ] Step 2: Write `health.py`
- [ ] Step 3: Write `suites.py`
- [ ] Step 4: Write `tests.py`
- [ ] Step 5: Write `runs.py`
- [ ] Step 6: Write `reports.py`
- [ ] Step 7: Write `api_keys.py`
- [ ] Step 8: Commit

---

## Phase 5: MCP Server

### Task 9: MCP Server Implementation

**Files:**
- Create: `api/app/mcp_server/server.py`
- Create: `api/app/mcp_server/tools.py`
- Create: `api/app/mcp_server/__init__.py`

**Key content:**
- `tools.py`: 9 async functions: create_test_suite, create_test_case, run_test, get_run_status, get_run_report, list_tests, list_runs, analyze_failure, self_heal_test. Each creates its own AsyncSessionLocal, calls appropriate service, returns dict.
- `server.py`: Creates mcp.server.Server("ai-test-platform"). Registers all 9 tools with @mcp_server.tool() decorator. Uses HttpServerTransport for Streamable HTTP. create_mcp_app() returns ASGI app.
- `main.py` mounts MCP app at `/mcp`.

**Steps:**
- [ ] Step 1: Write `tools.py`
- [ ] Step 2: Write `server.py`
- [ ] Step 3: Update `main.py` to mount MCP and include all routers + metrics
- [ ] Step 4: Commit

---

## Phase 6: Celery & Main App

### Task 10: Celery App & Tasks

**Files:**
- Create: `api/app/tasks/celery_app.py`
- Create: `api/app/tasks/run_test.py`
- Create: `api/app/tasks/__init__.py`
- Create: `api/app/main.py`

**Key content:**
- `celery_app.py`: Celery instance with broker_url and result_backend from REDIS_URL. task_track_started=True, task_time_limit=600, worker_prefetch_multiplier=1.
- `run_test.py`: execute_test_run Celery task (bind=True, max_retries=3, default_retry_delay=60). Sets TestRun status to running, calls runner.executor.execute_test_run(), handles exceptions with retry, updates final status and metrics.
- `main.py`: FastAPI app with CORS, includes all routers, mounts /metrics (Prometheus ASGI), mounts /mcp (MCP app). Startup/shutdown hooks for engine.

**Steps:**
- [ ] Step 1: Write `celery_app.py`
- [ ] Step 2: Write `run_test.py`
- [ ] Step 3: Write `main.py`
- [ ] Step 4: Commit

---

## Phase 7: Worker

### Task 11: Worker Dockerfile & Executor

**Files:**
- Create: `worker/Dockerfile`
- Create: `worker/runner/__init__.py`
- Create: `worker/runner/executor.py`
- Create: `worker/runner/actions.py`

**Key content:**
- `Dockerfile`: Based on `mcr.microsoft.com/playwright/python:v1.48.0-noble`. Installs deps, sets PYTHONPATH to include /app (where api/app is volume-mounted).
- `executor.py`: execute_test_run(run_id) fetches TestRun + TestCase from DB, launches Playwright browser with video recording and 1280x720 viewport. For each step: creates RunStep, calls execute_action(), handles failure with screenshot capture. After all steps: closes browser, calls save_artifacts(), determines final status (passed/failed).
- `actions.py`: execute_action() dispatches to handlers based on action string. Supported: navigate, click, type, select, wait_for, assert_visible, assert_text, assert_url, screenshot, extract, custom_js. Click/type/select call try_heal_selector on failure.

**Steps:**
- [ ] Step 1: Write `worker/Dockerfile`
- [ ] Step 2: Write `executor.py`
- [ ] Step 3: Write `actions.py`
- [ ] Step 4: Commit

---

### Task 12: Self-Heal & Artifacts

**Files:**
- Create: `worker/runner/self_heal.py`
- Create: `worker/runner/artifacts.py`

**Key content:**
- `self_heal.py`: try_heal_selector() implements two-phase strategy. Phase 1: heuristic heal (fuzzy text match, aria-label, placeholder, CSS partial class match). Phase 2: LLM heal (get DOM snippet, call provider.heal_selector(), verify new selector works with page.locator().count()). MAX_HEAL_RETRIES=2. Records Prometheus metrics.
- `artifacts.py`: save_artifacts() walks artifact directory, creates Artifact records for each file. _guess_type() maps extensions to types (png->screenshot, webm->video, zip->trace, har->har, log->log).

**Steps:**
- [ ] Step 1: Write `self_heal.py`
- [ ] Step 2: Write `artifacts.py`
- [ ] Step 3: Commit

---

## Phase 8: Web UI

### Task 13: Next.js Setup

**Files:**
- Create: `web/package.json`
- Create: `web/Dockerfile`
- Create: `web/next.config.mjs`
- Create: `web/tsconfig.json`
- Create: `web/tailwind.config.ts`
- Create: `web/components.json`
- Create: `web/app/globals.css`

**Key content:**
- `package.json`: next 14.2, react 18, tanstack-query, zustand, axios, tailwind-merge, clsx, lucide-react, radix-ui primitives. Dev: typescript, tailwindcss, eslint, vitest
- `Dockerfile`: node:20-alpine, npm install, build, npm start
- `next.config.mjs`: output standalone, rewrites /api/* to backend
- `tailwind.config.ts`: shadcn-style CSS variables for dark mode
- `globals.css`: Tailwind directives + CSS variable definitions for light/dark themes

**Steps:**
- [ ] Step 1: Write all config files
- [ ] Step 2: Commit

---

### Task 14: Web UI Core

**Files:**
- Create: `web/lib/utils.ts`
- Create: `web/lib/api.ts`
- Create: `web/lib/auth.tsx`
- Create: `web/lib/store.ts`
- Create: `web/app/layout.tsx`

**Key content:**
- `utils.ts`: cn() helper using clsx + tailwind-merge
- `api.ts`: Axios instance with baseURL, request interceptor adding Bearer token from localStorage, response interceptor handling 401 with refresh token flow
- `auth.tsx`: AuthProvider context with token state and logout function
- `store.ts`: Zustand store with theme (dark default) and toggleTheme
- `layout.tsx`: Root layout with Inter font, dark class, QueryClientProvider, AuthProvider

**Steps:**
- [ ] Step 1: Write all lib files
- [ ] Step 2: Write `layout.tsx`
- [ ] Step 3: Commit

---

### Task 15: Web UI Pages

**Files:**
- Create: `web/app/page.tsx`
- Create: `web/app/login/page.tsx`
- Create: `web/app/suites/page.tsx`
- Create: `web/app/suites/[id]/page.tsx`
- Create: `web/app/tests/[id]/page.tsx`
- Create: `web/app/runs/[id]/page.tsx`
- Create: `web/app/settings/page.tsx`

**Key content:**
- `page.tsx`: Dashboard with links to suites, recent runs, pass rate cards
- `login/page.tsx`: Email/password form, calls /auth/login, stores tokens, redirects to /
- `suites/page.tsx`: Suite list table with create button
- `suites/[id]/page.tsx`: Suite detail with test cases list
- `tests/[id]/page.tsx`: Test editor with JSON steps editor (textarea), natural language input, Generate Steps button, Run Test button
- `runs/[id]/page.tsx`: Run viewer showing status, progress, step results, screenshots (if failed), live SSE updates for running tests
- `settings/page.tsx`: API key management (list/create), LLM provider display, dark mode toggle

**Steps:**
- [ ] Step 1: Write `page.tsx`
- [ ] Step 2: Write `login/page.tsx`
- [ ] Step 3: Write `suites/page.tsx`
- [ ] Step 4: Write `suites/[id]/page.tsx`
- [ ] Step 5: Write `tests/[id]/page.tsx`
- [ ] Step 6: Write `runs/[id]/page.tsx`
- [ ] Step 7: Write `settings/page.tsx`
- [ ] Step 8: Commit

---

## Phase 9: Testing

### Task 16: API Tests

**Files:**
- Create: `tests/conftest.py`
- Create: `tests/api/test_health.py`
- Create: `tests/api/test_auth.py`
- Create: `tests/api/test_suites.py`
- Create: `tests/api/test_mcp.py`

**Key content:**
- `conftest.py`: pytest fixtures for async db session, test client, authenticated user
- `test_health.py`: /healthz returns ok, /readyz checks DB
- `test_auth.py`: Register, login, refresh, me endpoints
- `test_suites.py`: Create, list, get suite CRUD
- `test_mcp.py`: Call MCP tools via HTTP at /mcp, verify JSON responses

**Steps:**
- [ ] Step 1: Write `conftest.py`
- [ ] Step 2: Write all test files
- [ ] Step 3: Commit

---

### Task 17: Worker Tests & CI/CD

**Files:**
- Create: `tests/runner/test_executor.py`
- Create: `tests/runner/test_self_heal.py`
- Create: `.github/workflows/ci.yml`

**Key content:**
- `test_executor.py`: Mock Playwright page with AsyncMock, test action handlers
- `test_self_heal.py`: Test heuristic matching logic
- `ci.yml`: GitHub Actions workflow with jobs: lint-python (ruff, black --check, mypy), lint-web (eslint, prettier, tsc), test-api (pytest with Postgres service), test-worker (pytest), build-images (docker build for api/worker/web), push-images (to GHCR on main branch)

**Steps:**
- [ ] Step 1: Write worker tests
- [ ] Step 2: Write CI workflow
- [ ] Step 3: Commit

---

## Phase 10: Documentation & Final Polish

### Task 18: Documentation

**Files:**
- Create: `README.md`
- Create: `docs/architecture.md`
- Create: `docs/mcp-integration.md`
- Create: `docs/api.md`
- Create: `docs/deployment.md`

**Key content:**
- `README.md`: Quickstart (cp .env.example, set ANTHROPIC_API_KEY, docker-compose up --build). Links to architecture and deployment docs.
- `docs/architecture.md`: System diagram, service descriptions, data flow
- `docs/mcp-integration.md`: How to connect Claude Desktop/Cursor. Example tool calls. MCP server URL.
- `docs/api.md`: Auth methods, rate limits, error codes, OpenAPI docs link
- `docs/deployment.md`: Docker Compose prod, K8s manifests overview, monitoring setup

**Steps:**
- [ ] Step 1: Write `README.md`
- [ ] Step 2: Write `docs/architecture.md`
- [ ] Step 3: Write `docs/mcp-integration.md`
- [ ] Step 4: Write `docs/api.md`
- [ ] Step 5: Write `docs/deployment.md`
- [ ] Step 6: Final commit

---

## Spec Coverage Check

| Spec Section | Implementing Task(s) |
|--------------|---------------------|
| Architecture & Services | Task 1, 10, 11 |
| Database Schema | Task 4 |
| LLM Layer (providers, prompts) | Task 6 |
| MCP Server (tools, transport) | Task 9 |
| API Routers (auth, suites, tests, runs, reports) | Task 8 |
| Worker (executor, actions, self-heal) | Task 11, 12 |
| Web UI (pages, auth, dashboard) | Task 13, 14, 15 |
| Security (JWT, API key, RBAC) | Task 3, 8 |
| Observability (logs, metrics, health) | Task 3, 10 |
| Testing (pytest, CI/CD) | Task 16, 17 |
| Deployment (Docker, K8s) | Task 1, 18 |

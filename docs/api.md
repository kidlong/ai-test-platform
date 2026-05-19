# API Reference

## Authentication

- **JWT**: `Authorization: Bearer <access_token>` (for web UI)
- **API Key**: `X-API-Key: atp_<key>` (for programmatic access)

## Endpoints

### Auth
- `POST /auth/register` — Create account
- `POST /auth/login` — Get tokens
- `POST /auth/refresh` — Refresh access token
- `GET /auth/me` — Current user
- `POST /auth/api-keys` — Create API key

### Suites
- `POST /suites` — Create suite
- `GET /suites` — List suites
- `GET /suites/{id}` — Get suite
- `PATCH /suites/{id}` — Update suite

### Tests
- `POST /tests` — Create test
- `GET /tests` — List tests
- `GET /tests/{id}` — Get test
- `PATCH /tests/{id}` — Update test
- `POST /tests/{id}/generate-steps` — Regenerate steps via LLM

### Runs
- `POST /runs` — Enqueue test run
- `GET /runs/{id}` — Get run
- `GET /runs/{id}/status` — Get run status with progress

### Reports
- `GET /reports/{run_id}` — Full report
- `POST /reports/{run_id}/analyze` — AI failure analysis

### Health
- `GET /healthz` — Liveness
- `GET /readyz` — Readiness
- `GET /metrics` — Prometheus metrics

## Rate Limits

- 100 req/min per API key (REST)
- 30 req/min per API key (MCP tools)

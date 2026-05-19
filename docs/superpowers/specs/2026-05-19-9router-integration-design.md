# 9Router Integration — Design Spec

## Overview

Add 9Router as a dedicated LLM provider option in the AI Test Platform. 9Router exposes an OpenAI-compatible API endpoint (`/v1/chat/completions`) that routes requests across multiple AI providers with auto-fallback and token-saving features.

This is a **Basic integration** (Option A): the platform treats 9Router as a single provider that speaks OpenAI format, without managing combos or dashboard features.

## Goals

- Users can configure `LLM_PROVIDER=9router` to route all LLM calls through a 9Router instance
- Follow the existing provider pattern (`AnthropicProvider`, `OpenAIProvider`, `LocalProvider`)
- Minimal code changes, zero breaking changes to existing providers

## Non-Goals

- UI for managing 9Router combos or providers
- Quota tracking dashboard integration
- RTK token-saver configuration from the platform
- Auto-fallback logic inside the platform (handled by 9Router itself)

## Architecture

```
┌─────────────────┐
│   get_provider()│  ← dispatch by settings.llm_provider
└────────┬────────┘
         │
    ┌────▼─────────────┐
    │ NineRouterProvider│  ← new peer provider
    │  - AsyncOpenAI    │     with configurable base_url
    │  - _call()        │
    │  - generate_steps │
    │  - analyze_failure│
    │  - heal_selector  │
    └───────────────────┘
```

## Components

### NineRouterProvider (`api/app/llm/nine_router_provider.py`)

New file, structurally identical to `OpenAIProvider` but with configurable `base_url`:

- `__init__()`: creates `AsyncOpenAI(api_key=settings.nine_router_api_key, base_url=settings.nine_router_base_url)`
- `_call()`: renders Jinja2 prompt, calls `chat.completions.create` with `response_format={"type": "json_object"}`, parses JSON response, records metrics with `provider="9router"`
- `generate_steps()`, `analyze_failure()`, `heal_selector()`: identical signatures to other providers

### get_provider() (`api/app/llm/base.py`)

Add one `elif` branch:

```python
elif settings.llm_provider == "9router":
    from app.llm.nine_router_provider import NineRouterProvider
    return NineRouterProvider()
```

### Settings (`api/app/config.py`)

Add three new environment variables:

| Variable | Default | Description |
|---|---|---|
| `nine_router_api_key` | `""` | API key from 9Router dashboard |
| `nine_router_base_url` | `"http://localhost:20128/v1"` | 9Router OpenAI-compatible endpoint |
| `nine_router_model` | `"kr/claude-sonnet-4.5"` | Model or combo identifier (9Router prefix format) |

### Documentation & Examples

- `.env.example`: add the three new variables with comments
- `docs/architecture.md`: update provider list to include 9Router

## Data Flow

No change from existing flow:

1. `LLMOrchestrator` calls `get_provider()` → receives `NineRouterProvider`
2. `NineRouterProvider._call()` renders prompt via Jinja2
3. HTTP POST to `{nine_router_base_url}/chat/completions` in OpenAI format
4. 9Router handles provider selection, fallback, and format translation internally
5. Response returned in OpenAI format → parsed as JSON → returned to caller

## Error Handling

Reuse the existing try/except pattern in `_call()`:

- On success: `llm_requests_total.labels(provider="9router", status="success").inc()`
- On failure: `llm_requests_total.labels(provider="9router", status="error").inc()`, then re-raise

9Router errors (quota exhausted, provider down, etc.) are returned as OpenAI-compatible HTTP errors and propagate naturally through the `AsyncOpenAI` client.

## Testing

### Unit Tests

- `api/tests/test_nine_router_provider.py`
  - Mock `AsyncOpenAI.chat.completions.create` to return a valid JSON string
  - Verify `_call()` returns parsed dict
  - Verify metrics are labeled `provider="9router"`
  - Verify `generate_steps()`, `analyze_failure()`, `heal_selector()` delegate to `_call()` correctly

### Integration Tests

- Mock 9Router endpoint with `respx` or `httpx` mock transport
- Set `LLM_PROVIDER=9router` in test settings
- Verify `get_provider()` returns `NineRouterProvider`
- Verify end-to-end prompt → response flow

### Config Validation

- Verify `get_provider()` raises `ValueError` for unknown provider (existing behavior preserved)
- Verify `NineRouterProvider` instantiates with `base_url` override

## Configuration Example

```bash
# .env
LLM_PROVIDER=9router
NINE_ROUTER_API_KEY=sk_9router_xxx
NINE_ROUTER_BASE_URL=http://localhost:20128/v1
NINE_ROUTER_MODEL=kr/claude-sonnet-4.5
```

## Files Changed

| File | Change |
|---|---|
| `api/app/config.py` | +3 settings fields |
| `api/app/llm/base.py` | +1 elif branch in `get_provider()` |
| `api/app/llm/nine_router_provider.py` | New file |
| `api/tests/test_nine_router_provider.py` | New file |
| `.env.example` | +3 lines |
| `docs/architecture.md` | Update provider list |

## Rollout

1. Merge code changes
2. Update deployment environment variables
3. Verify 9Router instance is reachable from API container
4. Run smoke test: create a test case with `LLM_PROVIDER=9router` and verify steps are generated

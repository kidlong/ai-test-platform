# 9Router Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add 9Router as a dedicated LLM provider option using its OpenAI-compatible API endpoint.

**Architecture:** Create a new `NineRouterProvider` class that wraps `AsyncOpenAI` with a configurable `base_url`, following the exact same pattern as `OpenAIProvider`. Wire it into `get_provider()` dispatch and add three new environment variables.

**Tech Stack:** Python 3.12, FastAPI, Pydantic Settings, OpenAI Python SDK, pytest, pytest-asyncio

---

## File Structure

| File | Responsibility |
|---|---|
| `api/app/config.py` | Add `nine_router_*` settings fields |
| `api/app/llm/base.py` | Add `elif "9router"` dispatch in `get_provider()` |
| `api/app/llm/nine_router_provider.py` | New provider class: wraps AsyncOpenAI with custom base_url |
| `tests/api/test_nine_router_provider.py` | Unit tests for NineRouterProvider and get_provider() dispatch |
| `.env.example` | Document the three new env vars |
| `docs/architecture.md` | Update provider list |

---

### Task 1: Add 9Router settings to config

**Files:**
- Modify: `api/app/config.py`

- [ ] **Step 1: Add three settings fields after `local_llm_model`**

```python
    local_llm_url: str = "http://localhost:11434/v1"
    local_llm_model: str = "llama3.1"
    nine_router_api_key: str = ""
    nine_router_base_url: str = "http://localhost:20128/v1"
    nine_router_model: str = "kr/claude-sonnet-4.5"
    artifact_storage: str = "local"
```

- [ ] **Step 2: Commit**

```bash
git add api/app/config.py
git commit -m "feat(config): add 9router settings fields"
```

---

### Task 2: Wire 9Router into provider dispatch

**Files:**
- Modify: `api/app/llm/base.py`

- [ ] **Step 1: Add elif branch before the else clause**

Replace:
```python
    elif settings.llm_provider == "local":
        from app.llm.local_provider import LocalProvider

        return LocalProvider()
    else:
        raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")
```

With:
```python
    elif settings.llm_provider == "local":
        from app.llm.local_provider import LocalProvider

        return LocalProvider()
    elif settings.llm_provider == "9router":
        from app.llm.nine_router_provider import NineRouterProvider

        return NineRouterProvider()
    else:
        raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")
```

- [ ] **Step 2: Commit**

```bash
git add api/app/llm/base.py
git commit -m "feat(llm): add 9router to provider dispatch"
```

---

### Task 3: Create NineRouterProvider

**Files:**
- Create: `api/app/llm/nine_router_provider.py`

- [ ] **Step 1: Write the provider file**

```python
import json
import time
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader
from openai import AsyncOpenAI

from app.config import settings
from app.llm.base import LLMProvider
from app.metrics import llm_request_duration_seconds, llm_requests_total

_PROMPT_DIR = Path(__file__).with_name("prompts")


def _render_template(name: str, **ctx: Any) -> str:
    env = Environment(loader=FileSystemLoader(_PROMPT_DIR), autoescape=False)
    return env.get_template(f"{name}.j2").render(**ctx)


def _parse_json(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return json.loads(text)


class NineRouterProvider(LLMProvider):
    def __init__(self) -> None:
        self.client = AsyncOpenAI(
            api_key=settings.nine_router_api_key,
            base_url=settings.nine_router_base_url,
        )
        self.model = settings.nine_router_model

    async def _call(self, operation: str, template: str, **ctx: Any) -> dict[str, Any]:
        prompt = _render_template(template, **ctx)
        start = time.time()
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content
            result = _parse_json(content)
            llm_requests_total.labels(provider="9router", status="success").inc()
            return result
        except Exception:
            llm_requests_total.labels(provider="9router", status="error").inc()
            raise
        finally:
            duration = time.time() - start
            llm_request_duration_seconds.labels(
                provider="9router", operation=operation
            ).observe(duration)

    async def generate_steps(self, spec: str, base_url: str) -> list[dict[str, Any]]:
        result = await self._call(
            "generate_steps", "spec_to_steps", spec=spec, base_url=base_url
        )
        if isinstance(result, list):
            return result
        if isinstance(result, dict) and "steps" in result:
            return result["steps"]
        return []

    async def analyze_failure(self, run_context: dict[str, Any]) -> dict[str, Any]:
        return await self._call(
            "analyze_failure", "failure_analysis", run_context=run_context
        )

    async def heal_selector(
        self, dom_snippet: str, intent: str, failed_selector: str
    ) -> dict[str, Any]:
        return await self._call(
            "heal_selector",
            "selector_heal",
            dom_snippet=dom_snippet,
            intent=intent,
            failed_selector=failed_selector,
        )
```

- [ ] **Step 2: Commit**

```bash
git add api/app/llm/nine_router_provider.py
git commit -m "feat(llm): add NineRouterProvider with configurable base_url"
```

---

### Task 4: Write unit tests

**Files:**
- Create: `tests/api/test_nine_router_provider.py`

- [ ] **Step 1: Write tests for provider instantiation and get_provider dispatch**

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.llm.base import get_provider
from app.llm.nine_router_provider import NineRouterProvider


class TestGetProviderDispatch:
    def test_returns_nine_router_provider(self):
        with patch("app.llm.base.settings") as mock_settings:
            mock_settings.llm_provider = "9router"
            mock_settings.nine_router_api_key = "sk-test"
            mock_settings.nine_router_base_url = "http://localhost:20128/v1"
            mock_settings.nine_router_model = "kr/claude-sonnet-4.5"
            provider = get_provider()
            assert isinstance(provider, NineRouterProvider)


class TestNineRouterProvider:
    @pytest.fixture
    def provider(self):
        with patch("app.llm.nine_router_provider.settings") as mock_settings:
            mock_settings.nine_router_api_key = "sk-test"
            mock_settings.nine_router_base_url = "http://localhost:20128/v1"
            mock_settings.nine_router_model = "kr/claude-sonnet-4.5"
            yield NineRouterProvider()

    @pytest.mark.asyncio
    async def test_call_returns_parsed_json(self, provider):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"steps": [{"action": "click"}]}'

        with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_response
            result = await provider._call("generate_steps", "spec_to_steps", spec="test", base_url="http://test")

        assert result == {"steps": [{"action": "click"}]}
        mock_create.assert_awaited_once()
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["model"] == "kr/claude-sonnet-4.5"
        assert call_kwargs["response_format"] == {"type": "json_object"}

    @pytest.mark.asyncio
    async def test_generate_steps_returns_list(self, provider):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '[{"action": "click"}]'

        with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_response
            result = await provider.generate_steps("click login", "http://test")

        assert result == [{"action": "click"}]

    @pytest.mark.asyncio
    async def test_generate_steps_extracts_steps_key(self, provider):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"steps": [{"action": "navigate"}]}'

        with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_response
            result = await provider.generate_steps("go to home", "http://test")

        assert result == [{"action": "navigate"}]

    @pytest.mark.asyncio
    async def test_analyze_failure_returns_dict(self, provider):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"root_cause": "timeout"}'

        with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_response
            result = await provider.analyze_failure({"status": "failed"})

        assert result == {"root_cause": "timeout"}

    @pytest.mark.asyncio
    async def test_heal_selector_returns_dict(self, provider):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"selector": "#new-id"}'

        with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_response
            result = await provider.heal_selector("<div>", "click button", "#old-id")

        assert result == {"selector": "#new-id"}

    @pytest.mark.asyncio
    async def test_call_increments_error_metric_on_exception(self, provider):
        with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.side_effect = Exception("9router down")
            with patch("app.llm.nine_router_provider.llm_requests_total") as mock_metric:
                with pytest.raises(Exception, match="9router down"):
                    await provider._call("generate_steps", "spec_to_steps", spec="test", base_url="http://test")
                mock_metric.labels.assert_called_with(provider="9router", status="error")
```

- [ ] **Step 2: Run tests to verify they pass**

```bash
cd /Users/macbook/Projects/ai-test-platform
pytest tests/api/test_nine_router_provider.py -v
```

Expected: 7 tests PASS

- [ ] **Step 3: Commit**

```bash
git add tests/api/test_nine_router_provider.py
git commit -m "test(llm): add NineRouterProvider unit tests"
```

---

### Task 5: Update .env.example

**Files:**
- Modify: `.env.example`

- [ ] **Step 1: Add 9Router env vars after LOCAL_LLM_MODEL**

Replace:
```
LOCAL_LLM_URL=http://localhost:11434/v1
LOCAL_LLM_MODEL=llama3.1

# Application
```

With:
```
LOCAL_LLM_URL=http://localhost:11434/v1
LOCAL_LLM_MODEL=llama3.1
NINE_ROUTER_API_KEY=sk-your-9router-key
NINE_ROUTER_BASE_URL=http://localhost:20128/v1
NINE_ROUTER_MODEL=kr/claude-sonnet-4.5

# Application
```

- [ ] **Step 2: Commit**

```bash
git add .env.example
git commit -m "docs(env): add 9router configuration examples"
```

---

### Task 6: Update architecture documentation

**Files:**
- Modify: `docs/architecture.md`

- [ ] **Step 1: Add 9Router to the LLM providers list**

In `docs/architecture.md`, find the paragraph about the Worker component or add a provider list section. Since the file doesn't currently list providers explicitly, add a brief note under the Worker section:

Replace:
```
### Worker
- Celery task queue consumer
- Playwright browser automation
- LLM-assisted self-healing
- Artifact storage (local/S3)
```

With:
```
### Worker
- Celery task queue consumer
- Playwright browser automation
- LLM-assisted self-healing
- Artifact storage (local/S3)

### Supported LLM Providers
- Anthropic (Claude)
- OpenAI (GPT)
- Local (Ollama / OpenAI-compatible)
- 9Router (OpenAI-compatible router with auto-fallback)
```

- [ ] **Step 2: Commit**

```bash
git add docs/architecture.md
git commit -m "docs(arch): document 9router as supported LLM provider"
```

---

## Self-Review

### Spec Coverage

| Spec Requirement | Implementing Task |
|---|---|
| Add `nine_router_api_key` setting | Task 1 |
| Add `nine_router_base_url` setting | Task 1 |
| Add `nine_router_model` setting | Task 1 |
| `get_provider()` dispatch for `"9router"` | Task 2 |
| `NineRouterProvider` class with configurable base_url | Task 3 |
| Unit tests for provider | Task 4 |
| `.env.example` update | Task 5 |
| `docs/architecture.md` update | Task 6 |

### Placeholder Scan

- No "TBD", "TODO", or "implement later" found
- All steps contain actual code
- All test code is complete with assertions
- No vague references like "similar to Task N"

### Type Consistency

- `get_provider()` returns `LLMProvider` (unchanged signature)
- `NineRouterProvider` implements all three abstract methods from `LLMProvider`
- `_call()` signature matches `OpenAIProvider._call()` exactly
- Metrics labels use `"9router"` consistently across all tasks

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-05-19-9router-integration.md`. Two execution options:**

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** — Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**

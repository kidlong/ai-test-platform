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

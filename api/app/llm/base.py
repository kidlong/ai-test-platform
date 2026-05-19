from abc import ABC, abstractmethod
from typing import Any


class LLMProvider(ABC):
    @abstractmethod
    async def generate_steps(self, spec: str, base_url: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def analyze_failure(self, run_context: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    async def heal_selector(self, dom_snippet: str, intent: str, failed_selector: str) -> dict[str, Any]: ...


def get_provider() -> LLMProvider:
    from app.config import settings

    if settings.llm_provider == "anthropic":
        from app.llm.anthropic_provider import AnthropicProvider

        return AnthropicProvider()
    elif settings.llm_provider == "openai":
        from app.llm.openai_provider import OpenAIProvider

        return OpenAIProvider()
    elif settings.llm_provider == "local":
        from app.llm.local_provider import LocalProvider

        return LocalProvider()
    elif settings.llm_provider == "9router":
        from app.llm.nine_router_provider import NineRouterProvider

        return NineRouterProvider()
    else:
        raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")

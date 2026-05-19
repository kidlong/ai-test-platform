from openai import AsyncOpenAI

from app.config import settings
from app.llm.openai_compatible import OpenAICompatibleProvider


class NineRouterProvider(OpenAICompatibleProvider):
    def __init__(self) -> None:
        client = AsyncOpenAI(
            api_key=settings.nine_router_api_key,
            base_url=settings.nine_router_base_url,
        )
        super().__init__(client, settings.nine_router_model, "9router")

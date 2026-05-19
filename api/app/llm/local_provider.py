from openai import AsyncOpenAI

from app.config import settings
from app.llm.openai_compatible import OpenAICompatibleProvider


class LocalProvider(OpenAICompatibleProvider):
    def __init__(self) -> None:
        client = AsyncOpenAI(
            api_key="not-needed",
            base_url=settings.local_llm_url,
        )
        super().__init__(client, settings.local_llm_model, "local")

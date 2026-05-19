from openai import AsyncOpenAI

from app.config import settings
from app.llm.openai_compatible import OpenAICompatibleProvider


class OpenAIProvider(OpenAICompatibleProvider):
    def __init__(self) -> None:
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        super().__init__(client, settings.openai_model, "openai")

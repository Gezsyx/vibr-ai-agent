from openai import AsyncOpenAI

from app.core.config import settings


class LLMService:

    def __init__(self):

        self.client = AsyncOpenAI(
            api_key=settings.NINE_ROUTER_API_KEY,
            base_url=settings.NINE_ROUTER_BASE_URL,

            timeout=settings.LLM_TIMEOUT,

            # Fallback dikelola oleh 9Router
            max_retries=0,
        )

    async def generate_response(self, messages: list[dict]) -> str:

        response = await self.client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=messages,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )

        content = response.choices[0].message.content

        if not content:
            raise RuntimeError("Empty response from 9Router")

        return content

    async def close(self):

        await self.client.close()


llm_service = LLMService()
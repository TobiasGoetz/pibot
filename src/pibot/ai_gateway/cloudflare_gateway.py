"""OpenAI-compatible gateway client (supports Cloudflare, LiteLLM, Ollama, etc.)."""

from openai import AsyncOpenAI

from pibot.ai_gateway.gateway import AIGateway, ChatMessage


class OpenAICompatibleGateway(AIGateway):
    """OpenAI-compatible gateway via the OpenAI SDK."""

    def __init__(self, base_url: str, token: str, model: str = "openai/gpt-4o-mini") -> None:
        """Initialize the gateway client."""
        self.model = model
        self.client = AsyncOpenAI(
            api_key=token,
            base_url=base_url,
        )

    async def chat(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        max_tokens: int = 1024,
    ) -> str:
        """Request a chat completion."""
        response = await self.client.chat.completions.create(
            model=model or self.model,
            max_tokens=max_tokens,
            messages=[message.getOpenAiMessage() for message in messages],
        )
        if not response.choices:
            return ""
        return response.choices[0].message.content or ""

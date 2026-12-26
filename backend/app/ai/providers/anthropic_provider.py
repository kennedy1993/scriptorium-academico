import time

import httpx

from app.ai.base import ChatMessage, LLMProvider, LLMResponse
from app.core.exceptions import BadRequestError


class AnthropicProvider(LLMProvider):
    provider_type = "ANTHROPIC"
    DEFAULT_BASE_URL = "https://api.anthropic.com/v1"

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        if not self.api_key:
            raise BadRequestError("Chave de API da Anthropic Claude nao configurada.")

        system_parts = [m.content for m in messages if m.role == "system"]
        chat_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role in {"user", "assistant"}
        ]
        payload = {
            "model": self.model_name,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": "\n\n".join(system_parts),
            "messages": chat_messages,
        }
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }
        base = self.base_url or self.DEFAULT_BASE_URL
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(
                f"{base}/messages",
                headers=headers,
                json=payload,
            )
            if response.status_code >= 400:
                raise BadRequestError(
                    f"Erro ao consultar Anthropic Claude (HTTP {response.status_code})."
                )
            data = response.json()

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        blocks = data.get("content") or []
        text_out = "\n".join(
            block.get("text", "") for block in blocks if block.get("type") == "text"
        )
        usage = data.get("usage") or {}
        return LLMResponse(
            content=text_out,
            model_name=data.get("model") or self.model_name,
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
            latency_ms=elapsed_ms,
        )

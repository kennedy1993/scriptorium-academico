import time

import httpx

from app.ai.base import ChatMessage, LLMProvider, LLMResponse, normalize_embedding_dimension
from app.core.exceptions import BadRequestError


class GeminiProvider(LLMProvider):
    provider_type = "GEMINI"
    DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        if not self.api_key:
            raise BadRequestError("Chave de API do Google Gemini nao configurada.")

        system_parts = [m.content for m in messages if m.role == "system"]
        contents = [
            {
                "role": "model" if m.role == "assistant" else "user",
                "parts": [{"text": m.content}],
            }
            for m in messages
            if m.role in {"user", "assistant"}
        ]
        payload: dict[str, object] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if system_parts:
            payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}

        base = self.base_url or self.DEFAULT_BASE_URL
        url = f"{base}/models/{self.model_name}:generateContent"
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(
                url,
                headers={"x-goog-api-key": self.api_key, "Content-Type": "application/json"},
                json=payload,
            )
            if response.status_code >= 400:
                raise BadRequestError(
                    f"Erro ao consultar Google Gemini (HTTP {response.status_code})."
                )
            data = response.json()

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        candidates = data.get("candidates") or []
        parts = (candidates[0].get("content") or {}).get("parts") or [] if candidates else []
        text_out = "\n".join(p.get("text", "") for p in parts if "text" in p)
        usage = data.get("usageMetadata") or {}
        return LLMResponse(
            content=text_out,
            model_name=self.model_name,
            input_tokens=usage.get("promptTokenCount"),
            output_tokens=usage.get("candidatesTokenCount"),
            latency_ms=elapsed_ms,
        )

    async def embed(self, text: str) -> list[float] | None:
        if not self.api_key:
            return None
        embed_model = self.embedding_model_name or "text-embedding-004"
        base = self.base_url or self.DEFAULT_BASE_URL
        url = f"{base}/models/{embed_model}:embedContent"
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(
                url,
                headers={"x-goog-api-key": self.api_key, "Content-Type": "application/json"},
                json={"content": {"parts": [{"text": text[:8000]}]}},
            )
            if response.status_code >= 400:
                return None
            values = (response.json().get("embedding") or {}).get("values")
            if not values:
                return None
            return normalize_embedding_dimension(values)

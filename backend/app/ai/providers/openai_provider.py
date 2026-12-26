import time

import httpx

from app.ai.base import ChatMessage, LLMProvider, LLMResponse, normalize_embedding_dimension
from app.core.exceptions import BadRequestError


class OpenAIProvider(LLMProvider):
    provider_type = "OPENAI"
    DEFAULT_BASE_URL = "https://api.openai.com/v1"

    def _endpoint_base(self) -> str:
        return self.base_url or self.DEFAULT_BASE_URL

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        if self.provider_type == "OPENAI" and not self.api_key:
            raise BadRequestError("Chave de API da OpenAI nao configurada.")

        start = time.perf_counter()
        payload = {
            "model": self.model_name,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(
                f"{self._endpoint_base()}/chat/completions",
                headers=self._headers(),
                json=payload,
            )
            if response.status_code >= 400:
                detail = ""
                try:
                    err_body = response.json()
                    if isinstance(err_body, dict):
                        err_obj = err_body.get("error")
                        if isinstance(err_obj, dict) and err_obj.get("message"):
                            detail = f": {err_obj['message']}"
                        elif err_body.get("message"):
                            detail = f": {err_body['message']}"
                except Exception:
                    pass
                raise BadRequestError(
                    f"Erro ao consultar provedor {self.provider_type} (HTTP {response.status_code}){detail}."
                )
            data = response.json()

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        choices = data.get("choices") or []
        content = choices[0]["message"]["content"] if choices else ""
        usage = data.get("usage") or {}
        return LLMResponse(
            content=content or "",
            model_name=data.get("model") or self.model_name,
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
            latency_ms=elapsed_ms,
        )

    async def embed(self, text: str) -> list[float] | None:
        embed_model = self.embedding_model_name or (
            "text-embedding-3-small" if self.provider_type == "OPENAI" else None
        )
        if not embed_model:
            return None
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(
                f"{self._endpoint_base()}/embeddings",
                headers=self._headers(),
                json={"model": embed_model, "input": text[:8000]},
            )
            if response.status_code >= 400:
                return None
            data = response.json()
            items = data.get("data") or []
            if not items:
                return None
            return normalize_embedding_dimension(items[0]["embedding"])


class OpenAICompatibleProvider(OpenAIProvider):
    provider_type = "OPENAI_COMPATIBLE"

    def _endpoint_base(self) -> str:
        if not self.base_url:
            raise BadRequestError(
                "URL base obrigatoria para provedores compativeis com OpenAI."
            )
        return self.base_url

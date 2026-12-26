import time

import httpx

from app.ai.base import ChatMessage, LLMProvider, LLMResponse, normalize_embedding_dimension
from app.core.exceptions import BadRequestError


class OllamaProvider(LLMProvider):
    provider_type = "OLLAMA"
    DEFAULT_BASE_URL = "http://host.docker.internal:11434"

    def __init__(
        self,
        *,
        model_name: str,
        api_key: str | None = None,
        base_url: str | None = None,
        embedding_model_name: str | None = None,
        timeout_seconds: float = 120.0,
    ) -> None:
        super().__init__(
            model_name=model_name,
            api_key=api_key,
            base_url=base_url,
            embedding_model_name=embedding_model_name,
            timeout_seconds=timeout_seconds,
        )

    @classmethod
    async def list_installed_models(cls, base_url: str | None = None) -> list[dict[str, object]]:
        base = (base_url or cls.DEFAULT_BASE_URL).rstrip("/")
        async with httpx.AsyncClient(timeout=8.0) as client:
            try:
                response = await client.get(f"{base}/api/tags")
            except httpx.HTTPError as exc:
                raise BadRequestError(
                    f"Nao foi possivel conectar ao Ollama em {base}."
                ) from exc
            if response.status_code >= 400:
                raise BadRequestError(
                    f"Erro ao listar modelos do Ollama (HTTP {response.status_code})."
                )
            models = response.json().get("models") or []
            return [
                {
                    "name": str(m.get("name", "")),
                    "size_bytes": int(m.get("size", 0) or 0),
                }
                for m in models
                if m.get("name")
            ]

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        base = self.base_url or self.DEFAULT_BASE_URL
        payload = {
            "model": self.model_name,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": False,
            "think": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            try:
                response = await client.post(f"{base}/api/chat", json=payload)
            except httpx.HTTPError as exc:
                raise BadRequestError(
                    f"Nao foi possivel conectar ao Ollama em {base}."
                ) from exc
            if response.status_code >= 400:
                raise BadRequestError(
                    f"Erro ao consultar Ollama (HTTP {response.status_code})."
                )
            data = response.json()

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        message = data.get("message") or {}
        content = message.get("content", "")
        if not content and message.get("thinking"):
            content = str(message.get("thinking"))
        return LLMResponse(
            content=content,
            model_name=data.get("model") or self.model_name,
            input_tokens=data.get("prompt_eval_count"),
            output_tokens=data.get("eval_count"),
            latency_ms=elapsed_ms,
        )

    async def embed(self, text: str) -> list[float] | None:
        embed_model = self.embedding_model_name or self.model_name
        base = self.base_url or self.DEFAULT_BASE_URL
        truncated = text[:8000]
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            # 1. Endpoint moderno do Ollama (/api/embed)
            try:
                resp = await client.post(
                    f"{base}/api/embed",
                    json={"model": embed_model, "input": truncated},
                )
                if resp.status_code < 400:
                    embeddings = resp.json().get("embeddings") or []
                    if embeddings and embeddings[0]:
                        return normalize_embedding_dimension(embeddings[0])
            except httpx.HTTPError:
                return None

            # 2. Fallback para versoes anteriores (/api/embeddings)
            try:
                resp_legacy = await client.post(
                    f"{base}/api/embeddings",
                    json={"model": embed_model, "prompt": truncated},
                )
                if resp_legacy.status_code < 400:
                    embedding = resp_legacy.json().get("embedding")
                    if embedding:
                        return normalize_embedding_dimension(embedding)
            except httpx.HTTPError:
                return None
        return None

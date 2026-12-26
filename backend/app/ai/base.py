import math
from abc import ABC, abstractmethod
from dataclasses import dataclass

VECTOR_DIMENSION = 1536


@dataclass(slots=True)
class ChatMessage:
    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass(slots=True)
class LLMResponse:
    content: str
    model_name: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: int | None = None


def normalize_embedding_dimension(
    vector: list[float], target_dim: int = VECTOR_DIMENSION
) -> list[float]:
    """Padroniza vetores de diferentes modelos (ex.: 768, 1024, 1536) com normalizacao L2."""
    if not vector:
        raise ValueError("Vetor de embedding vazio.")
    if len(vector) > target_dim:
        adjusted = vector[:target_dim]
    elif len(vector) < target_dim:
        adjusted = vector + [0.0] * (target_dim - len(vector))
    else:
        adjusted = list(vector)

    norm = math.sqrt(sum(v * v for v in adjusted))
    if norm > 0:
        adjusted = [v / norm for v in adjusted]
    return adjusted


class LLMProvider(ABC):
    """Abstracao independente para provedores de LLM e Embeddings."""

    provider_type: str

    def __init__(
        self,
        *,
        model_name: str,
        api_key: str | None = None,
        base_url: str | None = None,
        embedding_model_name: str | None = None,
        timeout_seconds: float = 90.0,
    ) -> None:
        self.model_name = model_name
        self.api_key = api_key
        self.base_url = base_url.rstrip("/") if base_url else None
        self.embedding_model_name = embedding_model_name
        self.timeout_seconds = timeout_seconds

    @abstractmethod
    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        raise NotImplementedError

    async def embed(self, text: str) -> list[float] | None:
        """Retorna vetor normalizado de 1536 dimensoes ou None se o provedor nao suportar embeddings."""
        return None

    async def health_check(self) -> tuple[bool, str]:
        try:
            resp = await self.generate(
                [
                    ChatMessage(role="system", content="Responda apenas: OK"),
                    ChatMessage(role="user", content="Teste de conectividade."),
                ],
                temperature=0.0,
                max_tokens=16,
            )
            return True, f"Conexao bem-sucedida com {resp.model_name}."
        except Exception as exc:
            return False, str(exc)

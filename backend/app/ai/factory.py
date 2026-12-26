from app.ai.base import LLMProvider
from app.ai.providers.anthropic_provider import AnthropicProvider
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.providers.ollama_provider import OllamaProvider
from app.ai.providers.openai_provider import OpenAICompatibleProvider, OpenAIProvider
from app.core.encryption import SecretCipher
from app.core.exceptions import BadRequestError
from app.models.ai import AIProvider

PROVIDER_CLASSES: dict[str, type[LLMProvider]] = {
    "OPENAI": OpenAIProvider,
    "ANTHROPIC": AnthropicProvider,
    "GEMINI": GeminiProvider,
    "OLLAMA": OllamaProvider,
    "OPENAI_COMPATIBLE": OpenAICompatibleProvider,
}


def build_llm_provider(config: AIProvider) -> LLMProvider:
    cls = PROVIDER_CLASSES.get(config.provider_type)
    if cls is None:
        raise BadRequestError(f"Provedor de IA nao suportado: {config.provider_type}")

    api_key: str | None = None
    if config.api_key_encrypted:
        cipher = SecretCipher()
        api_key = cipher.decrypt(config.api_key_encrypted)

    return cls(
        model_name=config.model_name,
        api_key=api_key,
        base_url=config.base_url,
        embedding_model_name=config.embedding_model_name,
    )

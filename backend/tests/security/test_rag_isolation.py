import pymupdf
import pytest
from httpx import AsyncClient

import app.services.ai_service as ai_service_module
from app.ai.base import ChatMessage, LLMProvider, LLMResponse


class EchoNoSourceLLM(LLMProvider):
    provider_type = "OLLAMA"

    def __init__(self) -> None:
        super().__init__(model_name="echo-test")

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        return LLMResponse(content="Sem fontes suficientes.", model_name=self.model_name)


def _secret_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Protocolo sigiloso XENON_CONFIDENCIAL_2026 do laboratorio A.")
    raw = doc.tobytes()
    doc.close()
    return raw


@pytest.mark.asyncio
async def test_rag_never_leaks_documents_across_users_or_projects(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ai_service_module, "build_llm_provider", lambda _cfg: EchoNoSourceLLM())

    reg_a = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Lab A", "email": "laba@uni.br", "password": "Password123"},
    )
    headers_a = {"Authorization": f"Bearer {reg_a.json()['token']['access_token']}"}

    reg_b = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Lab B", "email": "labb@uni.br", "password": "Password123"},
    )
    headers_b = {"Authorization": f"Bearer {reg_b.json()['token']['access_token']}"}

    # Lab A sobe documento confidencial
    proj_a = (
        await client.post("/api/v1/projects", headers=headers_a, json={"title": "Projeto A"})
    ).json()["id"]
    up = await client.post(
        f"/api/v1/projects/{proj_a}/documents",
        headers=headers_a,
        files={"file": ("segredo_a.pdf", _secret_pdf(), "application/pdf")},
    )
    assert up.status_code == 201

    # Lab B configura provedor proprio e tenta consultar termo confidencial de Lab A no Projeto B
    await client.post(
        "/api/v1/ai/providers",
        headers=headers_b,
        json={"name": "Ollama B", "provider_type": "OLLAMA", "model_name": "llama3"},
    )
    proj_b = (
        await client.post("/api/v1/projects", headers=headers_b, json={"title": "Projeto B"})
    ).json()["id"]
    conv_b = (
        await client.post(
            f"/api/v1/projects/{proj_b}/ai/conversations",
            headers=headers_b,
            json={"title": "Busca B", "assistant_mode": "LITERATURE_ANALYST"},
        )
    ).json()["id"]

    msg_b = await client.post(
        f"/api/v1/projects/{proj_b}/ai/conversations/{conv_b}/messages",
        headers=headers_b,
        json={"content": "O que existe sobre XENON_CONFIDENCIAL_2026?"},
    )
    assert msg_b.status_code == 201
    body_b = msg_b.json()
    assert body_b["retrieved_sources"] == []
    assert len(body_b["structured_response"]["limitations"]) >= 1

    # Lab B tambem nao acessa conversas nem logs de IA do Projeto A
    assert (
        await client.get(f"/api/v1/projects/{proj_a}/ai/conversations", headers=headers_b)
    ).status_code == 404
    assert (
        await client.get(f"/api/v1/projects/{proj_a}/ai/interactions", headers=headers_b)
    ).status_code == 404

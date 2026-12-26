import json

import pymupdf
import pytest
from httpx import AsyncClient

import app.services.ai_service as ai_service_module
from app.ai.base import ChatMessage, LLMProvider, LLMResponse, normalize_embedding_dimension


class DeterministicTestLLMProvider(LLMProvider):
    """Provedor deterministico para testes de integracao sem chamadas externas."""

    provider_type = "OPENAI"

    def __init__(self, **kwargs: object) -> None:
        super().__init__(model_name="test-academic-llm")

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        system_prompt = messages[0].content
        if "Assistente de Leitura Academica" in system_prompt:
            payload = {
                "study_objective": "Investigar busca hibrida com rastreabilidade.",
                "research_problem": "Alucinacao de citacoes em revisoes.",
                "theoretical_framework": "Recuperacao Aumentada por Geracao.",
                "methodology": "Analise empirica em documentos cientificos.",
                "main_results": "Reducao de erros factuais em 40%.",
                "contributions": "Pipeline auditavel de fichamento.",
                "limitations": "Base restrita a artigos em portugues.",
                "key_concepts": ["RAG", "rastreabilidade"],
                "direct_quotes": [
                    {"quote": "Busca hibrida preserva paginas originais.", "page_number": 1},
                    {"quote": "Tentativa de pagina inventada.", "page_number": 99},
                ],
                "indirect_quotes": [
                    {"paraphrase": "Os autores defendem verificacao humana.", "page_number": 1}
                ],
                "keywords": ["rag", "auditoria"],
                "researcher_observations": "Conferir secao de resultados no PDF original.",
            }
            return LLMResponse(
                content=json.dumps(payload),
                model_name=self.model_name,
                input_tokens=120,
                output_tokens=90,
                latency_ms=15,
            )

        payload = {
            "summary": "Sintese ancorada no documento do projeto.",
            "facts_from_sources": [
                "O documento artigo_rag.pdf (p. 1) afirma que a busca hibrida preserva paginas originais."
            ],
            "interpretations": [
                "Essa abordagem atende diretamente ao requisito de integridade cientifica."
            ],
            "suggestions": [
                "Incorporar este argumento na secao de Referencial Teorico apos revisao."
            ],
            "limitations": [],
            "proposed_text": "A busca hibrida com rastreabilidade preserva a origem documental das citacoes.",
        }
        return LLMResponse(
            content=json.dumps(payload),
            model_name=self.model_name,
            input_tokens=200,
            output_tokens=110,
            latency_ms=22,
        )

    async def embed(self, text: str) -> list[float] | None:
        # Embedding deterministico simples baseado em contagem de caracteres
        base = [float((ord(ch) % 17) + 1) for ch in text[:32]] or [1.0]
        return normalize_embedding_dimension(base)


def _sample_rag_pdf() -> bytes:
    doc = pymupdf.open()
    p1 = doc.new_page()
    p1.insert_text(
        (72, 72),
        "Estudo de Recuperacao Aumentada\nBusca hibrida preserva paginas originais e garante rastreabilidade.",
    )
    raw = doc.tobytes()
    doc.close()
    return raw


@pytest.mark.asyncio
async def test_ai_provider_rag_human_approval_and_assisted_fichamento(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        ai_service_module,
        "build_llm_provider",
        lambda _cfg: DeterministicTestLLMProvider(),
    )

    reg = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Pesquisador IA", "email": "ia@uni.br", "password": "Password123"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['token']['access_token']}"}

    # 1. Cadastrar provedor com API key cifrada (retorno mascarado)
    prov_res = await client.post(
        "/api/v1/ai/providers",
        headers=headers,
        json={
            "name": "OpenAI Principal",
            "provider_type": "OPENAI",
            "model_name": "gpt-4o-mini",
            "embedding_model_name": "text-embedding-3-small",
            "api_key": "sk-secret-key-9876543210",
            "is_default": True,
        },
    )
    assert prov_res.status_code == 201
    prov_body = prov_res.json()
    assert prov_body["has_api_key"] is True
    assert prov_body["api_key_masked"] == "sk-s...3210"
    assert "9876543210" not in json.dumps(prov_body)

    # 2. Criar projeto e subir PDF na biblioteca
    proj_id = (
        await client.post(
            "/api/v1/projects",
            headers=headers,
            json={"title": "Pesquisa com Assistente RAG"},
        )
    ).json()["id"]
    sections = (await client.get(f"/api/v1/projects/{proj_id}/sections", headers=headers)).json()
    intro_id = sections[0]["id"]

    doc_res = await client.post(
        f"/api/v1/projects/{proj_id}/documents",
        headers=headers,
        files={"file": ("artigo_rag.pdf", _sample_rag_pdf(), "application/pdf")},
    )
    assert doc_res.status_code == 201
    doc_id = doc_res.json()["id"]

    # 3. Indexar embeddings no pgvector
    idx_res = await client.post(
        f"/api/v1/projects/{proj_id}/ai/index-documents",
        headers=headers,
        json={"reindex_all": True},
    )
    assert idx_res.status_code == 200
    assert idx_res.json()["indexed_chunks"] == 1

    # 4. Criar conversa (Modo 3 - Analista de Literatura) e enviar pergunta
    conv_res = await client.post(
        f"/api/v1/projects/{proj_id}/ai/conversations",
        headers=headers,
        json={
            "title": "Analise sobre busca hibrida",
            "assistant_mode": "LITERATURE_ANALYST",
            "section_id": intro_id,
        },
    )
    assert conv_res.status_code == 201
    conv_id = conv_res.json()["id"]

    msg_res = await client.post(
        f"/api/v1/projects/{proj_id}/ai/conversations/{conv_id}/messages",
        headers=headers,
        json={"content": "O que o artigo diz sobre busca hibrida e paginas originais?"},
    )
    assert msg_res.status_code == 201
    msg = msg_res.json()
    assert len(msg["retrieved_sources"]) == 1
    assert msg["retrieved_sources"][0]["filename"] == "artigo_rag.pdf"
    assert msg["retrieved_sources"][0]["page_number"] == 1
    assert msg["structured_response"]["facts_from_sources"]
    assert msg["interaction_log"]["approval_status"] == "PENDING"
    interaction_id = msg["interaction_log"]["id"]

    # Principio 5: Secao NAO foi alterada automaticamente antes da aprovacao
    sec_before = (
        await client.get(f"/api/v1/projects/{proj_id}/sections/{intro_id}", headers=headers)
    ).json()
    assert sec_before["current_version_number"] == 1
    assert sec_before["content_text"] == ""

    # 5. Aprovacao humana explicita incorpora texto e cria SectionVersion (v2, AI_APPROVED)
    dec_res = await client.post(
        f"/api/v1/projects/{proj_id}/ai/interactions/{interaction_id}/decision",
        headers=headers,
        json={
            "decision": "APPROVED",
            "target_section_id": intro_id,
            "approved_text": msg["structured_response"]["proposed_text"],
            "researcher_feedback": "Verificado na pagina 1 do artigo.",
        },
    )
    assert dec_res.status_code == 200
    assert dec_res.json()["approval_status"] == "APPROVED"
    assert dec_res.json()["applied_version_id"] is not None

    sec_after = (
        await client.get(f"/api/v1/projects/{proj_id}/sections/{intro_id}", headers=headers)
    ).json()
    assert sec_after["current_version_number"] == 2
    assert "busca hibrida" in sec_after["content_text"].lower()

    # 6. Fichamento assistido (Modo 5) cria DRAFT_AI e filtra pagina inventada (99 -> None)
    assist_res = await client.post(
        f"/api/v1/projects/{proj_id}/ai/assist-literature-note",
        headers=headers,
        json={"document_id": doc_id},
    )
    assert assist_res.status_code == 201
    note = assist_res.json()
    assert note["ai_assisted"] is True
    assert note["approval_status"] == "DRAFT_AI"
    pages_returned = [q["page_number"] for q in note["direct_quotes"]]
    assert 1 in pages_returned
    assert 99 not in pages_returned
    assert None in pages_returned

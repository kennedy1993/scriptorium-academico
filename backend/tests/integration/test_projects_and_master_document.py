import pytest
from httpx import AsyncClient


async def _register_and_auth(client: AsyncClient, email: str, name: str = "Pesquisador") -> dict[str, str]:
    res = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "Password123",
            "institution": "Universidade Estadual",
        },
    )
    assert res.status_code == 201
    token = res.json()["token"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_project_lifecycle_dashboard_and_master_document_versioning(
    client: AsyncClient,
) -> None:
    headers = await _register_and_auth(client, "pesquisador@uni.br", "Dr. Lucas Mendes")

    # 1. Criar projeto academico completo
    create_res = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "title": "Arquiteturas de RAG para Revisao Sistematica",
            "theme": "Recuperacao Aumentada em Ciencia",
            "knowledge_area": "Ciencia da Computacao",
            "work_type": "DISSERTATION",
            "course": "Mestrado em Computacao",
            "advisor_name": "Profa. Helena Souza",
            "research_problem": "Alucinacoes de LLMs comprometem revisoes cientificas.",
            "research_question": "Como RAG hibrido reduz erros factuais em fichamentos?",
            "general_objective": "Avaliar uma arquitetura de RAG com rastreabilidade.",
            "specific_objectives": [
                "Mapear metricas de fidelidade factual",
                "Implementar busca hibrida vetorial e lexical",
            ],
            "status": "IN_PROGRESS",
            "citation_style": "ABNT",
            "target_word_count": 15000,
        },
    )
    assert create_res.status_code == 201
    project = create_res.json()
    project_id = project["id"]
    assert project["institution"] == "Universidade Estadual"
    assert project["settings"]["citation_style"] == "ABNT"

    # 2. Verificar 7 secoes padrao do Documento Mestre + orientacoes (Modulo 8)
    sections_res = await client.get(f"/api/v1/projects/{project_id}/sections", headers=headers)
    assert sections_res.status_code == 200
    sections = sections_res.json()
    assert len(sections) == 7
    intro_id = sections[0]["id"]

    intro_detail = (
        await client.get(f"/api/v1/projects/{project_id}/sections/{intro_id}", headers=headers)
    ).json()
    assert len(intro_detail["guidance_checklist"]) == 7

    # 3. Editar secao com conteudo Tiptap + salvar snapshot v2 + atualizar checklist
    checklist = intro_detail["guidance_checklist"]
    checklist[0]["completed"] = True
    doc_v2 = {
        "type": "doc",
        "content": [
            {
                "type": "paragraph",
                "content": [
                    {
                        "type": "text",
                        "text": "Este estudo investiga tecnicas de recuperacao aumentada com fontes verificaveis.",
                    }
                ],
            }
        ],
    }
    patch_v2 = await client.patch(
        f"/api/v1/projects/{project_id}/sections/{intro_id}",
        headers=headers,
        json={
            "status": "DRAFT",
            "content_json": doc_v2,
            "guidance_checklist": checklist,
            "create_version": True,
            "change_summary": "Primeiro rascunho da introducao",
        },
    )
    assert patch_v2.status_code == 200
    v2_body = patch_v2.json()
    assert v2_body["current_version_number"] == 2
    assert v2_body["word_count"] == 10
    assert v2_body["guidance_checklist"][0]["completed"] is True

    # 4. Salvar v3, comparar diff v2 -> v3 e restaurar v2 (gerando v4)
    doc_v3 = {
        "type": "doc",
        "content": [
            {
                "type": "paragraph",
                "content": [
                    {
                        "type": "text",
                        "text": "Versao revisada com foco em integridade bibliografica e auditoria.",
                    }
                ],
            }
        ],
    }
    patch_v3 = await client.patch(
        f"/api/v1/projects/{project_id}/sections/{intro_id}",
        headers=headers,
        json={
            "content_json": doc_v3,
            "create_version": True,
            "change_summary": "Revisao conceitual",
        },
    )
    assert patch_v3.status_code == 200
    assert patch_v3.json()["current_version_number"] == 3

    versions_res = await client.get(
        f"/api/v1/projects/{project_id}/sections/{intro_id}/versions",
        headers=headers,
    )
    assert versions_res.status_code == 200
    versions = versions_res.json()
    assert [v["version_number"] for v in versions] == [3, 2, 1]
    v2_id = versions[1]["id"]

    diff_res = await client.get(
        f"/api/v1/projects/{project_id}/sections/{intro_id}/versions/diff",
        params={"from_version": 2, "to_version": 3},
        headers=headers,
    )
    assert diff_res.status_code == 200
    assert len(diff_res.json()["lines"]) > 0

    restore_res = await client.post(
        f"/api/v1/projects/{project_id}/sections/{intro_id}/versions/{v2_id}/restore",
        headers=headers,
    )
    assert restore_res.status_code == 200
    restored = restore_res.json()
    assert restored["current_version_number"] == 4
    assert "recuperacao aumentada" in restored["content_text"]

    # 5. Subsecao + Reordenacao + Notas de Pesquisa
    sub_res = await client.post(
        f"/api/v1/projects/{project_id}/sections",
        headers=headers,
        json={
            "title": "1.1 Contextualizacao do Problema",
            "section_type": "CUSTOM",
            "parent_section_id": intro_id,
        },
    )
    assert sub_res.status_code == 201

    note_res = await client.post(
        f"/api/v1/projects/{project_id}/notes",
        headers=headers,
        json={
            "section_id": intro_id,
            "note_type": "ARGUMENT",
            "title": "Tese central da lacuna",
            "content": "Faltam benchmarks de rastreabilidade de citacoes em portugues.",
            "tags": ["lacuna", "rag"],
        },
    )
    assert note_res.status_code == 201

    # 6. Metodologia + Decisoes Metodologicas + Tarefas
    dec_res = await client.post(
        f"/api/v1/projects/{project_id}/methodology/decisions",
        headers=headers,
        json={
            "decision": "Adotar protocolo PRISMA 2020",
            "rationale": "Garante reprodutibilidade na selecao de artigos.",
        },
    )
    assert dec_res.status_code == 201
    assert len(dec_res.json()["methodological_decisions"]) == 1

    task_res = await client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=headers,
        json={
            "title": "Revisar pergunta de pesquisa com orientadora",
            "priority": "HIGH",
            "due_date": "2027-02-15",
        },
    )
    assert task_res.status_code == 201

    # 7. Dashboard reflete dados reais do banco
    dash_res = await client.get("/api/v1/dashboard/summary", headers=headers)
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["total_projects"] == 1
    assert dash["in_progress_projects"] == 1
    assert dash["total_words_written"] == 10
    assert len(dash["upcoming_tasks"]) == 1
    assert len(dash["recent_activities"]) > 0

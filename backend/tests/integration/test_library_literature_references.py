import io

import fitz
import pytest
from docx import Document as DocxDocument
from httpx import AsyncClient


def _sample_pdf_bytes() -> bytes:
    doc = fitz.open()
    doc.set_metadata({"title": "Arquitetura de Conhecimento Cientifico", "author": "Pereira, L."})
    p1 = doc.new_page()
    p1.insert_text(
        (72, 72),
        "Arquitetura de Conhecimento Cientifico\nDOI: 10.5555/acad.2026.42\n"
        "A revisao estruturada reduz vieses e preserva a rastreabilidade das fontes.",
    )
    p2 = doc.new_page()
    p2.insert_text((72, 72), "Na pagina 2 apresentamos os achados da analise documental.")
    raw = doc.tobytes()
    doc.close()
    return raw


def _sample_docx_bytes() -> bytes:
    doc = DocxDocument()
    doc.core_properties.title = "Notas de Campo"
    doc.add_paragraph("Registro empirico coletado durante entrevistas semiestruturadas.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.mark.asyncio
async def test_library_upload_dedup_fichamentos_references_and_dashboard_counts(
    client: AsyncClient,
) -> None:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Pesquisadora Fase 4", "email": "fase4@uni.br", "password": "Password123"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['token']['access_token']}"}

    proj = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={"title": "Pesquisa com Biblioteca e Fichamentos"},
    )
    project_id = proj.json()["id"]

    # 1. Upload PDF real
    pdf_bytes = _sample_pdf_bytes()
    up_pdf = await client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=headers,
        files={"file": ("artigo_base.pdf", pdf_bytes, "application/pdf")},
        data={"category": "Artigo Base", "tags": "rag, revisao"},
    )
    assert up_pdf.status_code == 201
    doc_data = up_pdf.json()
    doc_id = doc_data["id"]
    assert doc_data["page_count"] == 2
    assert doc_data["processing_status"] == "READY"
    assert doc_data["chunks_count"] == 2
    assert doc_data["doc_metadata"]["validation_status"] == "UNVERIFIED"
    assert doc_data["doc_metadata"]["doi"] == "10.5555/acad.2026.42"

    # 2. Upload duplicado rejeitado com 409
    dup = await client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=headers,
        files={"file": ("copia.pdf", pdf_bytes, "application/pdf")},
    )
    assert dup.status_code == 409

    # 3. Upload DOCX real
    up_docx = await client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=headers,
        files={
            "file": (
                "campo.docx",
                _sample_docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={"category": "Dados de Campo"},
    )
    assert up_docx.status_code == 201

    # 4. Chunks preservam paginas e download autenticado funciona
    chunks_res = await client.get(
        f"/api/v1/projects/{project_id}/documents/{doc_id}/chunks",
        headers=headers,
    )
    assert chunks_res.status_code == 200
    assert [c["page_number"] for c in chunks_res.json()] == [1, 2]

    dl_res = await client.get(
        f"/api/v1/projects/{project_id}/documents/{doc_id}/file",
        headers=headers,
    )
    assert dl_res.status_code == 200
    assert dl_res.content.startswith(b"%PDF-")

    # 5. Conferir e validar metadados do documento
    val_doc = await client.patch(
        f"/api/v1/projects/{project_id}/documents/{doc_id}",
        headers=headers,
        json={
            "doc_metadata": {
                "journal_or_publisher": "Revista Brasileira de Ciencia",
                "publication_year": 2026,
                "mark_verified": True,
            }
        },
    )
    assert val_doc.status_code == 200
    assert val_doc.json()["doc_metadata"]["validation_status"] == "VERIFIED_USER"

    # 6. Gerar referencia a partir do documento
    ref_res = await client.post(
        f"/api/v1/projects/{project_id}/documents/{doc_id}/create-reference",
        headers=headers,
    )
    assert ref_res.status_code == 201
    ref_id = ref_res.json()["id"]
    assert ref_res.json()["is_validated"] is True
    assert ref_res.json()["missing_required_fields"] == []

    # 7. Criar e aprovar Fichamento estruturado (14 campos)
    note_res = await client.post(
        f"/api/v1/projects/{project_id}/literature-notes",
        headers=headers,
        json={
            "document_id": doc_id,
            "reference_id": ref_id,
            "title": "Fichamento - Pereira (2026)",
            "bibliographic_reference": "PEREIRA, L. Arquitetura de Conhecimento Cientifico. 2026.",
            "study_objective": "Analisar a rastreabilidade em revisoes cientificas.",
            "research_problem": "Perda de origem em sinteses automatizadas.",
            "theoretical_framework": "Gestao do conhecimento cientifico.",
            "methodology": "Analise documental qualitativa.",
            "main_results": "Reducao de erros de citacao.",
            "contributions": "Modelo verificavel de fichamento.",
            "limitations": "Amostra restrita a um dominio.",
            "key_concepts": ["rastreabilidade", "revisao estruturada"],
            "direct_quotes": [
                {
                    "quote": "A revisao estruturada reduz vieses e preserva a rastreabilidade das fontes.",
                    "page_number": 1,
                }
            ],
            "indirect_quotes": [
                {"paraphrase": "O autor defende revisoes baseadas em fontes verificaveis.", "page_number": 1}
            ],
            "source_pages": "p. 1-2",
            "researcher_observations": "Excelente base para o capitulo de referencial teorico.",
            "keywords": ["rag", "rastreabilidade"],
        },
    )
    assert note_res.status_code == 201
    note_id = note_res.json()["id"]

    app_res = await client.post(
        f"/api/v1/projects/{project_id}/literature-notes/{note_id}/approve",
        headers=headers,
    )
    assert app_res.status_code == 200
    assert app_res.json()["approval_status"] == "APPROVED"

    # 8. Dashboard agora reflete contagens reais do PostgreSQL
    dash = (await client.get("/api/v1/dashboard/summary", headers=headers)).json()
    assert dash["stored_documents"] == 2
    assert dash["literature_notes_count"] == 1
    assert dash["references_count"] == 1

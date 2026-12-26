import io

import pymupdf
import pytest
from docx import Document as DocxDocument
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_citations_unused_detection_bibtex_and_docx_pdf_exports(
    client: AsyncClient,
) -> None:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Dra. Beatriz Almeida",
            "email": "beatriz@uni.br",
            "password": "Password123",
            "institution": "Universidade Federal de Pesquisa",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['token']['access_token']}"}

    proj_res = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "title": "Sistemas de Apoio a Escrita Cientifica",
            "theme": "Producao Academica com Rigor",
            "work_type": "DISSERTATION",
            "course": "Mestrado em Ciencia da Informacao",
            "advisor_name": "Prof. Dr. Marcos Lima",
            "citation_style": "ABNT",
        },
    )
    project_id = proj_res.json()["id"]

    sections = (await client.get(f"/api/v1/projects/{project_id}/sections", headers=headers)).json()
    intro_id = sections[0]["id"]

    # Escreve conteudo rico (paragrafo + blockquote + tabela) na Introducao
    rich_doc = {
        "type": "doc",
        "content": [
            {
                "type": "paragraph",
                "content": [
                    {
                        "type": "text",
                        "text": "Este trabalho apresenta uma metodologia estruturada para pesquisa academica.",
                    }
                ],
            },
            {
                "type": "blockquote",
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": "Citacao longa formatada em recuo."}],
                    }
                ],
            },
            {
                "type": "table",
                "content": [
                    {
                        "type": "tableRow",
                        "content": [
                            {
                                "type": "tableHeader",
                                "content": [
                                    {
                                        "type": "paragraph",
                                        "content": [{"type": "text", "text": "Criterio"}],
                                    }
                                ],
                            },
                            {
                                "type": "tableHeader",
                                "content": [
                                    {
                                        "type": "paragraph",
                                        "content": [{"type": "text", "text": "Resultado"}],
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "type": "tableRow",
                        "content": [
                            {
                                "type": "tableCell",
                                "content": [
                                    {
                                        "type": "paragraph",
                                        "content": [{"type": "text", "text": "Rastreabilidade"}],
                                    }
                                ],
                            },
                            {
                                "type": "tableCell",
                                "content": [
                                    {
                                        "type": "paragraph",
                                        "content": [{"type": "text", "text": "100% verificada"}],
                                    }
                                ],
                            },
                        ],
                    },
                ],
            },
        ],
    }
    await client.patch(
        f"/api/v1/projects/{project_id}/sections/{intro_id}",
        headers=headers,
        json={"content_json": rich_doc},
    )

    # Cadastra 2 referencias e cita apenas a primeira
    ref1 = (
        await client.post(
            f"/api/v1/projects/{project_id}/references",
            headers=headers,
            json={
                "reference_type": "ARTICLE",
                "title": "Metodologia Cientifica Aplicada",
                "authors": ["Carlos Mendes"],
                "year": 2025,
                "journal": "Revista de Metodo",
                "pages": "10-22",
                "is_validated": True,
            },
        )
    ).json()
    ref2 = (
        await client.post(
            f"/api/v1/projects/{project_id}/references",
            headers=headers,
            json={
                "reference_type": "BOOK",
                "title": "Manual nao Citado",
                "authors": ["Joao Nogueira"],
                "year": 2024,
                "publisher": "Editora Teste",
                "is_validated": False,
            },
        )
    ).json()

    cit_res = await client.post(
        f"/api/v1/projects/{project_id}/citations",
        headers=headers,
        json={
            "section_id": intro_id,
            "reference_id": ref1["id"],
            "citation_type": "DIRECT",
            "page_reference": "15",
            "quoted_text": "A rastreabilidade e essencial.",
        },
    )
    assert cit_res.status_code == 201
    assert "(MENDES, 2025, p. 15)" in cit_res.json()["formatted_in_text"]

    # Relatorio bibliografico detecta referencia nao utilizada e nao validada
    bib_report = (
        await client.get(
            f"/api/v1/projects/{project_id}/references/bibliography?style=ABNT",
            headers=headers,
        )
    ).json()
    assert bib_report["total_references"] == 2
    assert bib_report["cited_count"] == 1
    assert bib_report["unused_count"] == 1
    assert ref2["id"] in bib_report["unused_reference_ids"]
    assert ref2["id"] in bib_report["unvalidated_reference_ids"]

    # Exportacao BibTeX
    bibtex_res = await client.get(
        f"/api/v1/projects/{project_id}/references/export-bibtex",
        headers=headers,
    )
    assert bibtex_res.status_code == 200
    assert "@article{" in bibtex_res.text

    # Exportacao DOCX real + validacao estrutural com python-docx
    docx_res = await client.post(
        f"/api/v1/projects/{project_id}/exports",
        headers=headers,
        json={
            "export_format": "DOCX",
            "template": {
                "include_cover": True,
                "include_title_page": True,
                "include_toc": True,
                "include_references": True,
                "include_ai_transparency_appendix": True,
                "citation_style": "ABNT",
                "city": "Belo Horizonte",
            },
        },
    )
    assert docx_res.status_code == 201
    docx_id = docx_res.json()["id"]
    docx_dl = await client.get(
        f"/api/v1/projects/{project_id}/exports/{docx_id}/download",
        headers=headers,
    )
    assert docx_dl.status_code == 200
    parsed_docx = DocxDocument(io.BytesIO(docx_dl.content))
    full_docx_text = "\n".join(p.text for p in parsed_docx.paragraphs)
    assert "SISTEMAS DE APOIO A ESCRITA CIENTIFICA" in full_docx_text
    assert "SUMÁRIO" in full_docx_text
    assert "MENDES, Carlos" in full_docx_text
    assert len(parsed_docx.tables) == 1

    # Exportacao PDF real via WeasyPrint + validacao com PyMuPDF
    pdf_res = await client.post(
        f"/api/v1/projects/{project_id}/exports",
        headers=headers,
        json={
            "export_format": "PDF",
            "template": {
                "include_cover": True,
                "include_title_page": True,
                "include_toc": True,
                "include_references": True,
                "citation_style": "APA",
                "city": "Belo Horizonte",
            },
        },
    )
    assert pdf_res.status_code == 201
    pdf_id = pdf_res.json()["id"]
    pdf_dl = await client.get(
        f"/api/v1/projects/{project_id}/exports/{pdf_id}/download",
        headers=headers,
    )
    assert pdf_dl.status_code == 200
    assert pdf_dl.content.startswith(b"%PDF-")

    pdf_doc = pymupdf.open(stream=pdf_dl.content, filetype="pdf")
    assert pdf_doc.page_count >= 4
    extracted_pdf = "\n".join(pdf_doc.load_page(i).get_text() for i in range(pdf_doc.page_count))
    pdf_doc.close()
    assert "SUMÁRIO" in extracted_pdf
    assert "Mendes, C. (2025)" in extracted_pdf

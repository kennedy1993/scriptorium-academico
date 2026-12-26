import io

import fitz
import pytest
from docx import Document as DocxDocument

from app.core.exceptions import BadRequestError
from app.document_processing.chunker import chunk_extracted_pages
from app.document_processing.extractors.base import detect_and_validate_file
from app.document_processing.extractors.docx_extractor import extract_docx
from app.document_processing.extractors.pdf_extractor import extract_pdf


def _make_sample_pdf() -> bytes:
    doc = fitz.open()
    doc.set_metadata({"title": "Estudo sobre RAG Academico", "author": "Silva, A.; Costa, B."})
    p1 = doc.new_page()
    p1.insert_text(
        (72, 72),
        "Estudo sobre RAG Academico\nDOI: 10.1234/scriptorium.2026.01\nConteudo da pagina um com fundamentacao cientifica.",
    )
    p2 = doc.new_page()
    p2.insert_text((72, 72), "Resultados empiricos descritos na pagina dois do artigo.")
    data = doc.tobytes()
    doc.close()
    return data


def _make_sample_docx() -> bytes:
    doc = DocxDocument()
    doc.core_properties.title = "Relatorio Tecnico de Pesquisa"
    doc.core_properties.author = "Maria Oliveira"
    doc.add_paragraph("Primeiro paragrafo do relatorio tecnico sobre metodologia qualitativa.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_pdf_extraction_preserves_page_numbers_and_metadata() -> None:
    pdf_bytes = _make_sample_pdf()
    ext, mime = detect_and_validate_file("artigo.pdf", pdf_bytes, 10 * 1024 * 1024)
    assert ext == "pdf"
    assert mime == "application/pdf"

    result = extract_pdf(pdf_bytes, "artigo.pdf")
    assert result.page_count == 2
    assert result.has_text_layer is True
    assert result.metadata.title == "Estudo sobre RAG Academico"
    assert result.metadata.doi == "10.1234/scriptorium.2026.01"
    assert result.metadata.authors == ["Silva, A.", "Costa, B."]

    chunks = chunk_extracted_pages(result.pages)
    assert len(chunks) == 2
    assert chunks[0].page_number == 1
    assert chunks[1].page_number == 2


def test_docx_extraction_never_invents_page_numbers() -> None:
    docx_bytes = _make_sample_docx()
    ext, _ = detect_and_validate_file("relatorio.docx", docx_bytes, 10 * 1024 * 1024)
    assert ext == "docx"

    result = extract_docx(docx_bytes, "relatorio.docx")
    assert result.page_count is None
    assert result.metadata.title == "Relatorio Tecnico de Pesquisa"
    chunks = chunk_extracted_pages(result.pages)
    assert len(chunks) == 1
    assert chunks[0].page_number is None


def test_rejects_disguised_or_invalid_files() -> None:
    with pytest.raises(BadRequestError):
        detect_and_validate_file("malicioso.pdf", b"not-a-real-pdf-header", 1024 * 1024)

    with pytest.raises(BadRequestError):
        detect_and_validate_file("script.exe", b"MZ...", 1024 * 1024)

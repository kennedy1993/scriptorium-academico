import re

import pymupdf

from app.core.exceptions import BadRequestError
from app.document_processing.extractors.base import (
    DocumentExtractionResult,
    ExtractedMetadata,
    ExtractedPage,
    extract_doi,
    extract_isbn,
    extract_probable_year,
    parse_authors_string,
)


def extract_pdf(content: bytes, fallback_filename: str) -> DocumentExtractionResult:
    try:
        doc = pymupdf.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise BadRequestError("Nao foi possivel abrir o arquivo PDF fornecido.") from exc

    pages: list[ExtractedPage] = []
    full_parts: list[str] = []
    try:
        page_count = doc.page_count
        raw_meta = doc.metadata or {}

        for idx in range(page_count):
            page = doc.load_page(idx)
            page_text = (page.get_text("text", sort=True) or "").strip()
            pages.append(ExtractedPage(page_number=idx + 1, text=page_text))
            if page_text:
                full_parts.append(page_text)
    finally:
        doc.close()

    full_text = "\n\n".join(full_parts).strip()
    has_text_layer = len(full_text) >= 20

    first_pages_sample = "\n".join(p.text for p in pages[:2])
    raw_title = (raw_meta.get("title") or "").strip()
    if not raw_title and pages and pages[0].text:
        first_line = next(
            (line.strip() for line in pages[0].text.splitlines() if len(line.strip()) >= 6),
            "",
        )
        raw_title = first_line[:300]
    if not raw_title:
        raw_title = fallback_filename.rsplit(".", 1)[0]

    raw_keywords = (raw_meta.get("keywords") or "").strip()
    keywords = [k.strip() for k in re.split(r"[,;]", raw_keywords) if k.strip()][:20]

    creation_date = raw_meta.get("creationDate") or ""
    year_match = re.search(r"(19[5-9]\d|20[0-3]\d)", creation_date)
    pub_year = int(year_match.group(1)) if year_match else extract_probable_year(first_pages_sample)

    metadata = ExtractedMetadata(
        title=raw_title[:500] if raw_title else None,
        authors=parse_authors_string(raw_meta.get("author")),
        publication_year=pub_year,
        doi=extract_doi(first_pages_sample),
        isbn=extract_isbn(first_pages_sample),
        keywords=keywords,
    )

    return DocumentExtractionResult(
        pages=pages,
        full_text=full_text,
        page_count=page_count,
        metadata=metadata,
        has_text_layer=has_text_layer,
    )

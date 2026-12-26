import io
import re
import zipfile

from docx import Document as DocxDocument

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

MAX_UNCOMPRESSED_DOCX_BYTES = 150 * 1024 * 1024  # Protecao contra zip bomb (150 MB)


def _validate_docx_archive(content: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            names = set(zf.namelist())
            if "word/document.xml" not in names:
                raise BadRequestError("Arquivo DOCX invalido: estrutura OOXML ausente.")
            total_uncompressed = sum(info.file_size for info in zf.infolist())
            if total_uncompressed > MAX_UNCOMPRESSED_DOCX_BYTES:
                raise BadRequestError("Arquivo DOCX rejeitado por exceder o limite seguro de descompressao.")
    except zipfile.BadZipFile as exc:
        raise BadRequestError("Arquivo DOCX corrompido ou invalido.") from exc


def extract_docx(content: bytes, fallback_filename: str) -> DocumentExtractionResult:
    _validate_docx_archive(content)
    try:
        document = DocxDocument(io.BytesIO(content))
    except Exception as exc:
        raise BadRequestError("Nao foi possivel ler o arquivo DOCX fornecido.") from exc

    blocks: list[str] = []
    for paragraph in document.paragraphs:
        txt = paragraph.text.strip()
        if txt:
            blocks.append(txt)

    for table in document.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                blocks.append(" | ".join(row_cells))

    full_text = "\n\n".join(blocks).strip()
    props = document.core_properties
    raw_title = (props.title or "").strip() or (blocks[0][:300] if blocks else fallback_filename.rsplit(".", 1)[0])
    raw_keywords = (props.keywords or "").strip()
    keywords = [k.strip() for k in re.split(r"[,;]", raw_keywords) if k.strip()][:20]
    pub_year = props.created.year if props.created else extract_probable_year(full_text)

    metadata = ExtractedMetadata(
        title=raw_title[:500] if raw_title else None,
        authors=parse_authors_string(props.author),
        publication_year=pub_year,
        doi=extract_doi(full_text[:3000]),
        isbn=extract_isbn(full_text[:3000]),
        keywords=keywords,
    )

    # DOCX nao possui paginacao fixa garantida sem renderizacao: preserva page_number=None (sem inventar pagina!)
    pages = [ExtractedPage(page_number=None, text=full_text)] if full_text else []
    return DocumentExtractionResult(
        pages=pages,
        full_text=full_text,
        page_count=None,
        metadata=metadata,
        has_text_layer=len(full_text) >= 10,
    )

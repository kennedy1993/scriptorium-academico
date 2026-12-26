import re
from dataclasses import dataclass, field

from app.core.exceptions import BadRequestError

ALLOWED_EXTENSIONS = {"pdf", "docx"}
PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"

DOI_PATTERN = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b")
ISBN_PATTERN = re.compile(
    r"\b(?:ISBN(?:-1[03])?:?\s*)?((?:97[89][-\s]?)?\d{1,5}[-\s]?\d{1,7}[-\s]?\d{1,7}[-\s]?[\dXx])\b"
)
YEAR_PATTERN = re.compile(r"\b(19[5-9]\d|20[0-3]\d)\b")


@dataclass(slots=True)
class ExtractedPage:
    page_number: int | None
    text: str


@dataclass(slots=True)
class ExtractedMetadata:
    title: str | None = None
    authors: list[str] = field(default_factory=list)
    publication_year: int | None = None
    journal_or_publisher: str | None = None
    doi: str | None = None
    isbn: str | None = None
    language: str | None = None
    keywords: list[str] = field(default_factory=list)
    abstract: str | None = None


@dataclass(slots=True)
class DocumentExtractionResult:
    pages: list[ExtractedPage]
    full_text: str
    page_count: int | None
    metadata: ExtractedMetadata
    has_text_layer: bool = True


def detect_and_validate_file(filename: str, content: bytes, max_size_bytes: int) -> tuple[str, str]:
    """Valida tamanho, extensao e assinatura binaria (magic bytes). Retorna (ext, mime_type)."""
    if not content:
        raise BadRequestError("O arquivo enviado esta vazio.")
    if len(content) > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        raise BadRequestError(f"O arquivo excede o limite maximo permitido de {max_mb} MB.")

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise BadRequestError("Apenas arquivos PDF e DOCX sao aceitos na Biblioteca Academica.")

    if ext == "pdf":
        if not content[:1024].lstrip().startswith(PDF_MAGIC):
            raise BadRequestError("Arquivo PDF invalido: assinatura binaria nao corresponde a um PDF.")
        return "pdf", "application/pdf"

    if ext == "docx":
        if not content.startswith(ZIP_MAGIC):
            raise BadRequestError("Arquivo DOCX invalido: assinatura binaria nao corresponde a um DOCX.")
        return (
            "docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

    raise BadRequestError("Tipo de arquivo nao suportado.")


def extract_doi(text: str) -> str | None:
    match = DOI_PATTERN.search(text)
    if not match:
        return None
    return match.group(0).rstrip(".,;)")


def extract_isbn(text: str) -> str | None:
    match = ISBN_PATTERN.search(text)
    if not match:
        return None
    candidate = re.sub(r"[^0-9Xx]", "", match.group(1))
    if len(candidate) in {10, 13}:
        return match.group(1).strip()
    return None


def extract_probable_year(text: str) -> int | None:
    match = YEAR_PATTERN.search(text[:2000])
    return int(match.group(1)) if match else None


def parse_authors_string(raw: str | None) -> list[str]:
    if not raw or not raw.strip():
        return []
    parts = re.split(r"[;\n]|(?:\s+and\s+)|(?:\s+e\s+)", raw.strip())
    return [p.strip() for p in parts if len(p.strip()) >= 2][:20]

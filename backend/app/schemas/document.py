import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ValidationStatus = Literal["UNVERIFIED", "VERIFIED_USER", "VERIFIED_EXTERNAL"]


class DocumentMetadataResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    document_id: uuid.UUID
    extracted_title: str | None = None
    authors: list[str]
    publication_year: int | None = None
    journal_or_publisher: str | None = None
    doi: str | None = None
    isbn: str | None = None
    language: str | None = None
    keywords: list[str]
    abstract: str | None = None
    validation_status: str
    extraction_source: str
    validated_at: datetime | None = None


class DocumentMetadataUpdate(BaseModel):
    extracted_title: str | None = Field(default=None, max_length=500)
    authors: list[str] | None = None
    publication_year: int | None = Field(default=None, ge=1400, le=2100)
    journal_or_publisher: str | None = Field(default=None, max_length=255)
    doi: str | None = Field(default=None, max_length=180)
    isbn: str | None = Field(default=None, max_length=64)
    language: str | None = Field(default=None, max_length=32)
    keywords: list[str] | None = None
    abstract: str | None = None
    mark_verified: bool = False


class DocumentUpdate(BaseModel):
    category: str | None = Field(default=None, max_length=120)
    tags: list[str] | None = None
    doc_metadata: DocumentMetadataUpdate | None = None


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    original_filename: str
    mime_type: str
    file_size_bytes: int
    file_hash_sha256: str
    category: str | None = None
    tags: list[str]
    page_count: int | None = None
    processing_status: str
    processing_error: str | None = None
    created_at: datetime
    updated_at: datetime
    doc_metadata: DocumentMetadataResponse | None = None
    chunks_count: int = 0


class DocumentChunkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    document_id: uuid.UUID
    chunk_index: int
    page_number: int | None = None
    char_start: int | None = None
    char_end: int | None = None
    content: str
    token_count: int

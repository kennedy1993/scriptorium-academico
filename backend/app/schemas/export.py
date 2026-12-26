import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.document_processing.exporters.template import ExportTemplateConfig

ExportFormat = Literal["DOCX", "PDF"]
CitationType = Literal["DIRECT", "INDIRECT", "APUD"]


class CitationCreate(BaseModel):
    section_id: uuid.UUID
    reference_id: uuid.UUID
    citation_type: CitationType = "INDIRECT"
    page_reference: str | None = Field(default=None, max_length=64)
    quoted_text: str | None = None
    context_snippet: str | None = None


class CitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    section_id: uuid.UUID
    reference_id: uuid.UUID
    citation_type: str
    page_reference: str | None = None
    quoted_text: str | None = None
    context_snippet: str | None = None
    formatted_in_text: str = ""
    created_at: datetime


class BibliographyEntryResponse(BaseModel):
    reference_id: uuid.UUID
    title: str
    is_validated: bool
    citations_count: int
    missing_required_fields: list[str]
    formatted_in_text: str
    formatted_reference: str


class BibliographyReportResponse(BaseModel):
    citation_style: str
    total_references: int
    cited_count: int
    unused_count: int
    unvalidated_count: int
    entries: list[BibliographyEntryResponse]
    unused_reference_ids: list[uuid.UUID]
    unvalidated_reference_ids: list[uuid.UUID]


class ExportCreateRequest(BaseModel):
    export_format: ExportFormat = "DOCX"
    template: ExportTemplateConfig = Field(default_factory=ExportTemplateConfig)


class ExportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    export_format: str
    citation_style: str
    template_snapshot: dict[str, Any]
    filename: str
    file_size_bytes: int | None = None
    status: str
    error_message: str | None = None
    created_at: datetime

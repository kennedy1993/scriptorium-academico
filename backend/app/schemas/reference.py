import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ReferenceType = Literal[
    "ARTICLE",
    "BOOK",
    "BOOK_CHAPTER",
    "THESIS",
    "DISSERTATION",
    "CONFERENCE",
    "REPORT",
    "WEBSITE",
    "OTHER",
]


class ReferenceCreate(BaseModel):
    document_id: uuid.UUID | None = None
    reference_type: ReferenceType = "ARTICLE"
    citation_key: str | None = Field(default=None, max_length=80)
    title: str = Field(min_length=2, max_length=500)
    authors: list[str] = Field(default_factory=list)
    year: int | None = Field(default=None, ge=1400, le=2100)
    publisher: str | None = Field(default=None, max_length=255)
    journal: str | None = Field(default=None, max_length=255)
    volume: str | None = Field(default=None, max_length=40)
    issue: str | None = Field(default=None, max_length=40)
    pages: str | None = Field(default=None, max_length=60)
    edition: str | None = Field(default=None, max_length=40)
    city: str | None = Field(default=None, max_length=120)
    doi: str | None = Field(default=None, max_length=180)
    isbn: str | None = Field(default=None, max_length=64)
    url: str | None = Field(default=None, max_length=1000)
    access_date: date | None = None
    extra_fields: dict[str, Any] = Field(default_factory=dict)
    is_validated: bool = False


class ReferenceUpdate(BaseModel):
    document_id: uuid.UUID | None = None
    reference_type: ReferenceType | None = None
    citation_key: str | None = Field(default=None, max_length=80)
    title: str | None = Field(default=None, min_length=2, max_length=500)
    authors: list[str] | None = None
    year: int | None = Field(default=None, ge=1400, le=2100)
    publisher: str | None = Field(default=None, max_length=255)
    journal: str | None = Field(default=None, max_length=255)
    volume: str | None = Field(default=None, max_length=40)
    issue: str | None = Field(default=None, max_length=40)
    pages: str | None = Field(default=None, max_length=60)
    edition: str | None = Field(default=None, max_length=40)
    city: str | None = Field(default=None, max_length=120)
    doi: str | None = Field(default=None, max_length=180)
    isbn: str | None = Field(default=None, max_length=64)
    url: str | None = Field(default=None, max_length=1000)
    access_date: date | None = None
    extra_fields: dict[str, Any] | None = None
    is_validated: bool | None = None


class ReferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    document_id: uuid.UUID | None = None
    reference_type: str
    citation_key: str | None = None
    title: str
    authors: list[str]
    year: int | None = None
    publisher: str | None = None
    journal: str | None = None
    volume: str | None = None
    issue: str | None = None
    pages: str | None = None
    edition: str | None = None
    city: str | None = None
    doi: str | None = None
    isbn: str | None = None
    url: str | None = None
    access_date: date | None = None
    extra_fields: dict[str, Any]
    is_validated: bool
    validation_source: str
    validated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    missing_required_fields: list[str] = Field(default_factory=list)
    citations_count: int = 0

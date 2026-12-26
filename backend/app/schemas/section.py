import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SectionType = Literal[
    "INTRODUCTION",
    "THEORETICAL_FRAMEWORK",
    "METHODOLOGY",
    "RESULTS_ANALYSIS",
    "DISCUSSION",
    "CONCLUSION",
    "REFERENCES",
    "CUSTOM",
]
SectionStatus = Literal["IDEATION", "DRAFT", "IN_REVIEW", "REVISED", "FINAL"]
NoteType = Literal[
    "IDEA",
    "ANNOTATION",
    "ARGUMENT",
    "SOURCE_EXCERPT",
    "AUTHOR_RELATION",
    "RESEARCH_DECISION",
]


class GuidanceItem(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=1000)
    completed: bool = False
    custom: bool = False


class SectionCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    section_type: SectionType = "CUSTOM"
    parent_section_id: uuid.UUID | None = None
    order_index: int | None = Field(default=None, ge=0)
    status: SectionStatus = "IDEATION"


class SectionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    section_type: SectionType | None = None
    parent_section_id: uuid.UUID | None = None
    status: SectionStatus | None = None
    content_json: dict[str, Any] | None = None
    guidance_checklist: list[GuidanceItem] | None = None
    create_version: bool = False
    change_summary: str | None = Field(default=None, max_length=255)


class SectionReorderItem(BaseModel):
    id: uuid.UUID
    parent_section_id: uuid.UUID | None = None
    order_index: int = Field(ge=0)


class SectionReorderRequest(BaseModel):
    items: list[SectionReorderItem] = Field(min_length=1)


class SectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    parent_section_id: uuid.UUID | None = None
    section_type: str
    title: str
    order_index: int
    status: str
    content_json: dict[str, Any]
    content_text: str
    word_count: int
    current_version_number: int
    guidance_checklist: list[dict[str, Any]]
    created_at: datetime
    updated_at: datetime


class SectionSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    parent_section_id: uuid.UUID | None = None
    section_type: str
    title: str
    order_index: int
    status: str
    word_count: int
    current_version_number: int
    updated_at: datetime


class SectionVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    section_id: uuid.UUID
    created_by: uuid.UUID | None = None
    version_number: int
    content_json: dict[str, Any]
    content_text: str
    word_count: int
    change_source: str
    change_summary: str | None = None
    created_at: datetime


class SectionVersionDiffLine(BaseModel):
    type: Literal["hunk", "added", "removed", "context"]
    content: str


class SectionVersionDiffResponse(BaseModel):
    from_version: int
    to_version: int
    lines: list[SectionVersionDiffLine]


class ResearchNoteCreate(BaseModel):
    section_id: uuid.UUID | None = None
    note_type: NoteType = "IDEA"
    title: str = Field(min_length=2, max_length=255)
    content: str = Field(min_length=1, max_length=10000)
    tags: list[str] = Field(default_factory=list)


class ResearchNoteUpdate(BaseModel):
    section_id: uuid.UUID | None = None
    note_type: NoteType | None = None
    title: str | None = Field(default=None, min_length=2, max_length=255)
    content: str | None = Field(default=None, min_length=1, max_length=10000)
    tags: list[str] | None = None


class ResearchNoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    section_id: uuid.UUID | None = None
    author_id: uuid.UUID
    note_type: str
    title: str
    content: str
    tags: list[str]
    created_at: datetime
    updated_at: datetime

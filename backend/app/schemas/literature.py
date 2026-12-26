import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ApprovalStatus = Literal["DRAFT", "DRAFT_AI", "APPROVED"]


class DirectQuoteItem(BaseModel):
    quote: str = Field(min_length=2, max_length=4000)
    page_number: int | None = Field(default=None, ge=1)
    chunk_id: str | None = None


class IndirectQuoteItem(BaseModel):
    paraphrase: str = Field(min_length=2, max_length=4000)
    page_number: int | None = Field(default=None, ge=1)


class LiteratureNoteCreate(BaseModel):
    document_id: uuid.UUID | None = None
    reference_id: uuid.UUID | None = None
    title: str = Field(min_length=2, max_length=300)
    bibliographic_reference: str | None = None
    study_objective: str | None = None
    research_problem: str | None = None
    theoretical_framework: str | None = None
    methodology: str | None = None
    main_results: str | None = None
    contributions: str | None = None
    limitations: str | None = None
    key_concepts: list[str] = Field(default_factory=list)
    direct_quotes: list[DirectQuoteItem] = Field(default_factory=list)
    indirect_quotes: list[IndirectQuoteItem] = Field(default_factory=list)
    source_pages: str | None = Field(default=None, max_length=120)
    researcher_observations: str | None = None
    keywords: list[str] = Field(default_factory=list)


class LiteratureNoteUpdate(BaseModel):
    document_id: uuid.UUID | None = None
    reference_id: uuid.UUID | None = None
    title: str | None = Field(default=None, min_length=2, max_length=300)
    bibliographic_reference: str | None = None
    study_objective: str | None = None
    research_problem: str | None = None
    theoretical_framework: str | None = None
    methodology: str | None = None
    main_results: str | None = None
    contributions: str | None = None
    limitations: str | None = None
    key_concepts: list[str] | None = None
    direct_quotes: list[DirectQuoteItem] | None = None
    indirect_quotes: list[IndirectQuoteItem] | None = None
    source_pages: str | None = Field(default=None, max_length=120)
    researcher_observations: str | None = None
    keywords: list[str] | None = None
    approval_status: ApprovalStatus | None = None


class LiteratureNoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    document_id: uuid.UUID | None = None
    reference_id: uuid.UUID | None = None
    title: str
    bibliographic_reference: str | None = None
    study_objective: str | None = None
    research_problem: str | None = None
    theoretical_framework: str | None = None
    methodology: str | None = None
    main_results: str | None = None
    contributions: str | None = None
    limitations: str | None = None
    key_concepts: list[str]
    direct_quotes: list[dict]
    indirect_quotes: list[dict]
    source_pages: str | None = None
    researcher_observations: str | None = None
    keywords: list[str]
    ai_assisted: bool
    approval_status: str
    approved_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class LiteratureReviewCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    topic_scope: str | None = None
    convergences: str | None = None
    divergences: str | None = None
    identified_gaps: str | None = None
    synthesis: str | None = None
    reference_ids: list[str] = Field(default_factory=list)


class LiteratureReviewUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    topic_scope: str | None = None
    convergences: str | None = None
    divergences: str | None = None
    identified_gaps: str | None = None
    synthesis: str | None = None
    reference_ids: list[str] | None = None


class LiteratureReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    topic_scope: str | None = None
    convergences: str | None = None
    divergences: str | None = None
    identified_gaps: str | None = None
    synthesis: str | None = None
    reference_ids: list[str]
    created_at: datetime
    updated_at: datetime

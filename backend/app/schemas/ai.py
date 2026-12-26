import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ProviderType = Literal["OPENAI", "ANTHROPIC", "GEMINI", "OLLAMA", "OPENAI_COMPATIBLE"]
AssistantMode = Literal[
    "RESEARCH_ADVISOR",
    "ACADEMIC_REVIEWER",
    "LITERATURE_ANALYST",
    "METHODOLOGY_ASSISTANT",
    "READING_NOTE_ASSISTANT",
    "REFERENCE_ASSISTANT",
    "STRUCTURE_REVIEWER",
]
ApprovalDecision = Literal["APPROVED", "EDITED_AND_APPROVED", "REJECTED"]


class AIProviderCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    provider_type: ProviderType
    model_name: str = Field(min_length=1, max_length=160)
    embedding_model_name: str | None = Field(default=None, max_length=160)
    base_url: str | None = Field(default=None, max_length=512)
    api_key: str | None = Field(default=None, max_length=512)
    default_params: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True
    is_default: bool = False


class AIProviderUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    model_name: str | None = Field(default=None, min_length=1, max_length=160)
    embedding_model_name: str | None = Field(default=None, max_length=160)
    base_url: str | None = Field(default=None, max_length=512)
    api_key: str | None = Field(default=None, max_length=512)
    default_params: dict[str, Any] | None = None
    is_active: bool | None = None
    is_default: bool | None = None


class AIProviderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    provider_type: str
    model_name: str
    embedding_model_name: str | None = None
    base_url: str | None = None
    has_api_key: bool = False
    api_key_masked: str | None = None
    default_params: dict[str, Any]
    is_active: bool
    is_default: bool
    created_at: datetime
    updated_at: datetime


class AIProviderTestResponse(BaseModel):
    ok: bool
    message: str


class AIConversationCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    assistant_mode: AssistantMode = "RESEARCH_ADVISOR"
    section_id: uuid.UUID | None = None


class AIConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    section_id: uuid.UUID | None = None
    assistant_mode: str
    title: str
    created_at: datetime
    updated_at: datetime


class AIMessageCreate(BaseModel):
    content: str = Field(min_length=2, max_length=8000)
    provider_id: uuid.UUID | None = None
    section_id: uuid.UUID | None = None
    use_rag: bool = True
    top_k: int = Field(default=6, ge=1, le=12)


class AIInteractionLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    section_id: uuid.UUID | None = None
    message_id: uuid.UUID
    provider_id: uuid.UUID | None = None
    applied_version_id: uuid.UUID | None = None
    provider_type: str
    model_name: str
    assistant_mode: str
    approval_status: str
    researcher_feedback: str | None = None
    decided_at: datetime | None = None
    created_at: datetime


class AIMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    structured_response: dict[str, Any] | None = None
    retrieved_sources: list[dict[str, Any]]
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: int | None = None
    created_at: datetime
    interaction_log: AIInteractionLogResponse | None = None


class AIInteractionDecisionRequest(BaseModel):
    decision: ApprovalDecision
    researcher_feedback: str | None = Field(default=None, max_length=2000)
    target_section_id: uuid.UUID | None = None
    approved_text: str | None = Field(default=None, max_length=30000)
    insertion_mode: Literal["APPEND", "REPLACE"] = "APPEND"


class IndexDocumentsRequest(BaseModel):
    provider_id: uuid.UUID | None = None
    reindex_all: bool = False


class IndexDocumentsResponse(BaseModel):
    indexed_chunks: int
    skipped_chunks: int
    embedding_model: str | None = None
    message: str


class AssistLiteratureNoteRequest(BaseModel):
    document_id: uuid.UUID
    provider_id: uuid.UUID | None = None
    title: str | None = Field(default=None, max_length=300)

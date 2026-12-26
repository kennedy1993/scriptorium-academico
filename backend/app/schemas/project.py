import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

WorkType = Literal[
    "ACADEMIC_WORK",
    "RESEARCH_PROJECT",
    "SCIENTIFIC_ARTICLE",
    "TCC",
    "DISSERTATION",
    "THESIS",
    "TECHNICAL_REPORT",
]
ProjectStatus = Literal["PLANNING", "IN_PROGRESS", "REVIEW", "COMPLETED", "ARCHIVED"]
CitationStyle = Literal["ABNT", "APA", "IEEE", "VANCOUVER"]
ObjectiveType = Literal["GENERAL", "SPECIFIC"]
ObjectiveStatus = Literal["PENDING", "IN_PROGRESS", "ACHIEVED"]
TaskPriority = Literal["LOW", "MEDIUM", "HIGH", "URGENT"]
TaskStatus = Literal["TODO", "IN_PROGRESS", "DONE"]


class ProjectSettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    citation_style: str
    citation_style_overrides: dict[str, Any]
    section_guidelines_config: dict[str, Any]
    export_template_config: dict[str, Any]
    target_word_count: int | None = None


class ProjectSettingsUpdate(BaseModel):
    citation_style: CitationStyle | None = None
    citation_style_overrides: dict[str, Any] | None = None
    section_guidelines_config: dict[str, Any] | None = None
    export_template_config: dict[str, Any] | None = None
    target_word_count: int | None = Field(default=None, ge=100, le=500000)


class MethodologicalDecision(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    decision: str = Field(min_length=3, max_length=500)
    rationale: str = Field(min_length=3, max_length=2000)
    decided_at: str


class MethodologicalDecisionCreate(BaseModel):
    decision: str = Field(min_length=3, max_length=500)
    rationale: str = Field(min_length=3, max_length=2000)


class ResearchMethodologyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    general_overview: str | None = None
    epistemological_orientation: str | None = None
    research_approach: str | None = None
    research_strategy: str | None = None
    empirical_context: str | None = None
    data_collection_techniques: str | None = None
    generated_data_description: str | None = None
    data_analysis_procedures: str | None = None
    methodological_decisions: list[dict[str, Any]]
    ethical_considerations: str | None = None
    updated_at: datetime


class ResearchMethodologyUpdate(BaseModel):
    general_overview: str | None = None
    epistemological_orientation: str | None = Field(default=None, max_length=180)
    research_approach: str | None = Field(default=None, max_length=120)
    research_strategy: str | None = Field(default=None, max_length=180)
    empirical_context: str | None = None
    data_collection_techniques: str | None = None
    generated_data_description: str | None = None
    data_analysis_procedures: str | None = None
    ethical_considerations: str | None = None


class ResearchObjectiveCreate(BaseModel):
    objective_type: ObjectiveType = "SPECIFIC"
    description: str = Field(min_length=3, max_length=2000)
    order_index: int | None = Field(default=None, ge=0)
    status: ObjectiveStatus = "PENDING"


class ResearchObjectiveUpdate(BaseModel):
    objective_type: ObjectiveType | None = None
    description: str | None = Field(default=None, min_length=3, max_length=2000)
    order_index: int | None = Field(default=None, ge=0)
    status: ObjectiveStatus | None = None


class ResearchObjectiveResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    objective_type: str
    description: str
    order_index: int
    status: str
    created_at: datetime
    updated_at: datetime


class ResearchTaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: str | None = None
    section_id: uuid.UUID | None = None
    priority: TaskPriority = "MEDIUM"
    status: TaskStatus = "TODO"
    due_date: date | None = None


class ResearchTaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = None
    section_id: uuid.UUID | None = None
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_date: date | None = None


class ResearchTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    section_id: uuid.UUID | None = None
    title: str
    description: str | None = None
    priority: str
    status: str
    due_date: date | None = None
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class ProjectCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    theme: str | None = Field(default=None, max_length=255)
    knowledge_area: str | None = Field(default=None, max_length=180)
    work_type: WorkType = "SCIENTIFIC_ARTICLE"
    institution: str | None = Field(default=None, max_length=255)
    course: str | None = Field(default=None, max_length=255)
    advisor_name: str | None = Field(default=None, max_length=180)
    research_problem: str | None = None
    research_question: str | None = None
    general_objective: str | None = None
    specific_objectives: list[str] = Field(default_factory=list)
    justification: str | None = None
    methodology_summary: str | None = None
    start_date: date | None = None
    deadline_date: date | None = None
    status: ProjectStatus = "PLANNING"
    citation_style: CitationStyle = "ABNT"
    target_word_count: int | None = Field(default=None, ge=100, le=500000)


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    theme: str | None = Field(default=None, max_length=255)
    knowledge_area: str | None = Field(default=None, max_length=180)
    work_type: WorkType | None = None
    institution: str | None = Field(default=None, max_length=255)
    course: str | None = Field(default=None, max_length=255)
    advisor_name: str | None = Field(default=None, max_length=180)
    research_problem: str | None = None
    research_question: str | None = None
    general_objective: str | None = None
    justification: str | None = None
    methodology_summary: str | None = None
    start_date: date | None = None
    deadline_date: date | None = None
    status: ProjectStatus | None = None


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    theme: str | None = None
    knowledge_area: str | None = None
    work_type: str
    institution: str | None = None
    course: str | None = None
    advisor_name: str | None = None
    research_problem: str | None = None
    research_question: str | None = None
    general_objective: str | None = None
    justification: str | None = None
    methodology_summary: str | None = None
    start_date: date | None = None
    deadline_date: date | None = None
    status: str
    created_at: datetime
    updated_at: datetime
    settings: ProjectSettingsResponse | None = None


class ProjectListItem(BaseModel):
    id: uuid.UUID
    title: str
    theme: str | None = None
    work_type: str
    institution: str | None = None
    status: str
    deadline_date: date | None = None
    updated_at: datetime
    word_count: int = 0
    progress_percent: int = 0
    sections_count: int = 0
    pending_tasks_count: int = 0

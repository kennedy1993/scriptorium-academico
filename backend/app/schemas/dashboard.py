import uuid
from datetime import date, datetime

from pydantic import BaseModel


class DashboardProjectProgress(BaseModel):
    id: uuid.UUID
    title: str
    work_type: str
    status: str
    deadline_date: date | None = None
    word_count: int
    target_word_count: int | None = None
    progress_percent: int
    updated_at: datetime


class DashboardTaskItem(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    project_title: str
    title: str
    priority: str
    status: str
    due_date: date | None = None


class DashboardActivityItem(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID | None = None
    entity_type: str
    action: str
    created_at: datetime


class DashboardSummaryResponse(BaseModel):
    total_projects: int
    in_progress_projects: int
    completed_projects: int
    stored_documents: int
    literature_notes_count: int
    references_count: int
    total_words_written: int
    projects_progress: list[DashboardProjectProgress]
    upcoming_tasks: list[DashboardTaskItem]
    recent_activities: list[DashboardActivityItem]

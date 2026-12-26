import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.audit_repository import AuditRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.literature_repository import LiteratureNoteRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.reference_repository import ReferenceRepository
from app.repositories.research_repository import TaskRepository
from app.repositories.section_repository import SectionRepository
from app.schemas.dashboard import (
    DashboardActivityItem,
    DashboardProjectProgress,
    DashboardSummaryResponse,
    DashboardTaskItem,
)
from app.services.project_service import compute_project_progress


class DashboardService:
    def __init__(self, session: AsyncSession) -> None:
        self.db = session
        self.project_repo = ProjectRepository(session)
        self.section_repo = SectionRepository(session)
        self.task_repo = TaskRepository(session)
        self.audit_repo = AuditRepository(session)
        self.doc_repo = DocumentRepository(session)
        self.lit_note_repo = LiteratureNoteRepository(session)
        self.ref_repo = ReferenceRepository(session)

    async def get_summary(self, owner_id: uuid.UUID) -> DashboardSummaryResponse:
        projects = await self.project_repo.list_all_active_by_owner(owner_id)
        status_counts = await self.project_repo.count_by_status(owner_id)

        project_ids = [p.id for p in projects]
        sec_stats = await self.section_repo.aggregate_project_stats(project_ids)
        upcoming_rows = await self.task_repo.list_upcoming_for_owner(owner_id, limit=8)
        recent_logs = await self.audit_repo.list_by_user(owner_id, limit=10)
        stored_documents = await self.doc_repo.count_by_owner(owner_id)
        literature_notes_count = await self.lit_note_repo.count_by_owner(owner_id)
        references_count = await self.ref_repo.count_by_owner(owner_id)

        total_words = 0
        projects_progress: list[DashboardProjectProgress] = []
        for proj in projects:
            stats = sec_stats.get(
                proj.id, {"sections_count": 0, "word_count": 0, "completed_sections": 0}
            )
            total_words += stats["word_count"]
            target_words = proj.settings.target_word_count if proj.settings else None
            progress = compute_project_progress(
                sections_count=stats["sections_count"],
                completed_sections=stats["completed_sections"],
                word_count=stats["word_count"],
                target_word_count=target_words,
                status=proj.status,
            )
            projects_progress.append(
                DashboardProjectProgress(
                    id=proj.id,
                    title=proj.title,
                    work_type=proj.work_type,
                    status=proj.status,
                    deadline_date=proj.deadline_date,
                    word_count=stats["word_count"],
                    target_word_count=target_words,
                    progress_percent=progress,
                    updated_at=proj.updated_at,
                )
            )

        in_progress = (
            status_counts.get("PLANNING", 0)
            + status_counts.get("IN_PROGRESS", 0)
            + status_counts.get("REVIEW", 0)
        )
        completed = status_counts.get("COMPLETED", 0)

        return DashboardSummaryResponse(
            total_projects=len(projects),
            in_progress_projects=in_progress,
            completed_projects=completed,
            stored_documents=stored_documents,
            literature_notes_count=literature_notes_count,
            references_count=references_count,
            total_words_written=total_words,
            projects_progress=projects_progress,
            upcoming_tasks=[
                DashboardTaskItem(
                    id=task.id,
                    project_id=task.project_id,
                    project_title=project_title,
                    title=task.title,
                    priority=task.priority,
                    status=task.status,
                    due_date=task.due_date,
                )
                for task, project_title in upcoming_rows
            ],
            recent_activities=[
                DashboardActivityItem(
                    id=log.id,
                    project_id=log.project_id,
                    entity_type=log.entity_type,
                    action=log.action,
                    created_at=log.created_at,
                )
                for log in recent_logs
            ],
        )

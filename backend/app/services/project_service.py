import math
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.section_templates import DEFAULT_MASTER_SECTIONS, get_default_guidelines
from app.models.project import AcademicProject, ProjectSettings
from app.models.research import ResearchMethodology, ResearchObjective
from app.models.section import ProjectSection, SectionVersion
from app.models.user import User
from app.repositories.project_repository import ProjectRepository
from app.repositories.research_repository import (
    MethodologyRepository,
    ObjectiveRepository,
    TaskRepository,
)
from app.repositories.section_repository import SectionRepository
from app.schemas.common import PaginatedResponse
from app.schemas.project import (
    ProjectCreate,
    ProjectListItem,
    ProjectSettingsUpdate,
    ProjectUpdate,
)
from app.services.audit_service import AuditService


def compute_project_progress(
    *,
    sections_count: int,
    completed_sections: int,
    word_count: int,
    target_word_count: int | None,
    status: str,
) -> int:
    if status == "COMPLETED":
        return 100
    section_ratio = (completed_sections / sections_count) if sections_count > 0 else 0.0
    if target_word_count and target_word_count > 0:
        word_ratio = min(word_count / target_word_count, 1.0)
        return int(round((section_ratio * 0.6 + word_ratio * 0.4) * 100))
    if sections_count > 0:
        # Progresso parcial se ja existe texto escrito mesmo antes de finalizar secoes
        draft_bonus = 0.15 if word_count > 0 and section_ratio == 0 else 0.0
        return int(round(min(section_ratio + draft_bonus, 0.99) * 100))
    return 0


class ProjectService:
    def __init__(self, session: AsyncSession) -> None:
        self.db = session
        self.project_repo = ProjectRepository(session)
        self.section_repo = SectionRepository(session)
        self.methodology_repo = MethodologyRepository(session)
        self.objective_repo = ObjectiveRepository(session)
        self.task_repo = TaskRepository(session)
        self.audit = AuditService(session)

    async def create_project(
        self,
        *,
        owner: User,
        payload: ProjectCreate,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AcademicProject:
        project = AcademicProject(
            owner_id=owner.id,
            title=payload.title.strip(),
            theme=payload.theme.strip() if payload.theme else None,
            knowledge_area=payload.knowledge_area.strip() if payload.knowledge_area else None,
            work_type=payload.work_type,
            institution=(
                payload.institution.strip()
                if payload.institution
                else (owner.profile.institution if owner.profile else None)
            ),
            course=payload.course.strip() if payload.course else None,
            advisor_name=payload.advisor_name.strip() if payload.advisor_name else None,
            research_problem=payload.research_problem,
            research_question=payload.research_question,
            general_objective=payload.general_objective,
            justification=payload.justification,
            methodology_summary=payload.methodology_summary,
            start_date=payload.start_date,
            deadline_date=payload.deadline_date,
            status=payload.status,
        )
        self.project_repo.add(project)
        await self.db.flush()

        settings = ProjectSettings(
            project_id=project.id,
            citation_style=payload.citation_style,
            target_word_count=payload.target_word_count,
        )
        self.project_repo.add_settings(settings)

        methodology = ResearchMethodology(
            project_id=project.id,
            general_overview=payload.methodology_summary,
        )
        self.methodology_repo.add(methodology)

        order_cursor = 0
        if payload.general_objective and payload.general_objective.strip():
            self.objective_repo.add(
                ResearchObjective(
                    project_id=project.id,
                    objective_type="GENERAL",
                    description=payload.general_objective.strip(),
                    order_index=order_cursor,
                )
            )
            order_cursor += 1

        for spec_obj in payload.specific_objectives:
            cleaned = spec_obj.strip()
            if cleaned:
                self.objective_repo.add(
                    ResearchObjective(
                        project_id=project.id,
                        objective_type="SPECIFIC",
                        description=cleaned,
                        order_index=order_cursor,
                    )
                )
                order_cursor += 1

        # Inicializa a arvore padrao do Documento Mestre com versao inicial v1
        empty_doc = {"type": "doc", "content": [{"type": "paragraph"}]}
        for idx, (sec_type, sec_title) in enumerate(DEFAULT_MASTER_SECTIONS):
            section = ProjectSection(
                project_id=project.id,
                section_type=sec_type,
                title=sec_title,
                order_index=idx,
                status="IDEATION",
                content_json=empty_doc,
                content_text="",
                word_count=0,
                current_version_number=1,
                guidance_checklist=get_default_guidelines(sec_type),
            )
            self.section_repo.add(section)
            await self.db.flush()
            self.section_repo.add_version(
                SectionVersion(
                    section_id=section.id,
                    created_by=owner.id,
                    version_number=1,
                    content_json=empty_doc,
                    content_text="",
                    word_count=0,
                    change_source="INITIAL",
                    change_summary="Estrutura inicial criada com o projeto",
                )
            )

        self.audit.record(
            entity_type="AcademicProject",
            entity_id=project.id,
            user_id=owner.id,
            project_id=project.id,
            action="PROJECT_CREATED",
            new_values={"title": project.title, "work_type": project.work_type},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.db.commit()

        reloaded = await self.project_repo.get_owned_project(project.id, owner.id)
        assert reloaded is not None
        return reloaded

    async def list_projects(
        self,
        *,
        owner_id: uuid.UUID,
        status: str | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[ProjectListItem]:
        projects, total = await self.project_repo.list_by_owner(
            owner_id,
            status=status,
            search=search,
            page=page,
            page_size=page_size,
        )
        project_ids = [p.id for p in projects]
        sec_stats = await self.section_repo.aggregate_project_stats(project_ids)
        pending_tasks = await self.task_repo.count_pending_by_projects(project_ids)

        items: list[ProjectListItem] = []
        for proj in projects:
            stats = sec_stats.get(
                proj.id, {"sections_count": 0, "word_count": 0, "completed_sections": 0}
            )
            target_words = proj.settings.target_word_count if proj.settings else None
            progress = compute_project_progress(
                sections_count=stats["sections_count"],
                completed_sections=stats["completed_sections"],
                word_count=stats["word_count"],
                target_word_count=target_words,
                status=proj.status,
            )
            items.append(
                ProjectListItem(
                    id=proj.id,
                    title=proj.title,
                    theme=proj.theme,
                    work_type=proj.work_type,
                    institution=proj.institution,
                    status=proj.status,
                    deadline_date=proj.deadline_date,
                    updated_at=proj.updated_at,
                    word_count=stats["word_count"],
                    progress_percent=progress,
                    sections_count=stats["sections_count"],
                    pending_tasks_count=pending_tasks.get(proj.id, 0),
                )
            )

        total_pages = max(1, math.ceil(total / page_size))
        return PaginatedResponse[ProjectListItem](
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    async def update_project(
        self,
        *,
        project: AcademicProject,
        user_id: uuid.UUID,
        payload: ProjectUpdate,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AcademicProject:
        update_data = payload.model_dump(exclude_unset=True)
        old_values: dict[str, object] = {}
        new_values: dict[str, object] = {}

        for field_name, field_value in update_data.items():
            old_values[field_name] = str(getattr(project, field_name))
            cleaned = field_value.strip() if isinstance(field_value, str) else field_value
            if cleaned == "" and field_name != "title":
                cleaned = None
            setattr(project, field_name, cleaned)
            new_values[field_name] = str(cleaned)

        if new_values:
            self.audit.record(
                entity_type="AcademicProject",
                entity_id=project.id,
                user_id=user_id,
                project_id=project.id,
                action="PROJECT_UPDATED",
                old_values=old_values,
                new_values=new_values,
                ip_address=ip_address,
                user_agent=user_agent,
            )
            await self.db.commit()

        reloaded = await self.project_repo.get_owned_project(project.id, user_id)
        assert reloaded is not None
        return reloaded

    async def delete_project(
        self,
        *,
        project: AcademicProject,
        user_id: uuid.UUID,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        project.soft_delete()
        self.audit.record(
            entity_type="AcademicProject",
            entity_id=project.id,
            user_id=user_id,
            project_id=project.id,
            action="PROJECT_DELETED",
            old_values={"title": project.title},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.db.commit()

    async def update_settings(
        self,
        *,
        project: AcademicProject,
        user_id: uuid.UUID,
        payload: ProjectSettingsUpdate,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> ProjectSettings:
        settings = project.settings
        if settings is None:
            raise NotFoundError("Configuracoes do projeto nao encontradas.")

        update_data = payload.model_dump(exclude_unset=True)
        for field_name, field_value in update_data.items():
            setattr(settings, field_name, field_value)

        self.audit.record(
            entity_type="ProjectSettings",
            entity_id=settings.id,
            user_id=user_id,
            project_id=project.id,
            action="PROJECT_SETTINGS_UPDATED",
            new_values=update_data,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.db.commit()
        await self.db.refresh(settings)
        return settings

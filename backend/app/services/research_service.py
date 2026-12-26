import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, NotFoundError
from app.models.project import AcademicProject
from app.models.research import (
    ResearchMethodology,
    ResearchNote,
    ResearchObjective,
    ResearchTask,
)
from app.repositories.research_repository import (
    MethodologyRepository,
    ObjectiveRepository,
    ResearchNoteRepository,
    TaskRepository,
)
from app.repositories.section_repository import SectionRepository
from app.schemas.project import (
    MethodologicalDecisionCreate,
    ResearchMethodologyUpdate,
    ResearchObjectiveCreate,
    ResearchObjectiveUpdate,
    ResearchTaskCreate,
    ResearchTaskUpdate,
)
from app.schemas.section import ResearchNoteCreate, ResearchNoteUpdate
from app.services.audit_service import AuditService


class ResearchService:
    def __init__(self, session: AsyncSession) -> None:
        self.db = session
        self.methodology_repo = MethodologyRepository(session)
        self.objective_repo = ObjectiveRepository(session)
        self.task_repo = TaskRepository(session)
        self.note_repo = ResearchNoteRepository(session)
        self.section_repo = SectionRepository(session)
        self.audit = AuditService(session)

    # --- Metodologia (Principio 7: decisoes registradas pelo pesquisador) ---

    async def get_methodology(self, project: AcademicProject) -> ResearchMethodology:
        methodology = await self.methodology_repo.get_by_project(project.id)
        if methodology is None:
            methodology = ResearchMethodology(project_id=project.id)
            self.methodology_repo.add(methodology)
            await self.db.commit()
            await self.db.refresh(methodology)
        return methodology

    async def update_methodology(
        self,
        *,
        project: AcademicProject,
        user_id: uuid.UUID,
        payload: ResearchMethodologyUpdate,
    ) -> ResearchMethodology:
        methodology = await self.get_methodology(project)
        update_data = payload.model_dump(exclude_unset=True)
        for field_name, field_value in update_data.items():
            cleaned = field_value.strip() if isinstance(field_value, str) else field_value
            setattr(methodology, field_name, cleaned or None)

        self.audit.record(
            entity_type="ResearchMethodology",
            entity_id=methodology.id,
            user_id=user_id,
            project_id=project.id,
            action="METHODOLOGY_UPDATED",
        )
        await self.db.commit()
        await self.db.refresh(methodology)
        return methodology

    async def add_methodological_decision(
        self,
        *,
        project: AcademicProject,
        user_id: uuid.UUID,
        payload: MethodologicalDecisionCreate,
    ) -> ResearchMethodology:
        methodology = await self.get_methodology(project)
        decisions = list(methodology.methodological_decisions or [])
        new_entry = {
            "id": str(uuid.uuid4()),
            "decision": payload.decision.strip(),
            "rationale": payload.rationale.strip(),
            "decided_at": datetime.now(UTC).isoformat(),
        }
        decisions.append(new_entry)
        methodology.methodological_decisions = decisions

        self.audit.record(
            entity_type="ResearchMethodology",
            entity_id=methodology.id,
            user_id=user_id,
            project_id=project.id,
            action="METHODOLOGICAL_DECISION_RECORDED",
            new_values=new_entry,
        )
        await self.db.commit()
        await self.db.refresh(methodology)
        return methodology

    async def remove_methodological_decision(
        self,
        *,
        project: AcademicProject,
        user_id: uuid.UUID,
        decision_id: str,
    ) -> ResearchMethodology:
        methodology = await self.get_methodology(project)
        decisions = list(methodology.methodological_decisions or [])
        filtered = [item for item in decisions if item.get("id") != decision_id]
        if len(filtered) == len(decisions):
            raise NotFoundError("Decisao metodologica nao encontrada.")
        methodology.methodological_decisions = filtered

        self.audit.record(
            entity_type="ResearchMethodology",
            entity_id=methodology.id,
            user_id=user_id,
            project_id=project.id,
            action="METHODOLOGICAL_DECISION_REMOVED",
            old_values={"decision_id": decision_id},
        )
        await self.db.commit()
        await self.db.refresh(methodology)
        return methodology

    # --- Objetivos ---

    async def list_objectives(self, project_id: uuid.UUID) -> list[ResearchObjective]:
        return await self.objective_repo.list_by_project(project_id)

    async def create_objective(
        self,
        *,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: ResearchObjectiveCreate,
    ) -> ResearchObjective:
        order_idx = (
            payload.order_index
            if payload.order_index is not None
            else await self.objective_repo.next_order_index(project_id)
        )
        objective = ResearchObjective(
            project_id=project_id,
            objective_type=payload.objective_type,
            description=payload.description.strip(),
            order_index=order_idx,
            status=payload.status,
        )
        self.objective_repo.add(objective)
        await self.db.flush()
        self.audit.record(
            entity_type="ResearchObjective",
            entity_id=objective.id,
            user_id=user_id,
            project_id=project_id,
            action="OBJECTIVE_CREATED",
        )
        await self.db.commit()
        await self.db.refresh(objective)
        return objective

    async def update_objective(
        self,
        *,
        project_id: uuid.UUID,
        objective_id: uuid.UUID,
        payload: ResearchObjectiveUpdate,
    ) -> ResearchObjective:
        objective = await self.objective_repo.get_in_project(objective_id, project_id)
        if objective is None:
            raise NotFoundError("Objetivo nao encontrado.")
        for field_name, field_value in payload.model_dump(exclude_unset=True).items():
            cleaned = field_value.strip() if isinstance(field_value, str) else field_value
            setattr(objective, field_name, cleaned)
        await self.db.commit()
        await self.db.refresh(objective)
        return objective

    async def delete_objective(
        self, *, project_id: uuid.UUID, objective_id: uuid.UUID
    ) -> None:
        objective = await self.objective_repo.get_in_project(objective_id, project_id)
        if objective is None:
            raise NotFoundError("Objetivo nao encontrado.")
        await self.db.delete(objective)
        await self.db.commit()

    # --- Tarefas e Prazos ---

    async def list_tasks(
        self, project_id: uuid.UUID, *, status: str | None = None
    ) -> list[ResearchTask]:
        return await self.task_repo.list_by_project(project_id, status=status)

    async def create_task(
        self,
        *,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: ResearchTaskCreate,
    ) -> ResearchTask:
        if payload.section_id is not None:
            sec = await self.section_repo.get_in_project(payload.section_id, project_id)
            if sec is None:
                raise BadRequestError("Secao informada nao pertence a este projeto.")

        task = ResearchTask(
            project_id=project_id,
            section_id=payload.section_id,
            title=payload.title.strip(),
            description=payload.description.strip() if payload.description else None,
            priority=payload.priority,
            status=payload.status,
            due_date=payload.due_date,
            completed_at=datetime.now(UTC) if payload.status == "DONE" else None,
        )
        self.task_repo.add(task)
        await self.db.flush()
        self.audit.record(
            entity_type="ResearchTask",
            entity_id=task.id,
            user_id=user_id,
            project_id=project_id,
            action="TASK_CREATED",
            new_values={"title": task.title},
        )
        await self.db.commit()
        await self.db.refresh(task)
        return task

    async def update_task(
        self,
        *,
        project_id: uuid.UUID,
        task_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: ResearchTaskUpdate,
    ) -> ResearchTask:
        task = await self.task_repo.get_in_project(task_id, project_id)
        if task is None:
            raise NotFoundError("Tarefa nao encontrada.")

        update_data = payload.model_dump(exclude_unset=True)
        if "section_id" in update_data and update_data["section_id"] is not None:
            sec = await self.section_repo.get_in_project(update_data["section_id"], project_id)
            if sec is None:
                raise BadRequestError("Secao informada nao pertence a este projeto.")

        for field_name, field_value in update_data.items():
            cleaned = field_value.strip() if isinstance(field_value, str) else field_value
            setattr(task, field_name, cleaned)

        if "status" in update_data:
            task.completed_at = datetime.now(UTC) if task.status == "DONE" else None

        self.audit.record(
            entity_type="ResearchTask",
            entity_id=task.id,
            user_id=user_id,
            project_id=project_id,
            action="TASK_UPDATED",
            new_values={"status": task.status},
        )
        await self.db.commit()
        await self.db.refresh(task)
        return task

    async def delete_task(
        self, *, project_id: uuid.UUID, task_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        task = await self.task_repo.get_in_project(task_id, project_id)
        if task is None:
            raise NotFoundError("Tarefa nao encontrada.")
        task.soft_delete()
        self.audit.record(
            entity_type="ResearchTask",
            entity_id=task.id,
            user_id=user_id,
            project_id=project_id,
            action="TASK_DELETED",
        )
        await self.db.commit()

    # --- Notas de Pesquisa (Ideias, Argumentos, Trechos, Relacoes, Decisoes) ---

    async def list_notes(
        self,
        project_id: uuid.UUID,
        *,
        section_id: uuid.UUID | None = None,
        note_type: str | None = None,
    ) -> list[ResearchNote]:
        return await self.note_repo.list_by_project(
            project_id, section_id=section_id, note_type=note_type
        )

    async def create_note(
        self,
        *,
        project_id: uuid.UUID,
        author_id: uuid.UUID,
        payload: ResearchNoteCreate,
    ) -> ResearchNote:
        if payload.section_id is not None:
            sec = await self.section_repo.get_in_project(payload.section_id, project_id)
            if sec is None:
                raise BadRequestError("Secao informada nao pertence a este projeto.")

        note = ResearchNote(
            project_id=project_id,
            section_id=payload.section_id,
            author_id=author_id,
            note_type=payload.note_type,
            title=payload.title.strip(),
            content=payload.content.strip(),
            tags=[t.strip() for t in payload.tags if t.strip()],
        )
        self.note_repo.add(note)
        await self.db.flush()
        self.audit.record(
            entity_type="ResearchNote",
            entity_id=note.id,
            user_id=author_id,
            project_id=project_id,
            action="NOTE_CREATED",
            new_values={"note_type": note.note_type, "title": note.title},
        )
        await self.db.commit()
        await self.db.refresh(note)
        return note

    async def update_note(
        self,
        *,
        project_id: uuid.UUID,
        note_id: uuid.UUID,
        payload: ResearchNoteUpdate,
    ) -> ResearchNote:
        note = await self.note_repo.get_in_project(note_id, project_id)
        if note is None:
            raise NotFoundError("Nota de pesquisa nao encontrada.")

        update_data = payload.model_dump(exclude_unset=True)
        if "section_id" in update_data and update_data["section_id"] is not None:
            sec = await self.section_repo.get_in_project(update_data["section_id"], project_id)
            if sec is None:
                raise BadRequestError("Secao informada nao pertence a este projeto.")

        for field_name, field_value in update_data.items():
            if field_name == "tags" and isinstance(field_value, list):
                note.tags = [str(t).strip() for t in field_value if str(t).strip()]
            elif isinstance(field_value, str):
                setattr(note, field_name, field_value.strip())
            else:
                setattr(note, field_name, field_value)

        await self.db.commit()
        await self.db.refresh(note)
        return note

    async def delete_note(
        self, *, project_id: uuid.UUID, note_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        note = await self.note_repo.get_in_project(note_id, project_id)
        if note is None:
            raise NotFoundError("Nota de pesquisa nao encontrada.")
        note.soft_delete()
        self.audit.record(
            entity_type="ResearchNote",
            entity_id=note.id,
            user_id=user_id,
            project_id=project_id,
            action="NOTE_DELETED",
        )
        await self.db.commit()

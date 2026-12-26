import uuid

from sqlalchemy import func, select

from app.models.project import AcademicProject
from app.models.research import (
    ResearchMethodology,
    ResearchNote,
    ResearchObjective,
    ResearchTask,
)
from app.repositories.base import BaseRepository


class MethodologyRepository(BaseRepository[ResearchMethodology]):
    model = ResearchMethodology

    async def get_by_project(self, project_id: uuid.UUID) -> ResearchMethodology | None:
        stmt = select(ResearchMethodology).where(ResearchMethodology.project_id == project_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class ObjectiveRepository(BaseRepository[ResearchObjective]):
    model = ResearchObjective

    async def list_by_project(self, project_id: uuid.UUID) -> list[ResearchObjective]:
        stmt = (
            select(ResearchObjective)
            .where(ResearchObjective.project_id == project_id)
            .order_by(ResearchObjective.order_index.asc(), ResearchObjective.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_in_project(
        self, objective_id: uuid.UUID, project_id: uuid.UUID
    ) -> ResearchObjective | None:
        stmt = select(ResearchObjective).where(
            ResearchObjective.id == objective_id,
            ResearchObjective.project_id == project_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def next_order_index(self, project_id: uuid.UUID) -> int:
        stmt = select(func.coalesce(func.max(ResearchObjective.order_index), -1)).where(
            ResearchObjective.project_id == project_id
        )
        return int((await self.session.execute(stmt)).scalar_one()) + 1


class TaskRepository(BaseRepository[ResearchTask]):
    model = ResearchTask

    async def list_by_project(
        self, project_id: uuid.UUID, *, status: str | None = None
    ) -> list[ResearchTask]:
        stmt = select(ResearchTask).where(
            ResearchTask.project_id == project_id,
            ResearchTask.deleted_at.is_(None),
        )
        if status:
            stmt = stmt.where(ResearchTask.status == status)
        stmt = stmt.order_by(
            ResearchTask.due_date.asc().nulls_last(),
            ResearchTask.created_at.desc(),
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_in_project(
        self, task_id: uuid.UUID, project_id: uuid.UUID
    ) -> ResearchTask | None:
        stmt = select(ResearchTask).where(
            ResearchTask.id == task_id,
            ResearchTask.project_id == project_id,
            ResearchTask.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_upcoming_for_owner(
        self, owner_id: uuid.UUID, *, limit: int = 10
    ) -> list[tuple[ResearchTask, str]]:
        stmt = (
            select(ResearchTask, AcademicProject.title)
            .join(AcademicProject, AcademicProject.id == ResearchTask.project_id)
            .where(
                AcademicProject.owner_id == owner_id,
                AcademicProject.deleted_at.is_(None),
                ResearchTask.deleted_at.is_(None),
                ResearchTask.status != "DONE",
            )
            .order_by(
                ResearchTask.due_date.asc().nulls_last(),
                ResearchTask.created_at.desc(),
            )
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [(row[0], str(row[1])) for row in result.all()]

    async def count_pending_by_projects(
        self, project_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, int]:
        if not project_ids:
            return {}
        stmt = (
            select(ResearchTask.project_id, func.count(ResearchTask.id))
            .where(
                ResearchTask.project_id.in_(project_ids),
                ResearchTask.deleted_at.is_(None),
                ResearchTask.status != "DONE",
            )
            .group_by(ResearchTask.project_id)
        )
        result = await self.session.execute(stmt)
        return {row[0]: int(row[1]) for row in result.all()}


class ResearchNoteRepository(BaseRepository[ResearchNote]):
    model = ResearchNote

    async def list_by_project(
        self,
        project_id: uuid.UUID,
        *,
        section_id: uuid.UUID | None = None,
        note_type: str | None = None,
    ) -> list[ResearchNote]:
        stmt = select(ResearchNote).where(
            ResearchNote.project_id == project_id,
            ResearchNote.deleted_at.is_(None),
        )
        if section_id is not None:
            stmt = stmt.where(ResearchNote.section_id == section_id)
        if note_type:
            stmt = stmt.where(ResearchNote.note_type == note_type)
        stmt = stmt.order_by(ResearchNote.updated_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_in_project(
        self, note_id: uuid.UUID, project_id: uuid.UUID
    ) -> ResearchNote | None:
        stmt = select(ResearchNote).where(
            ResearchNote.id == note_id,
            ResearchNote.project_id == project_id,
            ResearchNote.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

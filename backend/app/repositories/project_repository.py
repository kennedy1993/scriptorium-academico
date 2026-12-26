import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from app.models.project import AcademicProject, ProjectSettings
from app.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[AcademicProject]):
    model = AcademicProject

    async def get_owned_project(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> AcademicProject | None:
        stmt = (
            select(AcademicProject)
            .options(
                selectinload(AcademicProject.settings),
                selectinload(AcademicProject.methodology),
            )
            .where(
                AcademicProject.id == project_id,
                AcademicProject.owner_id == owner_id,
                AcademicProject.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_owner(
        self,
        owner_id: uuid.UUID,
        *,
        status: str | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AcademicProject], int]:
        stmt = (
            select(AcademicProject)
            .options(selectinload(AcademicProject.settings))
            .where(
                AcademicProject.owner_id == owner_id,
                AcademicProject.deleted_at.is_(None),
            )
        )
        if status:
            stmt = stmt.where(AcademicProject.status == status)
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    AcademicProject.title.ilike(term),
                    AcademicProject.theme.ilike(term),
                    AcademicProject.knowledge_area.ilike(term),
                )
            )
        stmt = stmt.order_by(AcademicProject.updated_at.desc())
        return await self.paginate(stmt, page=page, page_size=page_size)

    async def list_all_active_by_owner(self, owner_id: uuid.UUID) -> list[AcademicProject]:
        stmt = (
            select(AcademicProject)
            .options(selectinload(AcademicProject.settings))
            .where(
                AcademicProject.owner_id == owner_id,
                AcademicProject.deleted_at.is_(None),
            )
            .order_by(AcademicProject.updated_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_by_status(self, owner_id: uuid.UUID) -> dict[str, int]:
        stmt = (
            select(AcademicProject.status, func.count(AcademicProject.id))
            .where(
                AcademicProject.owner_id == owner_id,
                AcademicProject.deleted_at.is_(None),
            )
            .group_by(AcademicProject.status)
        )
        result = await self.session.execute(stmt)
        return {row[0]: int(row[1]) for row in result.all()}

    def add_settings(self, settings: ProjectSettings) -> ProjectSettings:
        self.session.add(settings)
        return settings

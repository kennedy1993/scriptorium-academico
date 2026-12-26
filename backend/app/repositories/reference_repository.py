import uuid

from sqlalchemy import Text, cast, func, or_, select

from app.models.project import AcademicProject
from app.models.reference import AcademicReference, Citation
from app.repositories.base import BaseRepository


class ReferenceRepository(BaseRepository[AcademicReference]):
    model = AcademicReference

    async def list_by_project(
        self,
        project_id: uuid.UUID,
        *,
        search: str | None = None,
        validated_only: bool | None = None,
    ) -> list[AcademicReference]:
        stmt = select(AcademicReference).where(
            AcademicReference.project_id == project_id,
            AcademicReference.deleted_at.is_(None),
        )
        if validated_only is True:
            stmt = stmt.where(AcademicReference.is_validated.is_(True))
        elif validated_only is False:
            stmt = stmt.where(AcademicReference.is_validated.is_(False))
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    AcademicReference.title.ilike(term),
                    cast(AcademicReference.authors, Text).ilike(term),
                    AcademicReference.doi.ilike(term),
                    AcademicReference.journal.ilike(term),
                )
            )
        stmt = stmt.order_by(AcademicReference.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_in_project(
        self, reference_id: uuid.UUID, project_id: uuid.UUID
    ) -> AcademicReference | None:
        stmt = select(AcademicReference).where(
            AcademicReference.id == reference_id,
            AcademicReference.project_id == project_id,
            AcademicReference.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def count_citations_by_references(
        self, reference_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, int]:
        if not reference_ids:
            return {}
        stmt = (
            select(Citation.reference_id, func.count(Citation.id))
            .where(Citation.reference_id.in_(reference_ids))
            .group_by(Citation.reference_id)
        )
        result = await self.session.execute(stmt)
        return {row[0]: int(row[1]) for row in result.all()}

    async def count_by_owner(self, owner_id: uuid.UUID) -> int:
        stmt = (
            select(func.count(AcademicReference.id))
            .join(AcademicProject, AcademicProject.id == AcademicReference.project_id)
            .where(
                AcademicProject.owner_id == owner_id,
                AcademicProject.deleted_at.is_(None),
                AcademicReference.deleted_at.is_(None),
            )
        )
        return int((await self.session.execute(stmt)).scalar_one())

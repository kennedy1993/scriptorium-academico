import uuid

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.export import ExportedDocument
from app.models.reference import Citation
from app.repositories.base import BaseRepository


class CitationRepository(BaseRepository[Citation]):
    model = Citation

    async def list_by_project(
        self, project_id: uuid.UUID, *, section_id: uuid.UUID | None = None
    ) -> list[Citation]:
        stmt = (
            select(Citation)
            .options(selectinload(Citation.reference))
            .where(Citation.project_id == project_id)
        )
        if section_id is not None:
            stmt = stmt.where(Citation.section_id == section_id)
        stmt = stmt.order_by(Citation.created_at.asc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_in_project(
        self, citation_id: uuid.UUID, project_id: uuid.UUID
    ) -> Citation | None:
        stmt = (
            select(Citation)
            .options(selectinload(Citation.reference))
            .where(Citation.id == citation_id, Citation.project_id == project_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class ExportRepository(BaseRepository[ExportedDocument]):
    model = ExportedDocument

    async def list_by_project(self, project_id: uuid.UUID) -> list[ExportedDocument]:
        stmt = (
            select(ExportedDocument)
            .where(ExportedDocument.project_id == project_id)
            .order_by(ExportedDocument.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_in_project(
        self, export_id: uuid.UUID, project_id: uuid.UUID
    ) -> ExportedDocument | None:
        stmt = select(ExportedDocument).where(
            ExportedDocument.id == export_id,
            ExportedDocument.project_id == project_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

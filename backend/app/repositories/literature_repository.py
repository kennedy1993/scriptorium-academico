import uuid

from sqlalchemy import Text, cast, func, or_, select

from app.models.literature import LiteratureNote, LiteratureReview
from app.models.project import AcademicProject
from app.repositories.base import BaseRepository


class LiteratureNoteRepository(BaseRepository[LiteratureNote]):
    model = LiteratureNote

    async def list_by_project(
        self,
        project_id: uuid.UUID,
        *,
        search: str | None = None,
        approval_status: str | None = None,
        document_id: uuid.UUID | None = None,
    ) -> list[LiteratureNote]:
        stmt = select(LiteratureNote).where(
            LiteratureNote.project_id == project_id,
            LiteratureNote.deleted_at.is_(None),
        )
        if approval_status:
            stmt = stmt.where(LiteratureNote.approval_status == approval_status)
        if document_id is not None:
            stmt = stmt.where(LiteratureNote.document_id == document_id)
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    LiteratureNote.title.ilike(term),
                    LiteratureNote.study_objective.ilike(term),
                    LiteratureNote.main_results.ilike(term),
                    cast(LiteratureNote.keywords, Text).ilike(term),
                )
            )
        stmt = stmt.order_by(LiteratureNote.updated_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_in_project(
        self, note_id: uuid.UUID, project_id: uuid.UUID
    ) -> LiteratureNote | None:
        stmt = select(LiteratureNote).where(
            LiteratureNote.id == note_id,
            LiteratureNote.project_id == project_id,
            LiteratureNote.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def count_by_owner(self, owner_id: uuid.UUID) -> int:
        stmt = (
            select(func.count(LiteratureNote.id))
            .join(AcademicProject, AcademicProject.id == LiteratureNote.project_id)
            .where(
                AcademicProject.owner_id == owner_id,
                AcademicProject.deleted_at.is_(None),
                LiteratureNote.deleted_at.is_(None),
            )
        )
        return int((await self.session.execute(stmt)).scalar_one())


class LiteratureReviewRepository(BaseRepository[LiteratureReview]):
    model = LiteratureReview

    async def list_by_project(self, project_id: uuid.UUID) -> list[LiteratureReview]:
        stmt = (
            select(LiteratureReview)
            .where(
                LiteratureReview.project_id == project_id,
                LiteratureReview.deleted_at.is_(None),
            )
            .order_by(LiteratureReview.updated_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_in_project(
        self, review_id: uuid.UUID, project_id: uuid.UUID
    ) -> LiteratureReview | None:
        stmt = select(LiteratureReview).where(
            LiteratureReview.id == review_id,
            LiteratureReview.project_id == project_id,
            LiteratureReview.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

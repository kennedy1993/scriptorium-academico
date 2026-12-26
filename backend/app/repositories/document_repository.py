import uuid

from sqlalchemy import Text, cast, func, or_, select
from sqlalchemy.orm import selectinload

from app.models.document import AcademicDocument, DocumentChunk, DocumentMetadata
from app.models.project import AcademicProject
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[AcademicDocument]):
    model = AcademicDocument

    async def get_in_project(
        self, document_id: uuid.UUID, project_id: uuid.UUID
    ) -> AcademicDocument | None:
        stmt = (
            select(AcademicDocument)
            .options(selectinload(AcademicDocument.doc_metadata))
            .where(
                AcademicDocument.id == document_id,
                AcademicDocument.project_id == project_id,
                AcademicDocument.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_hash_in_project(
        self, project_id: uuid.UUID, sha256_hex: str
    ) -> AcademicDocument | None:
        stmt = (
            select(AcademicDocument)
            .options(selectinload(AcademicDocument.doc_metadata))
            .where(
                AcademicDocument.project_id == project_id,
                AcademicDocument.file_hash_sha256 == sha256_hex,
                AcademicDocument.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_project(
        self,
        project_id: uuid.UUID,
        *,
        search: str | None = None,
        category: str | None = None,
        author: str | None = None,
        keyword: str | None = None,
    ) -> list[AcademicDocument]:
        stmt = (
            select(AcademicDocument)
            .outerjoin(DocumentMetadata, DocumentMetadata.document_id == AcademicDocument.id)
            .options(selectinload(AcademicDocument.doc_metadata))
            .where(
                AcademicDocument.project_id == project_id,
                AcademicDocument.deleted_at.is_(None),
            )
        )
        if category:
            stmt = stmt.where(AcademicDocument.category.ilike(f"%{category.strip()}%"))
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    AcademicDocument.original_filename.ilike(term),
                    DocumentMetadata.extracted_title.ilike(term),
                    cast(DocumentMetadata.authors, Text).ilike(term),
                    cast(DocumentMetadata.keywords, Text).ilike(term),
                    cast(AcademicDocument.tags, Text).ilike(term),
                )
            )
        if author:
            stmt = stmt.where(cast(DocumentMetadata.authors, Text).ilike(f"%{author.strip()}%"))
        if keyword:
            kw_term = f"%{keyword.strip()}%"
            stmt = stmt.where(
                or_(
                    cast(DocumentMetadata.keywords, Text).ilike(kw_term),
                    cast(AcademicDocument.tags, Text).ilike(kw_term),
                )
            )
        stmt = stmt.order_by(AcademicDocument.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().unique().all())

    async def count_chunks_by_documents(
        self, document_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, int]:
        if not document_ids:
            return {}
        stmt = (
            select(DocumentChunk.document_id, func.count(DocumentChunk.id))
            .where(DocumentChunk.document_id.in_(document_ids))
            .group_by(DocumentChunk.document_id)
        )
        result = await self.session.execute(stmt)
        return {row[0]: int(row[1]) for row in result.all()}

    async def list_chunks(self, document_id: uuid.UUID) -> list[DocumentChunk]:
        stmt = (
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_by_owner(self, owner_id: uuid.UUID) -> int:
        stmt = (
            select(func.count(AcademicDocument.id))
            .join(AcademicProject, AcademicProject.id == AcademicDocument.project_id)
            .where(
                AcademicProject.owner_id == owner_id,
                AcademicProject.deleted_at.is_(None),
                AcademicDocument.deleted_at.is_(None),
            )
        )
        return int((await self.session.execute(stmt)).scalar_one())

    def add_metadata(self, meta: DocumentMetadata) -> DocumentMetadata:
        self.session.add(meta)
        return meta

    def add_chunk(self, chunk: DocumentChunk) -> DocumentChunk:
        self.session.add(chunk)
        return chunk

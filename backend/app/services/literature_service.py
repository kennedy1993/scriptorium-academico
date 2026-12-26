import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, NotFoundError
from app.models.literature import LiteratureNote, LiteratureReview
from app.repositories.document_repository import DocumentRepository
from app.repositories.literature_repository import (
    LiteratureNoteRepository,
    LiteratureReviewRepository,
)
from app.repositories.reference_repository import ReferenceRepository
from app.schemas.literature import (
    LiteratureNoteCreate,
    LiteratureNoteUpdate,
    LiteratureReviewCreate,
    LiteratureReviewUpdate,
)
from app.services.audit_service import AuditService


class LiteratureService:
    def __init__(self, session: AsyncSession) -> None:
        self.db = session
        self.note_repo = LiteratureNoteRepository(session)
        self.review_repo = LiteratureReviewRepository(session)
        self.doc_repo = DocumentRepository(session)
        self.ref_repo = ReferenceRepository(session)
        self.audit = AuditService(session)

    async def _validate_links(
        self,
        project_id: uuid.UUID,
        document_id: uuid.UUID | None,
        reference_id: uuid.UUID | None,
    ) -> None:
        if document_id is not None:
            doc = await self.doc_repo.get_in_project(document_id, project_id)
            if doc is None:
                raise BadRequestError("Documento vinculado nao pertence a este projeto.")
        if reference_id is not None:
            ref = await self.ref_repo.get_in_project(reference_id, project_id)
            if ref is None:
                raise BadRequestError("Referencia vinculada nao pertence a este projeto.")

    async def list_notes(
        self,
        project_id: uuid.UUID,
        *,
        search: str | None = None,
        approval_status: str | None = None,
        document_id: uuid.UUID | None = None,
    ) -> list[LiteratureNote]:
        return await self.note_repo.list_by_project(
            project_id,
            search=search,
            approval_status=approval_status,
            document_id=document_id,
        )

    async def get_note(
        self, project_id: uuid.UUID, note_id: uuid.UUID
    ) -> LiteratureNote:
        note = await self.note_repo.get_in_project(note_id, project_id)
        if note is None:
            raise NotFoundError("Fichamento nao encontrado neste projeto.")
        return note

    async def create_note(
        self,
        *,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: LiteratureNoteCreate,
    ) -> LiteratureNote:
        await self._validate_links(project_id, payload.document_id, payload.reference_id)

        note = LiteratureNote(
            project_id=project_id,
            document_id=payload.document_id,
            reference_id=payload.reference_id,
            created_by=user_id,
            title=payload.title.strip(),
            bibliographic_reference=payload.bibliographic_reference,
            study_objective=payload.study_objective,
            research_problem=payload.research_problem,
            theoretical_framework=payload.theoretical_framework,
            methodology=payload.methodology,
            main_results=payload.main_results,
            contributions=payload.contributions,
            limitations=payload.limitations,
            key_concepts=[c.strip() for c in payload.key_concepts if c.strip()],
            direct_quotes=[q.model_dump() for q in payload.direct_quotes],
            indirect_quotes=[q.model_dump() for q in payload.indirect_quotes],
            source_pages=payload.source_pages.strip() if payload.source_pages else None,
            researcher_observations=payload.researcher_observations,
            keywords=[k.strip() for k in payload.keywords if k.strip()],
            ai_assisted=False,
            approval_status="DRAFT",
        )
        self.note_repo.add(note)
        await self.db.flush()

        self.audit.record(
            entity_type="LiteratureNote",
            entity_id=note.id,
            user_id=user_id,
            project_id=project_id,
            action="LITERATURE_NOTE_CREATED",
            new_values={"title": note.title},
        )
        await self.db.commit()
        await self.db.refresh(note)
        return note

    async def update_note(
        self,
        *,
        project_id: uuid.UUID,
        note_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: LiteratureNoteUpdate,
    ) -> LiteratureNote:
        note = await self.get_note(project_id, note_id)
        update_data = payload.model_dump(exclude_unset=True)
        await self._validate_links(
            project_id,
            update_data.get("document_id"),
            update_data.get("reference_id"),
        )

        for field_name, field_value in update_data.items():
            if field_name == "direct_quotes" and payload.direct_quotes is not None:
                note.direct_quotes = [q.model_dump() for q in payload.direct_quotes]
            elif field_name == "indirect_quotes" and payload.indirect_quotes is not None:
                note.indirect_quotes = [q.model_dump() for q in payload.indirect_quotes]
            elif field_name in {"key_concepts", "keywords"} and isinstance(field_value, list):
                setattr(note, field_name, [str(v).strip() for v in field_value if str(v).strip()])
            elif isinstance(field_value, str):
                setattr(note, field_name, field_value.strip() if field_name == "title" else field_value)
            else:
                setattr(note, field_name, field_value)

        if payload.approval_status == "APPROVED" and note.approved_at is None:
            note.approved_at = datetime.now(UTC)

        self.audit.record(
            entity_type="LiteratureNote",
            entity_id=note.id,
            user_id=user_id,
            project_id=project_id,
            action="LITERATURE_NOTE_UPDATED",
        )
        await self.db.commit()
        await self.db.refresh(note)
        return note

    async def approve_note(
        self, *, project_id: uuid.UUID, note_id: uuid.UUID, user_id: uuid.UUID
    ) -> LiteratureNote:
        note = await self.get_note(project_id, note_id)
        note.approval_status = "APPROVED"
        note.approved_at = datetime.now(UTC)
        self.audit.record(
            entity_type="LiteratureNote",
            entity_id=note.id,
            user_id=user_id,
            project_id=project_id,
            action="LITERATURE_NOTE_APPROVED",
        )
        await self.db.commit()
        await self.db.refresh(note)
        return note

    async def delete_note(
        self, *, project_id: uuid.UUID, note_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        note = await self.get_note(project_id, note_id)
        note.soft_delete()
        self.audit.record(
            entity_type="LiteratureNote",
            entity_id=note.id,
            user_id=user_id,
            project_id=project_id,
            action="LITERATURE_NOTE_DELETED",
        )
        await self.db.commit()

    # --- Revisoes de Literatura (Sinteses Comparativas) ---

    async def list_reviews(self, project_id: uuid.UUID) -> list[LiteratureReview]:
        return await self.review_repo.list_by_project(project_id)

    async def create_review(
        self,
        *,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: LiteratureReviewCreate,
    ) -> LiteratureReview:
        review = LiteratureReview(
            project_id=project_id,
            created_by=user_id,
            title=payload.title.strip(),
            topic_scope=payload.topic_scope,
            convergences=payload.convergences,
            divergences=payload.divergences,
            identified_gaps=payload.identified_gaps,
            synthesis=payload.synthesis,
            reference_ids=payload.reference_ids,
        )
        self.review_repo.add(review)
        await self.db.flush()
        self.audit.record(
            entity_type="LiteratureReview",
            entity_id=review.id,
            user_id=user_id,
            project_id=project_id,
            action="LITERATURE_REVIEW_CREATED",
        )
        await self.db.commit()
        await self.db.refresh(review)
        return review

    async def update_review(
        self,
        *,
        project_id: uuid.UUID,
        review_id: uuid.UUID,
        payload: LiteratureReviewUpdate,
    ) -> LiteratureReview:
        review = await self.review_repo.get_in_project(review_id, project_id)
        if review is None:
            raise NotFoundError("Revisao de literatura nao encontrada.")
        for field_name, field_value in payload.model_dump(exclude_unset=True).items():
            setattr(review, field_name, field_value)
        await self.db.commit()
        await self.db.refresh(review)
        return review

    async def delete_review(
        self, *, project_id: uuid.UUID, review_id: uuid.UUID
    ) -> None:
        review = await self.review_repo.get_in_project(review_id, project_id)
        if review is None:
            raise NotFoundError("Revisao de literatura nao encontrada.")
        review.soft_delete()
        await self.db.commit()

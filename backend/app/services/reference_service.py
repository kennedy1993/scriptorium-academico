import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, NotFoundError
from app.models.reference import AcademicReference
from app.repositories.document_repository import DocumentRepository
from app.repositories.reference_repository import ReferenceRepository
from app.schemas.reference import ReferenceCreate, ReferenceResponse, ReferenceUpdate
from app.services.audit_service import AuditService

REQUIRED_FIELDS_BY_TYPE: dict[str, list[tuple[str, str]]] = {
    "ARTICLE": [
        ("authors", "Autores"),
        ("title", "Título"),
        ("journal", "Periódico"),
        ("year", "Ano"),
    ],
    "BOOK": [
        ("authors", "Autores"),
        ("title", "Título"),
        ("publisher", "Editora"),
        ("year", "Ano"),
    ],
    "BOOK_CHAPTER": [
        ("authors", "Autores"),
        ("title", "Título"),
        ("publisher", "Editora"),
        ("year", "Ano"),
    ],
    "THESIS": [("authors", "Autores"), ("title", "Título"), ("year", "Ano")],
    "DISSERTATION": [("authors", "Autores"), ("title", "Título"), ("year", "Ano")],
    "CONFERENCE": [("authors", "Autores"), ("title", "Título"), ("year", "Ano")],
    "REPORT": [("authors", "Autores"), ("title", "Título"), ("year", "Ano")],
    "WEBSITE": [("title", "Título"), ("url", "URL"), ("access_date", "Data de acesso")],
    "OTHER": [("title", "Título")],
}


def compute_missing_fields(ref: AcademicReference) -> list[str]:
    required = REQUIRED_FIELDS_BY_TYPE.get(ref.reference_type, [("title", "Título")])
    missing: list[str] = []
    for attr, label in required:
        val = getattr(ref, attr, None)
        if val is None or (isinstance(val, (str, list)) and len(val) == 0):
            missing.append(label)
    return missing


class ReferenceService:
    def __init__(self, session: AsyncSession) -> None:
        self.db = session
        self.repo = ReferenceRepository(session)
        self.doc_repo = DocumentRepository(session)
        self.audit = AuditService(session)

    def _to_response(
        self, ref: AcademicReference, citations_count: int = 0
    ) -> ReferenceResponse:
        item = ReferenceResponse.model_validate(ref)
        item.missing_required_fields = compute_missing_fields(ref)
        item.citations_count = citations_count
        return item

    async def list_references(
        self,
        project_id: uuid.UUID,
        *,
        search: str | None = None,
        validated_only: bool | None = None,
    ) -> list[ReferenceResponse]:
        refs = await self.repo.list_by_project(
            project_id, search=search, validated_only=validated_only
        )
        citation_counts = await self.repo.count_citations_by_references([r.id for r in refs])
        return [self._to_response(r, citation_counts.get(r.id, 0)) for r in refs]

    async def create_reference(
        self,
        *,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: ReferenceCreate,
    ) -> ReferenceResponse:
        if payload.document_id is not None:
            doc = await self.doc_repo.get_in_project(payload.document_id, project_id)
            if doc is None:
                raise BadRequestError("Documento vinculado nao pertence a este projeto.")

        ref = AcademicReference(
            project_id=project_id,
            document_id=payload.document_id,
            reference_type=payload.reference_type,
            citation_key=payload.citation_key.strip() if payload.citation_key else None,
            title=payload.title.strip(),
            authors=[a.strip() for a in payload.authors if a.strip()],
            year=payload.year,
            publisher=payload.publisher.strip() if payload.publisher else None,
            journal=payload.journal.strip() if payload.journal else None,
            volume=payload.volume.strip() if payload.volume else None,
            issue=payload.issue.strip() if payload.issue else None,
            pages=payload.pages.strip() if payload.pages else None,
            edition=payload.edition.strip() if payload.edition else None,
            city=payload.city.strip() if payload.city else None,
            doi=payload.doi.strip() if payload.doi else None,
            isbn=payload.isbn.strip() if payload.isbn else None,
            url=payload.url.strip() if payload.url else None,
            access_date=payload.access_date,
            extra_fields=payload.extra_fields,
            is_validated=payload.is_validated,
            validation_source="USER" if payload.is_validated else "NONE",
            validated_at=datetime.now(UTC) if payload.is_validated else None,
        )
        self.repo.add(ref)
        await self.db.flush()
        self.audit.record(
            entity_type="AcademicReference",
            entity_id=ref.id,
            user_id=user_id,
            project_id=project_id,
            action="REFERENCE_CREATED",
            new_values={"title": ref.title, "is_validated": ref.is_validated},
        )
        await self.db.commit()
        await self.db.refresh(ref)
        return self._to_response(ref, 0)

    async def update_reference(
        self,
        *,
        project_id: uuid.UUID,
        reference_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: ReferenceUpdate,
    ) -> ReferenceResponse:
        ref = await self.repo.get_in_project(reference_id, project_id)
        if ref is None:
            raise NotFoundError("Referencia bibliografica nao encontrada.")

        update_data = payload.model_dump(exclude_unset=True)
        for field_name, field_value in update_data.items():
            if field_name == "authors" and isinstance(field_value, list):
                ref.authors = [str(a).strip() for a in field_value if str(a).strip()]
            elif isinstance(field_value, str):
                cleaned = field_value.strip()
                setattr(ref, field_name, cleaned if cleaned or field_name == "title" else None)
            else:
                setattr(ref, field_name, field_value)

        if payload.is_validated is True:
            ref.validation_source = "USER"
            ref.validated_at = datetime.now(UTC)
        elif payload.is_validated is False:
            ref.validation_source = "NONE"
            ref.validated_at = None

        self.audit.record(
            entity_type="AcademicReference",
            entity_id=ref.id,
            user_id=user_id,
            project_id=project_id,
            action="REFERENCE_UPDATED",
        )
        await self.db.commit()
        await self.db.refresh(ref)
        counts = await self.repo.count_citations_by_references([ref.id])
        return self._to_response(ref, counts.get(ref.id, 0))

    async def validate_reference(
        self, *, project_id: uuid.UUID, reference_id: uuid.UUID, user_id: uuid.UUID
    ) -> ReferenceResponse:
        ref = await self.repo.get_in_project(reference_id, project_id)
        if ref is None:
            raise NotFoundError("Referencia bibliografica nao encontrada.")
        ref.is_validated = True
        ref.validation_source = "USER"
        ref.validated_at = datetime.now(UTC)
        self.audit.record(
            entity_type="AcademicReference",
            entity_id=ref.id,
            user_id=user_id,
            project_id=project_id,
            action="REFERENCE_VALIDATED",
        )
        await self.db.commit()
        await self.db.refresh(ref)
        counts = await self.repo.count_citations_by_references([ref.id])
        return self._to_response(ref, counts.get(ref.id, 0))

    async def delete_reference(
        self, *, project_id: uuid.UUID, reference_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        ref = await self.repo.get_in_project(reference_id, project_id)
        if ref is None:
            raise NotFoundError("Referencia bibliografica nao encontrada.")
        ref.soft_delete()
        self.audit.record(
            entity_type="AcademicReference",
            entity_id=ref.id,
            user_id=user_id,
            project_id=project_id,
            action="REFERENCE_DELETED",
        )
        await self.db.commit()

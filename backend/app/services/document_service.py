import hashlib
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError
from app.core.storage import StorageBackend, get_storage_backend
from app.document_processing.chunker import chunk_extracted_pages
from app.document_processing.extractors.base import detect_and_validate_file
from app.document_processing.extractors.docx_extractor import extract_docx
from app.document_processing.extractors.pdf_extractor import extract_pdf
from app.models.document import AcademicDocument, DocumentChunk, DocumentMetadata
from app.models.reference import AcademicReference
from app.repositories.document_repository import DocumentRepository
from app.repositories.reference_repository import ReferenceRepository
from app.schemas.document import DocumentResponse, DocumentUpdate
from app.services.audit_service import AuditService


class DocumentService:
    def __init__(
        self,
        session: AsyncSession,
        storage: StorageBackend | None = None,
    ) -> None:
        self.db = session
        self.repo = DocumentRepository(session)
        self.ref_repo = ReferenceRepository(session)
        self.audit = AuditService(session)
        self.storage = storage or get_storage_backend()
        self.settings = get_settings()

    async def upload_document(
        self,
        *,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        filename: str,
        content: bytes,
        category: str | None = None,
        tags: list[str] | None = None,
    ) -> DocumentResponse:
        max_bytes = self.settings.max_upload_size_mb * 1024 * 1024
        safe_filename = Path(filename or "documento.pdf").name[:255]
        ext, mime_type = detect_and_validate_file(safe_filename, content, max_bytes)

        # Verifica duplicidade exata por SHA-256 antes de gravar no disco
        file_hash = hashlib.sha256(content).hexdigest()
        duplicate = await self.repo.get_by_hash_in_project(project_id, file_hash)
        if duplicate is not None:
            raise ConflictError(
                f"Este arquivo ja existe na biblioteca deste projeto como '{duplicate.original_filename}'.",
                details={"duplicate_document_id": str(duplicate.id)},
            )

        extraction = (
            extract_pdf(content, safe_filename)
            if ext == "pdf"
            else extract_docx(content, safe_filename)
        )

        storage_key, _ = self.storage.save_bytes(
            namespace=f"projects/{project_id}",
            extension=ext,
            content=content,
        )

        processing_status = "READY" if extraction.has_text_layer else "NO_TEXT_LAYER"
        processing_error = (
            None
            if extraction.has_text_layer
            else "Nenhum texto pesquisavel detectado no arquivo (pode ser um PDF escaneado sem OCR)."
        )

        doc = AcademicDocument(
            project_id=project_id,
            uploaded_by=user_id,
            original_filename=safe_filename,
            storage_key=storage_key,
            mime_type=mime_type,
            file_size_bytes=len(content),
            file_hash_sha256=file_hash,
            category=category.strip() if category else None,
            tags=[t.strip() for t in (tags or []) if t.strip()],
            page_count=extraction.page_count,
            extracted_text=extraction.full_text,
            processing_status=processing_status,
            processing_error=processing_error,
        )
        self.repo.add(doc)
        await self.db.flush()

        meta = DocumentMetadata(
            document_id=doc.id,
            extracted_title=extraction.metadata.title,
            authors=extraction.metadata.authors,
            publication_year=extraction.metadata.publication_year,
            journal_or_publisher=extraction.metadata.journal_or_publisher,
            doi=extraction.metadata.doi,
            isbn=extraction.metadata.isbn,
            language=extraction.metadata.language,
            keywords=extraction.metadata.keywords,
            abstract=extraction.metadata.abstract,
            validation_status="UNVERIFIED",
            extraction_source="FILE_EXTRACTION",
        )
        self.repo.add_metadata(meta)

        chunk_drafts = chunk_extracted_pages(extraction.pages)
        created_chunks: list[DocumentChunk] = []
        for draft in chunk_drafts:
            chunk = DocumentChunk(
                document_id=doc.id,
                project_id=project_id,
                chunk_index=draft.chunk_index,
                page_number=draft.page_number,
                char_start=draft.char_start,
                char_end=draft.char_end,
                content=draft.content,
                token_count=draft.token_count,
            )
            self.repo.add_chunk(chunk)
            created_chunks.append(chunk)

        await self.db.flush()

        if created_chunks:
            await self.db.execute(
                update(DocumentChunk)
                .where(DocumentChunk.document_id == doc.id)
                .values(search_vector=func.to_tsvector("portuguese", DocumentChunk.content))
            )

        self.audit.record(
            entity_type="AcademicDocument",
            entity_id=doc.id,
            user_id=user_id,
            project_id=project_id,
            action="DOCUMENT_UPLOADED",
            new_values={
                "filename": safe_filename,
                "page_count": extraction.page_count,
                "chunks": len(created_chunks),
                "status": processing_status,
            },
        )
        await self.db.commit()

        reloaded = await self.repo.get_in_project(doc.id, project_id)
        assert reloaded is not None
        response = DocumentResponse.model_validate(reloaded)
        response.chunks_count = len(created_chunks)
        return response

    async def list_documents(
        self,
        project_id: uuid.UUID,
        *,
        search: str | None = None,
        category: str | None = None,
        author: str | None = None,
        keyword: str | None = None,
    ) -> list[DocumentResponse]:
        docs = await self.repo.list_by_project(
            project_id,
            search=search,
            category=category,
            author=author,
            keyword=keyword,
        )
        chunk_counts = await self.repo.count_chunks_by_documents([d.id for d in docs])
        result: list[DocumentResponse] = []
        for doc in docs:
            item = DocumentResponse.model_validate(doc)
            item.chunks_count = chunk_counts.get(doc.id, 0)
            result.append(item)
        return result

    async def get_document(
        self, project_id: uuid.UUID, document_id: uuid.UUID
    ) -> DocumentResponse:
        doc = await self.repo.get_in_project(document_id, project_id)
        if doc is None:
            raise NotFoundError("Documento nao encontrado neste projeto.")
        chunk_counts = await self.repo.count_chunks_by_documents([doc.id])
        item = DocumentResponse.model_validate(doc)
        item.chunks_count = chunk_counts.get(doc.id, 0)
        return item

    async def update_document(
        self,
        *,
        project_id: uuid.UUID,
        document_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: DocumentUpdate,
    ) -> DocumentResponse:
        doc = await self.repo.get_in_project(document_id, project_id)
        if doc is None:
            raise NotFoundError("Documento nao encontrado neste projeto.")

        update_data = payload.model_dump(exclude_unset=True)
        if "category" in update_data:
            doc.category = payload.category.strip() if payload.category else None
        if "tags" in update_data and payload.tags is not None:
            doc.tags = [t.strip() for t in payload.tags if t.strip()]

        if payload.doc_metadata is not None:
            if doc.doc_metadata is None:
                doc.doc_metadata = DocumentMetadata(document_id=doc.id)
                self.repo.add_metadata(doc.doc_metadata)

            meta_updates = payload.doc_metadata.model_dump(
                exclude_unset=True, exclude={"mark_verified"}
            )
            for field_name, field_value in meta_updates.items():
                if isinstance(field_value, str):
                    setattr(doc.doc_metadata, field_name, field_value.strip() or None)
                elif isinstance(field_value, list):
                    setattr(
                        doc.doc_metadata,
                        field_name,
                        [str(v).strip() for v in field_value if str(v).strip()],
                    )
                else:
                    setattr(doc.doc_metadata, field_name, field_value)

            if payload.doc_metadata.mark_verified:
                doc.doc_metadata.validation_status = "VERIFIED_USER"
                doc.doc_metadata.validated_at = datetime.now(UTC)

        self.audit.record(
            entity_type="AcademicDocument",
            entity_id=doc.id,
            user_id=user_id,
            project_id=project_id,
            action="DOCUMENT_METADATA_UPDATED",
        )
        await self.db.commit()
        return await self.get_document(project_id, document_id)

    async def list_chunks(
        self, project_id: uuid.UUID, document_id: uuid.UUID
    ) -> list[DocumentChunk]:
        doc = await self.repo.get_in_project(document_id, project_id)
        if doc is None:
            raise NotFoundError("Documento nao encontrado neste projeto.")
        return await self.repo.list_chunks(doc.id)

    async def get_file_for_download(
        self, project_id: uuid.UUID, document_id: uuid.UUID
    ) -> tuple[Path, AcademicDocument]:
        doc = await self.repo.get_in_project(document_id, project_id)
        if doc is None:
            raise NotFoundError("Documento nao encontrado neste projeto.")
        file_path = self.storage.resolve_path(doc.storage_key)
        return file_path, doc

    async def create_reference_from_document(
        self,
        *,
        project_id: uuid.UUID,
        document_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> AcademicReference:
        doc = await self.repo.get_in_project(document_id, project_id)
        if doc is None:
            raise NotFoundError("Documento nao encontrado neste projeto.")

        meta = doc.doc_metadata
        is_verified = bool(meta and meta.validation_status in {"VERIFIED_USER", "VERIFIED_EXTERNAL"})
        ref = AcademicReference(
            project_id=project_id,
            document_id=doc.id,
            reference_type="ARTICLE",
            title=(meta.extracted_title if meta and meta.extracted_title else doc.original_filename),
            authors=list(meta.authors) if meta else [],
            year=meta.publication_year if meta else None,
            journal=meta.journal_or_publisher if meta else None,
            doi=meta.doi if meta else None,
            isbn=meta.isbn if meta else None,
            is_validated=is_verified,
            validation_source="USER" if is_verified else "NONE",
            validated_at=meta.validated_at if (meta and is_verified) else None,
        )
        self.ref_repo.add(ref)
        await self.db.flush()

        self.audit.record(
            entity_type="AcademicReference",
            entity_id=ref.id,
            user_id=user_id,
            project_id=project_id,
            action="REFERENCE_CREATED_FROM_DOCUMENT",
            new_values={"document_id": str(doc.id), "is_validated": is_verified},
        )
        await self.db.commit()
        await self.db.refresh(ref)
        return ref

    async def delete_document(
        self, *, project_id: uuid.UUID, document_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        doc = await self.repo.get_in_project(document_id, project_id)
        if doc is None:
            raise NotFoundError("Documento nao encontrado neste projeto.")
        doc.soft_delete()
        self.audit.record(
            entity_type="AcademicDocument",
            entity_id=doc.id,
            user_id=user_id,
            project_id=project_id,
            action="DOCUMENT_DELETED",
            old_values={"filename": doc.original_filename},
        )
        await self.db.commit()

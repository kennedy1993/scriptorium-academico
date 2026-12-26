import re
import uuid
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, NotFoundError
from app.core.storage import StorageBackend, get_storage_backend
from app.document_processing.citation_styles.formatter import (
    format_bibtex,
    format_in_text_citation,
    format_reference_entry,
)
from app.document_processing.exporters.docx_exporter import build_docx_bytes
from app.document_processing.exporters.pdf_exporter import build_pdf_bytes
from app.document_processing.exporters.template import order_sections_hierarchically
from app.models.export import ExportedDocument
from app.models.project import AcademicProject
from app.models.reference import Citation
from app.models.user import User
from app.repositories.ai_repository import AIInteractionLogRepository
from app.repositories.export_repository import CitationRepository, ExportRepository
from app.repositories.reference_repository import ReferenceRepository
from app.repositories.section_repository import SectionRepository
from app.schemas.export import (
    BibliographyEntryResponse,
    BibliographyReportResponse,
    CitationCreate,
    CitationResponse,
    ExportCreateRequest,
)
from app.services.audit_service import AuditService
from app.services.reference_service import compute_missing_fields


def _slugify_filename(title: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", title.strip()).strip("_")
    return (cleaned[:80] or "trabalho_academico").lower()


class BibliographyAndExportService:
    def __init__(
        self,
        session: AsyncSession,
        storage: StorageBackend | None = None,
    ) -> None:
        self.db = session
        self.storage = storage or get_storage_backend()
        self.citation_repo = CitationRepository(session)
        self.export_repo = ExportRepository(session)
        self.ref_repo = ReferenceRepository(session)
        self.section_repo = SectionRepository(session)
        self.ai_log_repo = AIInteractionLogRepository(session)
        self.audit = AuditService(session)

    # --- Citacoes e Bibliografia ---

    async def list_citations(
        self,
        project: AcademicProject,
        *,
        section_id: uuid.UUID | None = None,
    ) -> list[CitationResponse]:
        style = project.settings.citation_style if project.settings else "ABNT"
        overrides = project.settings.citation_style_overrides if project.settings else {}
        citations = await self.citation_repo.list_by_project(project.id, section_id=section_id)
        responses: list[CitationResponse] = []
        for idx, cit in enumerate(citations, start=1):
            resp = CitationResponse.model_validate(cit)
            if cit.reference is not None:
                resp.formatted_in_text = format_in_text_citation(
                    cit.reference,
                    style=style,
                    page_reference=cit.page_reference,
                    citation_index=idx,
                    overrides=overrides,
                )
            responses.append(resp)
        return responses

    async def create_citation(
        self,
        *,
        project: AcademicProject,
        user_id: uuid.UUID,
        payload: CitationCreate,
    ) -> CitationResponse:
        section = await self.section_repo.get_in_project(payload.section_id, project.id)
        if section is None:
            raise BadRequestError("Secao informada nao pertence a este projeto.")
        ref = await self.ref_repo.get_in_project(payload.reference_id, project.id)
        if ref is None:
            raise BadRequestError("Referencia informada nao pertence a este projeto.")

        citation = Citation(
            project_id=project.id,
            section_id=section.id,
            reference_id=ref.id,
            citation_type=payload.citation_type,
            page_reference=payload.page_reference.strip() if payload.page_reference else None,
            quoted_text=payload.quoted_text,
            context_snippet=payload.context_snippet,
        )
        self.citation_repo.add(citation)
        await self.db.flush()

        self.audit.record(
            entity_type="Citation",
            entity_id=citation.id,
            user_id=user_id,
            project_id=project.id,
            action="CITATION_ADDED",
            new_values={"section_id": str(section.id), "reference_id": str(ref.id)},
        )
        await self.db.commit()
        await self.db.refresh(citation)

        style = project.settings.citation_style if project.settings else "ABNT"
        overrides = project.settings.citation_style_overrides if project.settings else {}
        resp = CitationResponse.model_validate(citation)
        resp.formatted_in_text = format_in_text_citation(
            ref,
            style=style,
            page_reference=citation.page_reference,
            overrides=overrides,
        )
        return resp

    async def delete_citation(
        self, *, project_id: uuid.UUID, citation_id: uuid.UUID
    ) -> None:
        citation = await self.citation_repo.get_in_project(citation_id, project_id)
        if citation is None:
            raise NotFoundError("Citacao nao encontrada.")
        await self.db.delete(citation)
        await self.db.commit()

    async def build_bibliography_report(
        self,
        project: AcademicProject,
        *,
        style_override: str | None = None,
    ) -> BibliographyReportResponse:
        style = (
            style_override.upper()
            if style_override
            else (project.settings.citation_style if project.settings else "ABNT")
        )
        overrides = project.settings.citation_style_overrides if project.settings else {}
        refs = await self.ref_repo.list_by_project(project.id)
        citation_counts = await self.ref_repo.count_citations_by_references([r.id for r in refs])

        # Ordenacao alfabetica para ABNT/APA; ordem de cadastro/uso para IEEE/Vancouver
        if style in {"ABNT", "APA"}:
            refs.sort(
                key=lambda r: (
                    (r.authors[0].lower() if r.authors else r.title.lower()),
                    r.year or 0,
                )
            )

        entries: list[BibliographyEntryResponse] = []
        unused_ids: list[uuid.UUID] = []
        unvalidated_ids: list[uuid.UUID] = []

        for idx, ref in enumerate(refs, start=1):
            c_count = citation_counts.get(ref.id, 0)
            if c_count == 0:
                unused_ids.append(ref.id)
            if not ref.is_validated:
                unvalidated_ids.append(ref.id)

            entries.append(
                BibliographyEntryResponse(
                    reference_id=ref.id,
                    title=ref.title,
                    is_validated=ref.is_validated,
                    citations_count=c_count,
                    missing_required_fields=compute_missing_fields(ref),
                    formatted_in_text=format_in_text_citation(
                        ref, style=style, citation_index=idx, overrides=overrides
                    ),
                    formatted_reference=format_reference_entry(
                        ref, style=style, index=idx, overrides=overrides
                    ),
                )
            )

        return BibliographyReportResponse(
            citation_style=style,
            total_references=len(refs),
            cited_count=len(refs) - len(unused_ids),
            unused_count=len(unused_ids),
            unvalidated_count=len(unvalidated_ids),
            entries=entries,
            unused_reference_ids=unused_ids,
            unvalidated_reference_ids=unvalidated_ids,
        )

    async def export_bibtex(self, project: AcademicProject) -> str:
        refs = await self.ref_repo.list_by_project(project.id)
        return format_bibtex(refs)

    # --- Exportacao DOCX e PDF ---

    async def create_export(
        self,
        *,
        project: AcademicProject,
        author: User,
        payload: ExportCreateRequest,
    ) -> ExportedDocument:
        sections = await self.section_repo.list_by_project(project.id)
        ordered_sections = order_sections_hierarchically(sections)

        style = (
            payload.template.citation_style
            or (project.settings.citation_style if project.settings else "ABNT")
        ).upper()
        template = payload.template.model_copy(update={"citation_style": style})

        bib_report = await self.build_bibliography_report(project, style_override=style)
        formatted_refs = [entry.formatted_reference for entry in bib_report.entries]

        ai_logs = (
            await self.ai_log_repo.list_by_project(project.id)
            if template.include_ai_transparency_appendix
            else []
        )

        ext = "docx" if payload.export_format == "DOCX" else "pdf"
        filename = f"{_slugify_filename(project.title)}_{style.lower()}.{ext}"

        if payload.export_format == "DOCX":
            file_bytes = build_docx_bytes(
                project=project,
                author=author,
                ordered_sections=ordered_sections,
                formatted_references=formatted_refs,
                template=template,
                ai_logs=ai_logs,
            )
        else:
            file_bytes = build_pdf_bytes(
                project=project,
                author=author,
                ordered_sections=ordered_sections,
                formatted_references=formatted_refs,
                template=template,
                ai_logs=ai_logs,
            )

        storage_key, _ = self.storage.save_bytes(
            namespace=f"exports/{project.id}",
            extension=ext,
            content=file_bytes,
        )

        record = ExportedDocument(
            project_id=project.id,
            created_by=author.id,
            export_format=payload.export_format,
            citation_style=style,
            template_snapshot=template.model_dump(),
            filename=filename,
            storage_key=storage_key,
            file_size_bytes=len(file_bytes),
            status="COMPLETED",
        )
        self.export_repo.add(record)
        await self.db.flush()

        self.audit.record(
            entity_type="ExportedDocument",
            entity_id=record.id,
            user_id=author.id,
            project_id=project.id,
            action="DOCUMENT_EXPORTED",
            new_values={
                "format": payload.export_format,
                "style": style,
                "size_bytes": len(file_bytes),
            },
        )
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def list_exports(self, project_id: uuid.UUID) -> list[ExportedDocument]:
        return await self.export_repo.list_by_project(project_id)

    async def get_export_file(
        self, project_id: uuid.UUID, export_id: uuid.UUID
    ) -> tuple[Path, ExportedDocument]:
        record = await self.export_repo.get_in_project(export_id, project_id)
        if record is None or not record.storage_key:
            raise NotFoundError("Arquivo exportado nao encontrado.")
        path = self.storage.resolve_path(record.storage_key)
        return path, record

    async def delete_export(self, project_id: uuid.UUID, export_id: uuid.UUID) -> None:
        record = await self.export_repo.get_in_project(export_id, project_id)
        if record is None:
            raise NotFoundError("Registro de exportacao nao encontrado.")
        if record.storage_key:
            self.storage.delete(record.storage_key)
        await self.db.delete(record)
        await self.db.commit()

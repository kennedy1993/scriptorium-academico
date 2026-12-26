import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import FileResponse, PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_authorized_project, get_current_user
from app.core.rate_limit import expensive_rate_limit_dependency
from app.db.session import get_db_session
from app.models.project import AcademicProject
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.export import (
    BibliographyReportResponse,
    CitationCreate,
    CitationResponse,
    ExportCreateRequest,
    ExportResponse,
)
from app.services.export_service import BibliographyAndExportService

router = APIRouter(prefix="/projects/{project_id}", tags=["Formatacao e Exportacao"])


# --- Citacoes e Bibliografia Formatada ---


@router.get("/citations", response_model=list[CitationResponse])
async def list_citations(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    section_id: Annotated[uuid.UUID | None, Query()] = None,
) -> list[CitationResponse]:
    service = BibliographyAndExportService(db)
    return await service.list_citations(project, section_id=section_id)


@router.post("/citations", response_model=CitationResponse, status_code=status.HTTP_201_CREATED)
async def create_citation(
    payload: CitationCreate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> CitationResponse:
    service = BibliographyAndExportService(db)
    return await service.create_citation(
        project=project,
        user_id=current_user.id,
        payload=payload,
    )


@router.delete("/citations/{citation_id}", response_model=MessageResponse)
async def delete_citation(
    citation_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = BibliographyAndExportService(db)
    await service.delete_citation(project_id=project.id, citation_id=citation_id)
    return MessageResponse(message="Citacao removida.")


@router.get("/references/bibliography", response_model=BibliographyReportResponse)
async def get_bibliography_report(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    style: Annotated[str | None, Query()] = None,
) -> BibliographyReportResponse:
    service = BibliographyAndExportService(db)
    return await service.build_bibliography_report(project, style_override=style)


@router.get("/references/export-bibtex", response_class=PlainTextResponse)
async def export_bibtex(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> PlainTextResponse:
    service = BibliographyAndExportService(db)
    bib_text = await service.export_bibtex(project)
    return PlainTextResponse(
        content=bib_text,
        media_type="application/x-bibtex; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="referencias.bib"'},
    )


# --- Exportacao DOCX / PDF ---


@router.get("/exports", response_model=list[ExportResponse])
async def list_exports(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ExportResponse]:
    service = BibliographyAndExportService(db)
    items = await service.list_exports(project.id)
    return [ExportResponse.model_validate(item) for item in items]


@router.post(
    "/exports",
    response_model=ExportResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(expensive_rate_limit_dependency)],
)
async def create_export(
    payload: ExportCreateRequest,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ExportResponse:
    service = BibliographyAndExportService(db)
    record = await service.create_export(
        project=project,
        author=current_user,
        payload=payload,
    )
    return ExportResponse.model_validate(record)


@router.get("/exports/{export_id}/download")
async def download_export(
    export_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> FileResponse:
    service = BibliographyAndExportService(db)
    path, record = await service.get_export_file(project.id, export_id)
    media = (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        if record.export_format == "DOCX"
        else "application/pdf"
    )
    return FileResponse(
        path=path,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{record.filename}"'},
    )


@router.delete("/exports/{export_id}", response_model=MessageResponse)
async def delete_export(
    export_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = BibliographyAndExportService(db)
    await service.delete_export(project_id=project.id, export_id=export_id)
    return MessageResponse(message="Exportacao removida.")

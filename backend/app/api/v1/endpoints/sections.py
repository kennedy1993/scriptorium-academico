import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_authorized_project, get_current_user
from app.db.session import get_db_session
from app.models.project import AcademicProject
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.section import (
    SectionCreate,
    SectionReorderRequest,
    SectionResponse,
    SectionSummaryResponse,
    SectionUpdate,
    SectionVersionDiffResponse,
    SectionVersionResponse,
)
from app.services.section_service import SectionService

router = APIRouter(prefix="/projects/{project_id}/sections", tags=["Documento Mestre"])


@router.get("", response_model=list[SectionSummaryResponse])
async def list_sections(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[SectionSummaryResponse]:
    service = SectionService(db)
    sections = await service.list_sections(project.id)
    return [SectionSummaryResponse.model_validate(sec) for sec in sections]


@router.post("", response_model=SectionResponse, status_code=status.HTTP_201_CREATED)
async def create_section(
    payload: SectionCreate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> SectionResponse:
    service = SectionService(db)
    section = await service.create_section(
        project_id=project.id,
        user_id=current_user.id,
        payload=payload,
    )
    return SectionResponse.model_validate(section)


@router.post("/reorder", response_model=list[SectionSummaryResponse])
async def reorder_sections(
    payload: SectionReorderRequest,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[SectionSummaryResponse]:
    service = SectionService(db)
    sections = await service.reorder_sections(
        project_id=project.id,
        user_id=current_user.id,
        payload=payload,
    )
    return [SectionSummaryResponse.model_validate(sec) for sec in sections]


@router.get("/{section_id}", response_model=SectionResponse)
async def get_section(
    section_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> SectionResponse:
    service = SectionService(db)
    section = await service.get_section(project.id, section_id)
    return SectionResponse.model_validate(section)


@router.patch("/{section_id}", response_model=SectionResponse)
async def update_section(
    section_id: uuid.UUID,
    payload: SectionUpdate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> SectionResponse:
    service = SectionService(db)
    section = await service.update_section(
        project_id=project.id,
        section_id=section_id,
        user_id=current_user.id,
        payload=payload,
    )
    return SectionResponse.model_validate(section)


@router.delete("/{section_id}", response_model=MessageResponse)
async def delete_section(
    section_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = SectionService(db)
    await service.delete_section(
        project_id=project.id,
        section_id=section_id,
        user_id=current_user.id,
    )
    return MessageResponse(message="Secao removida com sucesso.")


@router.get("/{section_id}/versions", response_model=list[SectionVersionResponse])
async def list_section_versions(
    section_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[SectionVersionResponse]:
    service = SectionService(db)
    versions = await service.list_versions(project.id, section_id)
    return [SectionVersionResponse.model_validate(v) for v in versions]


@router.get("/{section_id}/versions/diff", response_model=SectionVersionDiffResponse)
async def diff_section_versions(
    section_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    from_version: int = Query(..., ge=1),
    to_version: int = Query(..., ge=1),
) -> SectionVersionDiffResponse:
    service = SectionService(db)
    return await service.diff_versions(
        project_id=project.id,
        section_id=section_id,
        from_version=from_version,
        to_version=to_version,
    )


@router.post("/{section_id}/versions/{version_id}/restore", response_model=SectionResponse)
async def restore_section_version(
    section_id: uuid.UUID,
    version_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> SectionResponse:
    service = SectionService(db)
    section = await service.restore_version(
        project_id=project.id,
        section_id=section_id,
        version_id=version_id,
        user_id=current_user.id,
    )
    return SectionResponse.model_validate(section)

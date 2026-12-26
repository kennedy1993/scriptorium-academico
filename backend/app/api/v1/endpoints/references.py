import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_authorized_project, get_current_user
from app.db.session import get_db_session
from app.models.project import AcademicProject
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.reference import ReferenceCreate, ReferenceResponse, ReferenceUpdate
from app.services.reference_service import ReferenceService

router = APIRouter(prefix="/projects/{project_id}/references", tags=["Referencias"])


@router.get("", response_model=list[ReferenceResponse])
async def list_references(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    search: Annotated[str | None, Query(max_length=120)] = None,
    validated_only: Annotated[bool | None, Query()] = None,
) -> list[ReferenceResponse]:
    service = ReferenceService(db)
    return await service.list_references(
        project.id,
        search=search,
        validated_only=validated_only,
    )


@router.post("", response_model=ReferenceResponse, status_code=status.HTTP_201_CREATED)
async def create_reference(
    payload: ReferenceCreate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ReferenceResponse:
    service = ReferenceService(db)
    return await service.create_reference(
        project_id=project.id,
        user_id=current_user.id,
        payload=payload,
    )


@router.patch("/{reference_id}", response_model=ReferenceResponse)
async def update_reference(
    reference_id: uuid.UUID,
    payload: ReferenceUpdate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ReferenceResponse:
    service = ReferenceService(db)
    return await service.update_reference(
        project_id=project.id,
        reference_id=reference_id,
        user_id=current_user.id,
        payload=payload,
    )


@router.post("/{reference_id}/validate", response_model=ReferenceResponse)
async def validate_reference(
    reference_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ReferenceResponse:
    service = ReferenceService(db)
    return await service.validate_reference(
        project_id=project.id,
        reference_id=reference_id,
        user_id=current_user.id,
    )


@router.delete("/{reference_id}", response_model=MessageResponse)
async def delete_reference(
    reference_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = ReferenceService(db)
    await service.delete_reference(
        project_id=project.id,
        reference_id=reference_id,
        user_id=current_user.id,
    )
    return MessageResponse(message="Referencia bibliografica removida.")

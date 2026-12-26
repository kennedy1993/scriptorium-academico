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
    ResearchNoteCreate,
    ResearchNoteResponse,
    ResearchNoteUpdate,
)
from app.services.research_service import ResearchService

router = APIRouter(prefix="/projects/{project_id}/notes", tags=["Notas de Pesquisa"])


@router.get("", response_model=list[ResearchNoteResponse])
async def list_notes(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    section_id: Annotated[uuid.UUID | None, Query()] = None,
    note_type: Annotated[str | None, Query()] = None,
) -> list[ResearchNoteResponse]:
    service = ResearchService(db)
    notes = await service.list_notes(
        project.id,
        section_id=section_id,
        note_type=note_type,
    )
    return [ResearchNoteResponse.model_validate(note) for note in notes]


@router.post("", response_model=ResearchNoteResponse, status_code=status.HTTP_201_CREATED)
async def create_note(
    payload: ResearchNoteCreate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResearchNoteResponse:
    service = ResearchService(db)
    note = await service.create_note(
        project_id=project.id,
        author_id=current_user.id,
        payload=payload,
    )
    return ResearchNoteResponse.model_validate(note)


@router.patch("/{note_id}", response_model=ResearchNoteResponse)
async def update_note(
    note_id: uuid.UUID,
    payload: ResearchNoteUpdate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResearchNoteResponse:
    service = ResearchService(db)
    note = await service.update_note(
        project_id=project.id,
        note_id=note_id,
        payload=payload,
    )
    return ResearchNoteResponse.model_validate(note)


@router.delete("/{note_id}", response_model=MessageResponse)
async def delete_note(
    note_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = ResearchService(db)
    await service.delete_note(
        project_id=project.id,
        note_id=note_id,
        user_id=current_user.id,
    )
    return MessageResponse(message="Nota removida com sucesso.")

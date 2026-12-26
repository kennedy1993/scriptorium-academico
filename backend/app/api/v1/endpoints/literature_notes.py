import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_authorized_project, get_current_user
from app.db.session import get_db_session
from app.models.project import AcademicProject
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.literature import (
    LiteratureNoteCreate,
    LiteratureNoteResponse,
    LiteratureNoteUpdate,
    LiteratureReviewCreate,
    LiteratureReviewResponse,
    LiteratureReviewUpdate,
)
from app.services.literature_service import LiteratureService

router = APIRouter(prefix="/projects/{project_id}", tags=["Fichamentos e Revisao"])


@router.get("/literature-notes", response_model=list[LiteratureNoteResponse])
async def list_literature_notes(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    search: Annotated[str | None, Query(max_length=120)] = None,
    approval_status: Annotated[str | None, Query()] = None,
    document_id: Annotated[uuid.UUID | None, Query()] = None,
) -> list[LiteratureNoteResponse]:
    service = LiteratureService(db)
    notes = await service.list_notes(
        project.id,
        search=search,
        approval_status=approval_status,
        document_id=document_id,
    )
    return [LiteratureNoteResponse.model_validate(n) for n in notes]


@router.post(
    "/literature-notes",
    response_model=LiteratureNoteResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_literature_note(
    payload: LiteratureNoteCreate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> LiteratureNoteResponse:
    service = LiteratureService(db)
    note = await service.create_note(
        project_id=project.id,
        user_id=current_user.id,
        payload=payload,
    )
    return LiteratureNoteResponse.model_validate(note)


@router.get("/literature-notes/{note_id}", response_model=LiteratureNoteResponse)
async def get_literature_note(
    note_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> LiteratureNoteResponse:
    service = LiteratureService(db)
    note = await service.get_note(project.id, note_id)
    return LiteratureNoteResponse.model_validate(note)


@router.patch("/literature-notes/{note_id}", response_model=LiteratureNoteResponse)
async def update_literature_note(
    note_id: uuid.UUID,
    payload: LiteratureNoteUpdate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> LiteratureNoteResponse:
    service = LiteratureService(db)
    note = await service.update_note(
        project_id=project.id,
        note_id=note_id,
        user_id=current_user.id,
        payload=payload,
    )
    return LiteratureNoteResponse.model_validate(note)


@router.post("/literature-notes/{note_id}/approve", response_model=LiteratureNoteResponse)
async def approve_literature_note(
    note_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> LiteratureNoteResponse:
    service = LiteratureService(db)
    note = await service.approve_note(
        project_id=project.id,
        note_id=note_id,
        user_id=current_user.id,
    )
    return LiteratureNoteResponse.model_validate(note)


@router.delete("/literature-notes/{note_id}", response_model=MessageResponse)
async def delete_literature_note(
    note_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = LiteratureService(db)
    await service.delete_note(
        project_id=project.id,
        note_id=note_id,
        user_id=current_user.id,
    )
    return MessageResponse(message="Fichamento removido com sucesso.")


# --- Revisoes de Literatura (Sinteses Comparativas) ---


@router.get("/literature-reviews", response_model=list[LiteratureReviewResponse])
async def list_literature_reviews(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[LiteratureReviewResponse]:
    service = LiteratureService(db)
    reviews = await service.list_reviews(project.id)
    return [LiteratureReviewResponse.model_validate(r) for r in reviews]


@router.post(
    "/literature-reviews",
    response_model=LiteratureReviewResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_literature_review(
    payload: LiteratureReviewCreate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> LiteratureReviewResponse:
    service = LiteratureService(db)
    review = await service.create_review(
        project_id=project.id,
        user_id=current_user.id,
        payload=payload,
    )
    return LiteratureReviewResponse.model_validate(review)


@router.patch("/literature-reviews/{review_id}", response_model=LiteratureReviewResponse)
async def update_literature_review(
    review_id: uuid.UUID,
    payload: LiteratureReviewUpdate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> LiteratureReviewResponse:
    service = LiteratureService(db)
    review = await service.update_review(
        project_id=project.id,
        review_id=review_id,
        payload=payload,
    )
    return LiteratureReviewResponse.model_validate(review)


@router.delete("/literature-reviews/{review_id}", response_model=MessageResponse)
async def delete_literature_review(
    review_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = LiteratureService(db)
    await service.delete_review(project_id=project.id, review_id=review_id)
    return MessageResponse(message="Revisao de literatura removida.")

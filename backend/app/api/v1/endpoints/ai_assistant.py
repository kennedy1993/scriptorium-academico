import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_authorized_project, get_current_user
from app.core.rate_limit import expensive_rate_limit_dependency
from app.db.session import get_db_session
from app.models.project import AcademicProject
from app.models.user import User
from app.schemas.ai import (
    AIConversationCreate,
    AIConversationResponse,
    AIInteractionDecisionRequest,
    AIInteractionLogResponse,
    AIMessageCreate,
    AIMessageResponse,
    AssistLiteratureNoteRequest,
    IndexDocumentsRequest,
    IndexDocumentsResponse,
)
from app.schemas.common import MessageResponse
from app.schemas.literature import LiteratureNoteResponse
from app.services.ai_service import AIAssistantService

router = APIRouter(prefix="/projects/{project_id}/ai", tags=["Assistente de IA e RAG"])


@router.post("/index-documents", response_model=IndexDocumentsResponse)
async def index_project_documents(
    payload: IndexDocumentsRequest,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> IndexDocumentsResponse:
    service = AIAssistantService(db)
    return await service.index_project_documents(
        project=project,
        user_id=current_user.id,
        payload=payload,
    )


@router.get("/conversations", response_model=list[AIConversationResponse])
async def list_conversations(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AIConversationResponse]:
    service = AIAssistantService(db)
    items = await service.list_conversations(project.id)
    return [AIConversationResponse.model_validate(item) for item in items]


@router.post(
    "/conversations",
    response_model=AIConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation(
    payload: AIConversationCreate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> AIConversationResponse:
    service = AIAssistantService(db)
    conv = await service.create_conversation(
        project=project,
        user_id=current_user.id,
        payload=payload,
    )
    return AIConversationResponse.model_validate(conv)


@router.delete("/conversations/{conversation_id}", response_model=MessageResponse)
async def delete_conversation(
    conversation_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = AIAssistantService(db)
    await service.delete_conversation(
        project_id=project.id,
        conversation_id=conversation_id,
    )
    return MessageResponse(message="Conversa removida.")


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[AIMessageResponse],
)
async def list_messages(
    conversation_id: uuid.UUID,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AIMessageResponse]:
    service = AIAssistantService(db)
    msgs = await service.list_messages(
        project_id=project.id,
        conversation_id=conversation_id,
    )
    return [AIMessageResponse.model_validate(m) for m in msgs]


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=AIMessageResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(expensive_rate_limit_dependency)],
)
async def send_message(
    conversation_id: uuid.UUID,
    payload: AIMessageCreate,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> AIMessageResponse:
    service = AIAssistantService(db)
    return await service.send_message(
        project=project,
        conversation_id=conversation_id,
        user_id=current_user.id,
        payload=payload,
    )


@router.get("/interactions", response_model=list[AIInteractionLogResponse])
async def list_interactions(
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AIInteractionLogResponse]:
    service = AIAssistantService(db)
    logs = await service.list_interactions(project.id)
    return [AIInteractionLogResponse.model_validate(log) for log in logs]


@router.post(
    "/interactions/{interaction_id}/decision",
    response_model=AIInteractionLogResponse,
)
async def decide_interaction(
    interaction_id: uuid.UUID,
    payload: AIInteractionDecisionRequest,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> AIInteractionLogResponse:
    service = AIAssistantService(db)
    log = await service.decide_interaction(
        project=project,
        interaction_id=interaction_id,
        user_id=current_user.id,
        payload=payload,
    )
    return AIInteractionLogResponse.model_validate(log)


@router.post(
    "/assist-literature-note",
    response_model=LiteratureNoteResponse,
    status_code=status.HTTP_201_CREATED,
)
async def assist_literature_note(
    payload: AssistLiteratureNoteRequest,
    project: Annotated[AcademicProject, Depends(get_authorized_project)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> LiteratureNoteResponse:
    service = AIAssistantService(db)
    note = await service.assist_literature_note(
        project=project,
        user_id=current_user.id,
        payload=payload,
    )
    return LiteratureNoteResponse.model_validate(note)

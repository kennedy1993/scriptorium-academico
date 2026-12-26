import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.providers.ollama_provider import OllamaProvider
from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.ai import (
    AIProviderCreate,
    AIProviderResponse,
    AIProviderTestResponse,
    AIProviderUpdate,
)
from app.schemas.common import MessageResponse
from app.services.ai_service import AIProviderService

router = APIRouter(prefix="/ai/providers", tags=["Provedores de IA"])


@router.get("/ollama/models")
async def list_ollama_models(
    _current_user: Annotated[User, Depends(get_current_user)],
    base_url: Annotated[str | None, Query()] = None,
) -> list[dict[str, object]]:
    settings = get_settings()
    return await OllamaProvider.list_installed_models(
        base_url=base_url or settings.default_ollama_base_url
    )


@router.get("", response_model=list[AIProviderResponse])
async def list_ai_providers(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AIProviderResponse]:
    service = AIProviderService(db)
    return await service.list_providers(current_user.id)


@router.post("", response_model=AIProviderResponse, status_code=status.HTTP_201_CREATED)
async def create_ai_provider(
    payload: AIProviderCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> AIProviderResponse:
    service = AIProviderService(db)
    return await service.create_provider(user_id=current_user.id, payload=payload)


@router.patch("/{provider_id}", response_model=AIProviderResponse)
async def update_ai_provider(
    provider_id: uuid.UUID,
    payload: AIProviderUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> AIProviderResponse:
    service = AIProviderService(db)
    return await service.update_provider(
        user_id=current_user.id,
        provider_id=provider_id,
        payload=payload,
    )


@router.post("/{provider_id}/test", response_model=AIProviderTestResponse)
async def test_ai_provider(
    provider_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> AIProviderTestResponse:
    service = AIProviderService(db)
    return await service.test_provider(user_id=current_user.id, provider_id=provider_id)


@router.delete("/{provider_id}", response_model=MessageResponse)
async def delete_ai_provider(
    provider_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    service = AIProviderService(db)
    await service.delete_provider(user_id=current_user.id, provider_id=provider_id)
    return MessageResponse(message="Provedor de IA removido.")

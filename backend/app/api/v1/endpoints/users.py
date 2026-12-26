from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    AuthenticatedContext,
    RequestContext,
    get_authenticated_context,
    get_request_context,
)
from app.db.session import get_db_session
from app.schemas.auth import ChangePasswordRequest
from app.schemas.common import MessageResponse
from app.schemas.user import UserResponse, UserUpdate
from app.services.auth_service import AuthService
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Usuarios"])


@router.get("/me", response_model=UserResponse)
async def get_me(
    auth: Annotated[AuthenticatedContext, Depends(get_authenticated_context)],
) -> UserResponse:
    return UserResponse.model_validate(auth.user)


@router.patch("/me", response_model=UserResponse)
async def update_me(
    payload: UserUpdate,
    auth: Annotated[AuthenticatedContext, Depends(get_authenticated_context)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> UserResponse:
    service = UserService(db)
    updated_user = await service.update_profile(
        user=auth.user,
        payload=payload,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    return UserResponse.model_validate(updated_user)


@router.post("/me/change-password", response_model=MessageResponse)
async def change_password(
    payload: ChangePasswordRequest,
    auth: Annotated[AuthenticatedContext, Depends(get_authenticated_context)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> MessageResponse:
    service = AuthService(db)
    await service.change_password(
        user=auth.user,
        current_session_id=auth.session_id,
        payload=payload,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    return MessageResponse(
        message="Senha alterada com sucesso. Outras sessoes ativas foram encerradas."
    )

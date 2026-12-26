import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    AuthenticatedContext,
    RequestContext,
    get_authenticated_context,
    get_request_context,
)
from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limit_dependency
from app.db.session import get_db_session
from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    SessionResponse,
    TokenResponse,
)
from app.schemas.common import MessageResponse
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Autenticacao"])


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_expire_days * 86400,
        path=f"{settings.api_v1_prefix}/auth",
    )


def _clear_refresh_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path=f"{settings.api_v1_prefix}/auth",
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(auth_rate_limit_dependency)],
)
async def register(
    payload: RegisterRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> AuthResponse:
    service = AuthService(db)
    result = await service.register(
        payload,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    _set_refresh_cookie(response, result.refresh_token)
    return AuthResponse(
        user=UserResponse.model_validate(result.user),
        token=TokenResponse(
            access_token=result.access_token,
            expires_in=result.expires_in,
        ),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    dependencies=[Depends(auth_rate_limit_dependency)],
)
async def login(
    payload: LoginRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> AuthResponse:
    service = AuthService(db)
    result = await service.login(
        payload,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    _set_refresh_cookie(response, result.refresh_token)
    return AuthResponse(
        user=UserResponse.model_validate(result.user),
        token=TokenResponse(
            access_token=result.access_token,
            expires_in=result.expires_in,
        ),
    )


@router.post(
    "/refresh",
    response_model=AuthResponse,
    dependencies=[Depends(auth_rate_limit_dependency)],
)
async def refresh_session(
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> AuthResponse:
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    service = AuthService(db)
    result = await service.refresh(
        raw_refresh,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    _set_refresh_cookie(response, result.refresh_token)
    return AuthResponse(
        user=UserResponse.model_validate(result.user),
        token=TokenResponse(
            access_token=result.access_token,
            expires_in=result.expires_in,
        ),
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    response: Response,
    auth: Annotated[AuthenticatedContext, Depends(get_authenticated_context)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> MessageResponse:
    service = AuthService(db)
    await service.logout(
        user_id=auth.user.id,
        session_id=auth.session_id,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    _clear_refresh_cookie(response)
    return MessageResponse(message="Sessao encerrada com sucesso.")


@router.post("/logout-all", response_model=MessageResponse)
async def logout_all(
    response: Response,
    auth: Annotated[AuthenticatedContext, Depends(get_authenticated_context)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> MessageResponse:
    service = AuthService(db)
    await service.logout_all(
        user_id=auth.user.id,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    _clear_refresh_cookie(response)
    return MessageResponse(message="Todas as sessoes foram encerradas com sucesso.")


@router.get("/sessions", response_model=list[SessionResponse])
async def list_sessions(
    auth: Annotated[AuthenticatedContext, Depends(get_authenticated_context)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[SessionResponse]:
    service = AuthService(db)
    sessions = await service.list_sessions(auth.user.id, auth.session_id)
    return [
        SessionResponse(
            id=sess.id,
            ip_address=sess.ip_address,
            user_agent=sess.user_agent,
            created_at=sess.created_at,
            expires_at=sess.expires_at,
            is_current=is_current,
        )
        for sess, is_current in sessions
    ]


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
async def revoke_session(
    session_id: uuid.UUID,
    auth: Annotated[AuthenticatedContext, Depends(get_authenticated_context)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> MessageResponse:
    service = AuthService(db)
    await service.revoke_session(
        user_id=auth.user.id,
        target_session_id=session_id,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    return MessageResponse(message="Sessao revogada com sucesso.")


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    dependencies=[Depends(auth_rate_limit_dependency)],
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> MessageResponse:
    service = AuthService(db)
    await service.forgot_password(
        payload.email,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    return MessageResponse(
        message="Se o e-mail estiver cadastrado, voce recebera instrucoes para redefinir sua senha."
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    dependencies=[Depends(auth_rate_limit_dependency)],
)
async def reset_password(
    payload: ResetPasswordRequest,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    req_ctx: Annotated[RequestContext, Depends(get_request_context)],
) -> MessageResponse:
    service = AuthService(db)
    await service.reset_password(
        payload,
        ip_address=req_ctx.ip_address,
        user_agent=req_ctx.user_agent,
    )
    return MessageResponse(message="Senha redefinida com sucesso. Faca login com a nova senha.")

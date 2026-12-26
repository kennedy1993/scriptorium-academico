import uuid
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, NotFoundError
from app.core.rate_limit import get_client_ip
from app.core.security import decode_access_token
from app.db.session import get_db_session
from app.models.project import AcademicProject
from app.models.user import User
from app.repositories.project_repository import ProjectRepository
from app.repositories.user_repository import UserRepository, UserSessionRepository

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(slots=True)
class RequestContext:
    ip_address: str
    user_agent: str | None


@dataclass(slots=True)
class AuthenticatedContext:
    user: User
    session_id: uuid.UUID


def get_request_context(request: Request) -> RequestContext:
    return RequestContext(
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )


async def get_authenticated_context(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> AuthenticatedContext:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError("Autenticacao obrigatoria.")

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(str(payload["sub"]))
        session_id = uuid.UUID(str(payload["sid"]))
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise AuthenticationError("Token de acesso invalido ou expirado.") from exc

    session_repo = UserSessionRepository(db)
    user_session = await session_repo.get_user_session(session_id, user_id)
    if user_session is None or not user_session.is_valid:
        raise AuthenticationError("Sessao expirada ou revogada. Faca login novamente.")

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id_with_profile(user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("Conta inativa ou nao encontrada.")

    return AuthenticatedContext(user=user, session_id=session_id)


async def get_current_user(
    auth: Annotated[AuthenticatedContext, Depends(get_authenticated_context)],
) -> User:
    return auth.user


async def get_authorized_project(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> AcademicProject:
    """Garante isolamento rigoroso: apenas o proprietario acessa o projeto e seus recursos."""
    repo = ProjectRepository(db)
    project = await repo.get_owned_project(project_id, current_user.id)
    if project is None:
        raise NotFoundError("Projeto academico nao encontrado.")
    return project

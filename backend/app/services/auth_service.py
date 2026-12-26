import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.email import EmailSender, get_email_sender
from app.core.exceptions import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    NotFoundError,
)
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    password_needs_rehash,
    verify_password,
)
from app.models.ai import AIProvider
from app.models.user import PasswordResetToken, User, UserProfile, UserSession
from app.repositories.user_repository import (
    PasswordResetRepository,
    UserRepository,
    UserSessionRepository,
)
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.services.audit_service import AuditService


@dataclass(slots=True)
class AuthSessionResult:
    user: User
    access_token: str
    expires_in: int
    refresh_token: str
    session_id: uuid.UUID


class AuthService:
    def __init__(
        self,
        session: AsyncSession,
        email_sender: EmailSender | None = None,
    ) -> None:
        self.db = session
        self.user_repo = UserRepository(session)
        self.session_repo = UserSessionRepository(session)
        self.reset_repo = PasswordResetRepository(session)
        self.audit = AuditService(session)
        self.email_sender = email_sender or get_email_sender()
        self.settings = get_settings()

    async def _issue_session(
        self,
        user: User,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuthSessionResult:
        raw_refresh = generate_opaque_token(48)
        refresh_hash = hash_token(raw_refresh)
        expires_at = datetime.now(UTC) + timedelta(days=self.settings.refresh_token_expire_days)

        user_session = UserSession(
            user_id=user.id,
            refresh_token_hash=refresh_hash,
            ip_address=ip_address,
            user_agent=user_agent[:512] if user_agent else None,
            expires_at=expires_at,
        )
        self.session_repo.add(user_session)
        await self.db.flush()

        access_token, expires_in = create_access_token(
            subject=user.id,
            session_id=user_session.id,
        )
        return AuthSessionResult(
            user=user,
            access_token=access_token,
            expires_in=expires_in,
            refresh_token=raw_refresh,
            session_id=user_session.id,
        )

    async def register(
        self,
        payload: RegisterRequest,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuthSessionResult:
        normalized_email = payload.email.strip().lower()
        existing = await self.user_repo.get_by_email(normalized_email)
        if existing is not None:
            raise ConflictError("Ja existe uma conta cadastrada com este e-mail.")

        user = User(
            email=normalized_email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name.strip(),
            is_active=True,
            last_login_at=datetime.now(UTC),
        )
        self.user_repo.add(user)
        await self.db.flush()

        profile = UserProfile(
            user_id=user.id,
            institution=payload.institution.strip() if payload.institution else None,
            academic_degree=payload.academic_degree.strip() if payload.academic_degree else None,
        )
        self.user_repo.add_profile(profile)
        user.profile = profile

        if self.settings.default_ollama_enabled and not self.settings.is_testing:
            self.db.add(
                AIProvider(
                    user_id=user.id,
                    name=f"Ollama Local ({self.settings.default_ollama_model})",
                    provider_type="OLLAMA",
                    model_name=self.settings.default_ollama_model,
                    embedding_model_name=self.settings.default_ollama_embedding_model,
                    base_url=self.settings.default_ollama_base_url,
                    is_active=True,
                    is_default=True,
                )
            )

        result = await self._issue_session(
            user,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        self.audit.record(
            entity_type="User",
            entity_id=user.id,
            user_id=user.id,
            action="USER_REGISTERED",
            new_values={"email": user.email, "full_name": user.full_name},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.db.commit()
        return result

    async def login(
        self,
        payload: LoginRequest,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuthSessionResult:
        normalized_email = payload.email.strip().lower()
        user = await self.user_repo.get_by_email(normalized_email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise AuthenticationError("E-mail ou senha invalidos.")
        if not user.is_active:
            raise AuthenticationError("Esta conta esta desativada.")

        if password_needs_rehash(user.password_hash):
            user.password_hash = hash_password(payload.password)

        user.last_login_at = datetime.now(UTC)
        result = await self._issue_session(
            user,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        self.audit.record(
            entity_type="UserSession",
            entity_id=result.session_id,
            user_id=user.id,
            action="USER_LOGIN",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.db.commit()
        return result

    async def refresh(
        self,
        raw_refresh_token: str | None,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuthSessionResult:
        if not raw_refresh_token:
            raise AuthenticationError("Sessao ausente ou expirada. Faca login novamente.")

        token_hash = hash_token(raw_refresh_token)
        existing_session = await self.session_repo.get_by_refresh_hash(token_hash)
        if existing_session is None:
            raise AuthenticationError("Token de atualizacao invalido.")

        if existing_session.revoked_at is not None:
            # Possivel tentativa de reuso de refresh token comprometido: revoga todas as sessoes
            await self.session_repo.revoke_all_for_user(existing_session.user_id)
            self.audit.record(
                entity_type="UserSession",
                entity_id=existing_session.id,
                user_id=existing_session.user_id,
                action="REFRESH_TOKEN_REUSE_DETECTED",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            await self.db.commit()
            raise AuthenticationError(
                "Sessao revogada por medida de seguranca. Faca login novamente."
            )

        if existing_session.expires_at <= datetime.now(UTC):
            existing_session.revoked_at = datetime.now(UTC)
            await self.db.commit()
            raise AuthenticationError("Sessao expirada. Faca login novamente.")

        user = await self.user_repo.get_by_id_with_profile(existing_session.user_id)
        if user is None or not user.is_active:
            raise AuthenticationError("Usuario inativo ou nao encontrado.")

        # Rotacao atomica: revoga sessao antiga e cria nova
        existing_session.revoked_at = datetime.now(UTC)
        new_session = await self._issue_session(
            user,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.db.commit()
        return new_session

    async def logout(
        self,
        *,
        user_id: uuid.UUID,
        session_id: uuid.UUID,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        user_session = await self.session_repo.get_user_session(session_id, user_id)
        if user_session and user_session.revoked_at is None:
            user_session.revoked_at = datetime.now(UTC)
            self.audit.record(
                entity_type="UserSession",
                entity_id=session_id,
                user_id=user_id,
                action="USER_LOGOUT",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            await self.db.commit()

    async def logout_all(
        self,
        *,
        user_id: uuid.UUID,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> int:
        revoked_count = await self.session_repo.revoke_all_for_user(user_id)
        self.audit.record(
            entity_type="User",
            entity_id=user_id,
            user_id=user_id,
            action="USER_LOGOUT_ALL",
            new_values={"revoked_sessions": revoked_count},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.db.commit()
        return revoked_count

    async def list_sessions(
        self, user_id: uuid.UUID, current_session_id: uuid.UUID
    ) -> list[tuple[UserSession, bool]]:
        sessions = await self.session_repo.list_active_by_user(user_id)
        return [(sess, sess.id == current_session_id) for sess in sessions]

    async def revoke_session(
        self,
        *,
        user_id: uuid.UUID,
        target_session_id: uuid.UUID,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        target = await self.session_repo.get_user_session(target_session_id, user_id)
        if target is None:
            raise NotFoundError("Sessao nao encontrada.")
        if target.revoked_at is None:
            target.revoked_at = datetime.now(UTC)
            self.audit.record(
                entity_type="UserSession",
                entity_id=target_session_id,
                user_id=user_id,
                action="SESSION_REVOKED",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            await self.db.commit()

    async def forgot_password(
        self,
        email: str,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        normalized_email = email.strip().lower()
        user = await self.user_repo.get_by_email(normalized_email)
        if user is None or not user.is_active:
            # Resposta silenciosa para evitar enumeracao de contas
            return

        await self.reset_repo.invalidate_active_for_user(user.id)
        raw_token = generate_opaque_token(32)
        reset_entry = PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(UTC)
            + timedelta(minutes=self.settings.password_reset_expire_minutes),
        )
        self.reset_repo.add(reset_entry)

        self.audit.record(
            entity_type="User",
            entity_id=user.id,
            user_id=user.id,
            action="PASSWORD_RESET_REQUESTED",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.db.commit()

        reset_link = f"{self.settings.frontend_url}/redefinir-senha?token={raw_token}"
        body = (
            f"Ola, {user.full_name}.\n\n"
            "Recebemos uma solicitacao para redefinir a senha da sua conta no Scriptorium.\n"
            f"Acesse o link abaixo (valido por {self.settings.password_reset_expire_minutes} minutos):\n\n"
            f"{reset_link}\n\n"
            f"Token de redefinicao: {raw_token}\n\n"
            "Se voce nao solicitou esta alteracao, ignore esta mensagem."
        )
        await self.email_sender.send(
            to_email=user.email,
            subject="Redefinicao de senha - Scriptorium",
            body=body,
        )

    async def reset_password(
        self,
        payload: ResetPasswordRequest,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        token_hash = hash_token(payload.token.strip())
        reset_entry = await self.reset_repo.get_by_token_hash(token_hash)
        if reset_entry is None or not reset_entry.is_usable:
            raise BadRequestError("Token de redefinicao invalido ou expirado.")

        user = await self.user_repo.get_by_id_with_profile(reset_entry.user_id)
        if user is None or not user.is_active:
            raise BadRequestError("Conta associada nao encontrada ou inativa.")

        user.password_hash = hash_password(payload.new_password)
        reset_entry.used_at = datetime.now(UTC)
        await self.session_repo.revoke_all_for_user(user.id)

        self.audit.record(
            entity_type="User",
            entity_id=user.id,
            user_id=user.id,
            action="PASSWORD_RESET_COMPLETED",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.db.commit()

    async def change_password(
        self,
        *,
        user: User,
        current_session_id: uuid.UUID,
        payload: ChangePasswordRequest,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        if not verify_password(payload.current_password, user.password_hash):
            raise BadRequestError("A senha atual informada esta incorreta.")
        if verify_password(payload.new_password, user.password_hash):
            raise BadRequestError("A nova senha deve ser diferente da senha atual.")

        user.password_hash = hash_password(payload.new_password)
        await self.session_repo.revoke_all_for_user(
            user.id,
            except_session_id=current_session_id,
        )

        self.audit.record(
            entity_type="User",
            entity_id=user.id,
            user_id=user.id,
            action="PASSWORD_CHANGED",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.db.commit()

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserProfile
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserUpdate
from app.services.audit_service import AuditService


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.db = session
        self.user_repo = UserRepository(session)
        self.audit = AuditService(session)

    async def update_profile(
        self,
        *,
        user: User,
        payload: UserUpdate,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> User:
        old_snapshot: dict[str, object] = {"full_name": user.full_name}
        new_snapshot: dict[str, object] = {}

        if payload.full_name is not None:
            cleaned_name = payload.full_name.strip()
            if cleaned_name != user.full_name:
                user.full_name = cleaned_name
                new_snapshot["full_name"] = cleaned_name

        if payload.profile is not None:
            if user.profile is None:
                user.profile = UserProfile(user_id=user.id)
                self.user_repo.add_profile(user.profile)

            update_data = payload.profile.model_dump(exclude_unset=True)
            for field_name, field_value in update_data.items():
                old_snapshot[field_name] = getattr(user.profile, field_name)
                cleaned = field_value.strip() if isinstance(field_value, str) else field_value
                cleaned = cleaned if cleaned != "" else None
                setattr(user.profile, field_name, cleaned)
                new_snapshot[field_name] = cleaned

        if new_snapshot:
            self.audit.record(
                entity_type="UserProfile",
                entity_id=user.id,
                user_id=user.id,
                action="USER_PROFILE_UPDATED",
                old_values=old_snapshot,
                new_values=new_snapshot,
                ip_address=ip_address,
                user_agent=user_agent,
            )
            await self.db.commit()
            reloaded = await self.user_repo.get_by_id_with_profile(user.id)
            if reloaded is not None:
                return reloaded

        return user

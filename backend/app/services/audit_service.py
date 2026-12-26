import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import redact_sensitive
from app.models.audit import AuditLog
from app.repositories.audit_repository import AuditRepository


class AuditService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = AuditRepository(session)

    def record(
        self,
        *,
        entity_type: str,
        action: str,
        user_id: uuid.UUID | None = None,
        project_id: uuid.UUID | None = None,
        entity_id: uuid.UUID | None = None,
        old_values: dict[str, Any] | None = None,
        new_values: dict[str, Any] | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuditLog:
        entry = AuditLog(
            user_id=user_id,
            project_id=project_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            old_values=redact_sensitive(old_values) if old_values else None,
            new_values=redact_sensitive(new_values) if new_values else None,
            ip_address=ip_address,
            user_agent=user_agent[:512] if user_agent else None,
        )
        return self.repo.add(entry)

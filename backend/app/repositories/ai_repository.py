import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from app.models.ai import AIConversation, AIInteractionLog, AIMessage, AIProvider
from app.repositories.base import BaseRepository


class AIProviderRepository(BaseRepository[AIProvider]):
    model = AIProvider

    async def list_by_user(self, user_id: uuid.UUID) -> list[AIProvider]:
        stmt = (
            select(AIProvider)
            .where(AIProvider.user_id == user_id)
            .order_by(AIProvider.is_default.desc(), AIProvider.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_owned(
        self, provider_id: uuid.UUID, user_id: uuid.UUID
    ) -> AIProvider | None:
        stmt = select(AIProvider).where(
            AIProvider.id == provider_id,
            AIProvider.user_id == user_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_default_for_user(self, user_id: uuid.UUID) -> AIProvider | None:
        stmt = (
            select(AIProvider)
            .where(AIProvider.user_id == user_id, AIProvider.is_active.is_(True))
            .order_by(AIProvider.is_default.desc(), AIProvider.created_at.asc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def clear_default_for_user(self, user_id: uuid.UUID) -> None:
        stmt = (
            update(AIProvider)
            .where(AIProvider.user_id == user_id, AIProvider.is_default.is_(True))
            .values(is_default=False)
        )
        await self.session.execute(stmt)


class AIConversationRepository(BaseRepository[AIConversation]):
    model = AIConversation

    async def list_by_project(self, project_id: uuid.UUID) -> list[AIConversation]:
        stmt = (
            select(AIConversation)
            .where(
                AIConversation.project_id == project_id,
                AIConversation.deleted_at.is_(None),
            )
            .order_by(AIConversation.updated_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_in_project(
        self, conversation_id: uuid.UUID, project_id: uuid.UUID
    ) -> AIConversation | None:
        stmt = select(AIConversation).where(
            AIConversation.id == conversation_id,
            AIConversation.project_id == project_id,
            AIConversation.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class AIMessageRepository(BaseRepository[AIMessage]):
    model = AIMessage

    async def list_by_conversation(
        self, conversation_id: uuid.UUID, *, limit: int = 100
    ) -> list[AIMessage]:
        stmt = (
            select(AIMessage)
            .options(selectinload(AIMessage.interaction_log))
            .where(AIMessage.conversation_id == conversation_id)
            .order_by(AIMessage.created_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


class AIInteractionLogRepository(BaseRepository[AIInteractionLog]):
    model = AIInteractionLog

    async def list_by_project(self, project_id: uuid.UUID) -> list[AIInteractionLog]:
        stmt = (
            select(AIInteractionLog)
            .where(AIInteractionLog.project_id == project_id)
            .order_by(AIInteractionLog.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_in_project(
        self, interaction_id: uuid.UUID, project_id: uuid.UUID
    ) -> AIInteractionLog | None:
        stmt = select(AIInteractionLog).where(
            AIInteractionLog.id == interaction_id,
            AIInteractionLog.project_id == project_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

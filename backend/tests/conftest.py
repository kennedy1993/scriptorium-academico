import os
from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

os.environ["ENVIRONMENT"] = "testing"

import app.models  # noqa: F401
from app.core.config import get_settings
from app.core.email import LocalOutboxEmailSender
from app.core.rate_limit import rate_limiter
from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app


@pytest.fixture(scope="session")
def test_database_url() -> str:
    get_settings.cache_clear()
    settings = get_settings()
    return os.environ.get("TEST_DATABASE_URL", settings.database_url)


@pytest.fixture
async def db_session(test_database_url: str) -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(test_database_url, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.execute(
            text(
                "TRUNCATE TABLE exported_documents, ai_interaction_logs, ai_messages, ai_conversations, ai_providers, "
                "literature_reviews, literature_notes, citations, "
                "academic_references, document_chunks, document_metadata, academic_documents, "
                "research_notes, research_tasks, research_objectives, "
                "research_methodologies, section_versions, project_sections, project_settings, "
                "academic_projects, audit_logs, password_reset_tokens, user_sessions, "
                "user_profiles, users RESTART IDENTITY CASCADE"
            )
        )
    await engine.dispose()


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    LocalOutboxEmailSender.outbox.clear()
    rate_limiter.reset()
    app = create_app()

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db_session] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client

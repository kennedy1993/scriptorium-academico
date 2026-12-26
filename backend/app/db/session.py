from collections.abc import AsyncGenerator
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings


def prepare_asyncpg_url_and_connect_args(
    raw_url: str, *, force_ssl: bool = False
) -> tuple[str, dict[str, Any]]:
    """Normaliza URLs PostgreSQL (incluindo Azure Flexible Server ?sslmode=require) para asyncpg."""
    normalized = raw_url.strip()
    if normalized.startswith("postgres://"):
        normalized = "postgresql+asyncpg://" + normalized[len("postgres://") :]
    elif normalized.startswith("postgresql://"):
        normalized = "postgresql+asyncpg://" + normalized[len("postgresql://") :]

    parts = urlsplit(normalized)
    query_pairs = parse_qsl(parts.query, keep_blank_values=True)
    connect_args: dict[str, Any] = {}
    filtered_query: list[tuple[str, str]] = []

    ssl_requested = force_ssl
    for key, value in query_pairs:
        lower_key = key.lower()
        if lower_key == "sslmode":
            if value.lower() in {"require", "verify-ca", "verify-full"}:
                ssl_requested = True
            continue
        if lower_key == "ssl":
            if value.lower() in {"true", "1", "require"}:
                ssl_requested = True
            continue
        filtered_query.append((key, value))

    if ssl_requested:
        connect_args["ssl"] = "require"

    clean_url = urlunsplit(
        (parts.scheme, parts.netloc, parts.path, urlencode(filtered_query), parts.fragment)
    )
    return clean_url, connect_args


def build_engine(database_url: str | None = None) -> AsyncEngine:
    settings = get_settings()
    clean_url, connect_args = prepare_asyncpg_url_and_connect_args(
        database_url or settings.database_url,
        force_ssl=settings.db_ssl_require,
    )
    return create_async_engine(
        clean_url,
        echo=settings.db_echo,
        pool_pre_ping=True,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        connect_args=connect_args,
    )


engine = build_engine()

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise

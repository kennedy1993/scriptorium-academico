from app.db.session import prepare_asyncpg_url_and_connect_args


def test_prepare_asyncpg_url_handles_azure_sslmode_require() -> None:
    azure_url = "postgresql://adminuser:secret@myserver.postgres.database.azure.com:5432/scriptorium_db?sslmode=require"
    clean_url, connect_args = prepare_asyncpg_url_and_connect_args(azure_url)

    assert clean_url.startswith("postgresql+asyncpg://")
    assert "sslmode" not in clean_url
    assert connect_args == {"ssl": "require"}


def test_prepare_asyncpg_url_preserves_local_non_ssl() -> None:
    local_url = "postgresql+asyncpg://scriptorium:pass@localhost:5440/scriptorium_db"
    clean_url, connect_args = prepare_asyncpg_url_and_connect_args(local_url)

    assert clean_url == local_url
    assert connect_args == {}

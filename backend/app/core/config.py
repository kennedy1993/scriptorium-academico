from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    environment: Literal["development", "testing", "production"] = "development"
    app_name: str = "Scriptorium API"
    app_version: str = "0.2.0"
    api_v1_prefix: str = "/api/v1"

    database_url: str = Field(
        default="postgresql+asyncpg://scriptorium:scriptorium_dev_password@localhost:5433/scriptorium_db"
    )
    db_ssl_require: bool = False
    db_echo: bool = False
    db_pool_size: int = 10
    db_max_overflow: int = 20

    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    password_reset_expire_minutes: int = 30

    encryption_key: str = Field(min_length=32)

    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    refresh_cookie_name: str = "scriptorium_refresh_token"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    frontend_url: str = "http://localhost:5173"

    rate_limit_auth_per_minute: int = 20
    rate_limit_default_per_minute: int = 120

    storage_backend: Literal["local", "azure_blob"] = "local"
    storage_dir: str = "./storage"
    azure_storage_connection_string: str = ""
    azure_storage_container: str = "scriptorium-files"
    max_upload_size_mb: int = 50

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "noreply@scriptorium.local"

    default_ollama_enabled: bool = False
    default_ollama_base_url: str = "http://host.docker.internal:11434"
    default_ollama_model: str = "qwen3.5:2b"
    default_ollama_embedding_model: str = "qwen3-embedding:0.6b"

    @field_validator("cors_origins")
    @classmethod
    def validate_cors(cls, value: str) -> str:
        return value.strip()

    def validate_production_readiness(self) -> None:
        if not self.is_production:
            return
        if "CHANGE_ME" in self.jwt_secret_key or "dev-jwt-secret" in self.jwt_secret_key:
            raise ValueError("JWT_SECRET_KEY insegura detectada em ambiente de producao.")
        if "CHANGE_ME" in self.encryption_key:
            raise ValueError("ENCRYPTION_KEY insegura detectada em ambiente de producao.")
        if not self.cookie_secure:
            raise ValueError("COOKIE_SECURE deve ser true em ambiente de producao (HTTPS).")

    @property
    def cors_origins_list(self) -> list[str]:
        if not self.cors_origins:
            return []
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def is_testing(self) -> bool:
        return self.environment == "testing"


@lru_cache
def get_settings() -> Settings:
    return Settings()

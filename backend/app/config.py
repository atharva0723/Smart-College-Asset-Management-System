from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.password_hash import is_supported_password_hash

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    admin_id: str = Field(validation_alias="ADMIN_ID")
    admin_password_hash: str = Field(
        validation_alias="ADMIN_PASSWORD_HASH", min_length=20
    )
    session_secret: str = Field(validation_alias="SESSION_SECRET", min_length=32)
    public_app_url: str = Field(
        default="http://localhost:5173", validation_alias="PUBLIC_APP_URL"
    )
    cookie_secure: bool = Field(default=False, validation_alias="COOKIE_SECURE")
    cors_origins: list[str] = Field(
        default=["http://localhost:5173"], validation_alias="CORS_ORIGINS"
    )
    database_url: str | None = Field(default=None, validation_alias="DATABASE_URL")

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("admin_password_hash")
    @classmethod
    def password_hash_must_be_supported(cls, value: str) -> str:
        if not is_supported_password_hash(value):
            raise ValueError("ADMIN_PASSWORD_HASH must be a supported scrypt hash.")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()

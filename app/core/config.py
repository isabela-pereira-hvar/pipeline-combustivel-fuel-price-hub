from __future__ import annotations

from functools import lru_cache
from urllib.parse import quote, unquote

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações da API carregadas via variáveis de ambiente."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Fuel Price Hub API"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"

    DATABASE_URL: str = "mysql+aiomysql://airflow_app:password@localhost:3307/db_combustivel"
    REDIS_URL: str = "redis://localhost:6379/0"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def encode_database_password(cls, value: str) -> str:
        """Codifica caracteres especiais (ex.: '@') na senha da DATABASE_URL."""
        if "://" not in value or "@" not in value:
            return value
        scheme, rest = value.split("://", 1)
        userinfo, hostpart = rest.rsplit("@", 1)
        if ":" not in userinfo:
            return value
        user, password = userinfo.split(":", 1)
        encoded_password = quote(unquote(password), safe="")
        return f"{scheme}://{user}:{encoded_password}@{hostpart}"


@lru_cache
def get_settings() -> Settings:
    """Retorna instância cacheada das configurações."""
    return Settings()

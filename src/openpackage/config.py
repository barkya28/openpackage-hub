"""Application settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "OpenPackage Hub"
    app_env: str = "development"
    database_url: str = "postgresql+asyncpg://openpackage:openpackage@localhost:5432/openpackage"
    redis_url: str = "redis://localhost:6379/0"
    s3_endpoint_url: str = "http://localhost:9000"
    s3_bucket: str = "openpackage-artifacts"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    jwt_issuer: str = "openpackage-hub"
    jwt_access_ttl_seconds: int = 900


@lru_cache
def get_settings() -> Settings:
    return Settings()

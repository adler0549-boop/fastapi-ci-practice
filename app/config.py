from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация приложения."""

    app_title: str = "Кулинарная книга — API"
    app_version: str = "1.0.0"
    database_url: str = "sqlite+aiosqlite:///./cookbook.db"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

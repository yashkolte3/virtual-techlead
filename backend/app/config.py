"""Application configuration via environment variables."""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App ---
    APP_NAME: str = "Virtual TechLead"
    DEV_MODE: bool = True
    SECRET_KEY: str = "change-me-in-production"
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    # --- Database ---
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/virtual_techlead.db"

    # --- LLM ---
    LLM_PROVIDER: Literal["openai", "anthropic", "gemini", "ollama"] = "openai"
    LLM_MODEL: str = "gpt-4o"
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str | None = None
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_TOKENS: int = 4096

    # --- Storage ---
    DATA_DIR: Path = Path("data")
    STORAGE_BACKEND: Literal["local", "s3"] = "local"
    S3_BUCKET: str = ""
    S3_REGION: str = ""

    # --- Analysis ---
    ANALYSIS_BATCH_SIZE: int = 25
    ANALYSIS_MAX_CONCURRENCY: int = 5
    MAX_UPLOAD_SIZE_MB: int = 100

    @property
    def projects_dir(self) -> Path:
        return self.DATA_DIR / "projects"


settings = Settings()

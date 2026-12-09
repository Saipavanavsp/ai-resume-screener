"""Central application settings, loaded from environment variables / .env."""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    # --- LLM ---------------------------------------------------------------
    # "demo" runs fully offline with deterministic heuristics (no API key needed).
    llm_provider: Literal["gemini", "anthropic", "openai", "demo"] = "gemini"
    google_api_key: str | None = None
    gemini_model: str = "gemini-3.6-flash"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-5-5"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    llm_timeout_seconds: int = 60
    max_resume_chars: int = 15_000

    # --- Storage -----------------------------------------------------------
    database_url: str = f"sqlite:///{(ROOT_DIR / 'data' / 'screener.db').as_posix()}"
    upload_dir: Path = ROOT_DIR / "data" / "uploads"
    applicant_dir: Path = ROOT_DIR / "data" / "applicants"
    max_upload_mb: int = 5
    # Load the demo catalogue (60 companies, 200 roles, 20 applicants) on startup if the DB is empty.
    seed_demo_data: bool = False

    # --- Pipeline ----------------------------------------------------------
    max_concurrent_jobs: int = 4

    # --- Integrations (optional) --------------------------------------------
    github_token: str | None = None
    enable_github_research: bool = True
    notion_api_key: str | None = None
    notion_database_id: str | None = None

    # --- API ---------------------------------------------------------------
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def effective_provider(self) -> str:
        """Fall back to demo mode explicitly (and visibly) when no key is configured."""
        keys = {
            "gemini": self.google_api_key,
            "anthropic": self.anthropic_api_key,
            "openai": self.openai_api_key,
        }
        if self.llm_provider == "demo" or not keys.get(self.llm_provider):
            return "demo"
        return self.llm_provider


@lru_cache
def get_settings() -> Settings:
    return Settings()

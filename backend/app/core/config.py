"""Application settings, read from the environment and the repo-root .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    frontend_dist: Path = REPO_ROOT / "frontend" / "dist"
    public_url: str = "http://localhost:8000"
    allowed_hosts: str = "localhost,127.0.0.1"
    dev_mcp_token: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()

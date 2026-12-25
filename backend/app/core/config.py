"""Application settings, read from the environment and the repo-root .env file."""

import os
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

    database_url: SecretStr | None = None
    db_schema: str | None = None  # tests run in a throwaway schema
    # Tried in this order: free tiers first, the paid model last.
    llm_models: str = (
        "groq:openai/gpt-oss-120b,groq:openai/gpt-oss-20b,groq:qwen/qwen3.8-27b,"
        "gemini:gemini-3.1-flash-lite,anthropic:claude-haiku-5-5"
    )
    groq_api_key: SecretStr | None = None
    gemini_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None
    genie_mcp_url: str = ""  # defaults to this server's own /mcp

    session_days: int = 7
    token_days: int = 30  # MCP and eval tokens
    enforce_open_hours: bool = False
    confirmation_ttl_seconds: int = 600
    sim_step_seconds: int = 60
    eval_tokens_per_minute: int = 120  # per caller
    chat_messages_per_minute: int = 15  # per user
    chat_messages_per_hour: int = 300  # everyone together

    @property
    def mcp_url(self) -> str:
        return self.genie_mcp_url or f"http://127.0.0.1:{os.environ.get('PORT', '8000')}/mcp"

    @property
    def sqlalchemy_url(self) -> str | None:
        """The Neon connection string, pointed at the psycopg 3 driver."""
        if self.database_url is None or not self.database_url.get_secret_value():
            return None
        _, _, rest = self.database_url.get_secret_value().partition("://")
        return f"postgresql+psycopg://{rest}"


@lru_cache
def get_settings() -> Settings:
    return Settings()

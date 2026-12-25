"""The language model behind Genie. Only this file knows which provider is used."""

from langchain_core.language_models import BaseChatModel
from langchain_groq import ChatGroq

from app.core.config import Settings
from app.core.errors import DomainError

DEFAULT_MODEL = "openai/gpt-oss-120b"


def build_model(settings: Settings) -> BaseChatModel:
    if settings.llm_provider != "groq":
        raise DomainError("LLM_UNAVAILABLE", "Only the groq provider is set up.", 503)
    if not settings.groq_api_key or not settings.groq_api_key.get_secret_value():
        raise DomainError("LLM_UNAVAILABLE", "GROQ_API_KEY is not set.", 503)
    model = settings.llm_model or DEFAULT_MODEL
    return ChatGroq(
        model=model,
        # Less hidden reasoning means fewer tokens against the per-minute limit.
        reasoning_effort="low" if model.startswith("openai/gpt-oss") else None,
        api_key=settings.groq_api_key,
        temperature=0,
        max_retries=3,  # free-tier rate limits are tight
    )

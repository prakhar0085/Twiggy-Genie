"""The language models behind Genie. Only this file knows which providers are used.

Models are tried in the order of LLM_MODELS. When one is rate limited or fails, the
next takes over. A model whose provider has no API key is left out.
"""

import asyncio
import logging
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from pydantic import SecretStr

from app.core.config import Settings
from app.core.errors import DomainError

logger = logging.getLogger(__name__)

# A provider that never answers must not hold up the chat: the next model takes over.
MODEL_SECONDS = 30


def _groq(model: str, key: SecretStr, retries: int):
    # Less hidden reasoning means fewer tokens against the per-minute limit.
    effort = "low" if model.startswith("openai/gpt-oss") else None
    return ChatGroq(
        model=model, api_key=key, temperature=0, reasoning_effort=effort, max_retries=retries
    )


def _gemini(model: str, key: SecretStr, retries: int):
    return ChatGoogleGenerativeAI(model=model, api_key=key, max_retries=max(retries, 1))


def _claude(model: str, key: SecretStr, retries: int):
    # Claude rejects a temperature here. Thinking is off: tool picking does not need it.
    return ChatAnthropic(
        model=model,
        api_key=key,
        max_tokens=2000,
        thinking={"type": "disabled"},
        max_retries=retries,
    )


PROVIDERS = {
    "groq": (_groq, "groq_api_key"),
    "gemini": (_gemini, "gemini_api_key"),
    "anthropic": (_claude, "anthropic_api_key"),
}


class FallbackModel:
    """Several chat models that behave as one."""

    def __init__(self, models: list[tuple[str, Any]], seconds: float = MODEL_SECONDS) -> None:
        self.models, self.seconds = models, seconds

    @property
    def names(self) -> list[str]:
        return [name for name, _ in self.models]

    def bind_tools(self, tools: list) -> "FallbackModel":
        bound = [(name, model.bind_tools(tools)) for name, model in self.models]
        return FallbackModel(bound, self.seconds)

    async def ainvoke(self, messages: list[BaseMessage]) -> AIMessage:
        messages = [_portable(m) for m in messages]
        failure = None
        for name, model in self.models:
            try:
                async with asyncio.timeout(self.seconds):
                    reply = await model.ainvoke(messages)
            except Exception as error:
                failure = error
                # The type only: provider messages can echo parts of a request.
                logger.warning("Model %s failed (%s), trying the next", name, type(error).__name__)
                continue
            if reply.tool_calls or str(reply.text).strip():
                return reply
            logger.warning("Model %s gave an empty reply, trying the next", name)
        raise DomainError(
            "LLM_UNAVAILABLE", "Every model is busy or unavailable. Try again shortly.", 503
        ) from failure


def _portable(message: BaseMessage) -> BaseMessage:
    """Earlier replies may come from another provider, whose content blocks differ."""
    if isinstance(message, AIMessage) and isinstance(message.content, list):
        return message.model_copy(update={"content": str(message.text)})
    return message


def build_model(settings: Settings) -> FallbackModel:
    chosen = []
    for entry in settings.llm_models.split(","):
        provider, _, model = entry.strip().partition(":")
        if provider not in PROVIDERS or not model:
            continue
        factory, key_setting = PROVIDERS[provider]
        key = getattr(settings, key_setting)
        if key and key.get_secret_value():
            chosen.append((entry.strip(), factory, model, key))
    if not chosen:
        raise DomainError("LLM_UNAVAILABLE", "No model has an API key set.", 503)
    # Move on at once while there is a next model; only the last one waits and retries.
    return FallbackModel(
        [
            (name, factory(model, key, 3 if i == len(chosen) - 1 else 0))
            for i, (name, factory, model, key) in enumerate(chosen)
        ]
    )

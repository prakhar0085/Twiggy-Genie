import asyncio

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import SecretStr

from app.core.config import Settings
from app.core.errors import DomainError
from app.genie.llm import FallbackModel, build_model

NO_KEYS = {"groq_api_key": None, "gemini_api_key": None, "anthropic_api_key": None}


class Fake:
    def __init__(self, reply: str | None) -> None:
        self.reply, self.calls = reply, 0

    async def ainvoke(self, messages: list) -> AIMessage:
        self.calls += 1
        if self.reply is None:
            raise RuntimeError("rate limited")
        return AIMessage(self.reply)


def ask(*models: Fake) -> str:
    named = [(str(i), model) for i, model in enumerate(models)]
    return asyncio.run(FallbackModel(named).ainvoke([HumanMessage("hi")])).content


def test_the_next_model_takes_over_and_later_ones_are_left_alone() -> None:
    first, second, third = Fake(None), Fake("from second"), Fake("from third")
    assert ask(first, second, third) == "from second"
    assert (first.calls, third.calls) == (1, 0)


def test_all_failing_is_a_clear_error() -> None:
    with pytest.raises(DomainError) as error:
        ask(Fake(None), Fake(None))
    assert error.value.code == "LLM_UNAVAILABLE"


def test_models_without_a_key_are_skipped_and_order_is_kept() -> None:
    keys = NO_KEYS | {"groq_api_key": SecretStr("k"), "anthropic_api_key": SecretStr("k")}
    names = build_model(Settings(**keys)).names
    assert [n.split(":")[0] for n in names] == ["groq", "groq", "groq", "anthropic"]


def test_no_keys_at_all_is_a_clear_error() -> None:
    with pytest.raises(DomainError):
        build_model(Settings(**NO_KEYS))


def test_an_empty_reply_counts_as_a_failure() -> None:
    assert ask(Fake(""), Fake("a real answer")) == "a real answer"


class Silent(Fake):
    """A provider that accepts the request and never answers."""

    async def ainvoke(self, messages: list) -> AIMessage:
        await asyncio.sleep(30)
        return AIMessage("too late")


def test_a_model_that_never_answers_is_given_up_on() -> None:
    models = [("silent", Silent(None)), ("next", Fake("answered"))]
    reply = asyncio.run(FallbackModel(models, seconds=0.1).ainvoke([HumanMessage("hi")]))
    assert reply.content == "answered"

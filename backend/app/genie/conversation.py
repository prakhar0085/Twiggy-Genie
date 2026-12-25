"""What Genie remembers between messages."""

from dataclasses import dataclass, field

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage


@dataclass
class Pending:
    """A preview waiting for the user's yes. It lasts for one reply only."""

    confirmation_id: str
    total: int
    needs_second_yes: bool
    first_yes_given: bool = False


@dataclass
class Blocked:
    """A cart change that was refused and that the user may still approve."""

    code: str
    arguments: dict
    total: int | None = None


@dataclass
class Conversation:
    history: list[BaseMessage] = field(default_factory=list)
    pending: Pending | None = None
    blocked: Blocked | None = None


def compact(history: list[BaseMessage]) -> list[BaseMessage]:
    """Keep the last exchange whole; reduce older ones to what was said.

    Old tool results are large, and free model tiers count every token.
    """
    starts = [i for i, m in enumerate(history) if isinstance(m, HumanMessage)]
    if len(starts) < 2:
        return history
    cut = starts[-1]
    older = [
        m if isinstance(m, HumanMessage) else AIMessage(str(m.text))
        for m in history[:cut]
        if isinstance(m, HumanMessage) or (isinstance(m, AIMessage) and str(m.text))
    ]
    return older + history[cut:]

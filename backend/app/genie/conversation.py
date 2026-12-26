"""What Genie remembers between messages."""

from dataclasses import asdict, dataclass, field

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    ToolMessage,
    messages_from_dict,
    messages_to_dict,
)


@dataclass
class Pending:
    """A preview waiting for the user's yes. It lasts for one reply only."""

    confirmation_id: str
    total: int
    needs_second_yes: bool
    first_yes_given: bool = False
    over_budget: bool = False  # the preview said so, so the yes covers it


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


def to_json(conversation: Conversation) -> dict:
    history = [
        # Artifacts repeat the tool result and are only needed within the turn.
        m.model_copy(update={"artifact": None}) if isinstance(m, ToolMessage) else m
        for m in conversation.history
    ]
    return {
        "history": messages_to_dict(history),
        "pending": asdict(conversation.pending) if conversation.pending else None,
        "blocked": asdict(conversation.blocked) if conversation.blocked else None,
    }


def from_json(data: dict) -> Conversation:
    pending, blocked = data.get("pending"), data.get("blocked")
    return Conversation(
        history=messages_from_dict(data.get("history", [])),
        pending=Pending(**pending) if pending else None,
        blocked=Blocked(**blocked) if blocked else None,
    )


def transcript(conversation: Conversation) -> list[dict]:
    """What was said, for showing the chat again."""
    shown = []
    for message in conversation.history:
        if isinstance(message, HumanMessage):
            shown.append({"role": "user", "text": str(message.content)})
        elif isinstance(message, AIMessage) and not message.tool_calls and str(message.text):
            shown.append({"role": "assistant", "text": str(message.text)})
    return shown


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

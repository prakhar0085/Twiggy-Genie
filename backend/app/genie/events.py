"""Progress of a turn, reported as it happens."""

import json
import time
from collections.abc import Callable

from langchain_core.messages import ToolMessage

Emit = Callable[[str, dict], None]


def ignore(event: str, data: dict) -> None:
    """For callers that only want the final answer."""


class ToolTrace:
    """Turns tool calls and results into tool_start and tool_end events."""

    def __init__(self, emit: Emit) -> None:
        self._emit = emit
        self._started: dict[str, float] = {}

    def start(self, call_id: str, name: str, arguments: dict) -> None:
        self._started[call_id] = time.monotonic()
        self._emit("tool_start", {"id": call_id, "name": name, "args": arguments})

    def end(self, message: ToolMessage) -> None:
        began = self._started.pop(message.tool_call_id, time.monotonic())
        self._emit(
            "tool_end",
            {
                "id": message.tool_call_id,
                "name": message.name,
                "status": message.status,
                "ms": round((time.monotonic() - began) * 1000),
                "summary": summarise(message),
            },
        )


def text_of(message: ToolMessage) -> str:
    content = message.content
    if isinstance(content, str):
        return content
    return " ".join(block.get("text", "") for block in content if isinstance(block, dict))


def summarise(message: ToolMessage) -> str:
    """One readable line about a tool result."""
    text = text_of(message)
    if message.status == "error":
        return text.split(": ", 1)[-1][:200]
    try:
        result = json.loads(text)
    except ValueError:
        return "done"
    if "restaurants" in result:
        return f"{result['total_restaurants']} restaurants found"
    if "hidden_unsafe_count" in result:
        return f"{len(result['items'])} dishes you can eat"
    if "status" in result:
        return f"order {result['status'].replace('_', ' ').lower()}"
    if "total" in result:
        return f"total ₹{result['total']}"
    return "done"

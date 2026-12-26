"""The agent loop: the model picks a tool, the tool runs, the model reads the result."""

import re
from typing import Any

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.genie.prompts import SYSTEM_PROMPT
from app.genie.understand import digits

# Never given to the model. Code places orders, after the user's own yes.
WITHHELD_TOOLS = frozenset({"place_order"})
MAX_TOOL_ROUNDS = 8
# Refusals that only the user can resolve. Without this the model may quietly pick
# a different dish or empty the cart to get round them.
ASK_USER_CODES = ("OVER_LIMIT", "DIFFERENT_RESTAURANT")


class GenieState(MessagesState):
    context: str


def must_ask_user(messages: list[BaseMessage]) -> bool:
    """Whether a tool just refused something that needs the user's decision."""
    for message in reversed(messages):
        if not isinstance(message, ToolMessage):
            return False
        if message.status == "error" and any(c in str(message.content) for c in ASK_USER_CODES):
            return True
    return False


def drop_invented_limits(reply: AIMessage, messages: list[BaseMessage]) -> AIMessage:
    """Remove a max_total the user never typed, such as one copied from their usual budget.

    It would be enforced as a hard limit and reported to them as one they gave.
    """
    typed = " ".join(str(m.content) for m in messages if isinstance(m, HumanMessage))
    numbers = set(re.findall(r"\d+", digits(typed)))
    for call in reply.tool_calls:
        if "max_total" in call["args"] and str(call["args"]["max_total"]) not in numbers:
            del call["args"]["max_total"]
    return reply


def build_graph(model: Any, tools: list[BaseTool]):
    allowed = [tool for tool in tools if tool.name not in WITHHELD_TOOLS]
    bound = model.bind_tools(allowed)

    async def agent(state: GenieState) -> dict:
        system = SystemMessage(f"{SYSTEM_PROMPT}\n\n{state['context']}")
        reply = await bound.ainvoke([system, *state["messages"]])
        return {"messages": [drop_invented_limits(reply, state["messages"])]}

    def after_tools(state: GenieState) -> str:
        # Stop here: only the user can decide, and code words the question.
        return END if must_ask_user(state["messages"]) else "agent"

    graph = StateGraph(GenieState)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(allowed))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_conditional_edges("tools", after_tools, ["agent", END])
    return graph.compile()

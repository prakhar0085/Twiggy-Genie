"""The agent loop: the model picks a tool, the tool runs, the model reads the result."""

from typing import Any

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import BaseTool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.genie.prompts import ASK_NOW, SYSTEM_PROMPT

# Never given to the model. Code places orders, after the user's own yes.
WITHHELD_TOOLS = frozenset({"place_order"})
MAX_TOOL_ROUNDS = 8
# Refusals that only the user can resolve. Without this the model may quietly pick
# a different dish or empty the cart to get round them.
ASK_USER_CODES = ("OVER_LIMIT", "DIFFERENT_RESTAURANT")


class GenieState(MessagesState):
    context: str


def _must_ask_user(messages: list[BaseMessage]) -> bool:
    """Whether a tool just refused something that needs the user's decision."""
    for message in reversed(messages):
        if not isinstance(message, ToolMessage):
            return False
        if message.status == "error" and any(c in str(message.content) for c in ASK_USER_CODES):
            return True
    return False


def _conversation_only(messages: list[BaseMessage]) -> list[BaseMessage]:
    """What was said, without tool calls: valid for every provider with no tools bound."""
    said = [
        m if isinstance(m, HumanMessage) else AIMessage(str(m.text))
        for m in messages
        if isinstance(m, HumanMessage) or (isinstance(m, AIMessage) and str(m.text))
    ]
    while said and isinstance(said[-1], AIMessage):
        said.pop()
    return said


def build_graph(model: Any, tools: list[BaseTool]):
    allowed = [tool for tool in tools if tool.name not in WITHHELD_TOOLS]
    bound = model.bind_tools(allowed)

    async def agent(state: GenieState) -> dict:
        system = SystemMessage(f"{SYSTEM_PROMPT}\n\n{state['context']}")
        history = state["messages"]
        if _must_ask_user(history):
            # No tools for this reply: it can only explain and ask.
            refusal = str(history[-1].content)
            system = SystemMessage(f"{system.content}\n\n{ASK_NOW}\nRefused: {refusal}")
            return {"messages": [await model.ainvoke([system, *_conversation_only(history)])]}
        return {"messages": [await bound.ainvoke([system, *history])]}

    graph = StateGraph(GenieState)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(allowed))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile()

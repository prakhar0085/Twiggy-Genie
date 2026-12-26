"""One turn of conversation with Genie.

The model searches and fills the cart. Code handles everything that needs the
user's consent: showing the preview, taking the yes, placing the order.
"""

import contextlib
import re
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from langchain.mcp import MCPAdapter
from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    ToolMessage,
)
from langchain_core.tools import BaseTool
from langgraph.errors import GraphRecursionError

from app.core.errors import DomainError
from app.db.models import User
from app.db.session import Database
from app.domain.auth import service as auth
from app.domain.cart import service as carts
from app.domain.catalog.service import missing_restaurant
from app.domain.catalog.suggestions import meal_time
from app.domain.checkout.service import HIGH_VALUE_LIMIT
from app.domain.orders.service import order_history
from app.genie import replies
from app.genie.conversation import Blocked, Conversation, Pending, compact
from app.genie.events import Emit, ToolTrace, ignore, text_of
from app.genie.graph import ASK_USER_CODES, MAX_TOOL_ROUNDS, build_graph
from app.genie.prompts import context_message
from app.genie.understand import (
    is_bare_reference,
    is_vague,
    is_yes,
    means_past,
    read_constraints,
)

GAVE_UP = "I could not finish that. Could you say it a different way?"
TOKEN_DAYS = 1 / 24  # one hour; revoked as soon as the turn ends
Tools = dict[str, BaseTool]


@dataclass
class Turn:
    reply: str
    conversation: Conversation  # pass this back with the next message
    messages: list[BaseMessage]  # what happened in this turn
    preview: dict | None = None
    order: dict | None = None
    usage: list[dict] = field(default_factory=list)  # one entry per model call


class Genie:
    """Uses the same /mcp tools and authentication as any outside assistant."""

    def __init__(self, database: Database, model: Any, mcp_url: str) -> None:
        self._database, self._model, self._mcp_url = database, model, mcp_url

    async def reply(
        self, user_id: uuid.UUID, conversation: Conversation, text: str, emit: Emit = ignore
    ) -> Turn:
        trace = ToolTrace(emit)
        approval = is_yes(text)
        pending = conversation.pending if approval else None
        blocked = conversation.blocked if approval else None
        async with self._database.session() as db:
            user = await db.get(User, user_id)
            if user is None:
                raise DomainError("UNAUTHENTICATED", "Unknown user.", 401)
            if not pending:
                stated = read_constraints(text)
                raised = blocked.total if blocked else None
                await carts.set_constraints(
                    db, user, max_total=raised or stated.max_total, allergens=stated.allergens
                )
            city = user.profile.city
            missing = None if approval else await missing_restaurant(db, text, city)
            cart = await carts.view_cart(db, user)
            past = await order_history(db, user_id)
            context = context_message(user.profile, cart, past)
            # So "something for now" means the right meal.
            context += f"\nTime in India: {meal_time()}."

        # Said by code: a model may take the "7" for an id and order from somewhere else.
        if missing:
            return self._said(conversation, text, replies.no_such_restaurant(missing, city))

        nothing_to_refer_to = not cart.items and not conversation.history
        # "My usual" does mean something to someone who has ordered before.
        if (
            is_bare_reference(text)
            and nothing_to_refer_to
            and not (past.total and means_past(text))
        ):
            return self._said(conversation, text, replies.WHICH_DISH)
        # Asked once only: whatever they answer next goes to the model.
        if is_vague(text) and nothing_to_refer_to:
            return self._said(conversation, text, replies.WHAT_KIND)

        async with self._tools(user_id) as tools:
            if pending:
                return await self._confirm(tools, trace, conversation, pending, text)
            if blocked:
                return await self._approved_change(tools, trace, conversation, blocked, text)
            return await self._agent(tools, trace, emit, conversation, context, text)

    @contextlib.asynccontextmanager
    async def _tools(self, user_id: uuid.UUID) -> AsyncIterator[Tools]:
        """The MCP tools, signed in as this user for the length of one turn."""
        async with self._database.session() as db:
            token = await auth.issue_token(db, user_id, "genie", TOKEN_DAYS)
        try:
            transport = StreamableHttpTransport(
                self._mcp_url, headers={"Authorization": f"Bearer {token}"}
            )
            async with MCPAdapter(Client(transport)) as adapter:
                yield {tool.name: tool for tool in await adapter.list_tools()}
        finally:
            async with self._database.session() as db:
                await auth.revoke_token(db, token)

    def _said(self, conversation: Conversation, text: str, reply: str, **details: Any) -> Turn:
        """A turn answered by code, with nothing left waiting unless given."""
        messages = [HumanMessage(text), AIMessage(reply)]
        following = Conversation(
            history=compact([*conversation.history, *messages]),
            pending=details.pop("pending", None),
            blocked=details.pop("blocked", None),
        )
        return Turn(reply, following, messages, **details)

    async def _confirm(
        self,
        tools: Tools,
        trace: ToolTrace,
        conversation: Conversation,
        pending: Pending,
        text: str,
    ) -> Turn:
        if pending.needs_second_yes and not pending.first_yes_given:
            pending.first_yes_given = True
            question = replies.second_yes(pending.total, HIGH_VALUE_LIMIT)
            return self._said(conversation, text, question, pending=pending)
        result = await _call(
            trace,
            tools["place_order"],
            confirmation_id=pending.confirmation_id,
            acknowledge_high_value=pending.needs_second_yes,
            acknowledge_over_budget=pending.over_budget,
        )
        if result.status == "error":
            return self._said(conversation, text, f"I could not place it. {_reason(result)}")
        order = result.artifact["structured_content"]
        return self._said(conversation, text, replies.placed(order), order=order)

    async def _approved_change(
        self,
        tools: Tools,
        trace: ToolTrace,
        conversation: Conversation,
        blocked: Blocked,
        text: str,
    ) -> Turn:
        """Repeat the refused change now that the user has allowed it."""
        arguments = {k: v for k, v in blocked.arguments.items() if k != "max_total"}
        if blocked.code == "DIFFERENT_RESTAURANT":
            arguments["replace_cart"] = True
        result = await _call(trace, tools["add_to_cart"], **arguments)
        if result.status == "error":
            return self._said(conversation, text, _reason(result))
        return await self._with_preview(tools, trace, conversation, text, "Done.")

    async def _with_preview(
        self,
        tools: Tools,
        trace: ToolTrace,
        conversation: Conversation,
        text: str,
        lead: str,
        made: ToolMessage | None = None,  # a preview the model just made itself
    ) -> Turn:
        result = made or await _call(trace, tools["preview_order"])
        if result.status == "error":
            return self._said(conversation, text, f"{lead}\n\n{_reason(result)}".strip())
        preview = result.artifact["structured_content"]
        pending = Pending(
            preview["confirmation_id"],
            preview["total"],
            preview["requires_high_value_ack"],
            over_budget=preview["over_budget"],
        )
        reply = f"{lead}\n\n{replies.preview_card(preview)}".strip()
        return self._said(conversation, text, reply, pending=pending, preview=preview)

    async def _agent(
        self,
        tools: Tools,
        trace: ToolTrace,
        emit: Emit,
        conversation: Conversation,
        context: str,
        text: str,
    ) -> Turn:
        before = [*conversation.history, HumanMessage(text)]
        graph = build_graph(self._model, list(tools.values()))
        try:
            state = await _stream(graph, {"messages": before, "context": context}, trace, emit)
        except GraphRecursionError:
            return self._said(conversation, text, GAVE_UP)
        new = state["messages"][len(before) :]
        results = [m for m in new if isinstance(m, ToolMessage)]

        if refusal := _needs_the_user(results):
            blocked = _blocked(new, refusal)
            question = (
                replies.over_limit(blocked.total)
                if blocked.code == "OVER_LIMIT"
                else replies.OTHER_RESTAURANT
            )
            turn = self._said(conversation, text, question, blocked=blocked)
        elif changes := [
            r for r in results if r.name in ("add_to_cart", "preview_order") and r.status != "error"
        ]:
            # Whatever the model wrote, the user approves what the database holds.
            made = changes[-1] if changes[-1].name == "preview_order" else None
            turn = await self._with_preview(tools, trace, conversation, text, "", made)
        else:
            turn = self._said(conversation, text, state["messages"][-1].text)

        turn.usage = [
            {
                "model": m.response_metadata.get("model_name", "unknown"),
                "input_tokens": m.usage_metadata["input_tokens"],
                "output_tokens": m.usage_metadata["output_tokens"],
            }
            for m in new
            if isinstance(m, AIMessage) and m.usage_metadata
        ]
        # Keep the tool calls too, so "the second one" still has ids to refer to.
        history = [*before, *new]
        last = history[-1]
        # Where code wrote the reply, the model's own closing words were never shown.
        if isinstance(last, AIMessage) and not last.tool_calls:
            history.pop()
        history.append(AIMessage(turn.reply))
        turn.conversation.history = compact(history)
        turn.messages = history[len(before) - 1 :]
        return turn


async def _stream(graph: Any, inputs: dict, trace: ToolTrace, emit: Emit) -> dict:
    """Run the graph, reporting tool calls and words as they arrive."""
    state = inputs
    modes = ["values", "updates", "messages"]
    config = {"recursion_limit": 2 * MAX_TOOL_ROUNDS + 1}
    async for mode, chunk in graph.astream(inputs, config, stream_mode=modes):
        if mode == "values":
            state = chunk
        elif mode == "messages":
            message, origin = chunk
            if isinstance(message, AIMessageChunk) and origin.get("langgraph_node") == "agent":
                if words := str(message.text):
                    emit("token", {"text": words})
        else:
            for message in (chunk.get("agent") or {}).get("messages", []):
                for call in message.tool_calls:
                    trace.start(call["id"], call["name"], call["args"])
            for message in (chunk.get("tools") or {}).get("messages", []):
                trace.end(message)
    return state


async def _call(trace: ToolTrace, tool: BaseTool, **arguments: Any) -> ToolMessage:
    call = {"name": tool.name, "args": arguments, "id": uuid.uuid4().hex, "type": "tool_call"}
    trace.start(call["id"], tool.name, arguments)
    result = await tool.ainvoke(call)
    trace.end(result)
    return result


def _reason(message: ToolMessage) -> str:
    """The plain sentence from "Error executing tool x: CODE: sentence"."""
    found = re.search(r"[A-Z_]{4,}: (.*)", text_of(message), re.DOTALL)
    return found.group(1) if found else "Something went wrong."


def _needs_the_user(results: list[ToolMessage]) -> ToolMessage | None:
    return next(
        (
            r
            for r in results
            if r.status == "error" and any(code in text_of(r) for code in ASK_USER_CODES)
        ),
        None,
    )


def _blocked(messages: list[BaseMessage], refusal: ToolMessage) -> Blocked:
    arguments = next(
        call["args"]
        for m in messages
        if isinstance(m, AIMessage)
        for call in m.tool_calls
        if call["id"] == refusal.tool_call_id
    )
    text = text_of(refusal)
    code = next(code for code in ASK_USER_CODES if code in text)
    total = re.search(r"would cost ₹(\d+)", text)
    return Blocked(code, arguments, int(total.group(1)) if total else None)

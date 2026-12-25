"""One turn of conversation with Genie."""

import uuid
from dataclasses import dataclass
from typing import Any

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from langchain.mcp import MCPAdapter
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langgraph.errors import GraphRecursionError

from app.core.errors import DomainError
from app.db.models import User
from app.db.session import Database
from app.domain.auth import service as auth
from app.domain.cart import service as carts
from app.genie.graph import MAX_TOOL_ROUNDS, build_graph
from app.genie.prompts import context_message

GAVE_UP = "I could not finish that. Could you say it a different way?"
TOKEN_DAYS = 1 / 24  # one hour; revoked as soon as the turn ends


@dataclass
class Turn:
    reply: str
    messages: list[BaseMessage]  # the whole history, including this turn


class Genie:
    """Uses the same /mcp tools and authentication as any outside assistant."""

    def __init__(self, database: Database, model: Any, mcp_url: str) -> None:
        self._database, self._model, self._mcp_url = database, model, mcp_url

    async def reply(self, user_id: uuid.UUID, history: list[BaseMessage], text: str) -> Turn:
        async with self._database.session() as db:
            user = await db.get(User, user_id)
            if user is None:
                raise DomainError("UNAUTHENTICATED", "Unknown user.", 401)
            context = context_message(user.profile, await carts.view_cart(db, user))
            token = await auth.issue_token(db, user_id, "genie", TOKEN_DAYS)
        messages = [*history, HumanMessage(text)]
        try:
            return await self._run(token, context, messages)
        finally:
            async with self._database.session() as db:
                await auth.revoke_token(db, token)

    async def _run(self, token: str, context: str, messages: list[BaseMessage]) -> Turn:
        transport = StreamableHttpTransport(
            self._mcp_url, headers={"Authorization": f"Bearer {token}"}
        )
        async with MCPAdapter(Client(transport)) as adapter:
            graph = build_graph(self._model, await adapter.list_tools())
            try:
                state = await graph.ainvoke(
                    {"messages": messages, "context": context},
                    {"recursion_limit": 2 * MAX_TOOL_ROUNDS + 1},
                )
            except GraphRecursionError:
                return Turn(GAVE_UP, [*messages, AIMessage(GAVE_UP)])
        return Turn(state["messages"][-1].text, state["messages"])

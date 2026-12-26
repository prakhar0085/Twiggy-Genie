"""The chat with Genie, streamed as server-sent events.

Events: conversation, tool_start, tool_end, token, preview, order, reply, cart,
error, done. "token" is a draft as the model writes; "reply" is the final answer, says
whether a yes is awaited,
and replaces the draft.
"""

import asyncio
import json
import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.deps import CurrentUser, Db
from app.core.errors import DomainError
from app.domain.cart import service as carts
from app.genie import store
from app.genie.conversation import transcript
from app.genie.llm import build_model
from app.genie.service import Genie
from app.schemas.chat import ChatRequest

router = APIRouter(prefix="/api/chat", tags=["chat"])
logger = logging.getLogger(__name__)


def _genie(request: Request) -> Genie:
    state = request.app.state
    if state.genie is None:
        model = state.model or build_model(state.settings)
        state.genie = Genie(state.database, model, state.settings.mcp_url)
    return state.genie


def _limit(request: Request, user_id: str) -> None:
    """Signup is open and models cost money, so there is a per-user and a total limit."""
    per_user, everyone = request.app.state.chat_limiters
    if not (per_user.allow(user_id) and everyone.allow("all")):
        raise DomainError("RATE_LIMITED", "Too many messages. Try again in a little while.", 429)


def _event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"


@router.post("")
async def chat(body: ChatRequest, request: Request, user: CurrentUser, db: Db) -> StreamingResponse:
    _limit(request, str(user.id))
    genie = _genie(request)
    conversation_id = body.conversation_id or await store.create(db, user.id)
    conversation = await store.load(db, user.id, conversation_id)
    # Give the connection back: a reply can take many seconds.
    await db.close()

    # One message at a time, so two cannot act on the same pending preview.
    busy = request.app.state.busy_conversations
    if conversation_id in busy:
        raise DomainError("BUSY", "Still answering your last message.", 409)
    busy.add(conversation_id)

    database, user_id = request.app.state.database, user.id
    queue: asyncio.Queue[tuple[str, dict] | None] = asyncio.Queue()

    def emit(name: str, data: dict) -> None:
        queue.put_nowait((name, data))

    async def run() -> None:
        try:
            emit("conversation", {"id": conversation_id})
            turn = await genie.reply(user_id, conversation, body.message, emit)
            async with database.session() as session:
                await store.save(session, user_id, conversation_id, turn.conversation)
                current = await session.get(type(user), user_id)
                cart = await carts.view_cart(session, current)
            if turn.preview:
                emit("preview", turn.preview)
            if turn.order:
                emit("order", turn.order)
            if turn.usage:
                emit("usage", {"calls": turn.usage})
            awaiting = bool(turn.conversation.pending or turn.conversation.blocked)
            emit("reply", {"text": turn.reply, "awaiting_yes": awaiting})
            emit("cart", cart.model_dump())
        except DomainError as error:
            emit("error", {"code": error.code, "message": error.message})
        except Exception:
            logger.exception("Chat turn failed")
            emit("error", {"code": "INTERNAL", "message": "Something went wrong. Try again."})
        finally:
            busy.discard(conversation_id)
            emit("done", {})
            queue.put_nowait(None)

    # A separate task: an order being placed finishes even if the browser goes away.
    task = asyncio.create_task(run())
    request.app.state.chat_tasks.add(task)
    task.add_done_callback(request.app.state.chat_tasks.discard)

    async def stream() -> AsyncIterator[str]:
        while item := await queue.get():
            yield _event(*item)

    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    return StreamingResponse(stream(), media_type="text/event-stream", headers=headers)


@router.get("/{conversation_id}")
async def history(conversation_id: str, user: CurrentUser, db: Db) -> list[dict]:
    return transcript(await store.load(db, user.id, conversation_id))

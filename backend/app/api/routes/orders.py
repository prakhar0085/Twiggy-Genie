import asyncio
import json
import time
from collections.abc import AsyncIterator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.deps import CurrentUser, Db
from app.domain.checkout import service
from app.domain.orders import service as orders
from app.schemas.order import (
    OrderPreview,
    OrderView,
    PlacedOrder,
    PlaceOrderRequest,
    PreviewRequest,
)

router = APIRouter(prefix="/api", tags=["orders"])


@router.post("/cart/preview")
async def preview_order(
    body: PreviewRequest, request: Request, user: CurrentUser, db: Db
) -> OrderPreview:
    settings = request.app.state.settings
    return await service.preview_order(
        db,
        user,
        body.max_total,
        enforce_hours=settings.enforce_open_hours,
        ttl_seconds=settings.confirmation_ttl_seconds,
    )


@router.post("/orders", status_code=201)
async def place_order(
    body: PlaceOrderRequest, request: Request, user: CurrentUser, db: Db
) -> PlacedOrder:
    settings = request.app.state.settings
    placed = await service.place_order(
        db,
        user,
        body.confirmation_id,
        acknowledge_high_value=body.acknowledge_high_value,
        acknowledge_over_budget=body.acknowledge_over_budget,
        enforce_hours=settings.enforce_open_hours,
        step_seconds=settings.sim_step_seconds,
    )
    request.app.state.simulator.wake()
    return placed


@router.get("/orders")
async def list_orders(request: Request, user: CurrentUser, db: Db) -> list[OrderView]:
    step = request.app.state.settings.sim_step_seconds
    return await orders.list_orders(db, user.id, step_seconds=step)


STREAM_SECONDS = 600  # the browser reconnects after this


@router.get("/orders/stream")
async def order_stream(request: Request, user: CurrentUser, db: Db) -> StreamingResponse:
    """Push the user's recent orders whenever a status changes (server-sent events).

    The stream ends with "done" once nothing is in progress, so an idle page does
    not keep querying the database.
    """
    settings = request.app.state.settings
    database, user_id = request.app.state.database, user.id
    await db.close()  # each poll below takes a connection only while it reads

    async def stream() -> AsyncIterator[str]:
        step = settings.sim_step_seconds
        pause = min(max(step / 4, 0.5), 5)
        deadline, seen = time.monotonic() + STREAM_SECONDS, None
        while time.monotonic() < deadline and not await request.is_disconnected():
            async with database.session() as session:
                recent = await orders.list_orders(session, user_id, step_seconds=step, limit=5)
            statuses = [(o.order_id, o.status) for o in recent]
            if statuses != seen:
                seen = statuses
                data = json.dumps([o.model_dump(mode="json") for o in recent], ensure_ascii=False)
                yield f"event: orders\ndata: {data}\n\n"
            if all(o.status in ("DELIVERED", "CANCELLED") for o in recent):
                yield "event: done\ndata: {}\n\n"
                return
            await asyncio.sleep(pause)

    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    return StreamingResponse(stream(), media_type="text/event-stream", headers=headers)


@router.get("/orders/{order_id}")
async def track_order(order_id: str, request: Request, user: CurrentUser, db: Db) -> OrderView:
    step = request.app.state.settings.sim_step_seconds
    return await orders.track_order(db, user.id, order_id, step_seconds=step)


@router.post("/orders/{order_id}/cancel")
async def cancel_order(order_id: str, request: Request, user: CurrentUser, db: Db) -> OrderView:
    step = request.app.state.settings.sim_step_seconds
    return await orders.cancel_order(db, user.id, order_id, step_seconds=step)

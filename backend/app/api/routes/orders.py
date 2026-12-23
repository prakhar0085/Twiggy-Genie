from fastapi import APIRouter, Request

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
        enforce_hours=settings.enforce_open_hours,
        step_seconds=settings.sim_step_seconds,
    )
    request.app.state.simulator.wake()
    return placed


@router.get("/orders")
async def list_orders(request: Request, user: CurrentUser, db: Db) -> list[OrderView]:
    step = request.app.state.settings.sim_step_seconds
    return await orders.list_orders(db, user.id, step_seconds=step)


@router.get("/orders/{order_id}")
async def track_order(order_id: str, request: Request, user: CurrentUser, db: Db) -> OrderView:
    step = request.app.state.settings.sim_step_seconds
    return await orders.track_order(db, user.id, order_id, step_seconds=step)


@router.post("/orders/{order_id}/cancel")
async def cancel_order(order_id: str, request: Request, user: CurrentUser, db: Db) -> OrderView:
    step = request.app.state.settings.sim_step_seconds
    return await orders.cancel_order(db, user.id, order_id, step_seconds=step)

from fastapi import APIRouter, Request

from app.api.deps import CurrentUser, Db
from app.domain.checkout import service
from app.schemas.order import OrderPreview, PlacedOrder, PlaceOrderRequest, PreviewRequest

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
    return await service.place_order(
        db,
        user,
        body.confirmation_id,
        acknowledge_high_value=body.acknowledge_high_value,
        enforce_hours=settings.enforce_open_hours,
        step_seconds=settings.sim_step_seconds,
    )

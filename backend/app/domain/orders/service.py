"""Order tracking, cancellation and the status lifecycle.

PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED. Each order stores
when its next step is due, so a restart loses nothing: the simulator or the next
read catches it up.
"""

import math
import uuid
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.db.models import Order, OrderEvent, OrderItem, Restaurant
from app.schemas.cart import CartLine, CartRestaurant
from app.schemas.order import DeliveryAddress, OrderEventView, OrderView

FLOW = ("PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED")
CANCELLABLE = ("PLACED", "ACCEPTED")


def advance(db: AsyncSession, order: Order, now: datetime, step_seconds: int) -> None:
    """Apply every step that has fallen due. The caller must hold the row lock."""
    while order.next_transition_at is not None and order.next_transition_at <= now:
        due = order.next_transition_at
        order.status = FLOW[FLOW.index(order.status) + 1]
        db.add(OrderEvent(order_id=order.id, status=order.status, at=due))
        finished = order.status == FLOW[-1]
        order.next_transition_at = None if finished else due + timedelta(seconds=step_seconds)


async def _now(db: AsyncSession) -> datetime:
    return await db.scalar(select(func.now()))


async def advance_due_orders(db: AsyncSession, step_seconds: int) -> bool:
    """Move every due order on. Returns whether any order is still in progress."""
    now = await _now(db)
    due = await db.scalars(
        select(Order).where(Order.next_transition_at <= now).with_for_update(skip_locked=True)
    )
    for order in due.all():
        advance(db, order, now, step_seconds)
    await db.commit()
    return (
        await db.scalar(select(Order.id).where(Order.next_transition_at.is_not(None)).limit(1))
        is not None
    )


async def _locked_order(
    db: AsyncSession, user_id: uuid.UUID, order_id: str | None, step_seconds: int
) -> tuple[Order, datetime]:
    """The user's order (their latest if no id), locked and brought up to date.

    Another user's order is reported exactly like one that does not exist.
    """
    query = select(Order).where(Order.user_id == user_id)
    if order_id is None:
        query = query.order_by(Order.created_at.desc()).limit(1)
    else:
        try:
            query = query.where(Order.id == uuid.UUID(order_id))
        except ValueError:
            raise DomainError("NOT_FOUND", "No such order.", 404) from None
    order = await db.scalar(query.with_for_update())
    if order is None:
        message = "No such order." if order_id else "You have no orders yet."
        raise DomainError("NOT_FOUND", message, 404)
    now = await _now(db)
    advance(db, order, now, step_seconds)
    await db.flush()
    return order, now


async def _view(db: AsyncSession, order: Order, now: datetime) -> OrderView:
    restaurant = await db.get(Restaurant, order.restaurant_id)
    items = await db.scalars(
        select(OrderItem).where(OrderItem.order_id == order.id).order_by(OrderItem.dish_id)
    )
    events = await db.scalars(
        select(OrderEvent).where(OrderEvent.order_id == order.id).order_by(OrderEvent.id)
    )
    remaining = 0
    if order.status in FLOW[:-1]:
        elapsed = (now - order.created_at).total_seconds() / 60
        remaining = max(1, math.ceil(order.eta_minutes - elapsed))
    return OrderView(
        order_id=str(order.id),
        status=order.status,
        restaurant=CartRestaurant(id=restaurant.id, name=restaurant.name),
        items=[
            CartLine(
                dish_id=i.dish_id,
                name=i.name,
                quantity=i.quantity,
                unit_price=i.unit_price,
                line_total=i.quantity * i.unit_price,
            )
            for i in items
        ],
        total=order.total,
        address=DeliveryAddress(address_line=order.address_line, city=order.city),
        eta_minutes=remaining,
        can_cancel=order.status in CANCELLABLE,
        placed_at=order.created_at,
        history=[OrderEventView(status=e.status, at=e.at) for e in events],
    )


async def track_order(
    db: AsyncSession, user_id: uuid.UUID, order_id: str | None, *, step_seconds: int
) -> OrderView:
    order, now = await _locked_order(db, user_id, order_id, step_seconds)
    view = await _view(db, order, now)
    await db.commit()
    return view


async def cancel_order(
    db: AsyncSession, user_id: uuid.UUID, order_id: str, *, step_seconds: int
) -> OrderView:
    order, now = await _locked_order(db, user_id, order_id, step_seconds)
    if order.status not in CANCELLABLE:
        await db.commit()  # keep the status catch-up
        raise DomainError(
            "NOT_CANCELLABLE",
            f"An order that is {order.status.replace('_', ' ').lower()} cannot be cancelled.",
            409,
        )
    order.status, order.next_transition_at = "CANCELLED", None
    db.add(OrderEvent(order_id=order.id, status="CANCELLED", at=now))
    await db.flush()
    view = await _view(db, order, now)
    await db.commit()
    return view


async def list_orders(
    db: AsyncSession, user_id: uuid.UUID, *, step_seconds: int, limit: int = 20
) -> list[OrderView]:
    ids = await db.scalars(
        select(Order.id)
        .where(Order.user_id == user_id)
        .order_by(Order.created_at.desc())
        .limit(limit)
    )
    return [await track_order(db, user_id, str(i), step_seconds=step_seconds) for i in ids.all()]

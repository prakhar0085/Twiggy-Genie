"""Order tracking, cancellation and the status lifecycle.

PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED. Each order stores
when its next step is due, so a restart loses nothing: the simulator or the next
read catches it up.
"""

import math
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import String, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.db.models import Order, OrderEvent, OrderItem, Restaurant
from app.schemas.cart import CartLine, CartRestaurant
from app.schemas.order import DeliveryAddress, OrderEventView, OrderView

FLOW = ("PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED")
CANCELLABLE = ("PLACED", "ACCEPTED")
# The order number shown to people is the first 8 characters of the id.
SHORT_ID_LENGTH = 8
_ID_PREFIX = re.compile(r"[0-9a-f][0-9a-f-]{7,35}")
_LATEST = {"", "latest", "last", "my order"}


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
    query = select(Order).where(Order.user_id == user_id).order_by(Order.created_at.desc())
    if order_id is None:
        query = query.limit(1)
    else:
        wanted = order_id.strip().lstrip("#").lower()
        if not _ID_PREFIX.fullmatch(wanted):
            raise DomainError("NOT_FOUND", "No such order.", 404)
        query = query.where(cast(Order.id, String).startswith(wanted)).limit(2)
    matches = (await db.scalars(query.with_for_update())).all()
    if len(matches) != 1:  # none, or a short number that fits two orders
        message = "No such order." if order_id else "You have no orders yet."
        raise DomainError("NOT_FOUND", message, 404)
    order = matches[0]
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
    if order_id is not None and order_id.strip().lower() in _LATEST:
        order_id = None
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


@dataclass(frozen=True)
class PastOrder:
    number: str
    restaurant: str
    status: str
    total: int
    dishes: list[str]  # "2 x Masala Dosa (D0018)"


@dataclass(frozen=True)
class OrderHistory:
    total: int
    cancelled: int
    recent: list[PastOrder]  # newest first


async def order_history(db: AsyncSession, user_id: uuid.UUID, *, limit: int = 5) -> OrderHistory:
    """What the user has ordered before, for questions like "my usual"."""
    counts = dict(
        (
            await db.execute(
                select(Order.status, func.count())
                .where(Order.user_id == user_id)
                .group_by(Order.status)
            )
        ).all()
    )
    rows = (
        await db.execute(
            select(Order, Restaurant.name)
            .join(Restaurant, Order.restaurant_id == Restaurant.id)
            .where(Order.user_id == user_id)
            .order_by(Order.created_at.desc())
            .limit(limit)
        )
    ).all()
    items = await db.scalars(
        select(OrderItem).where(OrderItem.order_id.in_([order.id for order, _ in rows]))
    )
    dishes: dict[uuid.UUID, list[str]] = {}
    for item in items:
        dishes.setdefault(item.order_id, []).append(
            f"{item.quantity} x {item.name} ({item.dish_id})"
        )
    recent = [
        PastOrder(
            number=str(order.id)[:SHORT_ID_LENGTH],
            restaurant=name,
            status=order.status,
            total=order.total,
            dishes=dishes.get(order.id, []),
        )
        for order, name in rows
    ]
    return OrderHistory(sum(counts.values()), counts.get("CANCELLED", 0), recent)

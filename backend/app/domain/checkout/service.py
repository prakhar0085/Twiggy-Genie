"""Preview and place orders.

The confirmation id lives here, in code and in the database, because a prompt is
only a request: a model can be talked out of it. These checks cannot be.
An order needs a confirmation that is this user's, unused, unexpired and made
from the cart exactly as it is now.
"""

import secrets
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.db.models import (
    Cart,
    CartItem,
    Confirmation,
    Dish,
    Order,
    OrderEvent,
    OrderItem,
    Restaurant,
    User,
)
from app.domain.cart import service as carts
from app.domain.catalog.eta import distance_km, travel_minutes
from app.schemas.cart import CartLine, CartRestaurant
from app.schemas.order import DeliveryAddress, OrderPreview, PlacedOrder

HIGH_VALUE_LIMIT = 2000  # rupees; orders above this need a second, explicit yes


def needs_high_value_ack(total: int) -> bool:
    return total > HIGH_VALUE_LIMIT


async def _checked_cart(
    db: AsyncSession, user: User, cart: Cart, *, enforce_hours: bool
) -> tuple[Restaurant, list[tuple[CartItem, Dish]], int]:
    """Re-apply every rule to the cart. Profiles and restaurants change after dishes are added."""
    lines = await carts.cart_lines(db, cart)
    if not lines:
        raise DomainError("CART_EMPTY", "Your cart is empty.", 409)
    restrictions = carts.restrictions_for(user, cart)
    for _, dish in lines:
        restrictions.require(dish)
    restaurant = await db.get(Restaurant, cart.restaurant_id)
    carts.require_orderable(user, restaurant, enforce_hours=enforce_hours)
    return restaurant, lines, sum(item.quantity * dish.price for item, dish in lines)


def _require_within(total: int, limit: int | None) -> None:
    if limit is not None and total > limit:
        raise DomainError("OVER_LIMIT", f"That would cost ₹{total}, over the ₹{limit} limit.", 409)


async def preview_order(
    db: AsyncSession,
    user: User,
    max_total: int | None,
    *,
    enforce_hours: bool,
    ttl_seconds: int,
) -> OrderPreview:
    cart = await carts.lock_cart(db, user.id)
    restaurant, lines, total = await _checked_cart(db, user, cart, enforce_hours=enforce_hours)
    limit = carts.tightest(cart.constraints.get("max_total"), max_total)
    _require_within(total, limit)
    cart.constraints = cart.constraints | {"max_total": limit}

    profile = user.profile
    km = distance_km(profile.lat, profile.lng, restaurant.lat, restaurant.lng)
    eta = max(dish.prep_minutes for _, dish in lines) + travel_minutes(km)
    address = DeliveryAddress(address_line=profile.address_line, city=profile.city)
    items = [
        CartLine(
            dish_id=dish.id,
            name=dish.name,
            quantity=item.quantity,
            unit_price=dish.price,
            line_total=item.quantity * dish.price,
        )
        for item, dish in lines
    ]
    warnings = carts.restrictions_for(user, cart).warnings()
    over_budget = total > profile.default_budget
    if over_budget:
        warnings.append(f"₹{total} is over your usual budget of ₹{profile.default_budget}.")
    if needs_high_value_ack(total):
        warnings.append(f"This order is above ₹{HIGH_VALUE_LIMIT}. Please confirm it twice.")

    confirmation = Confirmation(
        id=secrets.token_urlsafe(24),
        user_id=user.id,
        cart_version=cart.version,
        snapshot={
            "restaurant_id": restaurant.id,
            "items": [item.model_dump() for item in items],
            "total": total,
            "eta_minutes": eta,
            "address": address.model_dump(),
        },
        expires_at=func.now() + timedelta(seconds=ttl_seconds),
    )
    db.add(confirmation)
    await db.commit()
    await db.refresh(confirmation, ["expires_at"])
    return OrderPreview(
        confirmation_id=confirmation.id,
        expires_at=confirmation.expires_at,
        restaurant=CartRestaurant(id=restaurant.id, name=restaurant.name),
        items=items,
        total=total,
        eta_minutes=eta,
        address=address,
        requires_high_value_ack=needs_high_value_ack(total),
        over_budget=over_budget,
        warnings=warnings,
    )


async def place_order(
    db: AsyncSession,
    user: User,
    confirmation_id: str,
    *,
    acknowledge_high_value: bool,
    acknowledge_over_budget: bool,
    enforce_hours: bool,
    step_seconds: int,
) -> PlacedOrder:
    # The cart lock makes simultaneous calls for one user run one after another.
    cart = await carts.lock_cart(db, user.id)
    row = (
        await db.execute(
            select(Confirmation, Confirmation.expires_at <= func.now()).where(
                Confirmation.id == confirmation_id, Confirmation.user_id == user.id
            )
        )
    ).first()
    if row is None:
        raise DomainError(
            "CONFIRMATION_INVALID", "Unknown confirmation id. Preview the order first.", 409
        )
    confirmation, expired = row
    if confirmation.consumed_at is not None:
        raise DomainError("CONFIRMATION_USED", "That order has already been placed.", 409)
    if expired:
        raise DomainError("CONFIRMATION_EXPIRED", "That preview expired. Preview again.", 409)
    if confirmation.cart_version != cart.version:
        raise DomainError("CART_CHANGED", "Your cart changed. Preview again.", 409)

    restaurant, lines, total = await _checked_cart(db, user, cart, enforce_hours=enforce_hours)
    _require_within(total, cart.constraints.get("max_total"))
    shown = confirmation.snapshot
    address = {"address_line": user.profile.address_line, "city": user.profile.city}
    if total != shown["total"] or address != shown["address"]:
        raise DomainError("CART_CHANGED", "The price or address changed. Preview again.", 409)
    budget = user.profile.default_budget
    if total > budget and not acknowledge_over_budget:
        raise DomainError(
            "OVER_BUDGET_ACK_REQUIRED",
            f"₹{total} is over the user's usual budget of ₹{budget}. Ask them, and only after "
            "a yes call place_order with acknowledge_over_budget=true.",
            409,
        )
    if needs_high_value_ack(total) and not acknowledge_high_value:
        raise DomainError(
            "HIGH_VALUE_ACK_REQUIRED",
            f"Orders above ₹{HIGH_VALUE_LIMIT} need the user to confirm again.",
            409,
        )

    consumed = await db.execute(
        update(Confirmation)
        .where(Confirmation.id == confirmation.id, Confirmation.consumed_at.is_(None))
        .values(consumed_at=func.now())
    )
    if consumed.rowcount != 1:
        raise DomainError("CONFIRMATION_USED", "That order has already been placed.", 409)
    order = Order(
        user_id=user.id,
        restaurant_id=restaurant.id,
        confirmation_id=confirmation.id,
        status="PLACED",
        total=total,
        eta_minutes=shown["eta_minutes"],
        next_transition_at=func.now() + timedelta(seconds=step_seconds),
        **address,
    )
    db.add(order)
    await db.flush()
    db.add_all(
        OrderItem(
            order_id=order.id,
            dish_id=dish.id,
            name=dish.name,
            unit_price=dish.price,
            quantity=item.quantity,
        )
        for item, dish in lines
    )
    db.add(OrderEvent(order_id=order.id, status="PLACED"))
    await carts.empty(db, cart)
    await db.commit()
    return PlacedOrder(
        order_id=str(order.id), status="PLACED", total=total, eta_minutes=order.eta_minutes
    )

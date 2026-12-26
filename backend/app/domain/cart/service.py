"""The cart. Every rule is checked here, whoever is calling."""

import uuid

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.db.models import Cart, CartItem, Dish, Restaurant, User
from app.domain.catalog.hours import accepts_orders
from app.domain.guardrails.rules import Restrictions
from app.schemas.cart import MAX_QUANTITY, AddToCart, CartLine, CartRestaurant, CartView


async def lock_cart(db: AsyncSession, user_id: uuid.UUID) -> Cart:
    """The user's cart, created if needed and locked until the transaction ends."""
    await db.execute(
        insert(Cart)
        .values(id=uuid.uuid4(), user_id=user_id, version=0, constraints={})
        .on_conflict_do_nothing(index_elements=["user_id"])
    )
    return await db.scalar(select(Cart).where(Cart.user_id == user_id).with_for_update())


async def cart_lines(db: AsyncSession, cart: Cart) -> list[tuple[CartItem, Dish]]:
    rows = await db.execute(
        select(CartItem, Dish)
        .join(Dish, CartItem.dish_id == Dish.id)
        .where(CartItem.cart_id == cart.id)
        .order_by(Dish.id)
    )
    return [tuple(row) for row in rows.all()]


def restrictions_for(user: User, cart: Cart, extra: list[str] | None = None) -> Restrictions:
    return Restrictions.build(
        user.profile.diet,
        user.profile.allergens,
        cart.constraints.get("exclude_allergens", []),
        extra or [],
    )


def tightest(*limits: int | None) -> int | None:
    return min((limit for limit in limits if limit is not None), default=None)


async def add_to_cart(
    db: AsyncSession, user: User, request: AddToCart, *, enforce_hours: bool
) -> CartView:
    if request.quantity == 0 and request.mode == "add":
        raise DomainError("INVALID_QUANTITY", "Add at least one, or use mode 'set' to remove.")
    cart = await lock_cart(db, user.id)
    dish_id = request.dish_id.strip().upper()
    item = await db.get(CartItem, (cart.id, dish_id))

    if request.quantity == 0:  # removing is always allowed
        if item is None:
            raise DomainError("NOT_FOUND", "That dish is not in your cart.", 404)
        await db.delete(item)
    else:
        dish = await db.get(Dish, dish_id)
        if dish is None:
            raise DomainError("NOT_FOUND", "No such dish.", 404)
        restrictions = restrictions_for(user, cart, request.exclude_allergens)
        restrictions.require(dish)
        restaurant = await db.get(Restaurant, dish.restaurant_id)
        require_orderable(user, restaurant, enforce_hours=enforce_hours)

        if cart.restaurant_id not in (None, restaurant.id):
            if not request.replace_cart:
                raise DomainError(
                    "DIFFERENT_RESTAURANT",
                    "Your cart has dishes from another restaurant. "
                    "Set replace_cart to start a new one.",
                    409,
                )
            await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
            item = None

        quantity = request.quantity
        if item is not None and request.mode == "add":
            quantity += item.quantity
        if quantity > MAX_QUANTITY:
            raise DomainError("OVER_LIMIT", f"At most {MAX_QUANTITY} of one dish.", 409)
        if item is None:
            db.add(CartItem(cart_id=cart.id, dish_id=dish.id, quantity=quantity))
        else:
            item.quantity = quantity
        cart.restaurant_id = restaurant.id

    await db.flush()
    lines = await cart_lines(db, cart)
    if not lines:
        cart.restaurant_id = None
        # A mentioned allergy stays until an order is placed or the cart is cleared,
        # so removing a dish and adding another cannot forget it. A spending limit
        # belongs to the dishes just removed.
        cart.constraints = cart.constraints | {"max_total": None}
    elif request.quantity:
        # Keep what the user said, so later calls and the order preview obey it too.
        max_total = tightest(cart.constraints.get("max_total"), request.max_total)
        total = sum(line.quantity * dish.price for line, dish in lines)
        if max_total is not None and total > max_total:
            raise DomainError(
                "OVER_LIMIT", f"That would cost ₹{total}, over the ₹{max_total} limit.", 409
            )
        stated = restrictions_for(user, cart, request.exclude_allergens).allergens
        cart.constraints = {
            "exclude_allergens": sorted(set(stated) - set(user.profile.allergens)),
            "max_total": max_total,
        }
    cart.version += 1
    await db.commit()
    return await describe(db, user, cart)


async def set_constraints(
    db: AsyncSession, user: User, *, max_total: int | None, allergens: list[str]
) -> None:
    """Record what the user said themselves.

    Unlike a tool argument, their own newest spending limit replaces the old one, up
    or down. Allergies are only ever added.
    """
    if max_total is None and not allergens:
        return
    cart = await lock_cart(db, user.id)
    stated = set(cart.constraints.get("exclude_allergens", [])) | set(allergens)
    updated = {
        "exclude_allergens": sorted(stated - set(user.profile.allergens)),
        "max_total": max_total or cart.constraints.get("max_total"),
    }
    if updated != cart.constraints:
        cart.constraints = updated
        cart.version += 1  # an earlier preview was made under other rules
    await db.commit()


async def view_cart(db: AsyncSession, user: User) -> CartView:
    cart = await db.scalar(select(Cart).where(Cart.user_id == user.id))
    if cart is None:
        return CartView(restaurant=None, items=[], total=0, max_total=None, warnings=[])
    return await describe(db, user, cart)


async def clear_cart(db: AsyncSession, user: User) -> CartView:
    cart = await lock_cart(db, user.id)
    await empty(db, cart)
    await db.commit()
    return await describe(db, user, cart)


async def empty(db: AsyncSession, cart: Cart) -> None:
    await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
    cart.restaurant_id, cart.constraints = None, {}
    cart.version += 1


def require_orderable(user: User, restaurant: Restaurant, *, enforce_hours: bool) -> None:
    if restaurant.city != user.profile.city:
        raise DomainError(
            "OUT_OF_CITY", f"{restaurant.name} does not deliver to {user.profile.city}.", 409
        )
    if not accepts_orders(
        restaurant.is_open, restaurant.opens_at, restaurant.closes_at, enforce_hours=enforce_hours
    ):
        raise DomainError("RESTAURANT_CLOSED", f"{restaurant.name} is closed.", 409)


async def describe(db: AsyncSession, user: User, cart: Cart) -> CartView:
    """The cart priced from the database, with anything that now breaks a rule flagged."""
    lines = await cart_lines(db, cart)
    restrictions = restrictions_for(user, cart)
    warnings = restrictions.warnings()
    for _, dish in lines:
        warnings += [
            f"{message} Remove it to order." for _, message in restrictions.violations(dish)
        ]
    restaurant = await db.get(Restaurant, cart.restaurant_id) if cart.restaurant_id else None
    if restaurant and restaurant.city != user.profile.city:
        warnings.append(f"{restaurant.name} does not deliver to {user.profile.city}.")
    items = [
        CartLine(
            dish_id=dish.id,
            name=dish.name,
            quantity=item.quantity,
            unit_price=dish.price,
            line_total=item.quantity * dish.price,
            veg_type=dish.veg_type,
        )
        for item, dish in lines
    ]
    return CartView(
        restaurant=CartRestaurant(id=restaurant.id, name=restaurant.name) if restaurant else None,
        items=items,
        total=sum(line.line_total for line in items),
        max_total=cart.constraints.get("max_total"),
        warnings=warnings,
    )

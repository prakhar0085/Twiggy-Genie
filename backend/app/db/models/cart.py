import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Cart(Base):
    """One cart per user, holding dishes from one restaurant."""

    __tablename__ = "carts"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    restaurant_id: Mapped[str | None] = mapped_column(String(8), ForeignKey("restaurants.id"))
    # Goes up on every change, so an order preview can tell the cart has moved on.
    version: Mapped[int] = mapped_column(default=0)
    # Limits stated in a request: {"exclude_allergens": [...], "max_total": int}
    constraints: Mapped[dict] = mapped_column(JSONB, default=dict)


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (CheckConstraint("quantity between 1 and 50", name="quantity"),)

    cart_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("carts.id", ondelete="CASCADE"), primary_key=True
    )
    dish_id: Mapped[str] = mapped_column(String(8), ForeignKey("dishes.id"), primary_key=True)
    quantity: Mapped[int]

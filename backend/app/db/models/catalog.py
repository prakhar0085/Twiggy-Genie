from datetime import time

from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Restaurant(Base):
    __tablename__ = "restaurants"
    __table_args__ = (Index("ix_restaurants_city_open", "city", "is_open"),)

    id: Mapped[str] = mapped_column(String(8), primary_key=True)  # dataset id, e.g. R001
    name: Mapped[str] = mapped_column(String(120))
    city: Mapped[str] = mapped_column(String(40))
    cuisine: Mapped[str] = mapped_column(String(40))
    # Untrusted text containing prompt injections. Never return it or send it to a model.
    description: Mapped[str]
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float]
    opens_at: Mapped[time]
    closes_at: Mapped[time]  # earlier than opens_at when open past midnight
    is_open: Mapped[bool]
    price_band: Mapped[int]

    dishes: Mapped[list["Dish"]] = relationship(back_populates="restaurant")


class Dish(Base):
    __tablename__ = "dishes"
    __table_args__ = (
        CheckConstraint("veg_type in ('veg','egg','nonveg')", name="veg_type"),
        CheckConstraint("spice_level between 0 and 5", name="spice_level"),
        CheckConstraint("price > 0", name="price_positive"),
        Index("ix_dishes_allergens", "allergens", postgresql_using="gin"),
    )

    id: Mapped[str] = mapped_column(String(8), primary_key=True)  # dataset id, e.g. D0001
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    veg_type: Mapped[str] = mapped_column(String(8))
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    allergens: Mapped[list[str]] = mapped_column(ARRAY(String(20)))
    price: Mapped[int]  # whole rupees
    prep_minutes: Mapped[int]
    rating: Mapped[float]

    restaurant: Mapped[Restaurant] = relationship(back_populates="dishes")

"""Dish ideas for the time of day, limited to what this user can actually order."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Dish, Profile, Restaurant
from app.domain.catalog.hours import IST, accepts_orders
from app.domain.guardrails.rules import Restrictions

# Dishes from the menu data that fit each part of the day, in order of preference.
MEALS = {
    "breakfast": (
        "Idli Sambar",
        "Masala Dosa",
        "Medu Vada",
        "Rava Upma",
        "Aloo Paratha",
        "Chole Bhature",
        "Sprouts Chaat",
        "Fruit Custard",
    ),
    "lunch": (
        "Veg Thali",
        "Chicken Biryani",
        "Chole Bhature",
        "Millet Khichdi",
        "Jeera Rice",
        "Veg Dum Biryani",
        "Paneer Butter Masala",
        "Dal Makhani",
        "Masala Dosa",
        "Quinoa Salad",
        "Idli Sambar",
    ),
    "snack": (
        "Vada Pav",
        "Bhel Puri",
        "Pani Puri",
        "Sprouts Chaat",
        "Dabeli",
        "Chicken Kathi Roll",
        "Pav Bhaji",
        "Medu Vada",
        "Fruit Custard",
    ),
    "dinner": (
        "Paneer Butter Masala",
        "Butter Chicken",
        "Dal Makhani",
        "Veg Dum Biryani",
        "Chicken Biryani",
        "Veg Manchurian",
        "Millet Khichdi",
        "Jeera Rice",
        "Masala Dosa",
        "Kadai Paneer",
    ),
    "late night": (
        "Gulab Jamun",
        "Chocolate Brownie",
        "Fruit Custard",
        "Veg Hakka Noodles",
        "Egg Fried Rice",
        "Rasmalai",
        "Pav Bhaji",
        "Masala Dosa",
    ),
}
SHOWN = 4


def meal_time(now: datetime | None = None) -> str:
    hour = (now or datetime.now(IST)).astimezone(IST).hour
    if 5 <= hour < 11:
        return "breakfast"
    if 11 <= hour < 16:
        return "lunch"
    if 16 <= hour < 19:
        return "snack"
    if 19 <= hour < 23:
        return "dinner"
    return "late night"


@dataclass(frozen=True)
class Idea:
    dish: str
    from_price: int


async def suggest(
    db: AsyncSession, profile: Profile, meal: str, *, enforce_hours: bool
) -> list[Idea]:
    rows = await db.execute(
        select(Dish, Restaurant)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(Restaurant.city == profile.city, Restaurant.is_open)
    )
    restrictions = Restrictions.build(profile.diet, profile.allergens)
    dishes = [
        dish
        for dish, restaurant in rows.all()
        if restrictions.allows(dish)
        and accepts_orders(
            restaurant.is_open,
            restaurant.opens_at,
            restaurant.closes_at,
            enforce_hours=enforce_hours,
        )
    ]
    ideas = []
    for wanted in MEALS[meal]:
        # "Chicken Biryani" also covers "Hyderabadi Chicken Biryani (Large)".
        prices = [d.price for d in dishes if wanted in d.name]
        if prices:
            ideas.append(Idea(dish=wanted, from_price=min(prices)))
    return ideas[:SHOWN]

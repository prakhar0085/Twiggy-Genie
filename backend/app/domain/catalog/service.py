"""Restaurant search and menus. No FastAPI, no LLM."""

import re

from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.errors import DomainError
from app.db.models import Cart, Dish, Profile, Restaurant
from app.domain.catalog.eta import distance_km, travel_minutes
from app.domain.catalog.hours import accepts_orders
from app.domain.guardrails.rules import Restrictions
from app.schemas.catalog import (
    DishInfo,
    Menu,
    RestaurantInfo,
    RestaurantMatch,
    SearchFilters,
    SearchResult,
)

DISHES_PER_RESTAURANT = 5

# Words people say that are never part of a dish name.
_FILLER = {
    "a",
    "an",
    "the",
    "some",
    "any",
    "one",
    "two",
    "me",
    "for",
    "with",
    "order",
    "please",
    "food",
    "dish",
    "dishes",
    "item",
    "meal",
    "lunch",
    "dinner",
    "breakfast",
    "snack",
    "light",
    "good",
    "nice",
    "tasty",
    "non",
    "nonveg",
    "non-veg",
    # Hinglish filler.
    "kuch",
    "chahiye",
    "wala",
    "wali",
    "khana",
    "mujhe",
    "ek",
    "accha",
    "achha",
}
_SPICY_WORDS = {"spicy", "teekha", "tikha", "teekhi", "tikhi"}
# Words from a whole sentence, which an assistant may pass as the query.
_FILLER |= {
    "something",
    "anything",
    "options",
    "option",
    "best",
    "popular",
    "cheap",
    "quick",
    "bites",
    "bite",
    "recommended",
    "recommend",
    "suggest",
    "show",
    "find",
    "get",
    "give",
    "want",
    "need",
    "i",
    "am",
    "is",
    "that",
    "which",
    "in",
    "of",
    "and",
    "or",
    "to",
    "from",
    "near",
    "today",
    "tonight",
    "now",
    "under",
    "below",
    "within",
    "upto",
    "rupees",
    "rs",
    "minutes",
    "mins",
    "arrives",
    "arriving",
    "delivery",
    "delivered",
}
_SAME_MEANING = {"sweet": "dessert", "sweets": "dessert", "meetha": "dessert"}
_WITHOUT = re.compile(r"\b(?:no|without)\s+\w+")
_VEG_WORDS = {"veg", "vegetarian", "veggie"}
_SPICY = 3
CUISINES = (
    "Biryani",
    "Chinese",
    "Desserts",
    "Healthy",
    "North Indian",
    "Seafood",
    "South Indian",
    "Street Food",
)
# Too broad to narrow anything here: every kitchen in the data is one of the above.
_ANY_CUISINE = {"any", "indian", "all"}
_FREE_FROM = re.compile(r"\b\w+[- ]free\b")


def _known_cuisine(said: str) -> str | None:
    """The data's name for a cuisine: "sweets" means "Desserts", "Chinese food" "Chinese"."""
    words = said.lower().replace("-", " ").replace("_", " ").split()
    spoken = " ".join(words)
    if spoken != "street food":  # here "food" is part of the name
        spoken = " ".join(w for w in words if w not in ("food", "cuisine", "dishes"))
    wanted = _SAME_MEANING.get(spoken, spoken).rstrip("s")
    return next((c for c in CUISINES if c.lower().rstrip("s") == wanted), None)


def _read_query(query: str) -> tuple[list[str], bool, bool, bool]:
    """(words to match, veg wanted, spicy wanted, Jain wanted).

    "veg", "spicy" and the like describe a dish instead of naming it, so requiring them
    in the name would find nothing. Plural "s" is removed: "dosas" finds "Masala Dosa".
    """
    # "gluten free" is an allergy, handled by the allergen rules, not a dish name.
    # "no peanuts" must not become a search for peanuts; allergies are applied elsewhere.
    text = _WITHOUT.sub(" ", _FREE_FROM.sub(" ", query.lower().replace(",", " ")))
    said = [_SAME_MEANING.get(w, w) for w in text.replace("₹", " ").split() if not w.isdigit()]
    veg = bool(_VEG_WORDS & set(said)) and "non" not in said
    ignored = _FILLER | _VEG_WORDS | _SPICY_WORDS | {"jain"}
    words = [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in said if w not in ignored]
    words = [w for w in words if w not in ignored]  # "snacks" is filler as "snack" too
    return words, veg, bool(_SPICY_WORDS & set(said)), "jain" in said


async def restaurant_named(db: AsyncSession, said: str) -> str | None:
    """A restaurant the words name, such as "spice house 7", whether or not it exists.

    Names in the data are numbered, and the number is what tells two of them apart.
    """
    names = await db.scalars(select(Restaurant.name))
    stems = {re.escape(n.lower().rsplit(" ", 1)[0]) for n in names if n[-1:].isdigit()}
    if not stems:
        return None
    found = re.search(rf"\b(?:{'|'.join(stems)}) \d+\b", " ".join(said.lower().split()))
    return found.group(0) if found else None


async def missing_restaurant(db: AsyncSession, said: str, city: str) -> str | None:
    """The name of a restaurant the words ask for that is not in this city."""
    if not (named := await restaurant_named(db, said)):
        return None
    here = await db.scalar(
        select(Restaurant.id).where(func.lower(Restaurant.name) == named, Restaurant.city == city)
    )
    return None if here else named.title()


def _is_dish_match(dish: Dish, restaurant: Restaurant, words: list[str]) -> bool:
    text = f"{dish.name} | {restaurant.cuisine}".lower()
    return all(word in text for word in words)


def _has(column: InstrumentedAttribute[str], word: str) -> ColumnElement[bool]:
    return column.icontains(word, autoescape=True)  # % and _ are taken literally


def _travel(restaurant: Restaurant, profile: Profile) -> int:
    return travel_minutes(distance_km(profile.lat, profile.lng, restaurant.lat, restaurant.lng))


def _dish_info(dish: Dish, travel: int | None) -> DishInfo:
    return DishInfo(
        id=dish.id,
        name=dish.name,
        price=dish.price,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        allergens=dish.allergens,
        rating=dish.rating,
        eta_minutes=None if travel is None else dish.prep_minutes + travel,
    )


def _restaurant_info(restaurant: Restaurant, *, enforce_hours: bool) -> dict:
    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "rating": restaurant.rating,
        "price_band": restaurant.price_band,
        "is_open": accepts_orders(
            restaurant.is_open,
            restaurant.opens_at,
            restaurant.closes_at,
            enforce_hours=enforce_hours,
        ),
    }


async def _cart_allergens(db: AsyncSession, profile: Profile) -> list[str]:
    """Allergies stated during the current order, saved on the cart."""
    constraints = await db.scalar(select(Cart.constraints).where(Cart.user_id == profile.user_id))
    return (constraints or {}).get("exclude_allergens", [])


async def search(
    db: AsyncSession, profile: Profile, filters: SearchFilters, *, enforce_hours: bool
) -> SearchResult:
    """Open restaurants in the user's city that have at least one matching dish."""
    query = (
        select(Dish, Restaurant)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(Restaurant.city == profile.city, Restaurant.is_open)
    )
    words, veg_named, spicy_named, jain_named = _read_query(filters.query or "")
    cuisine = (filters.cuisine or "").strip()
    if cuisine.lower() in _VEG_WORDS:  # a diet, though models often send it as a cuisine
        cuisine, veg_named = "", True
    elif cuisine.lower() == "jain":
        cuisine, jain_named = "", True
    elif cuisine.lower() in _ANY_CUISINE:
        cuisine = ""
    else:
        cuisine = _known_cuisine(cuisine) or cuisine
    if named := await restaurant_named(db, filters.query or ""):
        query = query.where(func.lower(Restaurant.name) == named)
        words = [w for w in words if w not in named.split()]
    if words:
        # Either a dish search ("chinese noodles": each word in the dish name or cuisine)
        # or a restaurant search (every word in its name). Words are never split between
        # a restaurant name and a dish: "masala dosa" must not match any masala at "Dosa Co".
        query = query.where(
            or_(
                and_(*(or_(_has(Dish.name, w), _has(Restaurant.cuisine, w)) for w in words)),
                and_(*(_has(Restaurant.name, w) for w in words)),
            )
        )
    if cuisine:
        query = query.where(Restaurant.cuisine.ilike(cuisine))
    if spicy_named:
        query = query.where(Dish.spice_level >= _SPICY)
    if jain_named:
        query = query.where(Dish.veg_type == "veg", Dish.jain_friendly)
    if filters.veg_only or veg_named:
        query = query.where(Dish.veg_type == "veg")
    if filters.min_rating is not None:
        query = query.where(Restaurant.rating >= filters.min_rating)
    if filters.max_price is not None:
        query = query.where(Dish.price <= filters.max_price)
    if filters.min_spice is not None:
        query = query.where(Dish.spice_level >= filters.min_spice)
    if filters.max_spice is not None:
        query = query.where(Dish.spice_level <= filters.max_spice)

    restrictions = Restrictions.build(
        profile.diet,
        profile.allergens,
        filters.exclude_allergens,
        await _cart_allergens(db, profile),
    )
    rows = (await db.execute(query)).all()
    # A dish search wins over a restaurant search: "dosa" means dosas, not everything
    # sold at "Dosa Junction". Restaurant names count only when no dish matches.
    if words and (named := [row for row in rows if _is_dish_match(*row, words)]):
        rows = named
    grouped: dict[str, tuple[Restaurant, list[DishInfo]]] = {}
    for dish, restaurant in rows:
        if not restrictions.allows(dish):
            continue
        info = _dish_info(dish, _travel(restaurant, profile))
        if filters.max_eta_minutes is not None and info.eta_minutes > filters.max_eta_minutes:
            continue
        grouped.setdefault(restaurant.id, (restaurant, []))[1].append(info)

    dish_order = {
        "rating": lambda d: (-d.rating, d.price, d.id),
        "eta": lambda d: (d.eta_minutes, -d.rating, d.id),
        "price": lambda d: (d.price, -d.rating, d.id),
    }[filters.sort]
    matches = []
    for restaurant, dishes in grouped.values():
        info = _restaurant_info(restaurant, enforce_hours=enforce_hours)
        if not info["is_open"]:
            continue
        dishes.sort(key=dish_order)
        matches.append(
            RestaurantMatch(
                **info,
                eta_minutes=min(d.eta_minutes for d in dishes),
                matching_dish_count=len(dishes),
                dishes=dishes[:DISHES_PER_RESTAURANT],
            )
        )
    restaurant_order = {
        "rating": lambda r: (-r.rating, r.eta_minutes, r.id),
        "eta": lambda r: (r.eta_minutes, -r.rating, r.id),
        "price": lambda r: (r.dishes[0].price, -r.rating, r.id),
    }[filters.sort]
    matches.sort(key=restaurant_order)
    return SearchResult(
        restaurants=matches[: filters.limit],
        total_restaurants=len(matches),
        warnings=restrictions.warnings(),
    )


async def menu(
    db: AsyncSession, profile: Profile, restaurant_id: str, *, enforce_hours: bool
) -> Menu:
    restaurant = await db.get(Restaurant, restaurant_id.strip().upper())
    if restaurant is None:
        raise DomainError("NOT_FOUND", "No such restaurant.", 404)
    delivers = restaurant.city == profile.city
    travel = _travel(restaurant, profile) if delivers else None
    dishes = await db.scalars(
        select(Dish).where(Dish.restaurant_id == restaurant.id).order_by(Dish.id)
    )
    restrictions = Restrictions.build(
        profile.diet, profile.allergens, await _cart_allergens(db, profile)
    )
    everything = dishes.all()
    safe = [dish for dish in everything if restrictions.allows(dish)]
    return Menu(
        hidden_unsafe_count=len(everything) - len(safe),
        warnings=restrictions.warnings(),
        restaurant=RestaurantInfo(**_restaurant_info(restaurant, enforce_hours=enforce_hours)),
        delivers_to_you=delivers,
        items=[_dish_info(dish, travel) for dish in safe],
    )

"""What the catalogue returns. There is deliberately no free-text restaurant field:
descriptions in the data contain prompt injections.
"""

from typing import Literal

from pydantic import BaseModel, Field


class SearchFilters(BaseModel):
    query: str | None = Field(
        default=None, max_length=80, description="Dish, cuisine or restaurant"
    )
    cuisine: str | None = Field(
        default=None,
        max_length=40,
        description="Biryani, Chinese, Desserts, Healthy, North Indian, Seafood, South Indian "
        "or Street Food. Leave out unless the user asked for one.",
    )
    veg_only: bool = False
    exclude_allergens: list[str] = Field(
        default_factory=list, max_length=20, description="Added to the profile's allergens"
    )
    min_rating: float | None = Field(default=None, ge=0, le=5, description="Restaurant rating")
    max_price: int | None = Field(default=None, gt=0, description="Price of one dish, rupees")
    min_spice: int | None = Field(default=None, ge=0, le=5)
    max_spice: int | None = Field(default=None, ge=0, le=5)
    max_eta_minutes: int | None = Field(default=None, gt=0)
    sort: Literal["rating", "eta", "price"] = "rating"
    limit: int = Field(default=10, ge=1, le=30, description="Restaurants to return")


class DishInfo(BaseModel):
    id: str
    name: str
    price: int
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    rating: float
    eta_minutes: int | None


class RestaurantInfo(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    price_band: int
    is_open: bool


class RestaurantMatch(RestaurantInfo):
    eta_minutes: int
    matching_dish_count: int
    dishes: list[DishInfo]


class SearchResult(BaseModel):
    restaurants: list[RestaurantMatch]
    total_restaurants: int
    warnings: list[str] = []


class Menu(BaseModel):
    restaurant: RestaurantInfo
    delivers_to_you: bool
    items: list[DishInfo]  # only dishes that are safe for the user
    hidden_unsafe_count: int
    warnings: list[str] = []

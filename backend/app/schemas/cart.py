from typing import Literal

from pydantic import BaseModel, Field

MAX_QUANTITY = 50


class AddToCart(BaseModel):
    dish_id: str = Field(max_length=8)
    quantity: int = Field(default=1, ge=0, le=MAX_QUANTITY)
    mode: Literal["add", "set"] = Field(
        default="add", description="add to the quantity, or set it (set 0 removes the dish)"
    )
    replace_cart: bool = Field(
        default=False, description="Empty the cart first if it holds another restaurant's dishes"
    )
    exclude_allergens: list[str] = Field(
        default_factory=list, max_length=20, description="Added to the profile's allergens"
    )
    max_total: int | None = Field(
        default=None, gt=0, description="The most the user said the order may cost, rupees"
    )


class CartLine(BaseModel):
    dish_id: str
    name: str
    quantity: int
    unit_price: int
    line_total: int
    veg_type: str | None = None


class CartRestaurant(BaseModel):
    id: str
    name: str


class CartView(BaseModel):
    restaurant: CartRestaurant | None
    items: list[CartLine]
    total: int
    max_total: int | None
    warnings: list[str]

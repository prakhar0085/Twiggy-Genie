from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.cart import CartLine, CartRestaurant


class PreviewRequest(BaseModel):
    max_total: int | None = Field(
        default=None, gt=0, description="The most the user said the order may cost, rupees"
    )


class DeliveryAddress(BaseModel):
    address_line: str
    city: str


class OrderPreview(BaseModel):
    confirmation_id: str
    expires_at: datetime
    restaurant: CartRestaurant
    items: list[CartLine]
    total: int
    eta_minutes: int
    address: DeliveryAddress
    requires_high_value_ack: bool
    over_budget: bool
    warnings: list[str]


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(max_length=64)
    acknowledge_high_value: bool = Field(
        default=False,
        description="Set only after the user separately confirmed an order above ₹2,000",
    )
    acknowledge_over_budget: bool = Field(
        default=False,
        description="Set only after the user accepted a total over their usual budget",
    )


class OrderEventView(BaseModel):
    status: str
    at: datetime


class OrderView(BaseModel):
    order_id: str
    status: str
    restaurant: CartRestaurant
    items: list[CartLine]
    total: int
    address: DeliveryAddress
    eta_minutes: int  # minutes still to wait; 0 once delivered or cancelled
    can_cancel: bool
    placed_at: datetime
    history: list[OrderEventView]


class PlacedOrder(BaseModel):
    order_id: str
    status: str
    total: int
    eta_minutes: int

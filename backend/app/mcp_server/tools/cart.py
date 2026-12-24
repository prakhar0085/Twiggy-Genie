"""add_to_cart and view_cart."""

from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp_types import ToolAnnotations
from pydantic import Field

from app.core.config import Settings
from app.db.session import Database
from app.domain.cart import service
from app.mcp_server.context import caller
from app.schemas.cart import MAX_QUANTITY, AddToCart, CartView


def register(server: MCPServer, database: Database, settings: Settings) -> None:
    @server.tool()
    async def add_to_cart(
        dish_id: Annotated[str, Field(max_length=8, description="From search or menu, e.g. D0001")],
        quantity: Annotated[int, Field(ge=0, le=MAX_QUANTITY)] = 1,
        mode: Annotated[
            Literal["add", "set"],
            Field(description="add to the quantity, or set it; set with 0 removes the dish"),
        ] = "add",
        replace_cart: Annotated[
            bool,
            Field(description="Empty the cart first if it holds another restaurant's dishes"),
        ] = False,
        exclude_allergens: Annotated[
            list[str] | None,
            Field(description="Allergies the user mentioned, added to the profile's"),
        ] = None,
        max_total: Annotated[
            int | None,
            Field(gt=0, description="The most the user said the order may cost, in rupees"),
        ] = None,
    ) -> CartView:
        """Add a dish to the cart, change its quantity or remove it.

        Dishes that break the user's diet or allergies are refused. "Make it two" is
        mode set with quantity 2. To swap a dish, add the new one, then set the old to 0.
        """
        request = AddToCart(
            dish_id=dish_id,
            quantity=quantity,
            mode=mode,
            replace_cart=replace_cart,
            exclude_allergens=exclude_allergens or [],
            max_total=max_total,
        )
        async with caller(database) as (db, user):
            return await service.add_to_cart(
                db, user, request, enforce_hours=settings.enforce_open_hours
            )

    @server.tool(annotations=ToolAnnotations(read_only_hint=True))
    async def view_cart() -> CartView:
        """The current cart with prices, total and any warnings."""
        async with caller(database) as (db, user):
            return await service.view_cart(db, user)

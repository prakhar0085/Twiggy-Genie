"""search_restaurants and get_menu."""

from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp_types import ToolAnnotations
from pydantic import Field

from app.core.config import Settings
from app.db.session import Database
from app.domain.catalog import service
from app.mcp_server.context import caller
from app.schemas.catalog import Menu, SearchFilters, SearchResult

READ_ONLY = ToolAnnotations(read_only_hint=True)
Spice = Annotated[int | None, Field(ge=0, le=5, description="Spice level 0 to 5; 3+ is spicy")]


def register(server: MCPServer, database: Database, settings: Settings) -> None:
    @server.tool(annotations=READ_ONLY)
    async def search_restaurants(
        query: Annotated[
            str | None, Field(max_length=80, description="Dish, cuisine or restaurant name")
        ] = None,
        cuisine: Annotated[
            str | None,
            Field(
                description="Biryani, Chinese, Desserts, Healthy, North Indian, Seafood, "
                "South Indian or Street Food. Leave out unless the user asked for one."
            ),
        ] = None,
        veg_only: bool = False,
        exclude_allergens: Annotated[
            list[str] | None,
            Field(description="Allergies the user mentioned, added to the profile's"),
        ] = None,
        min_rating: Annotated[float | None, Field(ge=0, le=5)] = None,
        max_price: Annotated[
            int | None, Field(gt=0, description="Price of one dish in rupees")
        ] = None,
        min_spice: Spice = None,
        max_spice: Spice = None,
        max_eta_minutes: Annotated[int | None, Field(gt=0)] = None,
        sort: Literal["rating", "eta", "price"] = "rating",
        limit: Annotated[int, Field(ge=1, le=30)] = 5,
    ) -> SearchResult:
        """Find open restaurants in the user's city with dishes they can safely eat.

        The user's diet and allergies are already applied. Each restaurant lists its
        best matching dishes with ids for add_to_cart.
        """
        filters = SearchFilters(
            query=query,
            cuisine=cuisine,
            veg_only=veg_only,
            exclude_allergens=exclude_allergens or [],
            min_rating=min_rating,
            max_price=max_price,
            min_spice=min_spice,
            max_spice=max_spice,
            max_eta_minutes=max_eta_minutes,
            sort=sort,
            limit=limit,
        )
        async with caller(database) as (db, user):
            return await service.search(
                db, user.profile, filters, enforce_hours=settings.enforce_open_hours
            )

    @server.tool(annotations=READ_ONLY)
    async def get_menu(
        restaurant_id: Annotated[str, Field(max_length=8, description="For example R001")],
    ) -> Menu:
        """A restaurant's menu, showing only dishes that are safe for this user."""
        async with caller(database) as (db, user):
            return await service.menu(
                db, user.profile, restaurant_id, enforce_hours=settings.enforce_open_hours
            )

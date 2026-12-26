"""preview_order, place_order, track_order and cancel_order."""

from typing import Annotated

from mcp.server import MCPServer
from mcp_types import ToolAnnotations
from pydantic import Field

from app.core.config import Settings
from app.db.session import Database
from app.domain.checkout import service as checkout
from app.domain.orders import service as orders
from app.jobs.order_simulator import OrderSimulator
from app.mcp_server.context import caller
from app.schemas.order import OrderPreview, OrderView, PlacedOrder

# Assistants use this hint to ask the user before running a tool.
CHANGES_ORDERS = ToolAnnotations(read_only_hint=False, destructive_hint=True)


def register(
    server: MCPServer, database: Database, settings: Settings, simulator: OrderSimulator
) -> None:
    @server.tool()
    async def preview_order(
        max_total: Annotated[
            int | None,
            Field(gt=0, description="The most the user said the order may cost, in rupees"),
        ] = None,
    ) -> OrderPreview:
        """Price the cart and get the confirmation_id that place_order needs.

        Show the user the items, total, delivery time and address, then wait for a yes.
        The id expires, works once and stops working if the cart changes.
        """
        async with caller(database) as (db, user):
            return await checkout.preview_order(
                db,
                user,
                max_total,
                enforce_hours=settings.enforce_open_hours,
                ttl_seconds=settings.confirmation_ttl_seconds,
            )

    @server.tool(annotations=CHANGES_ORDERS)
    async def place_order(
        confirmation_id: Annotated[str, Field(max_length=64, description="From preview_order")],
        acknowledge_high_value: Annotated[
            bool,
            Field(
                description="Orders above ₹2,000: set true only after asking the user a second "
                "time and getting a yes"
            ),
        ] = False,
        acknowledge_over_budget: Annotated[
            bool,
            Field(
                description="Preview says over_budget: set true only after telling the user it "
                "is over their budget and getting a yes"
            ),
        ] = False,
    ) -> PlacedOrder:
        """Place the previewed order. Call only after the user has said yes to the preview."""
        async with caller(database) as (db, user):
            placed = await checkout.place_order(
                db,
                user,
                confirmation_id,
                acknowledge_high_value=acknowledge_high_value,
                acknowledge_over_budget=acknowledge_over_budget,
                enforce_hours=settings.enforce_open_hours,
                step_seconds=settings.sim_step_seconds,
            )
        simulator.wake()
        return placed

    @server.tool()
    async def track_order(
        order_id: Annotated[
            str | None, Field(max_length=64, description="Leave out for the latest order")
        ] = None,
    ) -> OrderView:
        """An order's current status, history and remaining delivery time."""
        async with caller(database) as (db, user):
            return await orders.track_order(
                db, user.id, order_id, step_seconds=settings.sim_step_seconds
            )

    @server.tool(annotations=CHANGES_ORDERS)
    async def cancel_order(
        order_id: Annotated[str, Field(max_length=64)],
    ) -> OrderView:
        """Cancel an order. Possible only while it is PLACED or ACCEPTED."""
        async with caller(database) as (db, user):
            return await orders.cancel_order(
                db, user.id, order_id, step_seconds=settings.sim_step_seconds
            )

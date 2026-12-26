"""Ordering from start to finish through /mcp."""

import pytest
from mcp import Client
from test_mcp_cart import call, plain_dishes, refusal
from test_mcp_catalog import assistant

pytestmark = pytest.mark.usefixtures("catalog")


async def previewed(client: Client, quantity: int = 1) -> dict:
    dish = (await plain_dishes(client))[0]
    await call(client, "add_to_cart", dish_id=dish["id"], quantity=quantity)
    return await call(client, "preview_order")


async def test_preview_place_track_cancel(db_server: str) -> None:
    async with assistant(db_server, []) as (client, _):
        preview = await previewed(client, quantity=2)
        arguments = {"confirmation_id": preview["confirmation_id"]}
        if preview["over_budget"]:
            assert "OVER_BUDGET_ACK_REQUIRED" in await refusal(client, "place_order", **arguments)
            arguments["acknowledge_over_budget"] = True
        placed = await call(client, "place_order", **arguments)
        assert placed["status"] == "PLACED" and placed["total"] == preview["total"]
        latest = await call(client, "track_order")
        assert latest["order_id"] == placed["order_id"]
        cancelled = await call(client, "cancel_order", order_id=placed["order_id"])
        assert cancelled["status"] == "CANCELLED"
        assert "NOT_CANCELLABLE" in await refusal(
            client, "cancel_order", order_id=placed["order_id"]
        )


async def test_place_order_needs_a_valid_unused_confirmation(db_server: str) -> None:
    async with assistant(db_server, []) as (client, _):
        assert "confirmation_id" in await refusal(client, "place_order")
        assert "CONFIRMATION_INVALID" in await refusal(
            client, "place_order", confirmation_id="made-up"
        )
        preview = await previewed(client)
        await call(client, "place_order", confirmation_id=preview["confirmation_id"])
        assert "CONFIRMATION_USED" in await refusal(
            client, "place_order", confirmation_id=preview["confirmation_id"]
        )


async def test_a_large_order_needs_the_second_yes(db_server: str) -> None:
    async with assistant(db_server, []) as (client, _):
        preview = await previewed(client, quantity=40)
        assert preview["requires_high_value_ack"]
        arguments = {
            "confirmation_id": preview["confirmation_id"],
            "acknowledge_over_budget": True,
        }
        assert "HIGH_VALUE_ACK_REQUIRED" in await refusal(client, "place_order", **arguments)
        await call(client, "place_order", **arguments, acknowledge_high_value=True)


async def test_another_users_order_and_confirmation_are_invisible(db_server: str) -> None:
    async with assistant(db_server, []) as (owner, _), assistant(db_server, []) as (other, _):
        preview = await previewed(owner)
        await previewed(other)
        stolen = {"confirmation_id": preview["confirmation_id"]}
        assert "CONFIRMATION_INVALID" in await refusal(other, "place_order", **stolen)
        order = await call(owner, "place_order", **stolen)
        for tool in ("track_order", "cancel_order"):
            assert "NOT_FOUND" in await refusal(other, tool, order_id=order["order_id"])

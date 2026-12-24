"""add_to_cart and view_cart, called the way an assistant calls them."""

import pytest
from mcp import Client
from test_mcp_catalog import assistant

from scripts.seed import load_rows

DISHES = load_rows()[1]
pytestmark = pytest.mark.usefixtures("catalog")


async def call(client: Client, tool: str, **arguments: object) -> dict:
    result = await client.call_tool(tool, arguments)
    assert not result.is_error, result.content
    return result.structured_content


async def refusal(client: Client, tool: str, **arguments: object) -> str:
    result = await client.call_tool(tool, arguments)
    assert result.is_error
    return result.content[0].text


async def plain_dishes(client: Client) -> list[dict]:
    menu = await call(client, "get_menu", restaurant_id="R001")
    return [d for d in menu["items"] if not d["allergens"]]


async def test_add_change_swap_and_view(db_server: str) -> None:
    async with assistant(db_server, []) as (client, _):
        first, second = (await plain_dishes(client))[:2]
        assert (await call(client, "view_cart"))["items"] == []
        await call(client, "add_to_cart", dish_id=first["id"])
        two = await call(client, "add_to_cart", dish_id=first["id"], mode="set", quantity=2)
        assert two["total"] == 2 * first["price"]
        await call(client, "add_to_cart", dish_id=second["id"])
        swapped = await call(client, "add_to_cart", dish_id=first["id"], mode="set", quantity=0)
        assert await call(client, "view_cart") == swapped
        assert [line["dish_id"] for line in swapped["items"]] == [second["id"]]


@pytest.mark.parametrize(
    ("wanted", "code"),
    [
        (lambda d: d["veg_type"] == "veg" and "peanut" in d["allergens"], "ALLERGEN_CONFLICT"),
        (lambda d: d["veg_type"] == "nonveg", "DIET_CONFLICT"),
        (
            lambda d: (
                d["restaurant_id"] == "R013"
                and d["veg_type"] == "veg"
                and "peanut" not in d["allergens"]
            ),
            "RESTAURANT_CLOSED",
        ),
    ],
)
async def test_unsafe_dishes_are_refused(db_server: str, wanted, code: str) -> None:
    dish = next(d for d in DISHES if wanted(d))
    async with assistant(db_server, ["peanuts"]) as (client, _):
        assert code in await refusal(client, "add_to_cart", dish_id=dish["id"])
        assert (await call(client, "view_cart"))["items"] == []


async def test_a_stated_limit_holds_on_later_calls(db_server: str) -> None:
    async with assistant(db_server, []) as (client, _):
        dish = (await plain_dishes(client))[0]
        await call(client, "add_to_cart", dish_id=dish["id"], max_total=dish["price"])
        assert "OVER_LIMIT" in await refusal(client, "add_to_cart", dish_id=dish["id"])


async def test_each_token_has_its_own_cart(db_server: str) -> None:
    async with assistant(db_server, []) as (first, _), assistant(db_server, []) as (second, _):
        dish = (await plain_dishes(first))[0]
        await call(first, "add_to_cart", dish_id=dish["id"])
        assert (await call(second, "view_cart"))["items"] == []

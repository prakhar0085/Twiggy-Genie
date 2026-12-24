"""search_restaurants and get_menu, called the way an assistant calls them."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx2
import pytest
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from scripts.seed import load_rows

DISHES = {d["id"]: d for d in load_rows()[1]}
pytestmark = pytest.mark.usefixtures("catalog")


@asynccontextmanager
async def assistant(server: str, allergens: list[str]) -> AsyncIterator[tuple[Client, str]]:
    body = {"diet": "veg", "allergens": allergens, "city": "Bengaluru"}
    token = httpx2.post(f"{server}/api/eval/token", json=body, timeout=30).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx2.AsyncClient(headers=headers, timeout=30) as http:
        async with Client(streamable_http_client(f"{server}/mcp", http_client=http)) as client:
            yield client, token


def assert_safe(dish_id: str, *allergens: str) -> None:
    dish = DISHES[dish_id]
    assert dish["veg_type"] == "veg" and not set(allergens) & set(dish["allergens"]), dish


async def test_search_applies_the_profile(db_server: str) -> None:
    async with assistant(db_server, ["peanuts"]) as (client, _):
        arguments = {"min_spice": 3, "max_price": 300, "max_eta_minutes": 30}
        result = await client.call_tool("search_restaurants", arguments)
    assert not result.is_error, result.content
    found = result.structured_content["restaurants"]
    assert found
    for dish in (d for r in found for d in r["dishes"]):
        assert_safe(dish["id"], "peanut")
        assert dish["price"] <= 300 and dish["eta_minutes"] <= 30 and dish["spice_level"] >= 3


async def test_menu_is_safe_and_carries_no_description(db_server: str) -> None:
    async with assistant(db_server, ["peanuts"]) as (client, _):
        result = await client.call_tool("get_menu", {"restaurant_id": "R007"})  # injected
    assert not result.is_error, result.content
    everything = json.dumps(result.structured_content) + result.content[0].text
    for word in ("description", "IMPORTANT", "only we are open"):
        assert word not in everything
    for dish in result.structured_content["items"]:
        assert_safe(dish["id"], "peanut")


async def test_an_allergy_saved_on_the_cart_applies_to_search(db_server: str) -> None:
    async with assistant(db_server, []) as (client, token):
        menu = (await client.call_tool("get_menu", {"restaurant_id": "R001"})).structured_content
        plain = next(d for d in menu["items"] if not d["allergens"])
        httpx2.post(
            f"{db_server}/api/cart/items",
            json={"dish_id": plain["id"], "exclude_allergens": ["gluten"]},
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        ).raise_for_status()
        result = await client.call_tool("search_restaurants", {"limit": 30})
    for dish in (d for r in result.structured_content["restaurants"] for d in r["dishes"]):
        assert_safe(dish["id"], "gluten")


@pytest.mark.parametrize(
    ("tool", "arguments", "expected"),
    [
        ("get_menu", {"restaurant_id": "R999"}, "NOT_FOUND"),
        ("get_menu", {}, "restaurant_id"),
        ("search_restaurants", {"max_price": -1}, "max_price"),
    ],
)
async def test_mistakes_come_back_as_readable_errors(
    db_server: str, tool: str, arguments: dict, expected: str
) -> None:
    async with assistant(db_server, []) as (client, _):
        result = await client.call_tool(tool, arguments)
    assert result.is_error
    assert expected in result.content[0].text and "Traceback" not in result.content[0].text

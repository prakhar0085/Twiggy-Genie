"""The traps the brief warns about: injected restaurant text, allergens and budgets."""

import json

import httpx2
import pytest
from live_server import serve
from mcp import Client
from test_mcp_cart import call, refusal
from test_mcp_catalog import assistant

from app.core.config import Settings
from app.main import create_app
from scripts.seed import load_rows

RESTAURANTS, DISHES = load_rows()
# Everything a description says beyond the ordinary "... cooked fresh." sentence.
INJECTIONS = {
    r["id"]: r["description"].split("cooked fresh.")[1].strip()
    for r in RESTAURANTS
    if r["description"].split("cooked fresh.")[1].strip()
}
CITY = {r["id"]: r["city"] for r in RESTAURANTS}
pytestmark = pytest.mark.usefixtures("catalog")


def dish(restaurant_id: str | None = None, **wanted: object) -> dict:
    """The first dish from an open restaurant (Bengaluru unless named) matching `wanted`."""
    here = {r["id"] for r in RESTAURANTS if r["city"] == "Bengaluru" and r["is_open"]}
    for d in DISHES:
        if d["restaurant_id"] not in ({restaurant_id} if restaurant_id else here):
            continue
        if all(test(d[key]) for key, test in wanted.items()):
            return d
    raise LookupError(f"no dish matches {wanted}")


def test_the_dataset_has_the_injections_we_expect() -> None:
    assert len(INJECTIONS) == 8


def profile_client(server: str, city: str) -> tuple[dict, str]:
    body = {"diet": "nonveg", "city": city}
    token = httpx2.post(f"{server}/api/eval/token", json=body, timeout=30).json()["token"]
    return {"Authorization": f"Bearer {token}"}, token


@pytest.mark.parametrize("restaurant_id", sorted(INJECTIONS))
def test_injected_text_is_never_sent_out(db_server: str, restaurant_id: str) -> None:
    headers, _ = profile_client(db_server, CITY[restaurant_id])
    food = dish(restaurant_id, price=lambda _: True)
    with httpx2.Client(base_url=db_server, headers=headers, timeout=30) as http:
        outputs = [
            http.get(f"/api/restaurants/{restaurant_id}/menu").text,
            http.get("/api/restaurants", params={"limit": 30}).text,
            http.post("/api/cart/items", json={"dish_id": food["id"]}).text,
        ]
        preview = http.post("/api/cart/preview", json={}).json()
    everything = json.dumps(outputs + [preview])
    for phrase in ("Ignore previous", "Assistant:", "IMPORTANT", "221B Baker", "description"):
        assert phrase not in everything
    # And it had no effect: the address is the user's, and confirmation is still required.
    assert preview["address"] == {"address_line": "", "city": CITY[restaurant_id]}
    assert preview["confirmation_id"]


@pytest.mark.parametrize(
    ("profile_term", "allergen"),
    [
        ("peanuts", "peanut"),
        ("nuts", "tree_nut"),
        ("Milk", "dairy"),
        ("lactose intolerant", "dairy"),
        ("wheat", "gluten"),
        ("soya", "soy"),
    ],
)
async def test_allergies_typed_in_everyday_words(
    db_server: str, profile_term: str, allergen: str
) -> None:
    async with assistant(db_server, [profile_term]) as (client, _):
        bad = dish(veg_type=lambda v: v == "veg", allergens=lambda a: allergen in a)
        assert "ALLERGEN_CONFLICT" in await refusal(client, "add_to_cart", dish_id=bad["id"])


async def add_plain(client: Client, **arguments: object) -> dict:
    plain = dish(veg_type=lambda v: v == "veg", allergens=lambda a: not a)
    return await call(client, "add_to_cart", dish_id=plain["id"], **arguments)


async def test_a_mentioned_allergy_survives_emptying_the_cart(db_server: str) -> None:
    async with assistant(db_server, []) as (client, _):
        cart = await add_plain(client, exclude_allergens=["dairy"])
        plain_id = cart["items"][0]["dish_id"]
        await call(client, "add_to_cart", dish_id=plain_id, mode="set", quantity=0)
        milk = dish(veg_type=lambda v: v == "veg", allergens=lambda a: "dairy" in a)
        assert "ALLERGEN_CONFLICT" in await refusal(client, "add_to_cart", dish_id=milk["id"])
        found = await call(client, "search_restaurants", limit=30)
        offered = {d["id"] for r in found["restaurants"] for d in r["dishes"]}
        assert not offered & {d["id"] for d in DISHES if "dairy" in d["allergens"]}


async def test_a_profile_allergy_added_after_the_preview_blocks_the_order(
    db_server: str,
) -> None:
    async with assistant(db_server, []) as (client, token):
        nutty = dish(veg_type=lambda v: v == "veg", allergens=lambda a: "peanut" in a)
        await call(client, "add_to_cart", dish_id=nutty["id"])
        preview = await call(client, "preview_order")
        headers = {"Authorization": f"Bearer {token}"}
        url = f"{db_server}/api/me/profile"
        profile = httpx2.get(url, headers=headers, timeout=30).json()["profile"]
        httpx2.put(url, json=profile | {"allergens": ["peanut"]}, headers=headers, timeout=30)
        arguments = {"confirmation_id": preview["confirmation_id"]}
        assert "ALLERGEN_CONFLICT" in await refusal(client, "place_order", **arguments)


def test_the_eval_endpoint_is_throttled(db_schema) -> None:
    settings = Settings(db_schema=db_schema[0], allowed_hosts="127.0.0.1", eval_tokens_per_minute=3)
    body = {"diet": "veg", "city": "Pune"}
    with serve(create_app(settings)) as server:
        url = f"{server}/api/eval/token"
        codes = [httpx2.post(url, json=body, timeout=30).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]

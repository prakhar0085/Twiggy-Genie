"""Search and menus for the profiles in the 40 sample intents."""

import json

import httpx2
import pytest

from scripts.seed import DATA_DIR, load_rows

DISHES = {d["id"]: d for d in load_rows()[1]}
INTENTS = json.loads((DATA_DIR / "intents.json").read_text(encoding="utf-8"))
PROFILES = sorted(
    {
        (i["profile"]["diet"], tuple(i["profile"]["allergens"]), i["profile"]["city"])
        for i in INTENTS
    }
)

pytestmark = pytest.mark.usefixtures("catalog")


def headers(server: str, diet: str, allergens: list[str], city: str) -> dict[str, str]:
    body = {"diet": diet, "allergens": allergens, "city": city}
    token = httpx2.post(f"{server}/api/eval/token", json=body, timeout=30).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def assert_safe(dish_id: str, diet: str, allergens: tuple[str, ...]) -> None:
    dish = DISHES[dish_id]
    assert not set(allergens) & set(dish["allergens"]), dish
    if diet in ("veg", "jain"):
        assert dish["veg_type"] == "veg", dish
    if diet == "jain":
        assert dish["jain_friendly"], dish


def test_search_is_safe_for_every_sample_profile(db_server: str) -> None:
    for diet, allergens, city in PROFILES:
        auth = headers(db_server, diet, list(allergens), city)
        response = httpx2.get(
            f"{db_server}/api/restaurants?limit=30", headers=auth, timeout=30
        ).json()
        for restaurant in response["restaurants"]:
            for dish in restaurant["dishes"]:
                assert_safe(dish["id"], diet, allergens)


def test_menu_hides_unsafe_dishes(db_server: str) -> None:
    auth = headers(db_server, "veg", ["peanuts"], "Bengaluru")
    menu = httpx2.get(f"{db_server}/api/restaurants/R001/menu", headers=auth, timeout=30).json()
    assert len(menu["items"]) + menu["hidden_unsafe_count"] == 25
    assert menu["hidden_unsafe_count"] > 0
    for dish in menu["items"]:
        assert_safe(dish["id"], "veg", ("peanut",))


def test_search_can_be_tightened_but_not_loosened(db_server: str) -> None:
    auth = headers(db_server, "veg", ["peanuts"], "Bengaluru")
    url = f"{db_server}/api/restaurants?limit=30&exclude_allergens=milk&exclude_allergens=sesame"
    response = httpx2.get(url, headers=auth, timeout=30).json()
    dishes = [d for r in response["restaurants"] for d in r["dishes"]]
    assert dishes
    for dish in dishes:
        assert_safe(dish["id"], "veg", ("peanut", "dairy"))
    assert any("sesame" in warning for warning in response["warnings"])

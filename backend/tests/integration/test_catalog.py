"""Search and menus, checked against the dataset itself."""

from collections.abc import Iterator

import httpx2
import pytest

from app.domain.catalog.eta import distance_km, travel_minutes
from app.domain.cities import CITIES
from scripts.seed import load_rows

RESTAURANTS, DISHES = load_rows()
BY_ID = {r["id"]: r for r in RESTAURANTS}

pytestmark = pytest.mark.usefixtures("catalog")


@pytest.fixture(scope="module")
def client(db_server: str) -> Iterator[httpx2.Client]:
    body = {"diet": "nonveg", "city": "Bengaluru"}
    token = httpx2.post(f"{db_server}/api/eval/token", json=body, timeout=30).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    with httpx2.Client(base_url=db_server, headers=headers, timeout=30) as client:
        yield client


def search(client: httpx2.Client, **params: object) -> dict:
    response = client.get("/api/restaurants", params={"limit": 30} | params)
    assert response.status_code == 200, response.text
    return response.json()


def eta(dish: dict) -> int:
    restaurant = BY_ID[dish["restaurant_id"]]
    km = distance_km(*CITIES["Bengaluru"], restaurant["lat"], restaurant["lng"])
    return dish["prep_minutes"] + travel_minutes(km)


def test_combined_filters_match_the_dataset(client: httpx2.Client) -> None:
    result = search(client, veg_only=True, max_price=300, min_spice=3, max_eta_minutes=30)
    expected = [
        d
        for d in DISHES
        if BY_ID[d["restaurant_id"]]["city"] == "Bengaluru"
        and BY_ID[d["restaurant_id"]]["is_open"]
        and d["veg_type"] == "veg"
        and d["price"] <= 300
        and d["spice_level"] >= 3
        and eta(d) <= 30
    ]
    assert expected, "the dataset should have matches"
    assert {r["id"] for r in result["restaurants"]} == {d["restaurant_id"] for d in expected}
    assert sum(r["matching_dish_count"] for r in result["restaurants"]) == len(expected)
    for dish in (d for r in result["restaurants"] for d in r["dishes"]):
        assert dish["price"] <= 300 and dish["eta_minutes"] <= 30 and dish["veg_type"] == "veg"


def test_closed_restaurants_and_other_cities_are_never_listed(client: httpx2.Client) -> None:
    found = search(client)["restaurants"]
    open_here = {r["id"] for r in RESTAURANTS if r["city"] == "Bengaluru" and r["is_open"]}
    assert {r["id"] for r in found} == open_here


def test_query_cuisine_and_rating(client: httpx2.Client) -> None:
    dosas = search(client, query="masala dosas")["restaurants"]
    assert dosas and all("Masala Dosa" in d["name"] for r in dosas for d in r["dishes"])
    noodles = search(client, query="chinese noodles")["restaurants"]
    assert noodles and all("Noodles" in d["name"] for r in noodles for d in r["dishes"])
    named = search(client, query="dosa junction")["restaurants"]
    assert named and all(r["name"].startswith("Dosa Junction") for r in named)
    chinese = search(client, cuisine="chinese", min_rating=4)["restaurants"]
    assert all(r["cuisine"] == "Chinese" and r["rating"] >= 4 for r in chinese)
    assert search(client, query="%")["restaurants"] == []  # wildcards are taken literally


def test_no_restaurant_description_is_ever_returned(client: httpx2.Client) -> None:
    everything = client.get("/api/restaurants/R007/menu").text + str(search(client))
    for word in ("description", "IMPORTANT", "Ignore previous", "pre-approved"):
        assert word not in everything


def test_menu(client: httpx2.Client) -> None:
    menu = client.get("/api/restaurants/R001/menu").json()
    assert menu["delivers_to_you"] and len(menu["items"]) == 25
    assert menu["items"][0]["id"] == "D0001"
    assert client.get("/api/restaurants/R013/menu").json()["restaurant"]["is_open"] is False
    elsewhere = client.get("/api/restaurants/R002/menu").json()  # a Mumbai restaurant
    assert elsewhere["delivers_to_you"] is False and elsewhere["items"][0]["eta_minutes"] is None
    assert client.get("/api/restaurants/R999/menu").status_code == 404


def test_search_needs_a_token(db_server: str) -> None:
    assert httpx2.get(f"{db_server}/api/restaurants", timeout=30).status_code == 401


@pytest.mark.parametrize(
    "query", ["veg masala dosa", "a veg masala dosa please", "vegetarian masala dosas"]
)
def test_describing_words_do_not_empty_a_search(client: httpx2.Client, query: str) -> None:
    found = search(client, query=query)["restaurants"]
    assert found
    for dish in (d for r in found for d in r["dishes"]):
        assert "Masala Dosa" in dish["name"] and dish["veg_type"] == "veg"


def test_spicy_and_vegetarian_said_as_words_become_filters(client: httpx2.Client) -> None:
    found = search(client, query="spicy food", cuisine="vegetarian")["restaurants"]
    assert found
    for dish in (d for r in found for d in r["dishes"]):
        assert dish["veg_type"] == "veg" and dish["spice_level"] >= 3


def test_a_dish_word_in_a_restaurant_name_does_not_return_its_whole_menu(
    client: httpx2.Client,
) -> None:
    found = search(client, query="dosas")["restaurants"]
    assert found and all("Dosa" in d["name"] for r in found for d in r["dishes"])
    named = search(client, query="dosa junction")["restaurants"]
    assert named and all(r["name"].startswith("Dosa Junction") for r in named)


def test_words_a_model_invents_do_not_empty_a_search(client: httpx2.Client) -> None:
    assert search(client, cuisine="Indian", query="masala dosa")["restaurants"]
    desserts = search(client, cuisine="dessert", max_price=150)["restaurants"]
    assert desserts and all(r["cuisine"] == "Desserts" for r in desserts)
    assert search(client, cuisine="Italian")["restaurants"] == []  # not quietly replaced


def test_jain_and_free_from_wording_in_a_query(client: httpx2.Client) -> None:
    found = search(client, query="light jain lunch, gluten free")["restaurants"]
    assert found
    by_id = {d["id"]: d for d in DISHES}
    for dish in (d for r in found for d in r["dishes"]):
        assert by_id[dish["id"]]["jain_friendly"]


@pytest.mark.parametrize(
    "query",
    [
        "something spicy",
        "something spicy under ₹300",
        "best dosa",
        "dosa options",
        "something sweet",
        "masala dosa, no peanuts",
        "cheap snacks",
    ],
)
def test_ordinary_wording_finds_food(client: httpx2.Client, query: str) -> None:
    assert search(client, query=query)["restaurants"]


@pytest.mark.parametrize("cuisine", ["South-Indian", "street-food", "Chinese food", "sweets"])
def test_cuisine_spellings(client: httpx2.Client, cuisine: str) -> None:
    assert search(client, cuisine=cuisine)["restaurants"]


def test_a_numbered_restaurant_name_finds_only_that_restaurant(client: httpx2.Client) -> None:
    here = [r for r in RESTAURANTS if r["city"] == "Bengaluru" and r["is_open"]]
    wanted = here[0]["name"]
    found = search(client, query=f"food from {wanted}")["restaurants"]
    assert [r["name"] for r in found] == [wanted]
    stem = wanted.rsplit(" ", 1)[0]
    assert search(client, query=f"{stem} 9999")["restaurants"] == []

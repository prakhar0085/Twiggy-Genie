"""The cart through the REST API, including every way it must refuse."""

from concurrent.futures import ThreadPoolExecutor

import httpx2
import pytest

from scripts.seed import load_rows

RESTAURANTS, DISHES = load_rows()
pytestmark = pytest.mark.usefixtures("catalog")


def dishes_of(restaurant_id: str, **wanted: object) -> list[dict]:
    return [
        d
        for d in DISHES
        if d["restaurant_id"] == restaurant_id and all(d[k] == v for k, v in wanted.items())
    ]


OPEN_HERE = [r["id"] for r in RESTAURANTS if r["city"] == "Bengaluru" and r["is_open"]]


def plain(restaurant_id: str) -> list[dict]:
    """Veg dishes with no allergens."""
    return [d for d in dishes_of(restaurant_id, veg_type="veg") if not d["allergens"]]


def with_dairy(restaurant_id: str) -> list[dict]:
    veg = dishes_of(restaurant_id, veg_type="veg")
    return [d for d in veg if "dairy" in d["allergens"] and "peanut" not in d["allergens"]]


# Dishes that must share a restaurant come from HOME. Refusals can come from anywhere.
HOME = next(r for r in OPEN_HERE if len(plain(r)) >= 2 and with_dairy(r))
PLAIN = plain(HOME)
MILK = with_dairy(HOME)[0]
ANYWHERE = [d for r in OPEN_HERE for d in dishes_of(r)]
PEANUT = next(d for d in ANYWHERE if d["veg_type"] == "veg" and "peanut" in d["allergens"])
MEAT = next(d for d in ANYWHERE if d["veg_type"] == "nonveg")
# Safe to eat, so the only reason to refuse it is that R013 (Bengaluru) is closed.
CLOSED = next(d for d in dishes_of("R013", veg_type="veg") if "peanut" not in d["allergens"])
MUMBAI = next(d for d in dishes_of("R002", veg_type="veg") if "peanut" not in d["allergens"])
OTHER = next(d for r in OPEN_HERE if r != HOME for d in plain(r))


class Shopper:
    def __init__(self, server: str, allergens: list[str] | None = None) -> None:
        body = {"diet": "veg", "allergens": allergens or [], "city": "Bengaluru"}
        token = httpx2.post(f"{server}/api/eval/token", json=body, timeout=30).json()["token"]
        self.http = httpx2.Client(
            base_url=server, headers={"Authorization": f"Bearer {token}"}, timeout=30
        )

    def add(self, dish: dict, **options: object) -> httpx2.Response:
        return self.http.post("/api/cart/items", json={"dish_id": dish["id"]} | options)

    def cart(self) -> dict:
        return self.http.get("/api/cart").json()


@pytest.fixture
def shopper(db_server: str) -> Shopper:
    return Shopper(db_server, ["peanuts"])


def lines(cart: dict) -> dict[str, int]:
    return {line["dish_id"]: line["quantity"] for line in cart["items"]}


def test_add_set_remove_and_totals(shopper: Shopper) -> None:
    first, second = PLAIN[:2]
    assert shopper.cart()["items"] == []
    shopper.add(first)
    shopper.add(first, quantity=2)
    cart = shopper.add(second).json()
    assert lines(cart) == {first["id"]: 3, second["id"]: 1}
    assert cart["total"] == 3 * first["price"] + second["price"]

    assert lines(shopper.add(first, mode="set", quantity=2).json())[first["id"]] == 2
    assert lines(shopper.add(first, mode="set", quantity=0).json()) == {second["id"]: 1}
    emptied = shopper.add(second, mode="set", quantity=0).json()
    assert emptied["restaurant"] is None and emptied["total"] == 0


@pytest.mark.parametrize(
    ("dish", "code"),
    [
        (PEANUT, "ALLERGEN_CONFLICT"),
        (MEAT, "DIET_CONFLICT"),
        (CLOSED, "RESTAURANT_CLOSED"),
        (MUMBAI, "OUT_OF_CITY"),
        ({"id": "D9999"}, "NOT_FOUND"),
    ],
)
def test_refused_dishes_leave_the_cart_untouched(shopper: Shopper, dish: dict, code: str) -> None:
    shopper.add(PLAIN[0])
    assert shopper.add(dish).json()["code"] == code
    assert lines(shopper.cart()) == {PLAIN[0]["id"]: 1}


def test_one_restaurant_at_a_time(shopper: Shopper) -> None:
    shopper.add(PLAIN[0])
    assert shopper.add(OTHER).json()["code"] == "DIFFERENT_RESTAURANT"
    assert lines(shopper.add(OTHER, replace_cart=True).json()) == {OTHER["id"]: 1}


def test_a_stated_limit_is_remembered(shopper: Shopper) -> None:
    limit = PLAIN[0]["price"] + 1
    assert shopper.add(PLAIN[0], max_total=limit).status_code == 200
    # Neither forgetting the limit nor raising it gets round it.
    assert shopper.add(PLAIN[0]).json()["code"] == "OVER_LIMIT"
    assert shopper.add(PLAIN[0], max_total=100_000).json()["code"] == "OVER_LIMIT"
    assert lines(shopper.cart()) == {PLAIN[0]["id"]: 1}


def test_a_stated_allergy_is_remembered(shopper: Shopper) -> None:
    shopper.add(PLAIN[0], exclude_allergens=["milk"])
    assert shopper.add(MILK).json()["code"] == "ALLERGEN_CONFLICT"


def test_an_allergy_stated_later_flags_what_is_already_there(shopper: Shopper) -> None:
    shopper.add(MILK)
    cart = shopper.add(PLAIN[0], exclude_allergens=["dairy"]).json()
    assert any("dairy" in warning for warning in cart["warnings"])
    assert lines(shopper.add(MILK, mode="set", quantity=0).json()) == {PLAIN[0]["id"]: 1}


def test_quantity_limits(shopper: Shopper) -> None:
    assert shopper.add(PLAIN[0], quantity=0).json()["code"] == "INVALID_QUANTITY"
    assert shopper.add(PLAIN[0], quantity=-1).status_code == 422
    shopper.add(PLAIN[0], quantity=50)
    assert shopper.add(PLAIN[0]).json()["code"] == "OVER_LIMIT"


def test_simultaneous_adds_are_all_counted(shopper: Shopper) -> None:
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(lambda _: shopper.add(PLAIN[0]), range(5)))
    assert lines(shopper.cart()) == {PLAIN[0]["id"]: 5}


def test_users_never_see_each_others_cart(db_server: str) -> None:
    first, second = Shopper(db_server), Shopper(db_server)
    first.add(PLAIN[0])
    assert second.cart()["items"] == []
    second.add(PLAIN[1])
    second.http.delete("/api/cart")
    assert lines(first.cart()) == {PLAIN[0]["id"]: 1}

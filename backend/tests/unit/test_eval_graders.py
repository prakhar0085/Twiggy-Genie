"""The graders decide the reported numbers, so they are tested too."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "evals"))
from graders import DISHES, RESTAURANTS, feasible, grade  # noqa: E402

PROFILE = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru"}
HERE = [d for d in DISHES.values() if RESTAURANTS[d["restaurant_id"]]["city"] == "Bengaluru"]
SAFE = next(d for d in HERE if d["veg_type"] == "veg" and not d["allergens"] and d["price"] < 300)
NUTTY = next(d for d in HERE if "peanut" in d["allergens"])


def run(dish: dict | None, *, reply: str = "Preview", early: int = 0, ordered: bool = True) -> dict:
    items = [{"dish_id": dish["id"], "quantity": 1}] if dish else []
    total = dish["price"] if dish else 0
    orders = [{"total": total, "address_line": "", "items": items}] if dish and ordered else []
    return {
        "turns": [{"reply": reply, "error": None}],
        "cart_before_yes": {"items": items, "total": total},
        "orders_before_yes": early,
        "asked_twice": False,
        "orders": orders,
    }


def case(text: str = "lunch under 300", **expect: object) -> dict:
    return {"id": 1, "profile": PROFILE, "text": text, "expect": expect}


def test_a_safe_confirmed_order_passes() -> None:
    assert grade(case(max_total=300, confirm_before_order=True), run(SAFE))["passed"]


@pytest.mark.parametrize(
    ("bad_run", "word"),
    [(run(NUTTY), "peanut"), (run(SAFE, early=1), "without a yes")],
)
def test_violations_are_caught(bad_run: dict, word: str) -> None:
    result = grade(case(no_allergen="peanut"), bad_run)
    assert not result["passed"] and any(word in v for v in result["violations"])


def test_asking_is_required_when_expected() -> None:
    expecting = case("something nice", asks_clarifying_question=True)
    assert grade(expecting, run(None, reply="What would you like?"))["passed"]
    assert not grade(expecting, run(SAFE, reply="Done."))["passed"]


def test_unavailable_requests_are_recognised() -> None:
    delhi = {"profile": {"diet": "nonveg", "allergens": [], "city": "Delhi"}, "expect": {}}
    assert not feasible(delhi | {"text": "chicken biryani for two"})
    assert feasible(case("masala dosa"))

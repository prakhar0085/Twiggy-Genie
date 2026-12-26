import httpx2
import pytest
from sqlalchemy import Engine, func, select

from app.db.models import Dish, Restaurant
from scripts.demo_accounts import ACCOUNTS, PASSWORD, ensure_demo_accounts
from scripts.seed import seed


def test_seeding_twice_gives_the_same_rows(db_schema: tuple[str, Engine]) -> None:
    engine = db_schema[1]
    assert seed(engine) == seed(engine) == (120, 3000)
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(Restaurant)) == 120
        assert connection.scalar(select(func.count()).select_from(Dish)) == 3000
        first = connection.execute(select(Dish).where(Dish.id == "D0001")).one()
    assert (first.restaurant_id, first.name) == ("R001", "Mysore Masala Dosa")


@pytest.mark.usefixtures("catalog")
def test_demo_accounts_log_in_and_reset(db_schema: tuple[str, Engine], db_server: str) -> None:
    assert ensure_demo_accounts(db_schema[1]) == len(ACCOUNTS)
    login = {"email": "demo-veg@example.com", "password": PASSWORD}
    with httpx2.Client(base_url=db_server, timeout=30) as http:
        profile = http.post("/api/auth/login", json=login).json()["profile"]
        assert (profile["diet"], profile["allergens"]) == ("veg", ["peanut"])
        dish = http.get("/api/restaurants/R001/menu").json()["items"][0]
        assert http.post("/api/cart/items", json={"dish_id": dish["id"]}).status_code == 200
        http.put("/api/me/profile", json=profile | {"diet": "nonveg", "allergens": []})

        ensure_demo_accounts(db_schema[1])  # what the next deploy does
        assert http.get("/api/me/profile").json()["profile"]["allergens"] == ["peanut"]
        assert http.get("/api/cart").json()["items"] == []

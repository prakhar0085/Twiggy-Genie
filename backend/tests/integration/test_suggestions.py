"""Every suggestion must be something this user can really order."""

import httpx2
import pytest

from app.domain.catalog.suggestions import MEALS
from app.domain.cities import CITIES
from scripts.seed import load_rows

RESTAURANTS, DISHES = load_rows()
pytestmark = pytest.mark.usefixtures("catalog")


@pytest.mark.parametrize("diet", ["veg", "jain", "nonveg"])
def test_suggestions_are_safe_and_available(db_server: str, diet: str) -> None:
    city = sorted(CITIES)[0]
    body = {"diet": diet, "city": city, "allergens": ["peanuts"]}
    token = httpx2.post(f"{db_server}/api/eval/token", json=body, timeout=30).json()["token"]
    auth = {"Authorization": f"Bearer {token}"}
    result = httpx2.get(f"{db_server}/api/suggestions", headers=auth, timeout=30).json()
    assert result["meal"] in MEALS and result["ideas"]
    here = {r["id"] for r in RESTAURANTS if r["city"] == city and r["is_open"]}
    for idea in result["ideas"]:
        assert any(
            idea["dish"] in d["name"]
            and d["restaurant_id"] in here
            and "peanut" not in d["allergens"]
            and (diet == "nonveg" or d["veg_type"] == "veg")
            and (diet != "jain" or d["jain_friendly"])
            and d["price"] == idea["from_price"]
            for d in DISHES
        ), idea

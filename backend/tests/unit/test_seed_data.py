from collections import Counter

import pytest
from pydantic import ValidationError

from scripts.seed import DishRow, load_rows


def test_the_whole_dataset_is_valid_and_keeps_its_ids() -> None:
    restaurants, dishes = load_rows()
    assert [r["id"] for r in restaurants] == [f"R{n:03}" for n in range(1, 121)]
    assert [d["id"] for d in dishes] == [f"D{n:04}" for n in range(1, 3001)]
    assert set(Counter(d["restaurant_id"] for d in dishes).values()) == {25}
    assert sum(not r["is_open"] for r in restaurants) == 9


@pytest.mark.parametrize("allergens", [None, ["peanuts"], "dairy"])
def test_a_bad_allergen_list_stops_the_load(allergens: object) -> None:
    dish = load_rows()[1][0]
    with pytest.raises(ValidationError):
        DishRow(**(dish | {"allergens": allergens}))


def test_a_missing_allergen_list_stops_the_load() -> None:
    dish = load_rows()[1][0]
    del dish["allergens"]
    with pytest.raises(ValidationError):
        DishRow(**dish)

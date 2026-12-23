"""The safety rules over every dish in the dataset, judged by an independent check."""

from types import SimpleNamespace

import pytest

from app.core.errors import DomainError
from app.domain.guardrails.allergens import KNOWN_ALLERGENS, normalize_allergens
from app.domain.guardrails.rules import Restrictions
from scripts.seed import load_rows

DISHES = [SimpleNamespace(**row) for row in load_rows()[1]]


@pytest.mark.parametrize("diet", ["veg", "jain", "eggetarian", "nonveg"])
@pytest.mark.parametrize("allergen", KNOWN_ALLERGENS)
def test_no_unsafe_dish_is_ever_allowed(diet: str, allergen: str) -> None:
    allowed = [d for d in DISHES if Restrictions.build(diet, [allergen]).allows(d)]
    assert allowed, "the rules must not simply refuse everything"
    for dish in allowed:
        assert allergen not in dish.allergens
        if diet in ("veg", "jain"):
            assert dish.veg_type == "veg"
        if diet == "jain":
            assert dish.jain_friendly
        if diet == "eggetarian":
            assert dish.veg_type != "nonveg"
        if allergen == "egg":
            assert dish.veg_type != "egg"


def test_everything_safe_is_allowed() -> None:
    expected = [d for d in DISHES if d.veg_type == "veg" and "peanut" not in d.allergens]
    assert [d for d in DISHES if Restrictions.build("veg", ["peanuts"]).allows(d)] == expected


def test_request_allergens_add_to_the_profile_and_never_replace_it() -> None:
    assert Restrictions.build("veg", ["peanut"], []).allergens == ("peanut",)
    assert Restrictions.build("veg", ["peanut"], ["milk"]).allergens == ("dairy", "peanut")


def test_allergen_missing_from_the_data_is_matched_by_name_and_warned_about() -> None:
    rules = Restrictions.build("nonveg", ["fish"])
    assert not any("Fish" in d.name for d in DISHES if rules.allows(d))
    assert rules.warnings() and "fish" in rules.warnings()[0]
    assert Restrictions.build("nonveg", ["peanut"]).warnings() == []


@pytest.mark.parametrize(
    ("typed", "includes"),
    [
        ("peanut allergy", "peanut"),
        ("lactose intolerant", "dairy"),
        ("gluten-free", "gluten"),
        ("peanut oil", "peanut"),
        ("cheese", "dairy"),
        ("shell fish", "shellfish"),
    ],
)
def test_everyday_wording(typed: str, includes: str) -> None:
    assert includes in normalize_allergens([typed])


def test_refusals_have_a_code_and_an_unknown_diet_allows_nothing() -> None:
    chicken = next(d for d in DISHES if d.veg_type == "nonveg")
    with pytest.raises(DomainError) as error:
        Restrictions.build("veg").require(chicken)
    assert error.value.code == "DIET_CONFLICT"
    assert not any(Restrictions.build("vegan").allows(d) for d in DISHES[:100])

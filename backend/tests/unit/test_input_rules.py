import pytest
from pydantic import ValidationError

from app.core.security import hash_password, hash_token, new_token, verify_password
from app.domain.guardrails.allergens import normalize_allergens
from app.schemas.profile import ProfileData


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        (["peanuts"], ["peanut"]),
        (["Peanut ", "PEANUTS"], ["peanut"]),
        (["nuts"], ["peanut", "tree_nut"]),
        (["Tree-Nuts"], ["tree_nut"]),
        (["tree_nut"], ["tree_nut"]),
        (
            ["milk", "wheat", "soya", "prawns", "eggs"],
            ["dairy", "egg", "gluten", "shellfish", "soy"],
        ),
        (["sesame", ""], ["sesame"]),  # unknown terms are kept, never dropped
    ],
)
def test_allergens_are_normalised(given: list[str], expected: list[str]) -> None:
    assert normalize_allergens(given) == expected


def test_profile_normalises_city_and_allergens() -> None:
    profile = ProfileData(city="bangalore", diet="veg", allergens=["peanuts"])
    assert (profile.city, profile.allergens, profile.default_budget) == (
        "Bengaluru",
        ["peanut"],
        500,
    )


@pytest.mark.parametrize("bad", [{"city": "Paris"}, {"diet": "vegan"}, {"default_budget": 0}])
def test_profile_rejects_bad_values(bad: dict) -> None:
    with pytest.raises(ValidationError):
        ProfileData(**({"city": "Pune", "diet": "veg"} | bad))


def test_passwords_and_tokens() -> None:
    stored = hash_password("correct horse")
    assert verify_password("correct horse", stored)
    assert not verify_password("wrong", stored)
    assert not verify_password("anything", None)
    assert new_token() != new_token()
    assert len(hash_token(new_token())) == 64

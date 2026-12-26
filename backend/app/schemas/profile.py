from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.domain.cities import normalize_city
from app.domain.guardrails.allergens import normalize_allergens

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
AllergenTerm = Annotated[str, StringConstraints(max_length=40)]


_DIET_SPELLINGS = {
    "vegetarian": "veg",
    "nonvegetarian": "nonveg",
    "eggitarian": "eggetarian",
    "eggeterian": "eggetarian",
}


def normalize_diet(value: object) -> object:
    """ "Non-Veg", "non_veg" and "Vegetarian" become the names used here."""
    if not isinstance(value, str):
        return value
    key = "".join(c for c in value.lower() if c.isalpha())
    return _DIET_SPELLINGS.get(key, key)


class ProfileData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    city: str
    diet: Diet
    allergens: list[AllergenTerm] = Field(default_factory=list, max_length=20)
    default_budget: int = Field(default=500, gt=0, le=100_000)
    address_line: str = Field(default="", max_length=200)

    @field_validator("diet", mode="before")
    @classmethod
    def _diet(cls, value: object) -> object:
        return normalize_diet(value)

    @field_validator("city")
    @classmethod
    def _city(cls, value: str) -> str:
        return normalize_city(value)

    @field_validator("allergens")
    @classmethod
    def _allergens(cls, value: list[str]) -> list[str]:
        return normalize_allergens(value)

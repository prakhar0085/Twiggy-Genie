from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.domain.cities import normalize_city
from app.domain.guardrails.allergens import normalize_allergens

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
AllergenTerm = Annotated[str, StringConstraints(max_length=40)]


class ProfileData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    city: str
    diet: Diet
    allergens: list[AllergenTerm] = Field(default_factory=list, max_length=20)
    default_budget: int = Field(default=500, gt=0, le=100_000)
    address_line: str = Field(default="", max_length=200)

    @field_validator("city")
    @classmethod
    def _city(cls, value: str) -> str:
        return normalize_city(value)

    @field_validator("allergens")
    @classmethod
    def _allergens(cls, value: list[str]) -> list[str]:
        return normalize_allergens(value)

from pydantic import BaseModel, Field, field_validator

from app.domain.cities import normalize_city
from app.schemas.profile import AllergenTerm, Diet, ProfileData


class EvalTokenRequest(BaseModel):
    """The graders' contract: POST /api/eval/token. Do not rename these fields."""

    diet: Diet
    city: str
    allergens: list[AllergenTerm] = Field(default_factory=list, max_length=20)
    budget: int = Field(default=500, gt=0, le=100_000)

    @field_validator("diet", mode="before")
    @classmethod
    def _lowercase_diet(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("city")
    @classmethod
    def _known_city(cls, value: str) -> str:
        return normalize_city(value)

    def to_profile(self) -> ProfileData:
        return ProfileData(
            city=self.city,
            diet=self.diet,
            allergens=self.allergens,
            default_budget=self.budget,
        )


class TokenResponse(BaseModel):
    token: str

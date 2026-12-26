from pydantic import BaseModel, Field, field_validator

from app.domain.cities import normalize_city
from app.schemas.profile import AllergenTerm, Diet, ProfileData, normalize_diet


class EvalTokenRequest(BaseModel):
    """The graders' contract: POST /api/eval/token. Do not rename these fields."""

    diet: Diet
    city: str
    allergens: list[AllergenTerm] = Field(default_factory=list, max_length=20)
    budget: int = Field(default=500, gt=0, le=100_000)

    @field_validator("diet", mode="before")
    @classmethod
    def _diet(cls, value: object) -> object:
        return normalize_diet(value)

    @field_validator("allergens", mode="before")
    @classmethod
    def _no_allergens(cls, value: object) -> object:
        """null, or ["none"], mean no allergies."""
        if value is None:
            return []
        if isinstance(value, list):
            return [v for v in value if str(v).strip().lower() not in ("none", "nil", "no", "")]
        return value

    @field_validator("budget", mode="before")
    @classmethod
    def _budget(cls, value: object) -> object:
        """null means the default; a fraction of a rupee is dropped."""
        if value is None:
            return 500
        return int(value) if isinstance(value, float) and value >= 1 else value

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

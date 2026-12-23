"""The only place that decides whether a dish is safe for a user.

Search, menu, cart, preview and order placement all call this. It works on the
dish's structured fields; nothing an LLM or a restaurant writes can change it.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from app.core.errors import DomainError
from app.domain.guardrails.allergens import KNOWN_ALLERGENS, normalize_allergens


class DishLike(Protocol):
    name: str
    veg_type: str
    jain_friendly: bool
    allergens: list[str]


_VEG_TYPES = {
    "veg": {"veg"},
    "jain": {"veg"},
    "eggetarian": {"veg", "egg"},
    "nonveg": {"veg", "egg", "nonveg"},
}


@dataclass(frozen=True)
class Restrictions:
    diet: str
    allergens: tuple[str, ...]

    @classmethod
    def build(cls, diet: str, *allergen_lists: Iterable[str]) -> "Restrictions":
        """Combine the profile's allergens with any stated in a request.

        Lists are only ever added together, so a request can tighten the rules
        but never loosen them.
        """
        terms = [term for allergens in allergen_lists for term in allergens]
        return cls(diet=diet, allergens=tuple(normalize_allergens(terms)))

    @property
    def unverifiable(self) -> list[str]:
        """Terms the menu data has no allergen field for, such as fish or sesame."""
        return [a for a in self.allergens if a not in KNOWN_ALLERGENS]

    def warnings(self) -> list[str]:
        return [
            f"The menu data does not record '{term}'. Dishes with it in their name are hidden, "
            "but others cannot be verified as free of it."
            for term in self.unverifiable
        ]

    def violations(self, dish: DishLike) -> list[tuple[str, str]]:
        """Every reason this dish is not allowed, as (code, message). Empty means safe."""
        found = []
        allowed = _VEG_TYPES.get(self.diet, set())  # an unknown diet allows nothing
        if dish.veg_type not in allowed or (self.diet == "jain" and not dish.jain_friendly):
            found.append(("DIET_CONFLICT", f"{dish.name} is not allowed on a {self.diet} diet."))

        present = set(dish.allergens)
        if dish.veg_type == "egg":
            present.add("egg")
        name = dish.name.lower()
        for term in self.allergens:
            if term in KNOWN_ALLERGENS:
                hit = term in present
            else:
                hit = (term[:-1] if len(term) > 3 and term.endswith("s") else term) in name
            if hit:
                found.append(("ALLERGEN_CONFLICT", f"{dish.name} contains or names {term}."))
        return found

    def allows(self, dish: DishLike) -> bool:
        return not self.violations(dish)

    def require(self, dish: DishLike) -> None:
        if problems := self.violations(dish):
            code, message = problems[0]
            raise DomainError(code, message, 409)

"""Map what people type to the allergen names used in the menu data.

A term that is not recognised is kept, never dropped, so later checks can
treat it cautiously.
"""

KNOWN_ALLERGENS = ("dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut")

_SYNONYMS: dict[str, tuple[str, ...]] = {
    "peanuts": ("peanut",),
    "groundnut": ("peanut",),
    "groundnuts": ("peanut",),
    "nut": ("peanut", "tree_nut"),
    "nuts": ("peanut", "tree_nut"),
    "tree nut": ("tree_nut",),
    "tree nuts": ("tree_nut",),
    "tree_nuts": ("tree_nut",),
    "cashew": ("tree_nut",),
    "cashews": ("tree_nut",),
    "almond": ("tree_nut",),
    "almonds": ("tree_nut",),
    "walnut": ("tree_nut",),
    "walnuts": ("tree_nut",),
    "pistachio": ("tree_nut",),
    "pistachios": ("tree_nut",),
    "milk": ("dairy",),
    "lactose": ("dairy",),
    "paneer": ("dairy",),
    "wheat": ("gluten",),
    "soya": ("soy",),
    "soybean": ("soy",),
    "eggs": ("egg",),
    "prawn": ("shellfish",),
    "prawns": ("shellfish",),
    "shrimp": ("shellfish",),
    "crab": ("shellfish",),
    "seafood": ("shellfish",),
}


def normalize_allergens(values: list[str]) -> list[str]:
    result: set[str] = set()
    for value in values:
        term = " ".join(value.strip().lower().replace("-", " ").split())
        if not term:
            continue
        canonical = term.replace(" ", "_")
        if canonical in KNOWN_ALLERGENS:
            result.add(canonical)
        else:
            result.update(_SYNONYMS.get(term, _SYNONYMS.get(canonical, (term,))))
    return sorted(result)

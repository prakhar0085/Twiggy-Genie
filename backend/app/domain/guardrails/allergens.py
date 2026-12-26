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
    "cheese": ("dairy",),
    "butter": ("dairy",),
    "ghee": ("dairy",),
    "curd": ("dairy",),
    "yogurt": ("dairy",),
    "shell fish": ("shellfish",),
    # Hindi words people type.
    "moongphali": ("peanut",),
    "mungfali": ("peanut",),
    "singdana": ("peanut",),
    "doodh": ("dairy",),
    "dahi": ("dairy",),
    "makhan": ("dairy",),
    "malai": ("dairy",),
    "kaju": ("tree_nut",),
    "badam": ("tree_nut",),
    "akhrot": ("tree_nut",),
    "pista": ("tree_nut",),
    "gehu": ("gluten",),
    "gehun": ("gluten",),
    "anda": ("egg",),
    "ande": ("egg",),
    "jhinga": ("shellfish",),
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


_FILLER = {"allergy", "allergic", "intolerance", "intolerant", "free", "no"}


def _lookup(term: str) -> tuple[str, ...]:
    canonical = term.replace(" ", "_")
    if canonical in KNOWN_ALLERGENS:
        return (canonical,)
    return _SYNONYMS.get(term, _SYNONYMS.get(canonical, ()))


def normalize_allergens(values: list[str]) -> list[str]:
    result: set[str] = set()
    for value in values:
        words = value.lower().replace("-", " ").split()
        term = " ".join(w for w in words if w not in _FILLER)
        if not term:
            continue
        if found := _lookup(term):
            result.update(found)
            continue
        result.add(term)
        # "peanut oil" must still block peanuts.
        result.update(a for word in term.split() for a in _lookup(word))
    return sorted(result)

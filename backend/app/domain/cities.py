"""The six cities served. Coordinates are the centre of each city's restaurants."""

CITIES: dict[str, tuple[float, float]] = {
    "Bengaluru": (12.968, 77.5871),
    "Chennai": (13.0689, 80.2747),
    "Delhi": (28.6225, 77.2146),
    "Hyderabad": (17.3892, 78.4804),
    "Mumbai": (19.059, 72.8782),
    "Pune": (18.5116, 73.8745),
}
_ALIASES = {"bangalore": "Bengaluru", "bombay": "Mumbai", "madras": "Chennai", "new delhi": "Delhi"}


def normalize_city(value: str) -> str:
    """Return the canonical city name, or raise ValueError."""
    key = value.strip().lower()
    for city in CITIES:
        if key == city.lower():
            return city
    if key in _ALIASES:
        return _ALIASES[key]
    raise ValueError(f"Unknown city {value!r}. Choose one of: {', '.join(CITIES)}.")

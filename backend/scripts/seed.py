"""Load the dataset into the database. Safe to run again: rows are updated by id.

Usage, from backend/:  python -m scripts.seed
"""

import json
from datetime import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Engine, create_engine
from sqlalchemy.dialects.postgresql import insert

from app.core.config import REPO_ROOT, get_settings
from app.db.models import Dish, Restaurant
from app.domain.cities import CITIES
from app.domain.guardrails.allergens import KNOWN_ALLERGENS
from scripts.demo_accounts import ensure_demo_accounts

DATA_DIR = REPO_ROOT / "data" / "twiggy_genie_v1"


class RestaurantRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    city: Literal[tuple(CITIES)]
    cuisine: str
    description: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int = Field(ge=1, le=4)

    def columns(self) -> dict:
        opens, closes = self.open_hours.split("-")
        hours = {"opens_at": time.fromisoformat(opens), "closes_at": time.fromisoformat(closes)}
        return self.model_dump(exclude={"open_hours"}) | hours


class DishRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    restaurant_id: str
    name: str
    veg_type: Literal["veg", "egg", "nonveg"]
    jain_friendly: bool
    spice_level: int = Field(ge=0, le=5)
    # Required, and only known names: a missing or misspelt list must stop the load,
    # not read as "no allergens".
    allergens: list[Literal[KNOWN_ALLERGENS]]
    price: int = Field(gt=0)
    prep_minutes: int = Field(gt=0)
    rating: float


def load_rows(data_dir: Path = DATA_DIR) -> tuple[list[dict], list[dict]]:
    def read(name: str) -> list[dict]:
        return json.loads((data_dir / name).read_text(encoding="utf-8"))

    restaurants = [RestaurantRow(**r).columns() for r in read("restaurants.json")]
    dishes = [DishRow(**d).model_dump() for d in read("dishes.json")]
    return restaurants, dishes


def seed(engine: Engine, data_dir: Path = DATA_DIR) -> tuple[int, int]:
    restaurants, dishes = load_rows(data_dir)  # validate everything before writing
    with engine.begin() as connection:
        for model, rows in ((Restaurant, restaurants), (Dish, dishes)):
            statement = insert(model)
            updates = {c: statement.excluded[c] for c in rows[0] if c != "id"}
            connection.execute(
                statement.on_conflict_do_update(index_elements=["id"], set_=updates), rows
            )
    return len(restaurants), len(dishes)


def main() -> None:
    url = get_settings().sqlalchemy_url
    if not url:
        raise SystemExit("DATABASE_URL is not set. Add it to the .env file in the repo root.")
    engine = create_engine(url, connect_args={"prepare_threshold": None})
    try:
        restaurants, dishes = seed(engine)
        accounts = ensure_demo_accounts(engine)
    finally:
        engine.dispose()
    print(f"Loaded {restaurants} restaurants, {dishes} dishes and {accounts} demo accounts.")


if __name__ == "__main__":
    main()

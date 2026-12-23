from sqlalchemy import Engine, func, select

from app.db.models import Dish, Restaurant
from scripts.seed import seed


def test_seeding_twice_gives_the_same_rows(db_schema: tuple[str, Engine]) -> None:
    engine = db_schema[1]
    assert seed(engine) == seed(engine) == (120, 3000)
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(Restaurant)) == 120
        assert connection.scalar(select(func.count()).select_from(Dish)) == 3000
        first = connection.execute(select(Dish).where(Dish.id == "D0001")).one()
    assert (first.restaurant_id, first.name) == ("R001", "Mysore Masala Dosa")

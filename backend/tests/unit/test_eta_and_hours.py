from datetime import datetime, time

import pytest

from app.domain.catalog.eta import distance_km, travel_minutes
from app.domain.catalog.hours import IST, accepts_orders, within_hours
from app.domain.catalog.suggestions import meal_time


def test_distance_and_travel_time() -> None:
    assert distance_km(12.97, 77.59, 12.97, 77.59) == 0
    assert distance_km(12.0, 77.0, 13.0, 77.0) == pytest.approx(111.2, abs=0.2)
    assert [travel_minutes(km) for km in (0, 1, 3.1, 10)] == [0, 3, 10, 30]


@pytest.mark.parametrize(
    ("opens", "closes", "now", "expected"),
    [
        (10, 23, 9, False),
        (10, 23, 10, True),
        (10, 23, 23, False),
        (18, 2, 23, True),
        (18, 2, 1, True),
        (18, 2, 12, False),
    ],
)
def test_opening_hours(opens: int, closes: int, now: int, expected: bool) -> None:
    assert within_hours(time(opens), time(closes), time(now)) is expected


def test_is_open_always_applies_but_hours_only_when_enforced() -> None:
    night = datetime(2026, 1, 1, 3, 0, tzinfo=IST)
    hours = (time(10), time(23))
    assert accepts_orders(True, *hours, enforce_hours=False, now=night)
    assert not accepts_orders(True, *hours, enforce_hours=True, now=night)
    assert not accepts_orders(False, *hours, enforce_hours=False)


@pytest.mark.parametrize(
    ("hour", "meal"),
    [
        (5, "breakfast"),
        (10, "breakfast"),
        (11, "lunch"),
        (16, "snack"),
        (19, "dinner"),
        (23, "late night"),
        (2, "late night"),
    ],
)
def test_the_meal_for_each_time_of_day(hour: int, meal: str) -> None:
    assert meal_time(datetime(2026, 1, 1, hour, 30, tzinfo=IST)) == meal

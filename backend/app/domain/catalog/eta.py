"""Delivery time = preparation time + travel time (straight-line distance)."""

import math

# Assumed average speed of a delivery rider in city traffic.
SPEED_KMH = 20
EARTH_DIAMETER_KM = 12_742


def distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle (haversine) distance."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    )
    return EARTH_DIAMETER_KM * math.asin(math.sqrt(h))


def travel_minutes(km: float) -> int:
    return math.ceil(km / SPEED_KMH * 60)

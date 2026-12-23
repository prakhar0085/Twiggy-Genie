from datetime import datetime, time, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))  # India has no daylight saving


def within_hours(opens_at: time, closes_at: time, now: time) -> bool:
    if opens_at <= closes_at:
        return opens_at <= now < closes_at
    return now >= opens_at or now < closes_at  # open past midnight


def accepts_orders(
    is_open: bool,
    opens_at: time,
    closes_at: time,
    *,
    enforce_hours: bool,
    now: datetime | None = None,
) -> bool:
    """`is_open` always applies; opening hours only when enforcement is switched on."""
    if not is_open:
        return False
    if not enforce_hours:
        return True
    moment = (now or datetime.now(IST)).astimezone(IST).time()
    return within_hours(opens_at, closes_at, moment)

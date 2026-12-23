from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from app.domain.orders.service import FLOW, advance

START = datetime(2026, 1, 1, tzinfo=UTC)


class Recorder(list):
    add = list.append


def new_order() -> SimpleNamespace:
    return SimpleNamespace(id=None, status="PLACED", next_transition_at=START)


def test_one_step_at_a_time() -> None:
    order, events = new_order(), Recorder()
    advance(events, order, START - timedelta(seconds=1), 60)
    assert (order.status, events) == ("PLACED", [])
    advance(events, order, START, 60)
    assert (order.status, order.next_transition_at) == ("ACCEPTED", START + timedelta(seconds=60))


def test_catches_up_in_order_and_stops_at_delivered() -> None:
    order, events = new_order(), Recorder()
    advance(events, order, START + timedelta(days=1), 60)
    assert [e.status for e in events] == list(FLOW[1:])
    assert [e.at for e in events] == [START + timedelta(seconds=60 * n) for n in range(4)]
    assert order.next_transition_at is None

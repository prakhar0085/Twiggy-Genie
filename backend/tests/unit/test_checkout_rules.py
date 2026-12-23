import pytest

from app.domain.checkout.service import needs_high_value_ack


@pytest.mark.parametrize(("total", "expected"), [(1999, False), (2000, False), (2001, True)])
def test_the_second_confirmation_starts_above_2000(total: int, expected: bool) -> None:
    assert needs_high_value_ack(total) is expected

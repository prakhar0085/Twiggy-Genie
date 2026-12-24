from app.core.rate_limit import RateLimiter


def test_limits_each_caller_and_recovers() -> None:
    now = [0.0]
    limiter = RateLimiter(2, seconds=60, clock=lambda: now[0])
    assert [limiter.allow("a") for _ in range(3)] == [True, True, False]
    assert limiter.allow("b")
    now[0] = 61
    assert limiter.allow("a")

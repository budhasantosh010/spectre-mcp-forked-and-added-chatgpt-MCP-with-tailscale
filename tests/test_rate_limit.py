from bridge.rate_limit import HourlyRateLimiter


def test_limiter_allows_up_to_hourly_limit():
    limiter = HourlyRateLimiter(max_calls=2, now=lambda: 100.0)

    assert limiter.try_acquire("pool_status").allowed
    assert limiter.try_acquire("search").allowed
    result = limiter.try_acquire("get_user")

    assert not result.allowed
    assert result.remaining == 0


def test_limiter_expires_calls_after_one_hour():
    now = 100.0
    limiter = HourlyRateLimiter(max_calls=1, now=lambda: now)

    assert limiter.try_acquire("pool_status").allowed
    now = 3701.0

    result = limiter.try_acquire("pool_status")

    assert result.allowed
    assert result.remaining == 0


def test_limiter_rejects_non_positive_limits():
    try:
        HourlyRateLimiter(max_calls=0)
    except ValueError as exc:
        assert "max_calls" in str(exc)
    else:
        raise AssertionError("expected ValueError")

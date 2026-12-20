from app.service.login_rate_limiter import LoginRateLimiter


def test_rate_limiter_blocks_and_expires() -> None:
    now = [100.0]
    limiter = LoginRateLimiter(3, 60, clock=lambda: now[0])
    for _ in range(3):
        assert limiter.retry_after("client") == 0
        limiter.record_failure("client")
    assert limiter.retry_after("client") == 60
    assert limiter.retry_after("other-client") == 0
    now[0] = 160.1
    assert limiter.retry_after("client") == 0


def test_rate_limiter_reset_clears_failures() -> None:
    limiter = LoginRateLimiter(2, 60, clock=lambda: 100.0)
    limiter.record_failure("client")
    limiter.record_failure("client")
    assert limiter.retry_after("client") > 0
    limiter.reset("client")
    assert limiter.retry_after("client") == 0

from app.service.totp_service import TotpService


class _FixedTotp:
    def __init__(self, counter: int | None) -> None:
        self.counter = counter

    def verify(self, _code: str) -> int | None:
        return self.counter


def test_totp_service_rejects_reused_or_older_counter() -> None:
    totp = _FixedTotp(100)
    service = TotpService(totp)
    assert service.verify("123456") is True
    assert service.verify("123456") is False

    totp.counter = 99
    assert service.verify("123456") is False

    totp.counter = 101
    assert service.verify("123456") is True


def test_totp_service_rejects_invalid_code() -> None:
    service = TotpService(_FixedTotp(None))
    assert service.verify("123456") is False

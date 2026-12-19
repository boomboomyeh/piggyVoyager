import pyotp

from app.infrastructure.pyotp_totp import PyotpTotp

_SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
_NOW = 1000.0
_STEP = int(_NOW // 30)


def _totp() -> PyotpTotp:
    return PyotpTotp(_SECRET, clock=lambda: _NOW)


def test_verify_accepts_current_previous_and_next_step() -> None:
    totp = _totp()
    for offset in (-1, 0, 1):
        code = pyotp.TOTP(_SECRET).at(_NOW + offset * 30)
        assert totp.verify(code) == _STEP + offset


def test_verify_rejects_code_outside_window_and_bad_format() -> None:
    totp = _totp()
    old_code = pyotp.TOTP(_SECRET).at(_NOW - 2 * 30)
    assert totp.verify(old_code) is None
    assert totp.verify("12345") is None
    assert totp.verify("abcdef") is None

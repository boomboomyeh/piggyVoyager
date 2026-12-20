import pytest

from app.config import Settings


def _set_required_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("R2_ACCOUNT_ID", "acct")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "key")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "secret")
    monkeypatch.setenv("R2_BUCKET_NAME", "bucket")
    monkeypatch.setenv("AUTH_PASSWORD", "pw")
    monkeypatch.setenv("SESSION_SECRET_KEY", "sess")


def test_settings_loads_required_env(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_required_env(monkeypatch)
    settings = Settings()  # type: ignore[call-arg]
    assert settings.r2_account_id == "acct"
    assert settings.metadata_index_key == "index.json"
    assert settings.session_max_age_seconds == 7 * 24 * 60 * 60
    assert settings.max_upload_bytes == 50 * 1024 * 1024
    assert settings.thumb_max_edge == 480
    assert settings.thumb_quality == 75
    assert settings.webp_max_edge == 2048
    assert settings.webp_quality == 82
    assert settings.jpeg_quality == 92
    assert settings.presigned_url_expires_seconds == 3600
    assert settings.google_maps_api_key is None
    assert settings.google_geocoding_api_key is None
    assert settings.google_geocoding_timeout_seconds == 5.0
    assert settings.login_max_failed_attempts == 5
    assert settings.login_failure_window_seconds == 300
    assert settings.totp_secret is None
    assert settings.totp_pending_max_age_seconds == 300
    assert settings.r2_endpoint == "https://acct.r2.cloudflarestorage.com"


def test_settings_uses_custom_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_required_env(monkeypatch)
    monkeypatch.setenv("R2_ENDPOINT_URL", "https://custom.example.com")
    settings = Settings()  # type: ignore[call-arg]
    assert settings.r2_endpoint == "https://custom.example.com"


def test_settings_loads_google_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_required_env(monkeypatch)
    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "browser-key")
    monkeypatch.setenv("GOOGLE_GEOCODING_API_KEY", "server-key")
    settings = Settings()  # type: ignore[call-arg]
    assert settings.google_maps_api_key == "browser-key"
    assert settings.google_geocoding_api_key == "server-key"

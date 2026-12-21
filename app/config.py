from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or a .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    r2_account_id: str
    r2_access_key_id: str
    r2_secret_access_key: str
    r2_bucket_name: str
    r2_endpoint_url: str | None = None
    metadata_index_key: str = "index.json"
    auth_password: str
    session_secret_key: str
    session_max_age_seconds: int = Field(default=7 * 24 * 60 * 60, gt=0)
    cookie_secure: bool = False
    max_upload_bytes: int = Field(default=50 * 1024 * 1024, gt=0)
    thumb_max_edge: int = Field(default=480, gt=0)
    thumb_quality: int = Field(default=75, ge=1, le=100)
    webp_max_edge: int = Field(default=2048, gt=0)
    webp_quality: int = Field(default=82, ge=1, le=100)
    jpeg_quality: int = Field(default=92, ge=1, le=100)
    presigned_url_expires_seconds: int = Field(default=3600, ge=1, le=604800)
    presigned_url_cache_ttl_seconds: int = Field(default=1800, gt=0)
    presigned_url_cache_max_entries: int = Field(default=4096, gt=0)
    google_maps_api_key: str | None = None
    google_geocoding_api_key: str | None = None
    google_geocoding_timeout_seconds: float = Field(default=5.0, gt=0, le=30)
    login_max_failed_attempts: int = Field(default=5, ge=1)
    login_failure_window_seconds: int = Field(default=300, gt=0)
    totp_secret: str | None = None
    totp_pending_max_age_seconds: int = Field(default=300, gt=0, le=3600)

    @property
    def r2_endpoint(self) -> str:
        """R2 S3 endpoint URL, derived from the account id when not set explicitly."""
        return self.r2_endpoint_url or f"https://{self.r2_account_id}.r2.cloudflarestorage.com"

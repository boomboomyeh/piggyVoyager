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
    cookie_secure: bool = False

    @property
    def r2_endpoint(self) -> str:
        """R2 S3 endpoint URL, derived from the account id when not set explicitly."""
        return self.r2_endpoint_url or f"https://{self.r2_account_id}.r2.cloudflarestorage.com"

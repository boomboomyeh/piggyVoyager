from app.service.protocols.auth import AuthProtocol


class AuthService:
    """Application entry point for login and session verification."""

    def __init__(self, auth: AuthProtocol) -> None:
        self._auth = auth

    def login(self, password: str) -> str | None:
        """Return a signed session token when the password matches, else ``None``."""
        if not self._auth.verify_password(password):
            return None
        return self._auth.create_session_token()

    def verify_token(self, token: str) -> bool:
        return self._auth.verify_session_token(token)

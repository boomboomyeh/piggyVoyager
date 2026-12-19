import hmac

from itsdangerous import BadSignature, URLSafeTimedSerializer

_SESSION_SALT = "piggyvoyager:session"
_PENDING_SALT = "piggyvoyager:totp-pending"


class CookieAuth:
    """Shared-password authentication backed by signed, stateless session tokens."""

    def __init__(
        self,
        auth_password: str,
        session_secret_key: str,
        max_age_seconds: int,
        pending_max_age_seconds: int = 300,
    ) -> None:
        self._password = auth_password
        self._max_age_seconds = max_age_seconds
        self._pending_max_age_seconds = pending_max_age_seconds
        self._serializer = URLSafeTimedSerializer(session_secret_key, salt=_SESSION_SALT)
        self._pending_serializer = URLSafeTimedSerializer(
            session_secret_key,
            salt=_PENDING_SALT,
        )

    def verify_password(self, password: str) -> bool:
        return hmac.compare_digest(password.encode(), self._password.encode())

    def create_session_token(self) -> str:
        return self._serializer.dumps({"authenticated": True})

    def verify_session_token(self, token: str) -> bool:
        try:
            payload = self._serializer.loads(token, max_age=self._max_age_seconds)
        except BadSignature:
            return False
        return isinstance(payload, dict) and payload.get("authenticated") is True

    def create_pending_token(self) -> str:
        return self._pending_serializer.dumps({"totp_pending": True})

    def verify_pending_token(self, token: str) -> bool:
        try:
            payload = self._pending_serializer.loads(
                token,
                max_age=self._pending_max_age_seconds,
            )
        except BadSignature:
            return False
        return isinstance(payload, dict) and payload.get("totp_pending") is True

"""Authentication for the AI service.

The AI assistant is not a user database.  It accepts the same HS256 token as
the market backend and uses only the signed ``userId`` claim to scope Redis
conversation memory and rate limits.  The request body never supplies an
identity.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import jwt
from jwt import InvalidTokenError

from app.config import Settings
from app.errors import ApiError

logger = logging.getLogger(__name__)

_UNAUTHORIZED_MESSAGE = "未登录或 token 无效"


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: int
    username: str | None = None
    role: str | None = None


class JwtAuthenticator:
    """Validates market-server JWT access tokens."""

    def __init__(self, settings: Settings) -> None:
        self._secret = settings.jwt_secret
        self._issuer = settings.jwt_issuer.strip()
        self._usable = self._check_secret(self._secret)
        if not self._usable:
            logger.warning(
                "JWT_SECRET 未配置、过短或仍为占位值；受保护接口将统一返回 401"
            )

    @staticmethod
    def _check_secret(secret: str) -> bool:
        if not secret or "change-me" in secret:
            return False
        return len(secret.encode("utf-8")) >= 32

    def authenticate(self, authorization: str | None) -> AuthenticatedUser:
        if not self._usable:
            raise self._unauthorized()
        if not authorization:
            raise self._unauthorized()

        parts = authorization.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise self._unauthorized()
        token = parts[1]
        if len(token) > 8192:
            raise self._unauthorized()

        try:
            options = {
                "require": ["exp", "userId"],
                "verify_aud": False,
                "verify_iss": bool(self._issuer),
            }
            kwargs = {"issuer": self._issuer} if self._issuer else {}
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=["HS256"],
                options=options,
                **kwargs,
            )
        except InvalidTokenError:
            raise self._unauthorized() from None

        user_id = self._userId(claims.get("userId"))
        if user_id is None:
            raise self._unauthorized()

        username = claims.get("username")
        role = claims.get("role")
        return AuthenticatedUser(
            user_id=user_id,
            username=username if isinstance(username, str) else None,
            role=role if isinstance(role, str) else None,
        )

    @staticmethod
    def _userId(value: object) -> int | None:
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            user_id = value
        elif isinstance(value, str) and value.strip().isdigit():
            user_id = int(value.strip())
        else:
            return None
        return user_id if user_id > 0 else None

    @staticmethod
    def _unauthorized() -> ApiError:
        return ApiError(
            40100,
            _UNAUTHORIZED_MESSAGE,
            401,
            headers={"WWW-Authenticate": "Bearer"},
        )

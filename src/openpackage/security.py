"""Password and token primitives."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from openpackage.config import get_settings

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, encoded: str) -> bool:
    return password_hash.verify(password, encoded)


def create_access_token(user_id: UUID) -> tuple[str, datetime]:
    settings = get_settings()
    now = datetime.now(UTC)
    expires = now + timedelta(seconds=settings.jwt_access_ttl_seconds)
    token = jwt.encode(
        {
            "sub": str(user_id),
            "iss": settings.jwt_issuer,
            "iat": now,
            "exp": expires,
            "jti": secrets.token_urlsafe(16),
            "type": "access",
        },
        settings.jwt_secret_key,
        algorithm="HS256",
    )
    return token, expires


def create_refresh_token() -> tuple[str, str, datetime]:
    raw = secrets.token_urlsafe(48)
    digest = hashlib.sha256(raw.encode()).hexdigest()
    expires = datetime.now(UTC) + timedelta(days=30)
    return raw, digest, expires


def digest_refresh_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def decode_access_token(raw: str) -> UUID:
    settings = get_settings()
    claims = jwt.decode(
        raw, settings.jwt_secret_key, algorithms=["HS256"], issuer=settings.jwt_issuer
    )
    if claims.get("type") != "access":
        raise jwt.InvalidTokenError("Not an access token")
    return UUID(claims["sub"])

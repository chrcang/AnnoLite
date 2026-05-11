import base64
import binascii
import bcrypt
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core.config import settings

ALGORITHM = "HS256"
_JWT_HEADER = {"alg": ALGORITHM, "typ": "JWT"}


def _base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _base64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _json_bytes(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sign(message: str, secret: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), message.encode("ascii"), hashlib.sha256).digest()
    return _base64url_encode(digest)


def _encode_jwt(payload: dict[str, Any], secret: str) -> str:
    header_segment = _base64url_encode(_json_bytes(_JWT_HEADER))
    payload_segment = _base64url_encode(_json_bytes(payload))
    signing_input = f"{header_segment}.{payload_segment}"
    return f"{signing_input}.{_sign(signing_input, secret)}"


def _decode_jwt(token: str, secret: str) -> dict[str, Any]:
    header_segment, payload_segment, signature_segment = token.split(".")
    signing_input = f"{header_segment}.{payload_segment}"
    expected_signature = _sign(signing_input, secret)
    if not hmac.compare_digest(expected_signature, signature_segment):
        raise ValueError("Invalid token signature")

    header = json.loads(_base64url_decode(header_segment).decode("utf-8"))
    if header.get("alg") != ALGORITHM:
        raise ValueError("Unsupported token algorithm")

    payload = json.loads(_base64url_decode(payload_segment).decode("utf-8"))
    if payload.get("iss") != settings.jwt_issuer:
        raise ValueError("Invalid issuer claim")
    if payload.get("aud") != settings.jwt_audience:
        raise ValueError("Invalid audience claim")

    exp = payload.get("exp")
    if exp is not None:
        try:
            exp_timestamp = float(exp)
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid expiration claim") from exc
        if datetime.now(timezone.utc).timestamp() >= exp_timestamp:
            raise ValueError("Token expired")
    return payload


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.jwt_expire_minutes))
    to_encode.update(
        {
            "exp": int(expire.timestamp()),
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
        }
    )
    return _encode_jwt(to_encode, settings.jwt_secret_key)


def verify_token(token: str) -> dict | None:
    try:
        return _decode_jwt(token, settings.jwt_secret_key)
    except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError, binascii.Error):
        return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

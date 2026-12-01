import hashlib
import hmac
import secrets
from functools import lru_cache
from typing import Any

import jwt
from fastapi import HTTPException, status
from jwt import PyJWKClient, PyJWKClientError
from starlette.concurrency import run_in_threadpool

from backend.core.config import Settings, get_settings

ASYMMETRIC_ALGORITHMS = ("ES256", "RS256", "EdDSA")


@lru_cache
def _jwks_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url, cache_keys=True)


def _decode_token(token: str, settings: Settings) -> dict[str, Any]:
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise _invalid_token() from exc

    algorithm = header.get("alg")
    issuer = f"{settings.supabase_url.rstrip('/')}/auth/v1" if settings.supabase_url else None
    if not issuer:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "AUTH_NOT_CONFIGURED", "message": "Authentication is not configured"},
        )

    try:
        if algorithm == "HS256":
            if not settings.supabase_jwt_secret:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail={"code": "AUTH_NOT_CONFIGURED", "message": "Authentication is not configured"},
                )
            key = settings.supabase_jwt_secret
            algorithms = ["HS256"]
        elif algorithm in ASYMMETRIC_ALGORITHMS:
            jwks = (
                settings.supabase_jwks_url
                or f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
            )
            key = _jwks_client(jwks).get_signing_key_from_jwt(token).key
            algorithms = [algorithm]
        else:
            raise _invalid_token()

        return jwt.decode(
            token,
            key,
            algorithms=algorithms,
            audience="authenticated",
            issuer=issuer,
        )
    except (jwt.PyJWTError, PyJWKClientError) as exc:
        raise _invalid_token() from exc


async def verify_supabase_token(token: str) -> dict[str, Any]:
    return await run_in_threadpool(_decode_token, token, get_settings())


def _invalid_token() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "INVALID_TOKEN", "message": "Invalid access token"},
        headers={"WWW-Authenticate": "Bearer"},
    )


def generate_signed_guest_token() -> str:
    raw_id = secrets.token_urlsafe(24)
    secret = get_settings().guest_token_secret.encode("utf-8")
    sig = hmac.new(secret, raw_id.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return f"{raw_id}.{sig}"


def verify_signed_guest_token(token: str) -> bool:
    if "." not in token:
        return False
    raw_id, sig = token.rsplit(".", 1)
    if not raw_id or not sig:
        return False
    secret = get_settings().guest_token_secret.encode("utf-8")
    expected = hmac.new(secret, raw_id.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return hmac.compare_digest(sig, expected)

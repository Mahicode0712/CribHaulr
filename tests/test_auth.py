import asyncio
from uuid import uuid4

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from backend.api.deps import AuthenticatedUser, get_current_user, get_optional_user, require_role
from backend.core import security
from backend.core.config import Settings
from backend.models.profile import UserRole

SUPABASE_URL = "https://cribhaulr-test.supabase.co"
JWT_SECRET = "test-signing-secret-that-is-only-used-in-tests"


def make_token(user_id: str, **claims: object) -> str:
    payload = {
        "sub": user_id,
        "aud": "authenticated",
        "iss": f"{SUPABASE_URL}/auth/v1",
        "email": "student@example.test",
        **claims,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


@pytest.fixture
def configured_settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    settings = Settings(
        supabase_url=SUPABASE_URL,
        supabase_jwt_secret=JWT_SECRET,
    )
    monkeypatch.setattr(security, "get_settings", lambda: settings)
    return settings


def test_valid_supabase_jwt_is_verified(configured_settings: Settings) -> None:
    user_id = str(uuid4())
    claims = asyncio.run(security.verify_supabase_token(make_token(user_id)))
    assert claims["sub"] == user_id


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": "anonymous"},
        {"iss": "https://attacker.example/auth/v1"},
    ],
)
def test_wrong_audience_or_issuer_is_rejected(
    configured_settings: Settings, claims: dict[str, str]
) -> None:
    token = make_token(str(uuid4()), **claims)
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(security.verify_supabase_token(token))
    assert exc_info.value.status_code == 401


def test_invalid_signature_is_rejected(configured_settings: Settings) -> None:
    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "aud": "authenticated",
            "iss": f"{SUPABASE_URL}/auth/v1",
        },
        "different-secret-that-is-long-enough-for-hs256",
        algorithm="HS256",
    )
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(security.verify_supabase_token(token))
    assert exc_info.value.status_code == 401


def test_optional_user_uses_profile_role_not_jwt_metadata(
    configured_settings: Settings,
) -> None:
    user_id = uuid4()

    class FakeSession:
        async def scalar(self, statement: object) -> str:
            return UserRole.CUSTOMER.value

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=make_token(str(user_id), app_metadata={"role": "owner"}),
    )
    user = asyncio.run(get_optional_user(credentials, FakeSession()))
    assert user == AuthenticatedUser(
        id=user_id,
        role=UserRole.CUSTOMER,
        email="student@example.test",
    )


def test_missing_user_is_rejected() -> None:
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(get_current_user(None))
    assert exc_info.value.status_code == 401


def test_role_dependency_rejects_customer_from_staff_route() -> None:
    dependency = require_role(UserRole.STAFF, UserRole.OWNER)
    customer = AuthenticatedUser(id=uuid4(), role=UserRole.CUSTOMER)
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(dependency(customer))
    assert exc_info.value.status_code == 403

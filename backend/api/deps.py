import secrets
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import get_session
from backend.core.security import verify_supabase_token
from backend.models.profile import ADMIN_ROLES, Profile, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedUser:
    id: UUID
    role: UserRole | None
    email: str | None = None


async def get_optional_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuthenticatedUser | None:
    if credentials is None:
        return None

    claims = await verify_supabase_token(credentials.credentials)
    try:
        user_id = UUID(claims["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": "Invalid access token"},
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    role_value = await session.scalar(
        select(Profile.role).where(Profile.id == user_id)
    )
    try:
        role = UserRole(role_value) if role_value is not None else None
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "INVALID_USER_ROLE", "message": "User role is invalid"},
        ) from exc

    email = claims.get("email")
    return AuthenticatedUser(
        id=user_id,
        role=role,
        email=email if isinstance(email, str) else None,
    )


async def get_current_user(
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
) -> AuthenticatedUser:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTHENTICATION_REQUIRED", "message": "Authentication required"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_role(*allowed_roles: UserRole) -> Callable:
    async def role_dependency(
        user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    ) -> AuthenticatedUser:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "Insufficient permissions"},
            )
        return user

    return role_dependency


require_admin = require_role(*ADMIN_ROLES)


def _generate_referral_code() -> str:
    return f"CRIB{secrets.token_hex(3).upper()}"


async def get_or_create_profile(
    session: AsyncSession, user: AuthenticatedUser
) -> Profile:
    profile = await session.get(Profile, user.id)
    if profile is not None:
        if not profile.referral_code:
            profile.referral_code = _generate_referral_code()
            await session.flush()
        return profile

    code = _generate_referral_code()
    while await session.scalar(select(Profile.id).where(Profile.referral_code == code)):
        code = _generate_referral_code()

    profile = Profile(
        id=user.id,
        name=(user.email.split("@")[0] if user.email else None),
        role=user.role.value if user.role is not None else UserRole.CUSTOMER.value,
        referral_code=code,
    )
    session.add(profile)
    await session.flush()
    return profile

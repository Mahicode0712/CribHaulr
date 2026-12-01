from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import AuthenticatedUser, get_current_user, get_or_create_profile
from backend.core.config import get_settings
from backend.core.database import get_session
from backend.models.address import Address
from backend.models.box import Box
from backend.models.order import Order
from backend.models.profile import Profile
from backend.models.referral import Referral
from backend.schemas.account import (
    AddressCreate,
    AddressPatch,
    AddressRead,
    ClaimGuestDataInput,
    ClaimGuestDataResult,
    ProfilePatch,
    ProfileRead,
    ReferralApplyInput,
    ReferralSummaryRead,
)

router = APIRouter(prefix="/api/v1", tags=["account"])

CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]
DbSession = Annotated[AsyncSession, Depends(get_session)]


def _profile_read(profile: Profile, email: str | None) -> ProfileRead:
    return ProfileRead(
        id=profile.id,
        email=email,
        name=profile.name,
        phone=profile.phone,
        college=profile.college,
        role=profile.role,
        referral_code=profile.referral_code,
        referred_by=profile.referred_by,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.get("/me", response_model=ProfileRead)
async def get_me(session: DbSession, user: CurrentUser) -> ProfileRead:
    profile = await get_or_create_profile(session, user)
    await session.commit()
    await session.refresh(profile)
    return _profile_read(profile, user.email)


@router.patch("/me", response_model=ProfileRead)
async def update_me(
    payload: ProfilePatch, session: DbSession, user: CurrentUser
) -> ProfileRead:
    profile = await get_or_create_profile(session, user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value.strip() if isinstance(value, str) else value)
    await session.commit()
    await session.refresh(profile)
    return _profile_read(profile, user.email)


@router.get("/me/addresses", response_model=list[AddressRead])
async def list_addresses(session: DbSession, user: CurrentUser) -> list[AddressRead]:
    await get_or_create_profile(session, user)
    await session.commit()
    addresses = (
        await session.scalars(
            select(Address)
            .where(Address.user_id == user.id)
            .order_by(Address.is_default.desc(), Address.created_at.desc())
        )
    ).all()
    return [AddressRead.model_validate(addr) for addr in addresses]


@router.post(
    "/me/addresses",
    response_model=AddressRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_address(
    payload: AddressCreate, session: DbSession, user: CurrentUser
) -> AddressRead:
    await get_or_create_profile(session, user)
    if payload.is_default:
        await session.execute(
            update(Address)
            .where(Address.user_id == user.id)
            .values(is_default=False)
        )
    address = Address(
        user_id=user.id,
        name=payload.name.strip(),
        phone=payload.phone.strip(),
        address_line1=payload.address_line1 or "",
        address_line2=payload.address_line2,
        hostel_block=payload.hostel_block.strip() if payload.hostel_block else None,
        room_no=payload.room_no.strip() if payload.room_no else None,
        city=payload.city.strip(),
        state=payload.state.strip(),
        postal_code=payload.postal_code or "",
        is_default=payload.is_default,
    )
    session.add(address)
    await session.commit()
    await session.refresh(address)
    return AddressRead.model_validate(address)


@router.patch("/me/addresses/{address_id}", response_model=AddressRead)
async def update_address(
    address_id: UUID,
    payload: AddressPatch,
    session: DbSession,
    user: CurrentUser,
) -> AddressRead:
    address = await session.scalar(
        select(Address).where(Address.id == address_id, Address.user_id == user.id)
    )
    if address is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Address not found"},
        )
    updates = payload.model_dump(exclude_unset=True)
    if "line1" in updates and "address_line1" not in updates:
        updates["address_line1"] = updates.pop("line1")
    else:
        updates.pop("line1", None)
    if "line2" in updates and "address_line2" not in updates:
        updates["address_line2"] = updates.pop("line2")
    else:
        updates.pop("line2", None)
    if "pincode" in updates and "postal_code" not in updates:
        updates["postal_code"] = updates.pop("pincode")
    else:
        updates.pop("pincode", None)

    if updates.get("is_default"):
        await session.execute(
            update(Address)
            .where(Address.user_id == user.id, Address.id != address.id)
            .values(is_default=False)
        )
    for field, value in updates.items():
        setattr(address, field, value.strip() if isinstance(value, str) else value)
    await session.commit()
    await session.refresh(address)
    return AddressRead.model_validate(address)


@router.delete("/me/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_address(
    address_id: UUID, session: DbSession, user: CurrentUser
) -> None:
    address = await session.scalar(
        select(Address).where(Address.id == address_id, Address.user_id == user.id)
    )
    if address is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Address not found"},
        )
    await session.delete(address)
    await session.commit()


@router.get("/me/referral", response_model=ReferralSummaryRead)
async def get_my_referral(
    session: DbSession, user: CurrentUser
) -> ReferralSummaryRead:
    profile = await get_or_create_profile(session, user)
    await session.commit()

    rows = (
        await session.execute(
            select(Referral.status, func.count(), func.coalesce(func.sum(Referral.reward_paise), 0))
            .where(Referral.referrer_id == user.id)
            .group_by(Referral.status)
        )
    ).all()

    pending = 0
    rewarded = 0
    reward_paise = 0
    for ref_status, count, total_paise in rows:
        if ref_status == "pending":
            pending = count
        elif ref_status == "rewarded":
            rewarded = count
            reward_paise = int(total_paise or 0)

    return ReferralSummaryRead(
        referral_code=profile.referral_code or "",
        referred_by=profile.referred_by,
        total_referrals=pending + rewarded,
        pending_referrals=pending,
        rewarded_referrals=rewarded,
        total_reward_paise=reward_paise,
    )


@router.post("/referrals/apply", response_model=ReferralSummaryRead)
async def apply_referral_code(
    payload: ReferralApplyInput, session: DbSession, user: CurrentUser
) -> ReferralSummaryRead:
    profile = await get_or_create_profile(session, user)
    if profile.referred_by is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "REFERRAL_ALREADY_APPLIED", "message": "Referral code already applied"},
        )

    code = payload.code.strip().upper()
    referrer = await session.scalar(
        select(Profile).where(Profile.referral_code == code)
    )
    if referrer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "INVALID_REFERRAL_CODE", "message": "Referral code not found"},
        )
    if referrer.id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "SELF_REFERRAL_NOT_ALLOWED", "message": "Cannot apply your own referral code"},
        )

    profile.referred_by = referrer.id
    session.add(
        Referral(
            referrer_id=referrer.id,
            referred_id=user.id,
            reward_paise=get_settings().referral_reward_paise,
            status="pending",
        )
    )
    await session.commit()
    return await get_my_referral(session, user)


@router.post("/auth/claim-guest-data", response_model=ClaimGuestDataResult)
async def claim_guest_data(
    session: DbSession,
    user: CurrentUser,
    payload: ClaimGuestDataInput | None = None,
    x_guest_token: Annotated[str | None, Header()] = None,
) -> ClaimGuestDataResult:
    await get_or_create_profile(session, user)

    tokens: list[str] = []
    if x_guest_token:
        tokens.append(x_guest_token)
    if payload:
        if payload.guest_token:
            tokens.append(payload.guest_token)
        tokens.extend(t for t in payload.guest_tokens if t)
    unique_tokens = list(dict.fromkeys(tokens))

    claimed_boxes = 0
    claimed_orders = 0

    if unique_tokens:
        box_result = await session.execute(
            update(Box)
            .where(Box.guest_token.in_(unique_tokens), Box.owner_id.is_(None))
            .values(owner_id=user.id, guest_token=None)
            .returning(Box.id)
        )
        claimed_boxes = len(box_result.all())

        order_result = await session.execute(
            update(Order)
            .where(Order.guest_token.in_(unique_tokens), Order.user_id.is_(None))
            .values(user_id=user.id)
            .returning(Order.id)
        )
        claimed_orders += len(order_result.all())

    if user.email:
        email_order_result = await session.execute(
            update(Order)
            .where(
                func.lower(Order.guest_email) == user.email.lower(),
                Order.user_id.is_(None),
            )
            .values(user_id=user.id)
            .returning(Order.id)
        )
        claimed_orders += len(email_order_result.all())

    await session.commit()
    return ClaimGuestDataResult(
        claimed_boxes=claimed_boxes,
        claimed_orders=claimed_orders,
    )

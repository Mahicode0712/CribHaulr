import re
from dataclasses import dataclass
from typing import Protocol

from backend.core.config import get_settings


@dataclass(frozen=True)
class ServiceabilityResult:
    pincode: str
    serviceable: bool
    cod_available: bool
    estimated_days: int
    zone: str
    shipping_fee_paise: int
    message: str


class ShippingProvider(Protocol):
    async def check_pincode(self, pincode: str, subtotal_paise: int = 0) -> ServiceabilityResult: ...


class PincodeTableShippingChecker:
    """Deterministic Indian pincode serviceability stub (Shiprocket-ready interface)."""

    METRO_PREFIXES = {"11", "40", "56", "60", "70", "50", "38", "41"}
    NON_SERVICEABLE_PREFIXES = {"79", "99", "00"}

    async def check_pincode(self, pincode: str, subtotal_paise: int = 0) -> ServiceabilityResult:
        cleaned = pincode.strip()
        settings = get_settings()
        if not re.fullmatch(r"[1-9]\d{5}", cleaned):
            return ServiceabilityResult(
                pincode=cleaned,
                serviceable=False,
                cod_available=False,
                estimated_days=0,
                zone="invalid",
                shipping_fee_paise=0,
                message="Enter a valid 6-digit Indian PIN code.",
            )

        prefix2 = cleaned[:2]
        if prefix2 in self.NON_SERVICEABLE_PREFIXES:
            return ServiceabilityResult(
                pincode=cleaned,
                serviceable=False,
                cod_available=False,
                estimated_days=0,
                zone="remote",
                shipping_fee_paise=0,
                message="Delivery is currently unavailable to this remote PIN code.",
            )

        free_shipping = subtotal_paise >= settings.free_shipping_threshold_paise
        fee = 0 if free_shipping else settings.flat_shipping_fee_paise

        if prefix2 in self.METRO_PREFIXES:
            return ServiceabilityResult(
                pincode=cleaned,
                serviceable=True,
                cod_available=True,
                estimated_days=3,
                zone="metro-campus",
                shipping_fee_paise=fee,
                message="Express campus delivery available (2-3 business days).",
            )

        return ServiceabilityResult(
            pincode=cleaned,
            serviceable=True,
            cod_available=True,
            estimated_days=5,
            zone="standard-india",
            shipping_fee_paise=fee,
            message="Standard hostel delivery available (4-5 business days).",
        )


def get_shipping_provider() -> ShippingProvider:
    return PincodeTableShippingChecker()

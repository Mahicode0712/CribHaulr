import hashlib
import hmac
import secrets
from typing import Any, Protocol

import httpx

from backend.core.config import get_settings


class RazorpayGateway(Protocol):
    async def create_order(
        self, *, amount_paise: int, receipt: str, notes: dict[str, str] | None = None
    ) -> dict[str, Any]: ...

    async def refund_payment(
        self, *, razorpay_payment_id: str, amount_paise: int
    ) -> dict[str, Any]: ...


class HttpRazorpayGateway:
    BASE_URL = "https://api.razorpay.com/v1"

    def __init__(self, key_id: str | None, key_secret: str | None) -> None:
        self.key_id = key_id
        self.key_secret = key_secret

    async def create_order(
        self, *, amount_paise: int, receipt: str, notes: dict[str, str] | None = None
    ) -> dict[str, Any]:
        if not self.key_id or not self.key_secret:
            # Local/test fallback when Razorpay test credentials are not set
            return {
                "id": f"order_test_{secrets.token_hex(8)}",
                "entity": "order",
                "amount": amount_paise,
                "currency": "INR",
                "receipt": receipt,
                "status": "created",
            }
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.post(
                f"{self.BASE_URL}/orders",
                auth=(self.key_id, self.key_secret),
                json={
                    "amount": amount_paise,
                    "currency": "INR",
                    "receipt": receipt[:40],
                    "notes": notes or {},
                },
            )
            res.raise_for_status()
            return res.json()

    async def refund_payment(
        self, *, razorpay_payment_id: str, amount_paise: int
    ) -> dict[str, Any]:
        if not self.key_id or not self.key_secret:
            return {
                "id": f"rfnd_test_{secrets.token_hex(8)}",
                "payment_id": razorpay_payment_id,
                "amount": amount_paise,
                "status": "processed",
            }
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.post(
                f"{self.BASE_URL}/payments/{razorpay_payment_id}/refund",
                auth=(self.key_id, self.key_secret),
                json={"amount": amount_paise},
            )
            res.raise_for_status()
            return res.json()


def get_razorpay_gateway() -> RazorpayGateway:
    settings = get_settings()
    return HttpRazorpayGateway(settings.razorpay_key_id, settings.razorpay_key_secret)


def verify_payment_signature(
    *,
    razorpay_order_id: str,
    razorpay_payment_id: str,
    razorpay_signature: str,
    secret: str | None = None,
) -> bool:
    resolved_secret = secret if secret is not None else get_settings().razorpay_key_secret
    if not resolved_secret:
        return False
    message = f"{razorpay_order_id}|{razorpay_payment_id}".encode("utf-8")
    expected = hmac.new(
        resolved_secret.encode("utf-8"), message, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, razorpay_signature)


def verify_webhook_signature(
    *,
    raw_body: bytes,
    signature: str | None,
    webhook_secret: str | None = None,
) -> bool:
    resolved_secret = (
        webhook_secret if webhook_secret is not None else get_settings().razorpay_webhook_secret
    )
    if not resolved_secret or not signature:
        return False
    expected = hmac.new(
        resolved_secret.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)

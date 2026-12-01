import logging
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.notification import NotificationLog

logger = logging.getLogger("backend.notifications")


class EmailProvider(Protocol):
    async def send(self, *, to: str, subject: str, body: str) -> str: ...


class SMSWhatsAppProvider(Protocol):
    async def send(self, *, channel: str, phone: str, template: str, payload: dict[str, Any]) -> str: ...


class ConsoleEmailProvider:
    async def send(self, *, to: str, subject: str, body: str) -> str:
        logger.info("Email notification [%s] to=%s", subject, to)
        return "logged"


class NoOpSMSWhatsAppProvider:
    async def send(
        self, *, channel: str, phone: str, template: str, payload: dict[str, Any]
    ) -> str:
        logger.debug("No-op %s notification [%s]", channel, template)
        return "noop"


async def notify_order_event(
    session: AsyncSession,
    *,
    order_id: UUID,
    template: str,
    email: str | None,
    phone: str | None,
    payload: dict[str, Any],
    email_provider: EmailProvider | None = None,
    sms_provider: SMSWhatsAppProvider | None = None,
) -> None:
    ep = email_provider or ConsoleEmailProvider()
    sp = sms_provider or NoOpSMSWhatsAppProvider()

    if email:
        status = await ep.send(
            to=email,
            subject=f"CribHaulr · {template.replace('_', ' ').title()}",
            body=str(payload),
        )
        session.add(
            NotificationLog(
                order_id=order_id,
                channel="email",
                template=template,
                status=status,
                payload={"to": email, **payload},
            )
        )

    if phone:
        status = await sp.send(
            channel="whatsapp",
            phone=phone,
            template=template,
            payload=payload,
        )
        session.add(
            NotificationLog(
                order_id=order_id,
                channel="whatsapp",
                template=template,
                status=status,
                payload={"phone_last4": phone[-4:], **payload},
            )
        )

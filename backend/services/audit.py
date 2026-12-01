from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.admin_audit_log import AdminAuditLog
from backend.models.order_event import OrderEvent


def record_admin_write(
    session: AsyncSession,
    *,
    actor_id: UUID,
    action: str,
    resource_type: str,
    resource_id: str | UUID,
    before_state: dict[str, Any] | None,
    after_state: dict[str, Any] | None,
    ip_address: str | None,
) -> AdminAuditLog:
    entry = AdminAuditLog(
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        before_state=before_state,
        after_state=after_state,
        ip_address=ip_address,
    )
    session.add(entry)
    return entry


def record_order_event(
    session: AsyncSession,
    *,
    order_id: UUID,
    event_type: str,
    data: dict[str, Any],
    user_id: UUID | None,
) -> OrderEvent:
    event = OrderEvent(
        order_id=order_id,
        type=event_type,
        data=data,
        user_id=user_id,
    )
    session.add(event)
    return event

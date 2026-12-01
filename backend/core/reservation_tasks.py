import asyncio
import logging

from sqlalchemy.exc import SQLAlchemyError

from backend.core.database import _session_factory
from backend.services.inventory import release_expired_reservations

logger = logging.getLogger(__name__)
RESERVATION_CLEANUP_INTERVAL_SECONDS = 30


async def reservation_cleanup_loop() -> None:
    while True:
        try:
            async with _session_factory()() as session:
                async with session.begin():
                    await release_expired_reservations(session)
        except SQLAlchemyError:
            logger.exception("Expired stock reservation cleanup failed")
        await asyncio.sleep(RESERVATION_CLEANUP_INTERVAL_SECONDS)

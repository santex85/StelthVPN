"""Subscription expiration check task."""
from sqlalchemy.ext.asyncio import AsyncSession
from backend.core.database import AsyncSessionLocal
from backend.services.subscription import SubscriptionService
from backend.services.marzban import get_marzban_client
from backend.models import Server
from sqlalchemy import select
import logging

logger = logging.getLogger(__name__)


async def check_expired_subscriptions():
    """Check and deactivate expired subscriptions."""
    async with AsyncSessionLocal() as db:
        try:
            service = SubscriptionService(db)
            expired = await service.check_expired_subscriptions()
            
            if not expired:
                logger.info("No expired subscriptions found")
                return
            
            # Get active server
            servers_result = await db.execute(
                select(Server).where(Server.is_active == True)
            )
            server = servers_result.scalars().first()
            
            marzban_client = None
            if server:
                marzban_client = get_marzban_client(
                    api_url=server.marzban_api_url,
                    admin_token=server.marzban_admin_token,
                )
            
            deactivated_count = 0
            for subscription in expired:
                try:
                    success = await service.deactivate_subscription(
                        subscription.id,
                        marzban_client=marzban_client,
                    )
                    if success:
                        deactivated_count += 1
                        logger.info(f"Deactivated expired subscription {subscription.id}")
                except Exception as e:
                    logger.error(f"Error deactivating subscription {subscription.id}: {e}")
            
            logger.info(f"Deactivated {deactivated_count} expired subscriptions")
            
        except Exception as e:
            logger.error(f"Error checking expired subscriptions: {e}", exc_info=True)



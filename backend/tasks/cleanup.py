"""Cleanup tasks."""
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, delete
from backend.core.database import AsyncSessionLocal
from backend.models import Subscription, Order
from backend.services.marzban import get_marzban_client
from backend.models import Server
from backend.core.config import settings
import logging

logger = logging.getLogger(__name__)


async def cleanup_old_subscriptions():
    """Clean up old expired subscriptions."""
    async with AsyncSessionLocal() as db:
        try:
            cleanup_days = settings.subscription_cleanup_days
            cutoff_date = datetime.utcnow() - timedelta(days=cleanup_days)
            
            # Find subscriptions that expired more than X days ago and are disabled
            result = await db.execute(
                select(Subscription).where(
                    and_(
                        Subscription.status == "disabled",
                        Subscription.expires_at < cutoff_date,
                    )
                )
            )
            old_subscriptions = result.scalars().all()
            
            if not old_subscriptions:
                logger.info("No old subscriptions to clean up")
                return
            
            # Get server for Marzban deletion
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
            
            deleted_count = 0
            for subscription in old_subscriptions:
                try:
                    # Delete from Marzban
                    if marzban_client:
                        username = f"user_{subscription.user_telegram_id}"
                        await marzban_client.delete_user(username)
                    
                    # Delete from database
                    await db.delete(subscription)
                    deleted_count += 1
                    
                except Exception as e:
                    logger.error(f"Error cleaning up subscription {subscription.id}: {e}")
            
            await db.commit()
            logger.info(f"Cleaned up {deleted_count} old subscriptions")
            
        except Exception as e:
            logger.error(f"Error cleaning up old subscriptions: {e}", exc_info=True)
            await db.rollback()


async def cleanup_old_orders():
    """Delete orders older than orders_cleanup_days (retention policy)."""
    async with AsyncSessionLocal() as db:
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=settings.orders_cleanup_days)
            result = await db.execute(delete(Order).where(Order.created_at < cutoff_date))
            deleted_count = result.rowcount
            await db.commit()
            if deleted_count:
                logger.info(f"Cleaned up {deleted_count} old orders")
        except Exception as e:
            logger.error(f"Error cleaning up old orders: {e}", exc_info=True)
            await db.rollback()


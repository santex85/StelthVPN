"""Notification tasks."""
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from backend.core.database import AsyncSessionLocal
from backend.models import Subscription, User
from backend.bot import create_bot
from backend.core.config import settings
import logging

logger = logging.getLogger(__name__)


async def send_expiry_notifications():
    """Send notifications about upcoming subscription expiry."""
    async with AsyncSessionLocal() as db:
        try:
            now = datetime.utcnow()
            notification_days = settings.notification_days_list
            
            for days_before in notification_days:
                target_date = now + timedelta(days=days_before)
                target_date_end = target_date + timedelta(hours=1)
                
                # Find subscriptions expiring in the target window
                result = await db.execute(
                    select(Subscription)
                    .join(User)
                    .where(
                        and_(
                            Subscription.status == "active",
                            Subscription.expires_at >= target_date,
                            Subscription.expires_at < target_date_end,
                            # Only send if not already notified for this period
                            (
                                (Subscription.last_notification_sent == None) |
                                (Subscription.last_notification_sent < target_date - timedelta(hours=23))
                            ),
                        )
                    )
                )
                subscriptions = result.scalars().all()
                
                if not subscriptions:
                    continue
                
                # Send notifications
                bot, _ = await create_bot()
                sent_count = 0
                
                for subscription in subscriptions:
                    try:
                        days_left = (subscription.expires_at - now).days
                        
                        if days_before == 1:
                            message = (
                                f"⏰ Ваша подписка истекает через {days_left} день!\n\n"
                                "Продлите подписку, чтобы не потерять доступ к VPN.\n\n"
                                "Нажмите «🛒 Купить подписку» для продления."
                            )
                        else:
                            message = (
                                f"⏰ Ваша подписка истекает через {days_left} дней!\n\n"
                                "Не забудьте продлить подписку.\n\n"
                                "Нажмите «🛒 Купить подписку» для продления."
                            )
                        
                        await bot.send_message(
                            chat_id=subscription.user_telegram_id,
                            text=message,
                        )
                        
                        subscription.last_notification_sent = now
                        sent_count += 1
                        
                    except Exception as e:
                        logger.error(
                            f"Failed to send notification to user {subscription.user_telegram_id}: {e}"
                        )
                
                await db.commit()
                logger.info(f"Sent {sent_count} expiry notifications ({days_before} days before)")
                
        except Exception as e:
            logger.error(f"Error sending expiry notifications: {e}", exc_info=True)


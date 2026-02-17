"""Task scheduler."""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from backend.tasks import subscription_check, notifications, cleanup
import logging

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


def start_scheduler():
    """Start the scheduler with all tasks."""
    # Check expired subscriptions every hour
    scheduler.add_job(
        subscription_check.check_expired_subscriptions,
        CronTrigger(minute=0),  # Every hour at :00
        id="check_expired_subscriptions",
        replace_existing=True,
    )
    
    # Send notifications every hour
    scheduler.add_job(
        notifications.send_expiry_notifications,
        CronTrigger(minute=0),  # Every hour at :00
        id="send_expiry_notifications",
        replace_existing=True,
    )
    
    # Cleanup old subscriptions daily at 3 AM
    scheduler.add_job(
        cleanup.cleanup_old_subscriptions,
        CronTrigger(hour=3, minute=0),  # Daily at 3:00 AM
        id="cleanup_old_subscriptions",
        replace_existing=True,
    )
    
    # Cleanup old orders (retention) daily at 3:15 AM
    scheduler.add_job(
        cleanup.cleanup_old_orders,
        CronTrigger(hour=3, minute=15),  # Daily at 3:15 AM
        id="cleanup_old_orders",
        replace_existing=True,
    )
    
    scheduler.start()
    logger.info("Scheduler started")


def stop_scheduler():
    """Stop the scheduler."""
    scheduler.shutdown()
    logger.info("Scheduler stopped")



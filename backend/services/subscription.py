"""Subscription management service."""
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from backend.models import User, Subscription, Plan, Server
from backend.services.marzban import MarzbanClient, get_marzban_client
import logging

logger = logging.getLogger(__name__)


class SubscriptionService:
    """Service for managing subscriptions."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_subscription(
        self,
        user_telegram_id: int,
        plan_id: int,
        marzban_client: Optional[MarzbanClient] = None,
    ) -> Optional[Subscription]:
        """
        Create a new subscription for user.
        
        Args:
            user_telegram_id: Telegram user ID
            plan_id: Plan ID
            marzban_client: Optional Marzban client (uses default if not provided)
        
        Returns:
            Created subscription or None
        """
        # Get plan
        plan_result = await self.db.execute(
            select(Plan).where(Plan.id == plan_id, Plan.is_active == True)
        )
        plan = plan_result.scalar_one_or_none()
        if not plan:
            logger.error(f"Plan {plan_id} not found or inactive")
            return None
        
        # Get or create user
        user_result = await self.db.execute(
            select(User).where(User.telegram_id == user_telegram_id)
        )
        user = user_result.scalar_one_or_none()
        if not user:
            logger.error(f"User {user_telegram_id} not found")
            return None
        
        # Calculate expiration date
        expires_at = datetime.utcnow() + timedelta(days=plan.period_days)
        
        # Get active servers
        servers_result = await self.db.execute(
            select(Server).where(Server.is_active == True)
        )
        servers = servers_result.scalars().all()
        
        if not servers:
            logger.error("No active servers found")
            return None
        
        # Use first active server for now (can be extended for multi-server)
        server = servers[0]
        marzban = marzban_client or get_marzban_client(
            api_url=server.marzban_api_url,
            admin_token=server.marzban_admin_token,
        )
        
        # Create Marzban user
        username = f"user_{user_telegram_id}"
        try:
            marzban_user = await marzban.create_user(
                username=username,
                expire=int(expires_at.timestamp()),
            )
            
            # Get subscription URL
            subscription_url = await marzban.get_subscription(username)
            
            # Create subscription record
            subscription = Subscription(
                user_telegram_id=user_telegram_id,
                plan_id=plan_id,
                subscription_url=subscription_url,
                status="active",
                expires_at=expires_at,
            )
            
            self.db.add(subscription)
            await self.db.commit()
            await self.db.refresh(subscription)
            
            logger.info(f"Created subscription for user {user_telegram_id}")
            return subscription
            
        except Exception as e:
            logger.error(f"Failed to create subscription: {e}")
            await self.db.rollback()
            return None
    
    async def extend_subscription(
        self,
        subscription_id: int,
        days: int,
        marzban_client: Optional[MarzbanClient] = None,
    ) -> bool:
        """Extend existing subscription."""
        result = await self.db.execute(
            select(Subscription).where(Subscription.id == subscription_id)
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            return False
        
        # Extend expiration date
        if subscription.expires_at > datetime.utcnow():
            # Add to existing expiration
            subscription.expires_at += timedelta(days=days)
        else:
            # Set from now
            subscription.expires_at = datetime.utcnow() + timedelta(days=days)
        
        subscription.status = "active"
        subscription.last_notification_sent = None
        
        # Update Marzban user expiration
        username = f"user_{subscription.user_telegram_id}"
        try:
            if marzban_client is None:
                # Get server for this subscription
                servers_result = await self.db.execute(
                    select(Server).where(Server.is_active == True)
                )
                server = servers_result.scalars().first()
                if server:
                    marzban_client = get_marzban_client(
                        api_url=server.marzban_api_url,
                        admin_token=server.marzban_admin_token,
                    )
            
            if marzban_client:
                await marzban_client.update_user(
                    username=username,
                    expire=int(subscription.expires_at.timestamp()),
                    status="active",
                )
        except Exception as e:
            logger.error(f"Failed to update Marzban user: {e}")
        
        await self.db.commit()
        logger.info(f"Extended subscription {subscription_id} by {days} days")
        return True
    
    async def deactivate_subscription(
        self,
        subscription_id: int,
        marzban_client: Optional[MarzbanClient] = None,
    ) -> bool:
        """Deactivate subscription."""
        result = await self.db.execute(
            select(Subscription).where(Subscription.id == subscription_id)
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            return False
        
        subscription.status = "disabled"
        
        # Disable Marzban user
        username = f"user_{subscription.user_telegram_id}"
        try:
            if marzban_client is None:
                servers_result = await self.db.execute(
                    select(Server).where(Server.is_active == True)
                )
                server = servers_result.scalars().first()
                if server:
                    marzban_client = get_marzban_client(
                        api_url=server.marzban_api_url,
                        admin_token=server.marzban_admin_token,
                    )
            
            if marzban_client:
                await marzban_client.update_user(username=username, status="disabled")
        except Exception as e:
            logger.error(f"Failed to disable Marzban user: {e}")
        
        await self.db.commit()
        logger.info(f"Deactivated subscription {subscription_id}")
        return True
    
    async def get_user_subscription(self, user_telegram_id: int) -> Optional[Subscription]:
        """Get active subscription for user."""
        result = await self.db.execute(
            select(Subscription)
            .where(
                and_(
                    Subscription.user_telegram_id == user_telegram_id,
                    Subscription.status == "active",
                )
            )
            .order_by(Subscription.created_at.desc())
            .options(selectinload(Subscription.plan))
        )
        return result.scalar_one_or_none()
    
    async def check_expired_subscriptions(self) -> list[Subscription]:
        """Get all expired subscriptions."""
        now = datetime.utcnow()
        result = await self.db.execute(
            select(Subscription).where(
                and_(
                    Subscription.status == "active",
                    Subscription.expires_at < now,
                )
            )
        )
        return list(result.scalars().all())



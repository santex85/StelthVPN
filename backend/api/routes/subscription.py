"""Subscription API routes."""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.core.database import get_db
from backend.models import User, Subscription
from backend.services.subscription import SubscriptionService

router = APIRouter()


@router.get("/{telegram_id}")
async def get_subscription(telegram_id: int, db: AsyncSession = Depends(get_db)):
    """Get subscription for user."""
    service = SubscriptionService(db)
    subscription = await service.get_user_subscription(telegram_id)
    
    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")
    
    return {
        "telegram_id": telegram_id,
        "status": subscription.status,
        "expires_at": subscription.expires_at.isoformat(),
        "subscription_url": subscription.subscription_url,
    }



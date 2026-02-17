"""Admin API routes."""
from fastapi import APIRouter, HTTPException, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from backend.core.database import get_db
from backend.core.config import settings
from backend.models import User, Order, Subscription, Plan, Transaction
from datetime import datetime, timedelta
from typing import Optional

router = APIRouter()


def verify_admin_token(authorization: str = Header(...)):
    """Verify admin API token."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    
    token = authorization.replace("Bearer ", "")
    if token != settings.admin_api_token:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    return token


@router.get("/stats")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    """Get system statistics."""
    # Total users
    users_result = await db.execute(select(func.count(User.telegram_id)))
    total_users = users_result.scalar() or 0
    
    # Active subscriptions
    active_subs_result = await db.execute(
        select(func.count(Subscription.id)).where(
            and_(
                Subscription.status == "active",
                Subscription.expires_at > datetime.utcnow(),
            )
        )
    )
    active_subscriptions = active_subs_result.scalar() or 0
    
    # Total revenue (from paid orders)
    revenue_result = await db.execute(
        select(func.sum(Order.amount_usd)).where(Order.status == "paid")
    )
    total_revenue = float(revenue_result.scalar() or 0)
    
    # Revenue today
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    revenue_today_result = await db.execute(
        select(func.sum(Order.amount_usd)).where(
            and_(
                Order.status == "paid",
                Order.paid_at >= today_start,
            )
        )
    )
    revenue_today = float(revenue_today_result.scalar() or 0)
    
    # Revenue this month
    month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    revenue_month_result = await db.execute(
        select(func.sum(Order.amount_usd)).where(
            and_(
                Order.status == "paid",
                Order.paid_at >= month_start,
            )
        )
    )
    revenue_month = float(revenue_month_result.scalar() or 0)
    
    # Pending orders
    pending_orders_result = await db.execute(
        select(func.count(Order.id)).where(Order.status == "pending")
    )
    pending_orders = pending_orders_result.scalar() or 0
    
    return {
        "users": {
            "total": total_users,
            "active_subscriptions": active_subscriptions,
        },
        "revenue": {
            "total_usd": total_revenue,
            "today_usd": revenue_today,
            "month_usd": revenue_month,
        },
        "orders": {
            "pending": pending_orders,
        },
    }


@router.get("/servers")
async def get_servers(
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    """Get list of servers."""
    from backend.models import Server
    
    result = await db.execute(select(Server))
    servers = result.scalars().all()
    
    return [
        {
            "id": server.id,
            "name": server.name,
            "location": server.location,
            "is_active": server.is_active,
            "created_at": server.created_at.isoformat() if server.created_at else None,
        }
        for server in servers
    ]


@router.post("/broadcast")
async def broadcast_message(
    message: str,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    """Broadcast message to all users (returns count, actual sending handled by bot)."""
    result = await db.execute(select(User).where(User.is_banned == False))
    users = result.scalars().all()
    
    return {
        "message": "Broadcast queued",
        "recipients_count": len(users),
        "message_text": message,
    }



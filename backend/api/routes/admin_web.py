"""Web admin panel API routes."""
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from backend.core.database import get_db
from backend.core.config import settings
from backend.models import User, Order, Subscription, Plan, Server
from datetime import datetime
from pathlib import Path

router = APIRouter()


def verify_admin_token(authorization: str = Header(...)):
    """Verify admin API token."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    
    token = authorization.replace("Bearer ", "")
    if token != settings.admin_api_token:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    return token


@router.get("/", response_class=HTMLResponse)
async def admin_panel():
    """Serve admin panel HTML."""
    html_path = Path(__file__).parent.parent.parent.parent / "frontend" / "index.html"
    if html_path.exists():
        return FileResponse(html_path)
    else:
        return HTMLResponse(content="<h1>Admin panel not found</h1>")


@router.get("/api/dashboard")
async def get_dashboard(
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    """Get dashboard data."""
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
    
    # Total revenue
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
    
    # Recent orders
    recent_orders_result = await db.execute(
        select(Order)
        .where(Order.status == "paid")
        .order_by(Order.paid_at.desc())
        .limit(10)
    )
    recent_orders = recent_orders_result.scalars().all()
    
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
        "recent_orders": [
            {
                "id": order.id,
                "user_id": order.user_telegram_id,
                "amount_usd": float(order.amount_usd or 0),
                "currency": order.currency,
                "paid_at": order.paid_at.isoformat() if order.paid_at else None,
            }
            for order in recent_orders
        ],
    }


@router.get("/api/plans")
async def get_plans(
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    """Get all plans."""
    result = await db.execute(select(Plan).order_by(Plan.period_days))
    plans = result.scalars().all()
    
    return [
        {
            "id": plan.id,
            "name": plan.name,
            "period_days": plan.period_days,
            "price_usd": float(plan.price_usd),
            "price_rub": float(plan.price_rub) if plan.price_rub else None,
            "is_active": plan.is_active,
        }
        for plan in plans
    ]


@router.get("/api/users")
async def get_users(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    """Get users list."""
    result = await db.execute(
        select(User)
        .order_by(User.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    users = result.scalars().all()
    
    return [
        {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "first_name": user.first_name,
            "is_active": user.is_active,
            "is_banned": user.is_banned,
            "created_at": user.created_at.isoformat() if user.created_at else None,
        }
        for user in users
    ]



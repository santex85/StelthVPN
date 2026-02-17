"""Admin command handlers."""
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from backend.core.config import settings
from backend.models import User, Order, Subscription
from backend.bot.middleware import DatabaseMiddleware, UserMiddleware
from datetime import datetime
import httpx

router = Router()


def is_admin(telegram_id: int) -> bool:
    """Check if user is admin."""
    return telegram_id in settings.admin_telegram_ids_list


@router.message(Command("admin_stats"))
async def cmd_admin_stats(message: Message, db: AsyncSession, db_user):
    """Show admin statistics."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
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
    
    text = (
        "📊 Статистика системы\n\n"
        f"👥 Всего пользователей: {total_users}\n"
        f"✅ Активных подписок: {active_subscriptions}\n\n"
        f"💰 Доход:\n"
        f"   Всего: ${total_revenue:.2f}\n"
        f"   Сегодня: ${revenue_today:.2f}\n"
        f"   Этот месяц: ${revenue_month:.2f}"
    )
    
    await message.answer(text)


@router.message(Command("admin_user"))
async def cmd_admin_user(message: Message, db: AsyncSession, db_user):
    """Get user information."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
    # Parse command arguments
    parts = message.text.split()
    if len(parts) < 2:
        await message.answer("Использование: /admin_user <telegram_id>")
        return
    
    try:
        user_id = int(parts[1])
    except ValueError:
        await message.answer("❌ Неверный формат ID пользователя.")
        return
    
    # Get user
    result = await db.execute(select(User).where(User.telegram_id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        await message.answer(f"❌ Пользователь {user_id} не найден.")
        return
    
    # Get subscription
    sub_result = await db.execute(
        select(Subscription)
        .where(
            and_(
                Subscription.user_telegram_id == user_id,
                Subscription.status == "active",
            )
        )
        .order_by(Subscription.created_at.desc())
    )
    subscription = sub_result.scalar_one_or_none()
    
    # Get orders
    orders_result = await db.execute(
        select(Order)
        .where(Order.user_telegram_id == user_id)
        .order_by(Order.created_at.desc())
        .limit(5)
    )
    orders = orders_result.scalars().all()
    
    text = (
        f"👤 Пользователь {user_id}\n\n"
        f"Имя: {user.first_name or 'Не указано'}\n"
        f"Username: @{user.username or 'Не указан'}\n"
        f"Статус: {'✅ Активен' if user.is_active else '❌ Неактивен'}\n"
        f"Забанен: {'Да' if user.is_banned else 'Нет'}\n"
        f"Регистрация: {user.created_at.strftime('%d.%m.%Y %H:%M') if user.created_at else 'N/A'}\n\n"
    )
    
    if subscription:
        days_left = (subscription.expires_at - datetime.utcnow()).days
        text += (
            f"📦 Подписка:\n"
            f"   Статус: {subscription.status}\n"
            f"   Осталось дней: {days_left}\n"
            f"   Истекает: {subscription.expires_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        )
    else:
        text += "❌ Нет активной подписки\n\n"
    
    if orders:
        text += "📋 Последние заказы:\n"
        for order in orders:
            status_emoji = "✅" if order.status == "paid" else "⏳" if order.status == "pending" else "❌"
            text += f"   {status_emoji} ${order.amount_usd:.2f} ({order.currency}) - {order.status}\n"
    
    await message.answer(text)


@router.message(Command("admin_ban"))
async def cmd_admin_ban(message: Message, db: AsyncSession, db_user):
    """Ban user."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
    parts = message.text.split()
    if len(parts) < 2:
        await message.answer("Использование: /admin_ban <telegram_id>")
        return
    
    try:
        user_id = int(parts[1])
    except ValueError:
        await message.answer("❌ Неверный формат ID пользователя.")
        return
    
    result = await db.execute(select(User).where(User.telegram_id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        await message.answer(f"❌ Пользователь {user_id} не найден.")
        return
    
    user.is_banned = True
    user.is_active = False
    await db.commit()
    
    await message.answer(f"✅ Пользователь {user_id} забанен.")


@router.message(Command("admin_unban"))
async def cmd_admin_unban(message: Message, db: AsyncSession, db_user):
    """Unban user."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
    parts = message.text.split()
    if len(parts) < 2:
        await message.answer("Использование: /admin_unban <telegram_id>")
        return
    
    try:
        user_id = int(parts[1])
    except ValueError:
        await message.answer("❌ Неверный формат ID пользователя.")
        return
    
    result = await db.execute(select(User).where(User.telegram_id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        await message.answer(f"❌ Пользователь {user_id} не найден.")
        return
    
    user.is_banned = False
    user.is_active = True
    await db.commit()
    
    await message.answer(f"✅ Пользователь {user_id} разбанен.")


@router.message(Command("admin_grant"))
async def cmd_admin_grant(message: Message, db: AsyncSession, db_user):
    """Grant subscription to user."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
    parts = message.text.split()
    if len(parts) < 3:
        await message.answer("Использование: /admin_grant <telegram_id> <days>")
        return
    
    try:
        user_id = int(parts[1])
        days = int(parts[2])
    except ValueError:
        await message.answer("❌ Неверный формат параметров.")
        return
    
    from backend.services.subscription import SubscriptionService
    
    service = SubscriptionService(db)
    subscription = await service.get_user_subscription(user_id)
    
    if subscription:
        # Extend existing
        success = await service.extend_subscription(subscription.id, days)
        if success:
            await message.answer(f"✅ Подписка пользователя {user_id} продлена на {days} дней.")
        else:
            await message.answer(f"❌ Ошибка при продлении подписки.")
    else:
        # Create new - need plan_id, use first active plan
        from backend.models import Plan
        plan_result = await db.execute(
            select(Plan).where(Plan.is_active == True).limit(1)
        )
        plan = plan_result.scalar_one_or_none()
        
        if not plan:
            await message.answer("❌ Нет активных тарифов.")
            return
        
        # Create subscription manually
        from datetime import timedelta
        subscription = await service.create_subscription(user_id, plan.id)
        
        if subscription:
            # Extend to requested days
            await service.extend_subscription(subscription.id, days - plan.period_days)
            await message.answer(f"✅ Пользователю {user_id} выдана подписка на {days} дней.")
        else:
            await message.answer(f"❌ Ошибка при создании подписки.")


@router.message(Command("admin_broadcast"))
async def cmd_admin_broadcast(message: Message, db: AsyncSession, db_user):
    """Start broadcast message flow."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав администратора.")
        return
    
    await message.answer(
        "📢 Рассылка сообщений\n\n"
        "Отправьте сообщение, которое нужно разослать всем пользователям.\n"
        "Используйте /cancel для отмены."
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message):
    """Cancel current operation."""
    await message.answer("❌ Операция отменена.")


# Broadcast handler (after admin_broadcast command)
@router.message(F.text.startswith("📢") | F.reply_to_message)
async def handle_broadcast(message: Message, db: AsyncSession, db_user):
    """Handle broadcast message (simplified - checks if admin and message is not a command)."""
    if not is_admin(message.from_user.id):
        return
    
    # Only process if it's a reply to broadcast command or explicit broadcast
    if message.reply_to_message and message.reply_to_message.text and "рассылк" in message.reply_to_message.text.lower():
        # Get all active users
        result = await db.execute(
            select(User).where(and_(User.is_banned == False, User.is_active == True))
        )
        users = result.scalars().all()
        
        from backend.bot import create_bot
        bot, _ = await create_bot()
        
        sent = 0
        failed = 0
        
        for user in users:
            try:
                await bot.send_message(chat_id=user.telegram_id, text=message.text)
                sent += 1
            except Exception as e:
                failed += 1
        
        await message.answer(
            f"✅ Рассылка завершена:\n"
            f"   Отправлено: {sent}\n"
            f"   Ошибок: {failed}"
        )


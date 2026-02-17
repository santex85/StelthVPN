"""Profile handler."""
from aiogram import Router, F
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select
from backend.models import Subscription, Plan
from backend.services.subscription import SubscriptionService
from datetime import datetime
from backend.bot.keyboards import get_main_menu

router = Router()


@router.message(F.text == "👤 Мой профиль")
async def show_profile(message: Message, db: AsyncSession, db_user):
    """Show user profile."""
    service = SubscriptionService(db)
    subscription = await service.get_user_subscription(message.from_user.id)
    
    if not subscription:
        text = (
            "👤 Ваш профиль\n\n"
            f"🆔 ID: {message.from_user.id}\n"
            f"📝 Имя: {message.from_user.first_name or 'Не указано'}\n"
            f"👤 Username: @{message.from_user.username or 'Не указан'}\n\n"
            "❌ У вас нет активной подписки\n\n"
            "Нажмите «🛒 Купить подписку» для приобретения доступа."
        )
    else:
        expires_at = subscription.expires_at
        days_left = (expires_at - datetime.utcnow()).days
        
        status_emoji = "✅" if subscription.status == "active" else "❌"
        status_text = "Активна" if subscription.status == "active" else "Неактивна"
        
        text = (
            "👤 Ваш профиль\n\n"
            f"🆔 ID: {message.from_user.id}\n"
            f"📝 Имя: {message.from_user.first_name or 'Не указано'}\n"
            f"👤 Username: @{message.from_user.username or 'Не указан'}\n\n"
            f"📦 Подписка: {status_emoji} {status_text}\n"
            f"📅 Осталось дней: {days_left}\n"
            f"⏰ Истекает: {expires_at.strftime('%d.%m.%Y %H:%M')} UTC\n\n"
        )
        
        if subscription.subscription_url:
            text += f"🔗 Ссылка на подписку:\n`{subscription.subscription_url}`\n\n"
            text += "Скопируйте эту ссылку и используйте в VPN-клиенте."
    
    await message.answer(
        text,
        reply_markup=get_main_menu(),
        parse_mode="Markdown"
    )



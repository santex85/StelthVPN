"""Support handler."""
from aiogram import Router, F
from aiogram.types import Message
from backend.bot.keyboards import get_main_menu

router = Router()


@router.message(F.text == "💬 Поддержка")
async def show_support(message: Message):
    """Show support information."""
    support_text = (
        "💬 Поддержка\n\n"
        "Если у вас возникли вопросы или проблемы:\n\n"
        "📧 Email: support@stealthvpn.example\n"
        "💬 Telegram: @stealthvpn_support\n\n"
        "⏰ Время ответа: до 24 часов\n\n"
        "Часто задаваемые вопросы:\n"
        "• Подписка не работает? Проверьте срок действия в профиле.\n"
        "• Не подключается? Убедитесь, что используете актуальную ссылку.\n"
        "• Медленная скорость? Попробуйте переподключиться к другому серверу."
    )
    
    await message.answer(
        support_text,
        reply_markup=get_main_menu()
    )



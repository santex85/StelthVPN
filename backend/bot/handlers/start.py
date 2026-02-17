"""Start command handler."""
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from backend.bot.keyboards import get_main_menu

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message):
    """Handle /start command."""
    welcome_text = (
        "👋 Добро пожаловать в StealthVPN!\n\n"
        "🔒 Полностью анонимный VPN-сервис\n"
        "💳 Оплата криптовалютой\n"
        "🚀 Высокая скорость и стабильность\n\n"
        "Выберите действие:"
    )
    await message.answer(
        welcome_text,
        reply_markup=get_main_menu()
    )



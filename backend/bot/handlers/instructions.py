"""Instructions handler."""
from aiogram import Router, F
from aiogram.types import Message
from backend.bot.keyboards import get_main_menu

router = Router()


@router.message(F.text == "📖 Инструкции")
async def show_instructions(message: Message):
    """Show setup instructions."""
    instructions = (
        "📖 Инструкция по настройке VPN\n\n"
        "1️⃣ Скачайте VPN-клиент (VLESS / Reality):\n"
        "   • Android: v2rayNG, V2Box или Nekoray\n"
        "   • iOS: Shadowrocket или V2Box\n"
        "   • Windows: v2rayN или Nekoray\n"
        "   • macOS: v2rayU или Nekoray\n\n"
        "2️⃣ Получите ссылку на подписку:\n"
        "   • Перейдите в «👤 Мой профиль»\n"
        "   • Скопируйте ссылку на подписку\n\n"
        "3️⃣ Импортируйте подписку в клиент:\n"
        "   • Откройте приложение\n"
        "   • Выберите «Импорт из URL» или «Подписка»\n"
        "   • Вставьте скопированную ссылку\n"
        "   • Подключитесь к серверу\n\n"
        "✅ Готово! Подписка работает по протоколу VLESS (Reality).\n\n"
        "💡 Совет: Подписка автоматически обновляется при добавлении новых серверов."
    )
    
    await message.answer(
        instructions,
        reply_markup=get_main_menu()
    )



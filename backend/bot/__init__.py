"""Telegram bot initialization."""
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from backend.core.config import settings
from backend.core.redis_client import get_redis
from backend.bot.middleware import DatabaseMiddleware, UserMiddleware
from backend.bot.handlers import (
    start,
    profile,
    instructions,
    support,
    purchase,
    admin,
)
import logging

logger = logging.getLogger(__name__)

# Global bot instance
_bot_instance: Bot = None
_dp_instance: Dispatcher = None


async def create_bot() -> tuple[Bot, Dispatcher]:
    """Create and configure bot."""
    global _bot_instance, _dp_instance
    
    if _bot_instance and _dp_instance:
        return _bot_instance, _dp_instance
    
    # Initialize Redis storage for FSM
    redis = get_redis()
    storage = RedisStorage(redis=redis)
    
    # Create bot
    _bot_instance = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    
    # Create dispatcher
    _dp_instance = Dispatcher(storage=storage)
    
    # Register middleware
    _dp_instance.message.middleware(DatabaseMiddleware())
    _dp_instance.callback_query.middleware(DatabaseMiddleware())
    _dp_instance.message.middleware(UserMiddleware())
    _dp_instance.callback_query.middleware(UserMiddleware())
    
    # Register routers
    _dp_instance.include_router(start.router)
    _dp_instance.include_router(profile.router)
    _dp_instance.include_router(instructions.router)
    _dp_instance.include_router(support.router)
    _dp_instance.include_router(purchase.router)
    _dp_instance.include_router(admin.router)
    
    logger.info("Bot initialized")
    return _bot_instance, _dp_instance


async def start_bot():
    """Start bot polling."""
    bot, dp = await create_bot()
    
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()

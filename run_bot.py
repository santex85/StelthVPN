"""Run Telegram bot."""
import asyncio
import logging
from backend.core.logging_config import setup_logging
from backend.core.redis_client import init_redis, close_redis
from backend.bot import start_bot

setup_logging()
logger = logging.getLogger(__name__)


async def main():
    """Main function."""
    try:
        await init_redis()
        logger.info("Starting Telegram bot...")
        await start_bot()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Bot error: {e}", exc_info=True)
    finally:
        await close_redis()


if __name__ == "__main__":
    asyncio.run(main())



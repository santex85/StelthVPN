"""Script to check all service connections."""
import asyncio
import sys
from backend.core.config import settings
from backend.core.database import engine, AsyncSessionLocal
from backend.core.redis_client import init_redis, get_redis, close_redis
from backend.services.cryptomus import get_cryptomus_client
from aiogram import Bot
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def check_postgres():
    """Check PostgreSQL connection."""
    print("\n🔍 Checking PostgreSQL...")
    try:
        if not settings.database_url:
            print("⚠️  PostgreSQL: DATABASE_URL not configured")
            return False
        
        from sqlalchemy import text
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT 1"))
            row = result.fetchone()
            if row and row[0] == 1:
                print("✅ PostgreSQL: Connected successfully")
                db_info = settings.database_url.split('@')[1] if '@' in settings.database_url else 'configured'
                print(f"   Database: {db_info}")
                return True
            else:
                print("❌ PostgreSQL: Connection failed - unexpected result")
                return False
    except Exception as e:
        print(f"❌ PostgreSQL: Connection failed - {e}")
        return False


async def check_redis():
    """Check Redis connection."""
    print("\n🔍 Checking Redis...")
    try:
        if not settings.redis_url:
            print("⚠️  Redis: REDIS_URL not configured")
            return False
        
        await init_redis()
        redis = get_redis()
        await redis.ping()
        print("✅ Redis: Connected successfully")
        print(f"   Redis URL: {settings.redis_url}")
        await close_redis()
        return True
    except Exception as e:
        print(f"❌ Redis: Connection failed - {e}")
        try:
            await close_redis()
        except:
            pass
        return False


async def check_telegram():
    """Check Telegram Bot connection."""
    print("\n🔍 Checking Telegram Bot...")
    try:
        if not settings.telegram_bot_token:
            print("⚠️  Telegram: Bot token not configured")
            return False
        
        # Check token format (should be like "123456789:ABCdefGHIjklMNOpqrsTUVwxyz")
        token_parts = settings.telegram_bot_token.split(":")
        if len(token_parts) != 2:
            print(f"❌ Telegram: Invalid token format (should be 'ID:TOKEN')")
            print(f"   Token length: {len(settings.telegram_bot_token)}")
            return False
        
        bot = Bot(token=settings.telegram_bot_token)
        bot_info = await bot.get_me()
        print(f"✅ Telegram: Connected successfully")
        print(f"   Bot username: @{bot_info.username}")
        print(f"   Bot name: {bot_info.first_name}")
        print(f"   Bot ID: {bot_info.id}")
        await bot.session.close()
        return True
    except Exception as e:
        error_msg = str(e)
        if "Unauthorized" in error_msg or "invalid" in error_msg.lower():
            print(f"❌ Telegram: Invalid token - check TELEGRAM_BOT_TOKEN in .env")
        else:
            print(f"❌ Telegram: Connection failed - {error_msg}")
        return False


async def check_cryptomus():
    """Check Cryptomus API connection."""
    print("\n🔍 Checking Cryptomus API...")
    try:
        if not settings.cryptomus_api_key:
            print("⚠️  Cryptomus: CRYPTOMUS_API_KEY not configured")
            return False
        
        if not settings.cryptomus_merchant_id:
            print("⚠️  Cryptomus: CRYPTOMUS_MERCHANT_ID not configured")
            return False
        
        cryptomus = get_cryptomus_client()
        # Test connection by verifying credentials format and signature generation
        connected = await cryptomus.test_connection()
        
        if connected:
            print("✅ Cryptomus: Connected successfully")
            print(f"   Merchant ID: {settings.cryptomus_merchant_id[:20]}...")
            print(f"   API Key: {'*' * 10}{settings.cryptomus_api_key[-4:] if len(settings.cryptomus_api_key) > 4 else '****'}")
            return True
        else:
            print("❌ Cryptomus: Connection failed - check API key and merchant ID")
            print(f"   Merchant ID length: {len(settings.cryptomus_merchant_id)}")
            print(f"   API Key length: {len(settings.cryptomus_api_key)}")
            return False
    except Exception as e:
        print(f"❌ Cryptomus: Connection failed - {e}")
        return False


async def check_marzban():
    """Check Marzban API connection."""
    print("\n🔍 Checking Marzban API...")
    try:
        if not settings.marzban_api_url or not settings.marzban_admin_token:
            print("❌ Marzban: API credentials not configured")
            return False
        
        from backend.services.marzban import get_marzban_client
        marzban = get_marzban_client()
        stats = await marzban.get_system_stats()
        
        if stats is not None:
            print("✅ Marzban: Connected successfully")
            print(f"   API URL: {settings.marzban_api_url}")
            return True
        else:
            print("❌ Marzban: Connection failed - no response")
            return False
    except Exception as e:
        print(f"❌ Marzban: Connection failed - {e}")
        return False


async def main():
    """Run all connection checks."""
    print("=" * 50)
    print("StealthVPN Connection Checker")
    print("=" * 50)
    
    results = {
        "PostgreSQL": await check_postgres(),
        "Redis": await check_redis(),
        "Telegram": await check_telegram(),
        "Cryptomus": await check_cryptomus(),
        "Marzban": await check_marzban(),
    }
    
    print("\n" + "=" * 50)
    print("Summary:")
    print("=" * 50)
    
    all_ok = True
    for service, status in results.items():
        status_icon = "✅" if status else "❌"
        print(f"{status_icon} {service}")
        if not status:
            all_ok = False
    
    print("=" * 50)
    
    if all_ok:
        print("✅ All services connected successfully!")
        sys.exit(0)
    else:
        print("❌ Some services failed to connect. Please check your configuration.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())


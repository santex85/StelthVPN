"""Bot middleware."""
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Callable, Awaitable, Any
from backend.core.database import AsyncSessionLocal
from backend.models import User as UserModel
import logging

logger = logging.getLogger(__name__)


class DatabaseMiddleware(BaseMiddleware):
    """Middleware to provide database session."""
    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        async with AsyncSessionLocal() as session:
            data["db"] = session
            return await handler(event, data)


class UserMiddleware(BaseMiddleware):
    """Middleware to ensure user exists in database."""
    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if "event_from_user" not in data:
            return await handler(event, data)
        
        user: User = data["event_from_user"]
        db: AsyncSession = data["db"]
        
        # Check if user exists
        result = await db.execute(
            select(UserModel).where(UserModel.telegram_id == user.id)
        )
        db_user = result.scalar_one_or_none()
        
        if not db_user:
            # Create new user
            db_user = UserModel(
                telegram_id=user.id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
            )
            db.add(db_user)
            await db.commit()
            logger.info(f"Created new user: {user.id}")
        
        data["db_user"] = db_user
        return await handler(event, data)



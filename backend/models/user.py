"""User model - minimal data for anonymity."""
from sqlalchemy import Column, BigInteger, Boolean, DateTime
from sqlalchemy.sql import func
from backend.core.database import Base


class User(Base):
    """User model - identified only by Telegram ID (no username/name stored)."""
    
    __tablename__ = "users"
    
    telegram_id = Column(BigInteger, primary_key=True, index=True)
    is_active = Column(Boolean, default=True)
    is_banned = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<User(telegram_id={self.telegram_id})>"



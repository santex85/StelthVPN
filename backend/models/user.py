"""User model."""
from sqlalchemy import Column, BigInteger, Boolean, DateTime, String
from sqlalchemy.sql import func
from backend.core.database import Base
import datetime


class User(Base):
    """User model - identified by Telegram ID."""
    
    __tablename__ = "users"
    
    telegram_id = Column(BigInteger, primary_key=True, index=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    is_banned = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<User(telegram_id={self.telegram_id}, username={self.username})>"



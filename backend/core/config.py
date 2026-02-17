"""Application configuration."""
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from typing import List
import os


class Settings(BaseSettings):
    """Application settings."""
    
    # Database
    database_url: str = Field(default="postgresql://stealthvpn:changeme@localhost:5432/stealthvpn")
    
    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0")
    
    # Telegram Bot
    telegram_bot_token: str = Field(default="")
    
    # Cryptomus
    cryptomus_api_key: str = Field(default="")
    cryptomus_merchant_id: str = Field(default="")
    cryptomus_webhook_secret: str = Field(default="")
    
    # Marzban
    marzban_api_url: str = Field(default="")
    marzban_admin_token: str = Field(default="")
    
    # Admin
    admin_telegram_ids: str = Field(default="")
    admin_api_token: str = Field(default="")
    
    # Application
    environment: str = Field(default="development")
    api_port: int = Field(default=8000)
    log_level: str = Field(default="WARNING")  # Stealth: reduce log verbosity
    
    # Subscription settings
    subscription_cleanup_days: int = Field(default=7)
    notification_days_before_expiry: str = Field(default="3,1")
    orders_cleanup_days: int = Field(default=30)  # Delete orders older than N days (retention)
    
    # Webhook base URL (for Cryptomus callbacks)
    webhook_base_url: str = Field(default="")
    
    @property
    def admin_telegram_ids_list(self) -> List[int]:
        """Parse admin telegram IDs from comma-separated string."""
        if not self.admin_telegram_ids:
            return []
        return [int(x.strip()) for x in self.admin_telegram_ids.split(",") if x.strip()]
    
    @property
    def notification_days_list(self) -> List[int]:
        """Parse notification days from comma-separated string."""
        return [int(x.strip()) for x in self.notification_days_before_expiry.split(",") if x.strip()]
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()


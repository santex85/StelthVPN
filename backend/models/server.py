"""Server model - VPN nodes."""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.sql import func
from backend.core.database import Base


class Server(Base):
    """VPN server/node model."""
    
    __tablename__ = "servers"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    marzban_api_url = Column(String(255), nullable=False)
    marzban_admin_token = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    location = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Server(id={self.id}, name={self.name})>"



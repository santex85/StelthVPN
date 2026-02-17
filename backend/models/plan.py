"""Plan model - subscription plans."""
from sqlalchemy import Column, Integer, String, Numeric, Boolean, DateTime
from sqlalchemy.sql import func
from backend.core.database import Base


class Plan(Base):
    """Subscription plan model."""
    
    __tablename__ = "plans"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    period_days = Column(Integer, nullable=False)  # 30, 90, 180, 365
    price_usd = Column(Numeric(10, 2), nullable=False)
    price_rub = Column(Numeric(10, 2), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Plan(id={self.id}, name={self.name}, period_days={self.period_days})>"



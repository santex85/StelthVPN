"""Order model."""
from sqlalchemy import Column, Integer, BigInteger, String, Numeric, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from backend.core.database import Base


class Order(Base):
    """Order model for purchases."""
    
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    user_telegram_id = Column(BigInteger, ForeignKey("users.telegram_id"), nullable=False, index=True)
    plan_id = Column(Integer, ForeignKey("plans.id"), nullable=False)
    status = Column(String(20), default="pending")  # pending, paid, failed, cancelled
    amount = Column(Numeric(10, 8), nullable=False)  # Crypto amount
    currency = Column(String(10), nullable=False)  # USDT, TON, BTC, XMR
    amount_usd = Column(Numeric(10, 2), nullable=True)
    cryptomus_order_id = Column(String(255), nullable=True, unique=True, index=True)
    cryptomus_payment_url = Column(Text, nullable=True)
    transaction_hash = Column(String(255), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    paid_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User", backref="orders")
    plan = relationship("Plan", backref="orders")
    
    def __repr__(self):
        return f"<Order(id={self.id}, user={self.user_telegram_id}, status={self.status})>"



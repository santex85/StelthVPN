"""Transaction model - Cryptomus transaction history."""
from sqlalchemy import Column, Integer, String, Numeric, DateTime, Text, JSON
from sqlalchemy.sql import func
from backend.core.database import Base


class Transaction(Base):
    """Transaction model for Cryptomus webhook data."""
    
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    cryptomus_order_id = Column(String(255), nullable=False, unique=True, index=True)
    order_id = Column(Integer, nullable=True, index=True)  # Link to Order
    status = Column(String(20), nullable=False)  # paid, pending, failed
    amount = Column(Numeric(10, 8), nullable=False)
    currency = Column(String(10), nullable=False)
    network = Column(String(20), nullable=True)  # TRC20, mainnet, etc.
    transaction_hash = Column(String(255), nullable=True, index=True)
    wallet_address = Column(String(255), nullable=True)
    webhook_data = Column(JSON, nullable=True)  # Full webhook payload
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Transaction(id={self.id}, order_id={self.cryptomus_order_id}, status={self.status})>"



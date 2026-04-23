from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from .database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    
    histories = relationship("ReconciliationHistory", back_populates="owner")

class ReconciliationHistory(Base):
    __tablename__ = "reconciliation_history"
    
    id = Column(Integer, primary_key=True, index=True)
    filename_bank = Column(String)
    filename_ledger = Column(String)
    date = Column(DateTime(timezone=True), server_default=func.now())
    total_bank_transactions = Column(Integer)
    auto_matched = Column(Integer)
    requires_review = Column(Integer)
    unmatched = Column(Integer)
    details_json = Column(String)  # New column for explainability and full comparison details
    owner_id = Column(Integer, ForeignKey("users.id"))
    
    owner = relationship("User", back_populates="histories")

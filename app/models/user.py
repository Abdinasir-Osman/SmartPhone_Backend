from sqlalchemy import Column, Integer, String, func
from sqlalchemy.orm import relationship
from app.database import Base
from sqlalchemy import DateTime

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    phone = Column(String(20), nullable=True)
    password = Column(String(255), nullable=True)
    role = Column(String(20), default="user")
    status = Column(String(20), default="active")
    created_at = Column(DateTime(timezone=True), server_default=func.now())  
    profile_image = Column(String(255), nullable=True) 
    inactive_reason = Column(String(255), nullable=True)  # Sababta inactive-ka
    google_id = Column(String(128), unique=True, nullable=True)
    is_google_account = Column(Integer, default=0)  # 0=False, 1=True
    otp_verified = Column(Integer, default=0)  # 0=False, 1=True
    otp_last_sent = Column(DateTime, nullable=True)
    reset_token = Column(String(255), nullable=True)
    reset_token_expiry = Column(DateTime, nullable=True)
    
     # ✅ Relationship: orders placed by this user
    orders = relationship("Order", back_populates="user", foreign_keys="[Order.user_id]")

    # ✅ Relationship: orders approved/rejected by this admin
    approved_orders = relationship("Order", back_populates="admin", foreign_keys="[Order.admin_id]")

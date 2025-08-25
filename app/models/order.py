from app.models.order_item import OrderItem  # ← Import sax ah
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    # ✅ Single Order only: FK to Phone
    phone_id = Column(Integer, ForeignKey("phones.id"), nullable=True)

    model_name = Column(String(255), nullable=True)
    quantity = Column(Integer, default=1)
    status = Column(String(50), default="pending")
    admin_action_time = Column(DateTime(timezone=True), nullable=True)
    reason = Column(String(255), nullable=True) 
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False)
    phone_No = Column(String(20), nullable=False)
    address = Column(String(255), nullable=False)
    total_price = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

      # ✅ Relationships
    user = relationship("User", back_populates="orders", foreign_keys=[user_id])
    admin = relationship("User", back_populates="approved_orders", foreign_keys=[admin_id])

    phone_obj = relationship("Phone")  # optional: add back_populates in Phone model
    order_items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
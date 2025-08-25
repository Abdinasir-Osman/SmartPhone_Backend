from sqlalchemy import Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    phone_id = Column(Integer, ForeignKey("phones.id"))

    # Model name (from dataset) si uu u muuqdo xitaa haddii phone_id aan laga helin DB
    model_name = Column(String(255), nullable=True)

    # Price (USD) si loo haysto qiimaha waqtiga order-ka
    price = Column(Float, nullable=False, default=0.0)

    quantity = Column(Integer, default=1)

    # ✅ Relationships
    order = relationship("Order", back_populates="order_items")
    phone = relationship("Phone")

from typing import List, Optional
from pydantic import BaseModel, EmailStr
from datetime import datetime

# ---- Item detail for bulk order ----
class OrderItemIn(BaseModel):
    phone_id: Optional[int] = None
    model_name: str
    quantity: int

class OrderItemOut(BaseModel):
    phone_id: Optional[int] = None
    model_name: str
    price: float
    quantity: int

    class Config:
        from_attributes = True


# ---- Bulk order payload ----
class OrderBulkCreate(BaseModel):
    full_name: str
    email: EmailStr
    phone: str
    address: str
    total_price: Optional[float] = 0.0
    items: List[OrderItemIn]


# ---- Single order payload ----
class OrderCreate(BaseModel):
    phone_id: Optional[int] = None
    model_name: str
    quantity: int
    full_name: str
    email: EmailStr
    phone_No: str
    address: str


# ---- Response model (single & bulk) ----
class OrderResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    phone_id: Optional[int] = None
    model_name: Optional[str] = None
    quantity: Optional[int] = None
    status: str
    full_name: str
    email: EmailStr
    phone_No: str
    address: str
    total_price: float
    reason: Optional[str] = None
    created_at: datetime
    admin_name: Optional[str] = None
    order_items: List[OrderItemOut] = []

    class Config:
        from_attributes = True


# ---- Dashboard summary ----
class OrderSummary(BaseModel):
    total: int
    pending: int
    approved: int
    rejected: int


# ---- Chart format ----
class OrderActivityResponse(BaseModel):
    date: str
    orders: int

    class Config:
        from_attributes = True


# ---- Output list format ----
class OrderOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    phone_id: Optional[int] = None
    model_name: Optional[str] = None
    full_name: str
    email: EmailStr
    phone_No: str
    address: str
    quantity: Optional[int] = None
    status: str
    total_price: float
    reason: Optional[str] = None
    created_at: datetime
    order_items: List[OrderItemOut] = []

    class Config:
        from_attributes = True


# ---- Order status update ----
class OrderStatusUpdate(BaseModel):
    new_status: str
    reason: Optional[str] = None
    admin_action_time: Optional[datetime] = None

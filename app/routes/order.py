from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from app.controllers import order_controller
from app.database import get_db
from app.schemas.order import OrderBulkCreate, OrderCreate, OrderResponse, OrderItemOut
from app.utils.token import get_current_user, role_checker
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.user import User
from app.schemas.user import UserOut

router = APIRouter(prefix="/orders", tags=["Orders"])


# ---- Status update payload ----
class StatusUpdatePayload(BaseModel):
    status: str
    reason: Optional[str] = None


# ---- Utility: Build full order response ----
def build_order_response(db: Session, order: Order) -> dict:
    items = db.query(OrderItem).options(joinedload(OrderItem.phone)).filter(OrderItem.order_id == order.id).all()
    order_items = [
        OrderItemOut(
            phone_id=item.phone_id,
            model_name=item.model_name,
            price=float(item.price or 0),
            quantity=item.quantity
        )
        for item in items
    ]

    admin_name = None
    if order.admin_id:
        admin = db.query(User).filter(User.id == order.admin_id).first()
        if admin:
            admin_name = admin.full_name

    return {
        "id": order.id,
        "user_id": order.user_id,
        "phone_id": order.phone_id,
        "model_name": order.model_name,
        "quantity": order.quantity,
        "status": order.status,
        "full_name": order.full_name,
        "email": order.email,
        "phone_No": order.phone_No,
        "address": order.address,
        "total_price": float(order.total_price or 0),
        "reason": order.reason,
        "created_at": order.created_at,
        "admin_name": admin_name,
        "order_items": order_items
    }


# ---- User cancels or deletes order ----
@router.put("/{order_id}/status")
def update_status(
    order_id: int,
    payload: StatusUpdatePayload,
    db: Session = Depends(get_db),
    current_user: UserOut = Depends(role_checker(["user", "admin"]))
):
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == current_user.id).first()
    if not order:
        raise HTTPException(status_code=403, detail="You can only cancel your own orders.")
    if payload.status not in ["cancelled"]:
        raise HTTPException(status_code=400, detail="Invalid status for user.")
    order.status = payload.status
    order.reason = payload.reason
    order.admin_action_time = datetime.utcnow()
    db.commit()
    return {"message": "Order updated successfully"}


# ---- Admin: Get all orders ----
@router.get("/all", response_model=List[OrderResponse])
def get_all_orders(
    db: Session = Depends(get_db),
    current_admin: UserOut = Depends(role_checker(["admin", "superadmin"]))
):
    orders = db.query(Order).all()
    return [build_order_response(db, o) for o in orders]


# ---- User: Get my orders ----
@router.get("/my-orders", response_model=List[OrderResponse])
def get_my_orders(
    db: Session = Depends(get_db),
    current_user: UserOut = Depends(get_current_user)
):
    orders = db.query(Order).filter(Order.user_id == current_user.id).all()
    return [build_order_response(db, o) for o in orders]


# ---- User: Get my orders by status ----
@router.get("/my-orders/{status}", response_model=List[OrderResponse])
def get_my_orders_by_status(
    status: str,
    db: Session = Depends(get_db),
    current_user: UserOut = Depends(get_current_user)
):
    allowed = ["pending", "approved", "rejected", "cancelled"]
    if status not in allowed:
        raise HTTPException(status_code=400, detail="Invalid status filter")
    orders = db.query(Order).filter(Order.user_id == current_user.id, Order.status == status).all()
    return [build_order_response(db, o) for o in orders]


# ---- Place single order ----
@router.post("/", response_model=OrderResponse)
def place_single_order(
    data: OrderCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    order = order_controller.create_single_order(data, db, current_user.id)
    return build_order_response(db, order)


# ---- Place bulk (cart) order ----
@router.post("/bulk", response_model=OrderResponse)
def place_bulk_order(
    data: OrderBulkCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    order = order_controller.create_bulk_order(data, db, current_user.id)
    return build_order_response(db, order)

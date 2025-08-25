from datetime import datetime
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.controllers.notification_controller import create_notification
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.phone import Phone
from app.models.user import User
from app.schemas.notification_schema import NotificationCreate
from app.utils.hybrid_loader import load_hybrid_features, normalize_price


# ---- Helper: Get normalized price from dataset ----
def get_normalized_price(model_name: str) -> float:
    df = load_hybrid_features()
    feature_row = df[df["Model"].str.strip().str.lower() == model_name.strip().lower()]
    if feature_row.empty:
        return 0.0
    return float(feature_row.apply(normalize_price, axis=1).values[0])


# ---- Create Single Order ----
def create_single_order(order_data, db: Session, user_id: int):
    phone = db.query(Phone).filter(Phone.model_name == order_data.model_name.strip()).first()
    if not phone:
        raise HTTPException(status_code=404, detail="Phone not found")

    price = get_normalized_price(phone.model_name)
    if price <= 0:
        raise HTTPException(status_code=404, detail="Price not found for phone")

    total_price = round(price * order_data.quantity, 2)

    order = Order(
        user_id=user_id,
        phone_id=phone.id,
        model_name=phone.model_name,
        quantity=order_data.quantity,
        full_name=order_data.full_name,
        email=order_data.email,
        phone_No=order_data.phone_No,
        address=order_data.address,
        total_price=total_price
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    # Save single item
    db.add(OrderItem(
        order_id=order.id,
        phone_id=phone.id,
        model_name=phone.model_name,
        price=price,
        quantity=order_data.quantity
    ))
    db.commit()

    # Notify admins
    admins = db.query(User).filter(User.role.in_(["admin", "superadmin"])).all()
    for admin in admins:
        create_notification(
            db,
            NotificationCreate(
                sender_id=user_id,
                receiver_id=admin.id,
                order_id=order.id,
                message=f"New order placed by {order.full_name}",
                type="order",
                extra_data={}
            )
        )
    return order


# ---- Create Bulk (Cart) Order ----
def create_bulk_order(payload, db: Session, user_id: int):
    total_price, total_qty = 0, 0

    # Pre-calculate totals before creating the parent order
    for item in payload.items:
        phone = None
        if item.phone_id:
            phone = db.query(Phone).filter(Phone.id == item.phone_id).first()
        if not phone and item.model_name:
            phone = db.query(Phone).filter(Phone.model_name.ilike(item.model_name.strip())).first()
        if not phone:
            raise HTTPException(status_code=404, detail=f"Phone '{item.model_name}' not found")

        price = get_normalized_price(phone.model_name)
        if price <= 0:
            raise HTTPException(status_code=404, detail=f"Price not found for '{phone.model_name}'")

        total_price += round(price * item.quantity, 2)
        total_qty += item.quantity

    # Create parent summary order
    order = Order(
        user_id=user_id,
        phone_id=None,
        model_name=f"Cart Order ({total_qty} items)",
        quantity=total_qty,
        full_name=payload.full_name,
        email=payload.email,
        phone_No=payload.phone,
        address=payload.address,
        total_price=round(total_price, 2)
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    # Save each cart item separately
    for item in payload.items:
        phone = None
        if item.phone_id:
            phone = db.query(Phone).filter(Phone.id == item.phone_id).first()
        if not phone and item.model_name:
            phone = db.query(Phone).filter(Phone.model_name.ilike(item.model_name.strip())).first()
        price = get_normalized_price(phone.model_name)

        db.add(OrderItem(
            order_id=order.id,
            phone_id=phone.id if phone else None,
            model_name=phone.model_name if phone else item.model_name,
            price=price,
            quantity=item.quantity
        ))

    db.commit()
    db.refresh(order)

    # Notify admins
    admins = db.query(User).filter(User.role.in_(["admin", "superadmin"])).all()
    for admin in admins:
        create_notification(
            db,
            NotificationCreate(
                sender_id=user_id,
                receiver_id=admin.id,
                order_id=order.id,
                message=f"New bulk order placed by {order.full_name} ({total_qty} items)",
                type="order",
                extra_data={}
            )
        )
    return order


# ---- Update order status ----
def update_order_status(db: Session, order_id: int, status: str, reason: str = None, current_user=None):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if status not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    order.status = status
    order.admin_id = current_user.id
    order.admin_action_time = datetime.utcnow()

    if status == "rejected":
        order.reason = reason
        create_notification(
            db,
            NotificationCreate(
                sender_id=current_user.id,
                receiver_id=order.user_id,
                order_id=order.id,
                message="Order rejected",
                type="reject",
                extra_data={"reason": reason, "refund": order.total_price > 0}
            )
        )
    else:
        create_notification(
            db,
            NotificationCreate(
                sender_id=current_user.id,
                receiver_id=order.user_id,
                order_id=order.id,
                message="Order approved",
                type="approve",
                extra_data={}
            )
        )

    db.commit()
    db.refresh(order)
    order_data = order.__dict__
    order_data["admin_name"] = current_user.full_name
    return order_data


# ---- Cancel Order ----
def cancel_order(db: Session, order_id: int, reason: str, current_user: User):
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == current_user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found or not yours")

    if order.status in ["approved", "rejected", "cancelled"]:
        raise HTTPException(status_code=400, detail="Order already processed")

    order.status = "cancelled"
    order.reason = reason

    from app.controllers.notification_controller import notify_on_cancelled_order
    notify_on_cancelled_order(db, current_user, order, reason)

    db.commit()
    db.refresh(order)
    return order

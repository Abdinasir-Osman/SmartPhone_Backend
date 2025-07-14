from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional
from app.models.phone import Phone
from app.models.user import User
from app.models.order import Order
from app.schemas.report_schema import AdminReportOut

def get_admin_actions(
    db: Session,
    admin_id: Optional[int] = None,
    action: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> list[AdminReportOut]:
    query = db.query(
        Order.id.label("order_id"),
        Order.status.label("status"),                          # ✅ Match with schema
        Order.reason,
        Order.admin_action_time.label("admin_action_time"),    # ✅ Match with schema
        User.id.label("admin_id"),
        User.full_name.label("admin_name"),
        Phone.model_name.label("model_name")
    ).join(User, User.id == Order.admin_id
    ).join(Phone, Phone.id == Order.phone_id, isouter=True)

    if admin_id:
        query = query.filter(User.id == admin_id)

    if action and action.lower() != "all":
        query = query.filter(Order.status == action)

    if start_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(Order.admin_action_time >= start_dt)
        except ValueError:
            pass  # Ama waxaad return-gareyn kartaa error

    if end_date:
        try:
            # Dhamaadka maalinta si loo daboolo ilaa 23:59:59
            end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1) - timedelta(seconds=1)
            query = query.filter(Order.admin_action_time <= end_dt)
        except ValueError:
            pass

    query = query.filter(Order.status.in_(["approved", "rejected"]))
    query = query.order_by(Order.admin_action_time.desc())

    result = query.all()

    return [AdminReportOut(**dict(row._mapping)) for row in result]

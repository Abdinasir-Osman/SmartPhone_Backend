import datetime
import csv
import io
import os
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, Body
from pydantic import EmailStr
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.database import SessionLocal
from app.models.user import User
from app.models.order import Order
from app.models.phone import Phone
from app.schemas.user import AdminCreateUser, UserCreate, UserResponse, UserOut, ToggleStatusRequest, ToggleStatusResponse
from app.utils.token import role_checker
from app.utils.hashing import Hash
from app.utils.csv_export import send_email

router = APIRouter(prefix="/super", tags=["Super Admin"])

# ✅ DB Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ✅ View All Users (search, filter)
@router.get("/users", response_model=list[UserResponse])
def view_all_users(
    search: str = "",
    role: str = "",
    status: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(role_checker(["superadmin"]))
):
    query = db.query(User)
    if search:
        query = query.filter(
            (User.full_name.ilike(f"%{search}%")) |
            (User.email.ilike(f"%{search}%"))
        )
    if role:
        query = query.filter(User.role == role)
    if status:
        query = query.filter(User.status == status)
    return query.order_by(User.created_at.desc()).all()

# ✅ Export Users to CSV
@router.get("/users/export")
def export_users_csv(
    db: Session = Depends(get_db),
    current_user: User = Depends(role_checker(["superadmin"]))
):
    users = db.query(User).filter(User.role != "superadmin").order_by(User.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Full Name", "Email", "Role", "Status", "Created At"])
    for user in users:
        writer.writerow([
            user.id,
            user.full_name,
            user.email,
            user.role,
            user.status,
            user.created_at.strftime("%Y-%m-%d %H:%M:%S")
        ])
    filename = f"users-{datetime.date.today().strftime('%Y-%m-%d')}.csv"
    response = Response(content=output.getvalue(), media_type="text/csv")
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    return response

# ✅ Toggle Status
@router.patch("/toggle-status/{user_id}", response_model=ToggleStatusResponse)
def toggle_user_status(
    user_id: int,
    payload: ToggleStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_checker(["superadmin"]))
):
    reason = payload.reason
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.status == "active":
        if not reason or not reason.strip():
            raise HTTPException(status_code=400, detail="Reason is required when deactivating a user.")
        user.status = "inactive"
        user.inactive_reason = reason
        # Send email notification to user
        if user.email:
            subject = "Your account has been deactivated"
            body = f"Dear {user.full_name},\n\nYour account has been deactivated for the following reason: {reason or 'No reason provided.'}.\nIf you believe this is a mistake or want to appeal, please contact support or use the appeal form in your account.\n\nThank you."
            send_email(user.email, subject, body)
    else:
        user.status = "active"
        user.inactive_reason = None
    db.commit()
    return ToggleStatusResponse(
        success=True,
        message=f"{user.full_name}'s status changed to {user.status}",
        status=user.status,
        inactive_reason=user.inactive_reason
    )

# ✅ Create Admin or SuperAdmin
@router.post("/add-user", response_model=UserResponse)
def add_user(
    full_name: str = Form(...),
    email: EmailStr = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    role: str = Form(...),
    phone: str = Form(...),
    profile_image: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(role_checker(["superadmin"]))
):
    # ✅ Check valid role
    allowed_roles = ["user","admin", "superadmin"]
    if role not in allowed_roles:
        raise HTTPException(status_code=400, detail="Only Admin or SuperAdmin roles are allowed")

    # ✅ Check if email exists
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    # ✅ Password match
    if password != confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    # ✅ Save profile image
    upload_dir = "uploads/profiles"
    os.makedirs(upload_dir, exist_ok=True)
    file_location = f"/{upload_dir}/{profile_image.filename}"  # stored with leading slash
    with open(f".{file_location}", "wb") as f:
        f.write(profile_image.file.read())

    # ✅ Create new user (all roles inactive, otp_verified=False)
    from app.routes.auth import generate_otp, send_otp_email
    from datetime import datetime, timedelta
    new_user = User(
        full_name=full_name,
        email=email,
        password=Hash.make(password),
        role=role,
        status="inactive",
        otp_verified=False,
        phone=phone,
        profile_image=file_location
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    # OTP flow
    otp = generate_otp()
    new_user.reset_token = otp
    new_user.reset_token_expiry = datetime.utcnow() + timedelta(minutes=5)
    db.commit()
    send_otp_email(email, otp)
    return new_user


# ✅ Delete User (only admin or superadmin)
@router.delete("/delete-user/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_checker(["superadmin"]))
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.role not in ["user","admin"]:
        raise HTTPException(status_code=403, detail="Only Admin or SuperAdmin can be deleted")

    db.delete(user)
    db.commit()
    return {"success": True, "message": f"{user.full_name} deleted successfully"}

# ✅ View Admins Only
@router.get("/active-admins", response_model=list[UserOut])
def view_active_admins(
    db: Session = Depends(get_db),
    current_user: User = Depends(role_checker(["superadmin"]))
):
    return db.query(User).filter(User.role == "admin").all()

# ✅ Analytics Summary
@router.get("/analytics/summary")
def analytics_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(role_checker(["superadmin"]))
):
    total_users = db.query(User).filter(User.role != "superadmin").count()
    total_orders = db.query(Order).count()
    total_revenue = db.query(func.sum(Order.total_price)).scalar() or 0
    return {
        "total_users": total_users,
        "total_orders": total_orders,
        "total_revenue": total_revenue
    }

# ✅ User Status Chart
@router.get("/analytics/user-status")
def user_status_chart(
    db: Session = Depends(get_db),
    current_user: User = Depends(role_checker(["superadmin"]))
):
    active = db.query(User).filter(User.status == "active", User.role != "superadmin").count()
    inactive = db.query(User).filter(User.status == "inactive", User.role != "superadmin").count()
    return {"active": active, "inactive": inactive}

# ✅ Orders Trend (Weekly)
@router.get("/analytics/orders-trend")
def orders_trend(
    range: str = Query("weekly", enum=["weekly"]),
    db: Session = Depends(get_db),
    current_user: User = Depends(role_checker(["superadmin"]))
):
    today = datetime.date.today()
    week_ago = today - datetime.timedelta(days=6)
    result = (
        db.query(func.date(Order.created_at).label("date"), func.count().label("count"))
        .filter(Order.created_at >= week_ago)
        .group_by(func.date(Order.created_at))
        .order_by("date")
        .all()
    )
    return [{"date": str(row.date), "count": row.count} for row in result]

# ✅ Top 5 Ordered Phones
@router.get("/analytics/top-phones")
def top_phones(
    db: Session = Depends(get_db),
    current_user: User = Depends(role_checker(["superadmin"]))
):
    results = (
        db.query(Phone.model_name, func.count(Order.id).label("orders"))
        .join(Order, Phone.id == Order.phone_id)
        .group_by(Phone.model_name)
        .order_by(desc("orders"))
        .limit(5)
        .all()
    )
    return [{"model_name": model, "orders": count} for model, count in results]

# ✅ Get User Profile (with inactive_reason if inactive)
@router.get("/user/{user_id}")
def get_user_profile(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(role_checker(["superadmin", "admin"]))):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    response = {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "status": user.status
    }
    if user.status == "inactive":
        response["inactive_reason"] = user.inactive_reason
    return response

#aoth_controller
from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.orm import Session
import os

# ✅ Schema Imports
from app.models.order_item import OrderItem
from app.schemas.order import OrderOut
from app.schemas.user import UserCreate, UserLogin, UserOut
from app.schemas.notification_schema import NotificationCreate

# ✅ Utility Imports
from app.utils.hashing import Hash
from app.utils.token import create_access_token, get_current_user
from app.database import get_db
from app.models.order import Order
from app.models.user import User
from app.utils.csv_export import send_email
from app.controllers.notification_controller import create_notification

# ✅ Router Object with Tags
router = APIRouter(tags=["Admin and Super Admin"])

# ✅ User Registration
def create_user(db: Session, user_data: UserCreate):
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    if user_data.password != user_data.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwords do not match"
        )

    hashed_password = Hash.make(user_data.password)
    new_user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        password=hashed_password,
        role="user",
        status="inactive",
        otp_verified=False
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)


    from app.routes.auth import generate_otp, send_otp_email
    otp = generate_otp()
    new_user.reset_token = otp
    from datetime import datetime, timedelta
    new_user.reset_token_expiry = datetime.utcnow() + timedelta(minutes=5)
    db.commit()
    send_otp_email(new_user.email, otp)
    return {"message": "Signup successful. OTP sent to your email.", "email": new_user.email}

# ✅ Login Logic
def login_user(db: Session, login_data: UserLogin):
    user = db.query(User).filter(User.email == login_data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Invalid credentials")

    if not Hash.verify(login_data.password, user.password):
        raise HTTPException(status_code=403, detail="Incorrect password")

    if user.status != "active" or not user.otp_verified:
        from app.routes.auth import generate_otp, send_otp_email
        from datetime import datetime, timedelta
        if not user.reset_token or not user.reset_token_expiry or user.reset_token_expiry < datetime.utcnow():
            otp = generate_otp()
            user.reset_token = otp
            user.reset_token_expiry = datetime.utcnow() + timedelta(minutes=5)
            db.commit()
            send_otp_email(user.email, otp)
        return {"require_otp": True, "email": user.email}

    access_token = create_access_token(data={"sub": str(user.id), "role": user.role})
    return {
        "token": access_token,
        "role": user.role,
        "email": user.email,
        "full_name": user.full_name,
        "profile_image": user.profile_image or ""
    }



# ✅ Auto-create Superadmin
def create_super_admin_if_not_exists(db: Session):
    superadmin_email = os.getenv("SUPERADMIN_EMAIL")
    superadmin_password = os.getenv("SUPERADMIN_PASSWORD")

    existing = db.query(User).filter(User.email == superadmin_email).first()
    if not existing:
        super_admin = User(
            full_name="Abdinasir Osman Warsame",
            email=superadmin_email,
            password=Hash.make(superadmin_password),
            role="superadmin"
        )
        db.add(super_admin)
        db.commit()


def user_appeal_logic(
    message: str,
    email: str | None,
    db,
    current_user
):
    # Haddii user la'aan (unauthenticated), ogolow appeal
    if current_user is not None and current_user.status == "active":
        raise HTTPException(status_code=400, detail="Your account is active. Appeal not allowed.")

    support_email = os.getenv("SUPPORT_EMAIL", "mlteamfp161@gmail.com")
    contact_email = email
    user_name = current_user.full_name if current_user else "Anonymous"
    user_email = current_user.email if current_user else email

    subject = f"User Appeal: {user_name} ({contact_email})"
    body = f"User {user_name} ({contact_email}) has submitted an appeal:\n\nMessage: {message}"
    if current_user and getattr(current_user, 'inactive_reason', None):
        body += f"\nReason for deactivation: {current_user.inactive_reason}"

    send_email(support_email, subject, body)

    # Notifications: kaliya haddii user la helay
    if current_user:
        superadmins = db.query(User).filter(User.role == "superadmin").all()
        for admin in superadmins:
            create_notification(
                db,
                NotificationCreate(
                    sender_id=current_user.id,
                    receiver_id=admin.id,
                    order_id=None,
                    message=f"User {user_name} sent an appeal.",
                    type="appeal",
                    extra_data={
                        "appeal_message": message,
                        "contact_email": contact_email,
                        "inactive_reason": current_user.inactive_reason
                    }
                )
            )
        create_notification(
            db,
            NotificationCreate(
                sender_id=superadmins[0].id if superadmins else None,
                receiver_id=current_user.id,
                order_id=None,
                message="Your appeal has been received. Support will contact you soon.",
                type="appeal_ack",
                extra_data={}
            )
        )
    return {"message": "Your appeal has been received. Support will contact you soon."}




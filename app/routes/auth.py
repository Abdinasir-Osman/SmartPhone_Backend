from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Body, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from pathlib import Path as SysPath
import os
import requests, random, string
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from pydantic import BaseModel

from app.database import SessionLocal
from app.models.user import User
from app.schemas.user import OTPVerifyRequest, TokenResponse, UserCreate, UserLogin, UserResponse, ChangePassword, UserAppealRequest, MessageResponse
from app.controllers.auth_controller import create_user, login_user, user_appeal_logic
from app.utils.token import create_access_token, get_current_user
from app.utils.hashing import Hash

router = APIRouter(prefix="/auth", tags=["Authentication"])

# ==========================
# ENV CONFIG
# ==========================
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI")
GOOGLE_JAVASCRIPT_ORIGIN = os.getenv("GOOGLE_JAVASCRIPT_ORIGIN")

EMAIL_HOST = os.getenv("EMAIL_HOST")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 587))
EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")

FRONTEND_URL = os.getenv("FRONTEND_URL")

# ==========================
# DB DEPENDENCY
# ==========================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
class EmailRequest(BaseModel):
    email: str
# ==========================
# IMAGE UPLOAD UTILITY
# ==========================
UPLOAD_DIR = "uploads/profiles"
SysPath(UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

def save_profile_image(file: UploadFile) -> str:
    file_ext = file.filename.split(".")[-1]
    file_name = f"{uuid4().hex}.{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, file_name)
    with open(file_path, "wb") as f:
        f.write(file.file.read())
    return f"/{UPLOAD_DIR}/{file_name}"

# ==========================
# EMAIL UTILS
# ==========================
def generate_otp():
    return ''.join(random.choices(string.digits, k=6))

def send_otp_email(email, otp):
    msg = MIMEText(f"Your OTP code is: {otp}\nThis code expires in 5 minutes.")
    msg["Subject"] = "Your OTP Code"
    msg["From"] = EMAIL_USER
    msg["To"] = email
    with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
        server.starttls()
        server.login(EMAIL_USER, EMAIL_PASSWORD)
        server.sendmail(EMAIL_USER, [email], msg.as_string())

# ==========================
# USER ENDPOINTS
# ==========================
@router.post("/signup", response_model=MessageResponse)
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    return create_user(db, user)

@router.post("/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    result = login_user(db, user)
    # If require_otp, just return as is
    if result.get("require_otp"):
        return result
    # Always return the full user info
    return {
        "access_token": result["token"],
        "role": result["role"],
        "email": result["email"],
        "full_name": result["full_name"],
        "profile_image": result.get("profile_image", "")
    }

@router.get("/profile", response_model=UserResponse)
def get_user_profile(current_user: User = Depends(get_current_user)):
    return current_user

@router.put("/update-profile")
def update_profile(
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(""),
    file: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    existing_user = db.query(User).filter(User.email == email, User.id != current_user.id).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already in use")

    user = db.query(User).get(current_user.id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.full_name = full_name
    user.email = email
    user.phone = phone
    if file:
        user.profile_image = save_profile_image(file)

    db.commit()
    db.refresh(user)

    return {
        "message": "Profile updated successfully",
        "user": {
            "full_name": user.full_name,
            "email": user.email,
            "phone": user.phone,
            "profile_image": user.profile_image,
        }
    }

@router.put("/change-password")
def change_password(
    data: ChangePassword,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not Hash.verify(data.old_password, current_user.password):
        raise HTTPException(status_code=400, detail="Old password is incorrect")

    if data.new_password != data.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    user = db.query(User).get(current_user.id)
    user.password = Hash.make(data.new_password)
    db.commit()
    db.refresh(user)

    new_token = create_access_token(data={"sub": user.email, "role": user.role})
    return {"message": "Password changed", "token": new_token}

@router.post("/appeal")
def appeal(data: UserAppealRequest, db: Session = Depends(get_db)):
    return user_appeal_logic(data.message, data.email, db, None)

# ==========================
# GOOGLE OAUTH LOGIN
# ==========================
@router.get("/google/login")
def google_login():
    url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?"
        f"client_id={GOOGLE_CLIENT_ID}&"
        f"redirect_uri={GOOGLE_REDIRECT_URI}&"
        f"response_type=code&"
        f"scope=openid%20email%20profile&"
        f"access_type=offline&"
        f"prompt=consent"
    )
    return RedirectResponse(url)

@router.get("/google/callback")
def google_callback(request: Request, code: str, db: Session = Depends(get_db)):
    # Step 1: Get token from Google
    token_url = "https://oauth2.googleapis.com/token"
    data = {
        "code": code,
        "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "grant_type": "authorization_code"
    }
    r = requests.post(token_url, data=data)
    if not r.ok:
        raise HTTPException(status_code=400, detail="Failed to get token from Google")
    tokens = r.json()
    access_token = tokens.get("access_token")
    userinfo_url = "https://www.googleapis.com/oauth2/v2/userinfo"
    headers = {"Authorization": f"Bearer {access_token}"}
    r = requests.get(userinfo_url, headers=headers)
    if not r.ok:
        raise HTTPException(status_code=400, detail="Failed to get user info from Google")
    info = r.json()
    email = info.get("email")
    name = info.get("name")
    google_id = info.get("id")
    picture = info.get("picture")  # Google profile image URL
    if not email:
        raise HTTPException(status_code=400, detail="No email from Google")

    user = db.query(User).filter(User.email == email).first()
    is_new_user = False
    if not user:
        # User cusub, abuur inactive, OTP u dir, kaydi profile_image
        user = User(
            full_name=name,
            email=email,
            google_id=google_id,
            is_google_account=True,
            role="user",
            status="inactive",
            otp_verified=False,
            profile_image=picture
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        is_new_user = True
    else:
        # Haddii user horey u jiray, update profile_image haddii uu jiro
        if picture and user.profile_image != picture:
            user.profile_image = picture
            db.commit()

    # Haddii user horey u jiray oo active/otp_verified=True
    if user.status == "active" and user.otp_verified:
        token = create_access_token({"sub": str(user.id), "role": user.role})
        from urllib.parse import urlencode
        query = urlencode({
            "token": token,
            "role": user.role,
            "email": user.email,
            "full_name": user.full_name,
            "profile_image": user.profile_image or ""
        })
        return RedirectResponse(f"{FRONTEND_URL}/auth/callback?{query}")

    # Haddii user cusub, OTP u dir
    from app.routes.auth import generate_otp, send_otp_email
    from datetime import datetime, timedelta
    if is_new_user:
        otp = generate_otp()
        user.reset_token = otp
        user.reset_token_expiry = datetime.utcnow() + timedelta(minutes=5)
        db.commit()
        send_otp_email(email, otp)
    # Haddii user horey u jiray oo aan verify ahayn, ha dirin OTP markale
    from urllib.parse import urlencode
    query = urlencode({"email": email})
    return RedirectResponse(f"{FRONTEND_URL}/otp?{query}")

@router.post("/resend-reset-otp")
def resend_reset_otp(req: EmailRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # ✅ Haddii uu verified yahay ama aan verified ahayn waa la oggol yahay
    otp = generate_otp()
    user.reset_token = otp
    user.reset_token_expiry = datetime.utcnow() + timedelta(minutes=5)
    db.commit()

    send_otp_email(user.email, otp)

    return {"message": "Reset OTP sent successfully", "email": user.email}


@router.post("/reset-password")
def reset_password(email: str, otp: str, new_password: str, confirm_password: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not user.reset_token or user.reset_token != otp or datetime.utcnow() > user.reset_token_expiry:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    if new_password != confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")
    user.password = Hash.make(new_password)
    user.reset_token = None
    user.reset_token_expiry = None
    db.commit()
    return {"message": "Password reset successful"}


@router.post("/verify-otp", response_model=TokenResponse)
def verify_otp(data: OTPVerifyRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.reset_token != data.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")

    if user.reset_token_expiry < datetime.utcnow():
        raise HTTPException(status_code=400, detail="OTP has expired")

    # Mark user as verified and activate
    user.otp_verified = True
    user.status = "active"
    user.reset_token = None
    user.reset_token_expiry = None
    db.commit()

    # Create JWT token
    access_token = create_access_token(data={"sub": str(user.id), "role": user.role})

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.id,
        "email": user.email,
        "role": user.role
    }

class EmailRequest(BaseModel):
    email: str

@router.post("/resend-otp")
def resend_otp(req: EmailRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    # Only allow resend if user is not yet verified
    if user.otp_verified:
        raise HTTPException(status_code=400, detail="User already verified")
    from datetime import datetime, timedelta
    otp = generate_otp()
    user.reset_token = otp
    user.reset_token_expiry = datetime.utcnow() + timedelta(minutes=5)
    db.commit()
    send_otp_email(user.email, otp)
    return {"message": "OTP resent successfully", "email": user.email}
 
from jose import JWTError, jwt
from datetime import datetime, timedelta
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from typing import Optional as TypingOptional

# Sirta JWT
SECRET_KEY = "supersecretkey"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Security scheme
security = HTTPBearer()

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# ✅ Extract user from token
def get_current_user(
    token: HTTPAuthorizationCredentials = Depends(security),                                                                                
    db: Session = Depends(get_db)
) -> User:
    try:
        payload = jwt.decode(token.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token payload (no sub)")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# Optional get_current_user for guest endpoints
def optional_get_current_user(
    request: Request,
    db: Session = Depends(get_db)
) -> TypingOptional[User]:
    auth: str = request.headers.get("authorization")
    if not auth:
        return None
    try:
        scheme, token = auth.split()
        if scheme.lower() != "bearer":
            return None
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            return None
        user = db.query(User).filter(User.id == int(user_id)).first()
        return user
    except Exception:
        return None

# ✅ Role Checker: allows multiple roles
def role_checker(allowed_roles: list):
    def checker(current_user: User = Depends(get_current_user)):
        if current_user.role in allowed_roles:
            return current_user
        # ✅ Special rule: superadmin can act as admin
        if "admin" in allowed_roles and current_user.role == "superadmin":
            return current_user
        raise HTTPException(status_code=403, detail="You don'nt have ability to Access")
    return checker

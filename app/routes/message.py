from typing import List
from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException
from sqlalchemy.orm import Session
import os
from uuid import uuid4
from app.controllers import message_controller
from app.schemas.message_schema import MessageOut, UserOutBasic
from app.database import get_db
from app.models.user import User
from app.utils.token import get_current_user

router = APIRouter(prefix="/messages", tags=["Messages"])

# Ensure uploads/messages folder exists
UPLOAD_FOLDER = "uploads/messages"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@router.post("/send", response_model=MessageOut)
def send_message_with_file(
    receiver_id: int = Form(...),
    message: str = Form(""),
    type: str = Form("text"),  # Options: text, image, audio
    file: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    file_url = None

    # If file is attached
    if file:
        # Validate file type (optional)
        allowed_types = ["image/jpeg", "image/png", "audio/mpeg", "audio/wav"]
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="Unsupported file type")

        # Generate unique filename
        extension = file.filename.split(".")[-1]
        filename = f"{uuid4()}.{extension}"
        file_path = os.path.join(UPLOAD_FOLDER, filename)

        with open(file_path, "wb") as f:
            f.write(file.file.read())

        file_url = f"/uploads/messages/{filename}"

    return message_controller.send_message_with_file(
        sender_id=current_user.id,
        receiver_id=receiver_id,
        message=message,
        type=type,
        file_url=file_url,
        db=db
    )


@router.get("/inbox", response_model=list[MessageOut])
def inbox_messages(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return message_controller.get_inbox_messages(current_user.id, db)


@router.get("/chat/{user_id}", response_model=list[MessageOut])
def chat_thread(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return message_controller.get_chat_with_user(current_user.id, user_id, db)


@router.put("/{message_id}/read")
def mark_as_read(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return message_controller.mark_message_as_read(message_id, current_user.id, db)


@router.delete("/{message_id}")
def delete_message(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return message_controller.delete_message(message_id, current_user.id, db)


@router.get("/chat-list")
def get_chat_list(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return message_controller.get_chat_list(current_user.id, current_user.role, db)


@router.get("/unread/count")
def unread_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    count = message_controller.get_unread_count(current_user.id, db)
    return {"count": count}

@router.get("/chat-available", response_model=List[UserOutBasic])
def get_available_chat_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    user_role = current_user.role

    if user_role == "user":
        # Users can only message Admins
        available = db.query(User).filter(User.role == "admin").all()

    elif user_role == "admin":
        # Admins can message Users and Superadmins
        available = db.query(User).filter(User.role.in_(["user", "superadmin"])).all()

    elif user_role == "superadmin":
        # Superadmins can only message Admins
        available = db.query(User).filter(User.role == "admin").all()
    
    else:
        raise HTTPException(status_code=403, detail="Invalid user role.")

    return available
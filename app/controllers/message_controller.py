from sqlalchemy.orm import Session
from sqlalchemy import or_, func, desc
from fastapi import HTTPException
from typing import List
from app.models.message import Message
from app.models.user import User


def check_permission(sender_role: str, receiver_role: str):
    if sender_role == "user" and receiver_role == "superadmin":
        return False
    if sender_role == "superadmin" and receiver_role == "user":
        return False
    return True


def send_message_with_file(sender_id, receiver_id, message, type, file_url, db: Session):
    receiver = db.query(User).filter(User.id == receiver_id).first()
    sender = db.query(User).filter(User.id == sender_id).first()

    if not receiver:
        raise HTTPException(status_code=404, detail="Receiver not found")

    if not check_permission(sender.role, receiver.role):
        raise HTTPException(status_code=403, detail="You are not allowed to message this user.")

    if not message and not file_url:
        raise HTTPException(status_code=400, detail="Message or file is required.")

    new_msg = Message(
        sender_id=sender_id,
        receiver_id=receiver_id,
        message=message,
        type=type,
        file_url=file_url
    )
    db.add(new_msg)
    db.commit()
    db.refresh(new_msg)
    return new_msg


def get_inbox_messages(user_id: int, db: Session) -> List[Message]:
    return db.query(Message).filter(Message.receiver_id == user_id).order_by(Message.timestamp.desc()).all()


def get_chat_with_user(user_id: int, other_user_id: int, db: Session) -> List[Message]:
    return db.query(Message).filter(
        or_(
            (Message.sender_id == user_id) & (Message.receiver_id == other_user_id),
            (Message.sender_id == other_user_id) & (Message.receiver_id == user_id)
        )
    ).order_by(Message.timestamp.asc()).all()


def mark_message_as_read(message_id: int, user_id: int, db: Session):
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    if message.receiver_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to mark this message")

    message.is_read = True
    db.commit()
    return {"message": "Marked as read"}


def delete_message(message_id: int, user_id: int, db: Session):
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    if message.sender_id != user_id and message.receiver_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this message")

    db.delete(message)
    db.commit()
    return {"message": "Message deleted"}


def get_chat_list(current_user_id: int, current_user_role: str, db: Session):
    subquery = db.query(
        func.max(Message.id).label("latest_id")
    ).filter(
        or_(
            Message.sender_id == current_user_id,
            Message.receiver_id == current_user_id
        )
    ).group_by(
        func.least(Message.sender_id, Message.receiver_id),
        func.greatest(Message.sender_id, Message.receiver_id)
    ).subquery()

    messages = db.query(Message).filter(Message.id.in_(subquery)).order_by(desc(Message.timestamp)).all()

    chat_list = []
    for msg in messages:
        other_id = msg.receiver_id if msg.sender_id == current_user_id else msg.sender_id
        other_user = db.query(User).filter(User.id == other_id).first()

        if current_user_role == "user" and other_user.role != "admin":
            continue
        if current_user_role == "admin" and other_user.role != "superadmin":
            continue
        if current_user_role == "superadmin" and other_user.role != "admin":
            continue

        unread_count = db.query(func.count()).select_from(Message).filter(
            Message.sender_id == other_id,
            Message.receiver_id == current_user_id,
            Message.is_read == False
        ).scalar()

        chat_list.append({
            "user_id": other_user.id,
            "full_name": other_user.full_name,
            "role": other_user.role,
            "last_message": msg.message or msg.type,
            "timestamp": msg.timestamp,
            "unread_count": unread_count
        })

    return chat_list


def get_unread_count(current_user_id: int, db: Session):
    return db.query(func.count()).select_from(Message).filter(
        Message.receiver_id == current_user_id,
        Message.is_read == False
    ).scalar()


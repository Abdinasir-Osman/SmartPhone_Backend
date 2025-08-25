from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class MessageOut(BaseModel):
    id: int
    sender_id: int
    receiver_id: int
    message: Optional[str]
    type: str
    file_url: Optional[str]
    is_read: bool
    timestamp: datetime

    class Config:
        orm_mode = True

class UserOutBasic(BaseModel):
    id: int
    full_name: str
    role: str

    class Config:
        orm_mode = True
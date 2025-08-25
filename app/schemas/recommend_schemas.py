from pydantic import BaseModel
from typing import Optional

class PhoneOut(BaseModel):
    Brand: str
    Model: str
    RAM: str
    Storage: str
    Rating: float
    Price: float
    Image_URL: str
    similarity: Optional[float] = None
    Hybrid_Score: Optional[float] = None
    formatted_message: Optional[str] = None

    class Config:
        from_attributes = True

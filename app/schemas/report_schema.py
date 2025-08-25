# 📁 app/schemas/report_schema.py
from typing import Optional
from pydantic import BaseModel
from datetime import datetime

class AdminReportOut(BaseModel):
    admin_id: int
    admin_name: str
    order_id: int
    model_name:  Optional[str] = None 
    status: str
    reason: Optional[str]
    admin_action_time: datetime

    class Config:
        from_attributes = True

# ✅ For file download metadata (PDF/CSV reports)
class FileDownloadMeta(BaseModel):
    filename: str
    file_type: str
    download_url: str


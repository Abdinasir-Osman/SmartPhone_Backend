from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional, List
from app.controllers.report_controller import get_admin_actions
from app.schemas.report_schema import AdminReportOut
from app.utils.csv_export import export_to_csv, export_to_image, export_to_pdf
from app.utils.token import role_checker
from app.database import get_db

router = APIRouter(prefix="/super/reports", tags=["Admin Reports"])


@router.get("/data", response_model=List[AdminReportOut])
def get_admin_data(
    admin_id: Optional[int] = Query(None),
    action: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: bool = Depends(role_checker(["superadmin"]))
):
    return get_admin_actions(db, admin_id, action, start_date, end_date)


@router.get("/export/pdf")
def export_pdf(
    admin_id: Optional[int] = Query(None),
    action: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: bool = Depends(role_checker(["superadmin"]))
):
    data = get_admin_actions(db, admin_id, action, start_date, end_date)
    file_path = export_to_pdf([r.dict() for r in data])
    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename=file_path.split("/")[-1]
    )


@router.get("/export/csv")
def export_csv(
    admin_id: Optional[int] = Query(None),
    action: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: bool = Depends(role_checker(["superadmin"]))
):
    data = get_admin_actions(db, admin_id, action, start_date, end_date)
    file_path = export_to_csv([r.dict() for r in data])
    return FileResponse(
        path=file_path,
        media_type="text/csv",
        filename=file_path.split("/")[-1]
    )


@router.get("/export/image")
def export_image(
    admin_id: Optional[int] = Query(None),
    action: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: bool = Depends(role_checker(["superadmin"]))
):
    data = get_admin_actions(db, admin_id, action, start_date, end_date)
    file_path = export_to_image([r.dict() for r in data])
    return FileResponse(
        path=file_path,
        media_type="image/png",  # ama "image/jpeg" haddii aad jpeg isticmaasho
        filename=file_path.split("/")[-1]
    )

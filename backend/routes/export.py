from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.database.models import AnalysisSession

router = APIRouter(prefix="/api/v1/export", tags=["export"])


def _ensure_session_exists(analysis_id: str, db: Session) -> None:
    """Return 404 if the requested analysis_id does not exist in SQLite."""
    record = db.query(AnalysisSession).filter(AnalysisSession.analysis_id == analysis_id).first()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis session '{analysis_id}' not found.",
        )


@router.get("/pdf")
def export_pdf(
    analysis_id: str = Query(..., description="Analysis session ID to export as PDF."),
    db: Session = Depends(get_db),
) -> dict:
    """Stub endpoint ready to connect to reports/intake_exporter.py."""
    _ensure_session_exists(analysis_id, db)
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"PDF export for '{analysis_id}' is not yet wired to reports/intake_exporter.py.",
    )


@router.get("/qr")
def export_qr(
    analysis_id: str = Query(..., description="Analysis session ID to encode as a QR code."),
    db: Session = Depends(get_db),
) -> dict:
    """Stub endpoint ready to connect to reports/intake_exporter.py."""
    _ensure_session_exists(analysis_id, db)
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"QR export for '{analysis_id}' is not yet wired to reports/intake_exporter.py.",
    )

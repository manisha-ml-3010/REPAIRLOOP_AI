from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.database.models import AnalysisSession
from reports.intake_exporter import generate_intake_pdf, generate_intake_qr

router = APIRouter(prefix="/api/v1/export", tags=["export"])


def _get_session_or_404(analysis_id: str, db: Session) -> AnalysisSession:
    """Return AnalysisSession or raise 404 if the requested analysis_id does not exist."""
    record = db.query(AnalysisSession).filter(AnalysisSession.analysis_id == analysis_id).first()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis session '{analysis_id}' not found.",
        )
    return record


def _session_to_report_dict(record: AnalysisSession) -> dict:
    user_input = dict(record.user_input or {})
    meta = user_input.pop("_report_meta", {}) if isinstance(user_input.get("_report_meta"), dict) else {}
    model_estimates = meta.get("model_estimates") or {}
    return {
        "analysis_id": record.analysis_id,
        "created_at": record.created_at.isoformat(),
        "user_input": user_input,
        "device_category": user_input.get("device_category", "smartphone"),
        "brand": user_input.get("brand"),
        "model": user_input.get("model"),
        "agent_outputs": record.agent_outputs or {},
        "model_estimates": model_estimates,
        "memory_context": model_estimates.get("memory_context"),
        "warnings": meta.get("warnings") or [],
        "final_recommendation": record.final_recommendation,
    }


@router.get("/pdf")
def export_pdf(
    analysis_id: str = Query(..., description="Analysis session ID to export as PDF."),
    db: Session = Depends(get_db),
) -> Response:
    """Generate and stream a 1-page Technician Intake Sheet PDF via ReportLab."""
    record = _get_session_or_404(analysis_id, db)
    pdf_bytes = generate_intake_pdf(_session_to_report_dict(record))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="repairloop_intake_{analysis_id}.pdf"'},
    )


@router.get("/qr")
def export_qr(
    analysis_id: str = Query(..., description="Analysis session ID to encode as a QR code."),
    db: Session = Depends(get_db),
) -> Response:
    """Generate and stream a scannable Technician Intake QR PNG."""
    record = _get_session_or_404(analysis_id, db)
    qr_bytes = generate_intake_qr(_session_to_report_dict(record))
    return Response(
        content=qr_bytes,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="repairloop_qr_{analysis_id}.png"'},
    )
